#!/usr/bin/env bash
# ============================================================
# Crea el rol, la base de datos y el esquema completo
# (todas las tablas y campos) en PostgreSQL.
#
# Uso:
#   ./scripts/setup_db.sh            # PostgreSQL local (pide tu sudo)
#   ./scripts/setup_db.sh --docker   # PostgreSQL via Docker Compose
#   ./scripts/setup_db.sh --yes      # no pedir confirmacion
#
# Variables opcionales (toman valores de .env o por defecto):
#   DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT
# ============================================================
set -euo pipefail

cd "$(dirname "$0")/.."

if [ -f .env ]; then
    set -a
    # shellcheck disable=SC1091
    . ./.env
    set +a
fi

DB_NAME="${DB_NAME:-financiera_db}"
DB_USER="${DB_USER:-financiera_user}"
DB_PASSWORD="${DB_PASSWORD:-financiera_password}"
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5432}"

SCHEMA="sql/schema.sql"
MODE="native"
ASSUME_YES="no"

for arg in "$@"; do
    case "$arg" in
        --docker) MODE="docker" ;;
        --yes|-y) ASSUME_YES="yes" ;;
        *) echo "Opcion desconocida: $arg"; exit 1 ;;
    esac
done

if [ ! -f "$SCHEMA" ]; then
    echo "ERROR: no se encontro $SCHEMA"
    exit 1
fi

if [ ! -f .env ] && [ -f .env.example ]; then
    cp .env.example .env
    echo "==> Creado .env a partir de .env.example"
fi

echo "============================================================"
echo " Base de datos: $DB_NAME"
echo " Usuario:       $DB_USER"
echo " Host:          $DB_HOST:$DB_PORT"
echo " Modo:          $MODE"
echo "============================================================"
echo "ATENCION: el esquema reinicia las tablas (DESTRUCTIVO si ya"
echo "existen datos)."

if [ "$ASSUME_YES" != "yes" ]; then
    read -r -p "Continuar? [s/N] " answer
    case "$answer" in
        s|S|si|SI|y|Y) ;;
        *) echo "Cancelado."; exit 0 ;;
    esac
fi

if [ "$MODE" = "docker" ]; then
    command -v docker >/dev/null || { echo "ERROR: docker no esta instalado"; exit 1; }
    echo "==> Levantando PostgreSQL con Docker Compose..."
    docker compose up -d postgres

    echo "==> Esperando a que PostgreSQL este listo..."
    for _ in $(seq 1 30); do
        if docker exec financiera_db pg_isready -U "$DB_USER" -d "$DB_NAME" >/dev/null 2>&1; then
            break
        fi
        sleep 1
    done

    echo "==> Aplicando esquema..."
    docker exec -i financiera_db \
        psql -v ON_ERROR_STOP=1 -U "$DB_USER" -d "$DB_NAME" < "$SCHEMA"
else
    command -v psql >/dev/null || { echo "ERROR: psql no esta instalado"; exit 1; }
    command -v sudo >/dev/null || { echo "ERROR: sudo no esta disponible"; exit 1; }

    echo "==> Creando rol '$DB_USER' (pide tu contrasena de sudo)..."
    sudo -u postgres psql -v ON_ERROR_STOP=1 -q <<SQL
DO \$\$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '${DB_USER}') THEN
        CREATE ROLE ${DB_USER} LOGIN PASSWORD '${DB_PASSWORD}';
    ELSE
        ALTER ROLE ${DB_USER} WITH LOGIN PASSWORD '${DB_PASSWORD}';
    END IF;
END
\$\$;
SQL

    echo "==> Creando base de datos '$DB_NAME' si no existe..."
    if ! sudo -u postgres psql -tAc \
        "SELECT 1 FROM pg_database WHERE datname='${DB_NAME}'" | grep -q 1; then
        sudo -u postgres createdb -O "$DB_USER" "$DB_NAME"
    fi

    echo "==> Aplicando esquema como '$DB_USER'..."
    PGPASSWORD="$DB_PASSWORD" psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" \
        -d "$DB_NAME" -v ON_ERROR_STOP=1 -q -f "$SCHEMA"
fi

echo "==> Verificando tablas creadas..."
if [ "$MODE" = "docker" ]; then
    docker exec -i financiera_db psql -U "$DB_USER" -d "$DB_NAME" -c "\dt"
else
    PGPASSWORD="$DB_PASSWORD" psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" \
        -d "$DB_NAME" -c "\dt"
fi

echo
echo "Listo. La base de datos esta creada con todas las tablas."
echo "Ejecuta la aplicacion con: ./run.sh"
