#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import subprocess
import sys
from pathlib import Path

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from core.config import APP_DATA_DIR, db_config, ocr_config
from ui.app import FinancialApp


def _selftest() -> int:
    from services.database import db_service

    db_service.initialize_schema()
    db_ok = db_service.test_connection()
    tesseract = ocr_config.TESSERACT_CMD
    langs = subprocess.run(
        [tesseract, "--list-langs"],
        capture_output=True,
        text=True,
        check=False,
    )
    from PIL import Image, ImageDraw, ImageFont

    from services.ocr.ocr_service import OCRService

    image_path = APP_DATA_DIR / "selftest_ocr.png"
    image = Image.new("RGB", (640, 160), "white")
    draw = ImageDraw.Draw(image)
    draw.text((20, 50), "TOTAL 100.00", fill="black", font=ImageFont.load_default(size=32))
    image.save(image_path)
    extracted = OCRService().extract_text(str(image_path))
    ocr_ok = langs.returncode == 0 and bool(extracted.strip())
    print(f"datos: {APP_DATA_DIR}", flush=True)
    print(f"base: {db_config.describe()}", flush=True)
    print(f"db_ok: {db_ok}", flush=True)
    print(f"tesseract: {tesseract}", flush=True)
    print(f"ocr_lang: {ocr_config.OCR_LANG}", flush=True)
    print(f"ocr_ok: {ocr_ok}", flush=True)
    if not ocr_ok:
        print(langs.stderr.strip(), flush=True)
    return 0 if db_ok and ocr_ok else 1


def main() -> None:
    if "--selftest" in sys.argv:
        raise SystemExit(_selftest())
    FinancialApp().run()


if __name__ == "__main__":
    main()
