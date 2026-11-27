# Herramienta Financiera - Corretaje de Seguros

Herramienta financiera local (escritorio) y profesional para una empresa de corretaje de seguros. Ejecutable de forma estrictamente local y multiplataforma (Windows, macOS, Linux), sin depender de servicios web.

## Características

- **Cálculo de Comisiones**: Comisión por producto y nivel, prima en Bs.S o USD, tasa del día y recibo de liquidación
- **Red de Reclutamiento**: Jerarquía de asesores con árbol y diferenciales de comisión hasta la raíz
- **Carga de Facturas con OCR Local**: Extracción automática de datos usando Tesseract OCR
- **Gestión de Ingresos y Egresos**: Registro completo con historial y filtros
- **Catálogo de Seguros**: Gestión de productos de seguro
- **Base de Datos Local**: PostgreSQL en desarrollo, SQLite embebida en el paquete de escritorio
- **100% Local**: Sin envío de datos a servicios externos

## Ejecutable de un clic

Los paquetes de escritorio incluyen Python, SQLite embebida y Tesseract OCR. El usuario final no necesita instalar PostgreSQL, Python ni Tesseract.

- **Windows**: extraer el ZIP y hacer doble clic en `Iniciar.bat` o `HerramientaFinanciera.exe`.
- **macOS**: extraer el ZIP, arrastrar `HerramientaFinanciera.app` a Aplicaciones y abrirla. Si macOS la bloquea por venir de internet, haz clic derecho → **Abrir**, o ejecuta `xattr -d com.apple.quarantine HerramientaFinanciera.app`.
- **Linux**: extraer el ZIP, dar permiso de ejecución a `Iniciar.sh` y abrirlo.

Los datos se crean automáticamente en el directorio de usuario de la aplicación. Se puede cambiar la ubicación con `APP_DATA_DIR` o `DB_PATH` antes de iniciar.

## Requisitos Previos

Para **ejecutar el paquete**: solo descomprimir y abrir el ejecutable de tu sistema.

Para **desarrollar o empaquetar desde el código**:

- [Python 3.10+](https://www.python.org/)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) o Docker Engine + Docker Compose
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) (incluido en Dockerfile para contenedor; para ejecución local instalar manualmente)

## Instalación Rápida

### 1. Clonar/Configurar Proyecto

```bash
cd /home/vixt0/Projects/Herramienta\ financiera
```

### 2. Configurar Variables de Entorno

```bash
cp .env.example .env
```

Editar `.env` según configuración local si es necesario.

### 3. Crear la Base de Datos (rol + base + esquema completo)

El esquema (`sql/schema.sql`) se genera desde los modelos y contiene **todas las
tablas y campos**. Hay un script que crea el rol, la base de datos y aplica el
esquema:

```bash
# PostgreSQL local (pedirá tu contraseña de sudo)
./scripts/setup_db.sh

# o usando Docker Compose (levanta el contenedor y aplica el esquema)
./scripts/setup_db.sh --docker
```

También puedes levantar la base con Docker directamente (el esquema se aplica
automáticamente la primera vez que se crea el volumen):

```bash
docker compose up -d postgres
```

Regenerar el esquema tras cambiar un modelo:

```bash
.venv/bin/python scripts/generate_schema.py
```

### 4. Crear Entorno Virtual e Instalar Dependencias

#### Linux/macOS
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

#### Windows
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 5. Ejecutar la Aplicación

#### Opción A: Lanzador (recomendado)
```bash
# Linux/macOS
./run.sh

# Windows
run.bat
```

#### Opción B: Manual (activando el venv primero)
```bash
source .venv/bin/activate   # Linux/macOS
.venv\Scripts\activate      # Windows
python main.py
```

> **Nota:** usar `python main.py` sin activar el entorno virtual falla con
> `ModuleNotFoundError: No module named 'customtkinter'` porque usa el Python del sistema.

## Empaquetar desde el código

```bash
.venv/bin/pip install -r requirements-packaging.txt
.venv/bin/python scripts/build_desktop.py
```

El script copia Tesseract y sus datos de idioma dentro del paquete, genera `dist/HerramientaFinanciera-1.0.0-<so>.zip` y deja el ejecutable listo para abrir con un clic. Para verificar el paquete:

```bash
./dist/HerramientaFinanciera/HerramientaFinanciera --selftest
```

Windows y macOS deben empaquetarse en un equipo de ese sistema. El workflow `.github/workflows/build.yml` genera los tres artefactos en runners de GitHub Actions. En macOS el build copia el paquete `cv2` completo dentro de la `.app` para evitar el error `recursion is detected during loading of "cv2" binary extensions`.

## Estructura del Proyecto

```
Herramienta financiera/
├── src/
│   ├── core/           # Configuración, excepciones, constantes
│   ├── models/         # Modelos SQLAlchemy
│   ├── repositories/   # Acceso a datos (DAO)
│   ├── services/       # Lógica de negocio (OCR, DB)
│   ├── ui/             # Interfaz gráfica (CustomTkinter)
│   │   ├── views/      # Vistas/pantallas
│   │   ├── components/ # Componentes reutilizables
│   │   └── styles/     # Estilos y temas
│   ├── utils/          # Utilidades
│   └── config/         # Configuraciones
├── data/               # Volúmenes persistentes (Postgres)
├── sql/                # schema.sql (esquema generado desde los modelos)
├── scripts/            # setup_db.sh, generate_schema.py
├── tests/              # Pruebas
├── assets/             # Recursos (iconos, imágenes)
├── docs/               # Documentación
├── docker-compose.yml  # Configuración Docker
├── requirements.txt    # Dependencias Python
└── main.py             # Punto de entrada
```

## Documentación

- [AGENTS.md](AGENTS.md) - Contexto completo para agentes IA (canónico)
- [AGENTS_CONTEXT.md](AGENTS_CONTEXT.md) - Espejo de compatibilidad del contexto
- [docs/](docs/) - Documentación detallada

## Desarrollo

### Ejecutar Tests
```bash
python -m pytest tests/ -q
```

### Formatear Código
```bash
black src/
```

### Linting
```bash
flake8 src/
mypy src/
```

## Notas de Seguridad

- **100% Local**: Todos los datos se almacenan únicamente en la base local (PostgreSQL en desarrollo, SQLite en el paquete)
- **Sin Nube**: No hay sincronización con servicios externos
- **Multiplataforma**: Funciona en Windows, macOS y Linux
