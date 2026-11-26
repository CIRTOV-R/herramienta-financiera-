#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from logging.config import fileConfig
from pathlib import Path
import sys

from sqlalchemy import engine_from_config, pool
from alembic import context

# Ensure src is importable
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from core.config import db_config  # noqa: E402

# Import all models so metadata is complete
import models.empresa  # noqa: F401, E402
import models.seguro  # noqa: F401, E402
import models.vendedor  # noqa: F401, E402
import models.historial_cambio_nivel  # noqa: F401, E402
import models.producto_financiero  # noqa: F401, E402
import models.venta  # noqa: F401, E402
import models.comision_diferencial  # noqa: F401, E402
import models.ingreso  # noqa: F401, E402
import models.categoria_egreso  # noqa: F401, E402
import models.egreso  # noqa: F401, E402
import models.factura  # noqa: F401, E402
import models.factura_detalle  # noqa: F401, E402
from models import Base  # noqa: E402

config = context.config
config.set_main_option("sqlalchemy.url", db_config.url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
