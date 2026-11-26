#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate sql/schema.sql from the SQLAlchemy models (source of truth).

Run:  .venv/bin/python scripts/generate_schema.py
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sqlalchemy.dialects import postgresql  # noqa: E402
from sqlalchemy.schema import CreateIndex, CreateTable  # noqa: E402

# Register all models
import models.empresa  # noqa: F401, E402
import models.seguro  # noqa: F401, E402
import models.vendedor  # noqa: F401, E402
import models.venta  # noqa: F401, E402
import models.comision_diferencial  # noqa: F401, E402
import models.ingreso  # noqa: F401, E402
import models.categoria_egreso  # noqa: E402
import models.egreso  # noqa: F401, E402
import models.factura  # noqa: F401, E402
import models.factura_detalle  # noqa: F401, E402
from models import Base  # noqa: E402

# Column-name -> SQL default expression (applied to generated DDL)
COLUMN_DEFAULTS = {
    "created_at": "now()",
    "updated_at": "now()",
    "fecha": "CURRENT_DATE",
    "fecha_venta": "CURRENT_DATE",
    "fecha_factura": "CURRENT_DATE",
    "activo": "true",
    "usuario_editado": "false",
}

# (table, column) pairs that get a performance index
INDEXED_COLUMNS = [
    ("empresas", "activo"),
    ("ventas", "vendedor_id"),
    ("ventas", "seguro_id"),
    ("ventas", "fecha_venta"),
    ("ingresos", "fecha"),
    ("ingresos", "tipo"),
    ("egresos", "fecha"),
    ("egresos", "categoria_id"),
    ("facturas", "fecha_factura"),
    ("seguros", "empresa_id"),
    ("seguros", "codigo"),
    ("vendedores", "activo"),
    ("vendedores", "asesor_superior_id"),
    ("comisiones_diferenciales", "venta_id"),
    ("comisiones_diferenciales", "asesor_id"),
]

SEED_CATEGORIAS = [
    ("Oficina", "Gastos de papelería, útiles de oficina"),
    ("Transporte", "Gasolina, viáticos, transporte"),
    ("Comunicaciones", "Teléfono, internet"),
    ("Servicios", "Agua, luz, renta"),
    ("Software", "Licencias, herramientas"),
    ("Impuestos", "IVA, ISR, otros impuestos"),
    ("Publicidad", "Marketing y publicidad"),
    ("Otros", "Gastos diversos"),
]

dialect = postgresql.dialect()


def apply_defaults(table, ddl: str) -> str:
    """Inject DEFAULT clauses for known columns (SQLAlchemy ignores
    server_default assigned after Column creation)."""
    for column in table.columns:
        default = COLUMN_DEFAULTS.get(column.name)
        if default is None:
            continue
        pattern = re.compile(rf"(\t{re.escape(column.name)} .*?)(,\s*\n)")

        def repl(match: re.Match) -> str:
            if "DEFAULT" in match.group(1):
                return match.group(0)
            return f"{match.group(1)} DEFAULT {default}{match.group(2)}"

        ddl = pattern.sub(repl, ddl, count=1)
    return ddl


tables = Base.metadata.sorted_tables

lines: list[str] = []
lines.append("-- ============================================================")
lines.append("-- Herramienta Financiera - Corretaje de Seguros")
lines.append("-- Esquema PostgreSQL generado automaticamente desde los modelos")
lines.append("-- (src/models/*.py). NO editar a mano: regenerar con")
lines.append("--   .venv/bin/python scripts/generate_schema.py")
lines.append("-- ============================================================")
lines.append("")
lines.append("-- Reinicio limpio (DESTRUCTIVO: elimina los datos existentes)")
lines.append("BEGIN;")

for table in reversed(tables):
    lines.append(f"DROP TABLE IF EXISTS {table.name} CASCADE;")

lines.append("")
lines.append("-- Tablas")

for table in tables:
    ddl = apply_defaults(table, str(CreateTable(table).compile(dialect=dialect)))
    lines.append(ddl.strip() + ";")
    for index in table.indexes:
        lines.append(str(CreateIndex(index).compile(dialect=dialect)).strip() + ";")
    lines.append("")

lines.append("-- Indices adicionales de rendimiento")
for table_name, column_name in INDEXED_COLUMNS:
    lines.append(
        f"CREATE INDEX IF NOT EXISTS idx_{table_name}_{column_name} "
        f"ON {table_name} ({column_name});"
    )

lines.append("")
lines.append("-- Datos iniciales: categorias de egreso")
lines.append("INSERT INTO categorias_egreso (nombre, descripcion) VALUES")
lines.append(",\n".join(f"    ('{n}', '{d}')" for n, d in SEED_CATEGORIAS))
lines.append("ON CONFLICT (nombre) DO NOTHING;")
lines.append("")
lines.append("COMMIT;")
lines.append("")

output = ROOT / "sql" / "schema.sql"
output.write_text("\n".join(lines))

print(f"Escrito: {output}")
print(f"Tablas: {len(tables)}")
for table in tables:
    print(f"  - {table.name}: {', '.join(c.name for c in table.columns)}")
