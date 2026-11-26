#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
from contextlib import contextmanager
from typing import Generator

from core.config import db_config
from core.exceptions import DatabaseConnectionError, DatabaseOperationError


class DatabaseService:
    """Database service for managing connections."""
    
    def __init__(self):
        self._engine = None
        self._session_factory = None
        self._initialize()
    
    def _initialize(self) -> None:
        """Initialize database engine and session factory."""
        try:
            if db_config.is_sqlite:
                sqlite_path = db_config.sqlite_path
                sqlite_path.parent.mkdir(parents=True, exist_ok=True)
                self._engine = create_engine(
                    db_config.url,
                    echo=False,
                    pool_pre_ping=True,
                    connect_args={"check_same_thread": False, "timeout": 30},
                )

                @event.listens_for(self._engine, "connect")
                def _sqlite_pragmas(dbapi_connection, connection_record):
                    cursor = dbapi_connection.cursor()
                    cursor.execute("PRAGMA foreign_keys=ON")
                    cursor.execute("PRAGMA busy_timeout=30000")
                    cursor.execute("PRAGMA journal_mode=WAL")
                    cursor.close()

            else:
                self._engine = create_engine(
                    db_config.url,
                    echo=False,
                    pool_pre_ping=True,
                    pool_size=5,
                    max_overflow=10,
                    pool_timeout=30,
                    pool_recycle=1800,
                )
            self._session_factory = sessionmaker(
                bind=self._engine,
                autocommit=False,
                autoflush=False,
                expire_on_commit=False,
            )
        except Exception as e:
            raise DatabaseConnectionError(f"Failed to initialize database: {str(e)}")
    
    @property
    def engine(self):
        """Get database engine."""
        return self._engine
    
    def create_session(self) -> Session:
        """Create a new database session."""
        try:
            if self._session_factory is None:
                raise DatabaseConnectionError("Database not initialized")
            return self._session_factory()
        except SQLAlchemyError as e:
            raise DatabaseOperationError(f"Failed to create session: {str(e)}")
    
    @contextmanager
    def session_scope(self) -> Generator[Session, None, None]:
        """Provide a transactional scope around a series of operations."""
        from core.exceptions import FinancialAppException

        session = self.create_session()
        try:
            yield session
            session.commit()
        except SQLAlchemyError as e:
            session.rollback()
            raise DatabaseOperationError(f"Database operation failed: {str(e)}")
        except FinancialAppException:
            session.rollback()
            raise
        except Exception as e:
            session.rollback()
            raise DatabaseOperationError(f"Unexpected error: {str(e)}")
        finally:
            session.close()
    
    def initialize_schema(self) -> None:
        """Create tables from models (dev bootstrap)."""
        # Import models so they register on Base.metadata
        import models.empresa  # noqa: F401
        import models.seguro  # noqa: F401
        import models.vendedor  # noqa: F401
        import models.historial_cambio_nivel  # noqa: F401
        import models.producto_financiero  # noqa: F401
        import models.venta  # noqa: F401
        import models.comision_diferencial  # noqa: F401
        import models.ingreso  # noqa: F401
        import models.categoria_egreso  # noqa: F401
        import models.egreso  # noqa: F401
        import models.factura  # noqa: F401
        import models.factura_detalle  # noqa: F401
        from models import Base
        from models.categoria_egreso import CategoriaEgreso
        from sqlalchemy import select

        try:
            Base.metadata.create_all(self._engine)
            # Seed default expense categories if table empty
            with self.session_scope() as session:
                count = session.scalar(select(CategoriaEgreso.id).limit(1))
                if count is None:
                    defaults = [
                        ("Oficina", "Gastos de papelería, útiles de oficina"),
                        ("Transporte", "Gasolina, viáticos, transporte"),
                        ("Comunicaciones", "Teléfono, internet"),
                        ("Servicios", "Agua, luz, renta"),
                        ("Software", "Licencias, herramientas"),
                        ("Impuestos", "IVA, ISR, otros impuestos"),
                        ("Publicidad", "Marketing y publicidad"),
                        ("Otros", "Gastos diversos"),
                    ]
                    for nombre, desc in defaults:
                        session.add(CategoriaEgreso(nombre=nombre, descripcion=desc))
        except SQLAlchemyError as e:
            raise DatabaseConnectionError(f"Failed to initialize schema: {str(e)}")

    def test_connection(self) -> bool:
        """Test database connection."""
        from sqlalchemy import text

        try:
            with self.session_scope() as session:
                session.execute(text("SELECT 1"))
            return True
        except Exception:
            return False


# Global database service instance
db_service = DatabaseService()
