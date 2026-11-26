#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
from pathlib import Path

from dotenv import load_dotenv


def _env(name: str, default: str) -> str:
    value = os.getenv(name)
    return default if value is None or value == "" else value


IS_FROZEN = getattr(sys, "frozen", False)
SOURCE_DIR = Path(__file__).resolve().parent.parent.parent
APP_DIR = Path(sys.executable).resolve().parent if IS_FROZEN else SOURCE_DIR
BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", APP_DIR))
APP_SLUG = "HerramientaFinanciera"

if sys.platform == "win32":
    _DEFAULT_APP_DATA = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / APP_SLUG
elif sys.platform == "darwin":
    _DEFAULT_APP_DATA = Path.home() / "Library" / "Application Support" / APP_SLUG
else:
    _DEFAULT_APP_DATA = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / APP_SLUG

APP_DATA_DIR = Path(_env("APP_DATA_DIR", str(_DEFAULT_APP_DATA))).expanduser().resolve()
APP_DATA_DIR.mkdir(parents=True, exist_ok=True)

load_dotenv(dotenv_path=SOURCE_DIR / ".env")
load_dotenv(dotenv_path=APP_DATA_DIR / ".env")

BASE_DIR = BUNDLE_DIR
DATA_DIR = APP_DATA_DIR
ASSETS_DIR = BUNDLE_DIR / "assets"
SQL_DIR = BUNDLE_DIR / "sql"


class DatabaseConfig:
    """Database configuration class."""

    MODE = _env("FINANCIERA_DB_MODE", "sqlite" if IS_FROZEN else "postgresql").lower()
    HOST = os.getenv("DB_HOST", "localhost")
    PORT = int(os.getenv("DB_PORT", 5432))
    NAME = os.getenv("DB_NAME", "financiera_db")
    USER = os.getenv("DB_USER", "financiera_user")
    PASSWORD = os.getenv("DB_PASSWORD", "financiera_password")

    @property
    def is_sqlite(self) -> bool:
        return self.MODE == "sqlite"

    @property
    def sqlite_path(self) -> Path:
        return Path(_env("DB_PATH", str(APP_DATA_DIR / "financiera.db"))).expanduser().resolve()

    @property
    def url(self) -> str:
        if self.is_sqlite:
            return f"sqlite:///{self.sqlite_path.as_posix()}"
        return f"postgresql+psycopg2://{self.USER}:{self.PASSWORD}@{self.HOST}:{self.PORT}/{self.NAME}"

    @property
    def sync_url(self) -> str:
        return self.url

    def describe(self) -> str:
        if self.is_sqlite:
            return f"SQLite portable: {self.sqlite_path}"
        return f"PostgreSQL local: {self.HOST}:{self.PORT}/{self.NAME}"


def _resolve_ocr_langs(requested: str, tessdata: Path) -> str:
    if not tessdata.exists():
        return requested
    available = {path.stem for path in tessdata.glob("*.traineddata")}
    selected = [lang for lang in requested.split("+") if lang in available]
    return "+".join(selected) if selected else requested


class OCRConfig:
    """OCR configuration class."""

    BUNDLED_DIR = BUNDLE_DIR / "tesseract"
    BUNDLED_BIN_DIR = BUNDLED_DIR / "bin"
    BUNDLED_LIB_DIR = BUNDLED_DIR / "lib"
    BUNDLED_TESSDATA = BUNDLED_DIR / "tessdata"

    if IS_FROZEN and BUNDLED_BIN_DIR.exists():
        os.environ["PATH"] = str(BUNDLED_BIN_DIR) + os.pathsep + os.environ.get("PATH", "")
        if sys.platform == "linux" and BUNDLED_LIB_DIR.exists():
            os.environ["LD_LIBRARY_PATH"] = (
                str(BUNDLED_LIB_DIR) + os.pathsep + os.environ.get("LD_LIBRARY_PATH", "")
            )
        if sys.platform == "darwin" and BUNDLED_LIB_DIR.exists():
            os.environ["DYLD_LIBRARY_PATH"] = (
                str(BUNDLED_LIB_DIR) + os.pathsep + os.environ.get("DYLD_LIBRARY_PATH", "")
            )

    _BUNDLED_EXE = BUNDLED_BIN_DIR / ("tesseract.exe" if sys.platform == "win32" else "tesseract")

    TESSERACT_CMD = _env(
        "TESSERACT_CMD", str(_BUNDLED_EXE) if _BUNDLED_EXE.exists() else "tesseract"
    )

    if BUNDLED_TESSDATA.exists():
        os.environ.setdefault("TESSDATA_PREFIX", str(BUNDLED_TESSDATA))

    OCR_LANG = _resolve_ocr_langs(_env("OCR_LANG", "spa+eng"), BUNDLED_TESSDATA)
    CONFIDENCE_THRESHOLD = float(os.getenv("OCR_CONFIDENCE_THRESHOLD", 60.0))


class AppConfig:
    """Application configuration class."""

    NAME = os.getenv("APP_NAME", "Herramienta Financiera - Corretaje de Seguros")
    VERSION = os.getenv("APP_VERSION", "1.0.0")
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"

    WINDOW_WIDTH = int(os.getenv("WINDOW_WIDTH", 1320))
    WINDOW_HEIGHT = int(os.getenv("WINDOW_HEIGHT", 720))
    MIN_WIDTH = int(os.getenv("MIN_WIDTH", 1040))
    MIN_HEIGHT = int(os.getenv("MIN_HEIGHT", 620))


db_config = DatabaseConfig()
ocr_config = OCRConfig()
app_config = AppConfig()
