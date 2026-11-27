#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import argparse
import importlib.util
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Sequence

ROOT = Path(__file__).resolve().parents[1]
APP_NAME = "HerramientaFinanciera"
DEFAULT_VERSION = os.getenv("APP_VERSION", "1.0.0")
LINUX_SYSTEM_LIBS = (
    "libc.so",
    "ld-linux",
    "libpthread.so",
    "libdl.so",
    "libm.so",
    "libstdc++.so",
    "libgcc_s.so",
)


def _run(command: Sequence[str | Path]) -> None:
    subprocess.run([str(part) for part in command], cwd=ROOT, check=True)


def find_tesseract() -> Path:
    candidates: list[Path] = []
    configured = os.getenv("TESSERACT_CMD")
    if configured:
        candidates.append(Path(configured))
    found = shutil.which("tesseract")
    if found:
        candidates.append(Path(found))
    if sys.platform == "win32":
        program_files = os.getenv("ProgramFiles")
        if program_files:
            candidates.append(Path(program_files) / "Tesseract-OCR" / "tesseract.exe")
    if sys.platform == "darwin":
        candidates.extend(
            [
                Path("/opt/homebrew/bin/tesseract"),
                Path("/usr/local/bin/tesseract"),
            ]
        )
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    raise RuntimeError(
        "No se encontró Tesseract. Instálalo o define TESSERACT_CMD con la ruta al ejecutable."
    )


def find_tessdata(tesseract_exe: Path) -> Path:
    roots: list[Path] = []
    configured = os.getenv("TESSDATA_PREFIX")
    if configured:
        roots.append(Path(configured))
    roots.extend(
        [
            tesseract_exe.parent / "tessdata",
            tesseract_exe.parent / "share" / "tessdata",
            tesseract_exe.parent.parent / "share" / "tessdata",
        ]
    )
    if sys.platform == "linux":
        roots.append(Path("/usr/share/tessdata"))
        roots.extend(sorted(Path("/usr/share/tesseract-ocr").glob("*/tessdata")))
    if sys.platform == "darwin":
        roots.extend(sorted(Path("/opt/homebrew/share").glob("tesseract*/tessdata")))
        roots.extend(sorted(Path("/usr/local/share").glob("tesseract*/tessdata")))
    for root in roots:
        if root.is_dir() and any(root.glob("*.traineddata")):
            return root.resolve()
    raise RuntimeError(
        "No se encontró tessdata. Define TESSDATA_PREFIX con la carpeta de datos de Tesseract."
    )


def _linux_linked_libs(path: Path) -> list[Path]:
    output = subprocess.check_output(["ldd", str(path)], text=True, stderr=subprocess.DEVNULL)
    libs: list[Path] = []
    for line in output.splitlines():
        match = re.search(r"=>\s+(/\S+)", line)
        if match:
            libs.append(Path(match.group(1)))
        elif line.strip().startswith("/"):
            libs.append(Path(line.strip().split()[0]))
    return libs


def _macos_linked_libs(path: Path) -> list[Path]:
    output = subprocess.check_output(["otool", "-L", str(path)], text=True)
    libs: list[Path] = []
    for line in output.splitlines()[1:]:
        entry = line.strip().split(" (")[0]
        if entry.startswith(("/opt/homebrew/", "/usr/local/")):
            libs.append(Path(entry))
    return libs


def copy_linux_libs(tesseract_exe: Path, lib_dir: Path) -> None:
    pending = _linux_linked_libs(tesseract_exe)
    copied: set[str] = set()
    while pending:
        source = pending.pop().resolve()
        name = source.name
        if not source.is_file() or name in copied:
            continue
        if any(name.startswith(prefix) for prefix in LINUX_SYSTEM_LIBS):
            continue
        copied.add(name)
        target = lib_dir / name
        if not target.exists():
            shutil.copy2(source, target)
        pending.extend(_linux_linked_libs(source))


def copy_macos_libs(tesseract_exe: Path, lib_dir: Path) -> None:
    mapping: dict[str, Path] = {}
    pending = _macos_linked_libs(tesseract_exe)
    while pending:
        source = pending.pop().resolve()
        if not source.is_file() or source.name in mapping:
            continue
        target = lib_dir / source.name
        if not target.exists():
            shutil.copy2(source, target)
        mapping[source.name] = source
        pending.extend(_macos_linked_libs(source))
    for binary in [tesseract_exe, *[lib_dir / name for name in mapping]]:
        output = subprocess.check_output(["otool", "-L", str(binary)], text=True)
        for line in output.splitlines()[1:]:
            old = line.strip().split(" (")[0]
            for name, source in mapping.items():
                if old == str(source) or old.endswith(f"/{name}"):
                    _run(
                        [
                            "install_name_tool",
                            "-change",
                            old,
                            f"@executable_path/../lib/{name}",
                            binary,
                        ]
                    )
    for name in mapping:
        _run(["install_name_tool", "-id", f"@executable_path/../lib/{name}", lib_dir / name])
        _run(["codesign", "--force", "--sign", "-", lib_dir / name])
    _run(["codesign", "--force", "--sign", "-", tesseract_exe])


def prepare_vendor(staging: Path) -> None:
    if staging.exists():
        shutil.rmtree(staging)
    tesseract_exe = find_tesseract()
    tessdata = find_tessdata(tesseract_exe)
    bin_dir = staging / "bin"
    lib_dir = staging / "lib"
    data_dir = staging / "tessdata"
    bin_dir.mkdir(parents=True)
    lib_dir.mkdir(parents=True)
    shutil.copy2(tesseract_exe, bin_dir / tesseract_exe.name)
    shutil.copytree(tessdata, data_dir)
    if sys.platform == "win32":
        for dll in tesseract_exe.parent.glob("*.dll"):
            shutil.copy2(dll, bin_dir / dll.name)
    elif sys.platform == "linux":
        copy_linux_libs(tesseract_exe, lib_dir)
    elif sys.platform == "darwin":
        copy_macos_libs(tesseract_exe, lib_dir)


def _write_launcher(artifact: Path) -> None:
    if sys.platform == "win32":
        launcher = artifact / "Iniciar.bat"
        launcher.write_text('@echo off\ncd /d "%~dp0"\nstart "" "HerramientaFinanciera.exe" %*\n')
    elif sys.platform.startswith("linux"):
        launcher = artifact / "Iniciar.sh"
        launcher.write_text(
            '#!/usr/bin/env bash\nset -e\ncd "$(dirname "$0")"\nexec ./HerramientaFinanciera "$@"\n'
        )
        launcher.chmod(0o755)


def _write_version(artifact: Path, version: str) -> None:
    target = (
        artifact / "Contents" / "Resources" / "VERSION.txt"
        if artifact.suffix == ".app"
        else artifact / "VERSION.txt"
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(f"{APP_NAME}\n{version}\n")


def _fix_macos_cv2_bundle(artifact: Path) -> None:
    try:
        import cv2
    except ImportError as exc:
        print(f"No se pudo preparar cv2 para macOS: {exc}")
        return
    source = Path(cv2.__file__).resolve().parent
    resources = artifact / "Contents" / "Resources" / "cv2"
    frameworks = artifact / "Contents" / "Frameworks" / "cv2"

    def remove(path: Path) -> None:
        if path.is_symlink() or path.exists():
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path)
            else:
                path.unlink()

    remove(resources)
    remove(frameworks)
    frameworks.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, frameworks, ignore=shutil.ignore_patterns("__pycache__"))

    config_content = (
        "import os\n"
        "BINARIES_PATHS = [os.path.dirname(os.path.abspath(__file__))]\n"
        "PYTHON_EXTENSIONS_PATHS = [os.path.dirname(os.path.abspath(__file__))]\n"
    )
    configs = [frameworks / "config.py", *sorted(frameworks.glob("config-*.py"))]
    for config_path in configs:
        config_path.write_text(config_content, encoding="utf-8")

    resources.parent.mkdir(parents=True, exist_ok=True)
    resources.symlink_to("../Frameworks/cv2", target_is_directory=True)


def _codesign_macos(artifact: Path) -> None:
    subprocess.run(["xattr", "-cr", str(artifact)], check=False)
    main_exe = artifact / "Contents" / "MacOS" / APP_NAME
    commands: list[list[str | Path]] = []
    if main_exe.exists():
        commands.append(["codesign", "--force", "--sign", "-", main_exe])
    commands.append(["codesign", "--force", "--deep", "--sign", "-", artifact])
    commands.append(["codesign", "--force", "--sign", "-", artifact])
    for command in commands:
        result = subprocess.run(
            [str(part) for part in command],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            detail = result.stderr.strip() or result.stdout.strip()
            print(f"No se pudo firmar {command[-1]}, se continúa sin esa firma: {detail}")


def build(args: argparse.Namespace) -> Path:
    if importlib.util.find_spec("PyInstaller") is None:
        raise RuntimeError("Instala PyInstaller: pip install -r requirements-packaging.txt")

    version = args.version
    staging = ROOT / "build" / "vendor"
    dist_dir = ROOT / "dist"
    work_dir = ROOT / "build" / "pyinstaller"
    prepare_vendor(staging)

    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--name",
        APP_NAME,
        "--paths",
        str(ROOT / "src"),
        "--distpath",
        str(dist_dir),
        "--workpath",
        str(work_dir),
        "--specpath",
        str(work_dir),
        "--add-data",
        f"{staging}{os.pathsep}tesseract",
        "--collect-data",
        "reportlab",
        "--collect-submodules",
        "reportlab",
        "--collect-all=cv2",
        "--hidden-import",
        "PIL._tkinter_finder",
        "--hidden-import",
        "sqlalchemy.dialects.sqlite",
        "--hidden-import",
        "pytesseract",
        "--hidden-import",
        "cv2",
        "--exclude-module",
        "pandas",
        "--exclude-module",
        "pytest",
        "--exclude-module",
        "mypy",
        "--exclude-module",
        "black",
        "--exclude-module",
        "flake8",
        "--exclude-module",
        "alembic",
    ]
    if not args.console:
        command.append("--windowed")
    command.append(str(ROOT / "main.py"))
    _run(command)

    artifact = dist_dir / f"{APP_NAME}.app" if sys.platform == "darwin" else dist_dir / APP_NAME
    if not artifact.exists():
        raise RuntimeError(f"No se generó el artefacto esperado: {artifact}")

    _write_launcher(artifact)
    _write_version(artifact, version)
    if sys.platform == "darwin":
        _fix_macos_cv2_bundle(artifact)
        _codesign_macos(artifact)
    return artifact


def make_archive(artifact: Path, version: str) -> Path:
    system = platform_key()
    archive = ROOT / "dist" / f"{APP_NAME}-{version}-{system}"
    if sys.platform == "darwin":
        _run(
            [
                "ditto",
                "-c",
                "-k",
                "--sequesterRsrc",
                "--keepParent",
                artifact,
                f"{archive}.zip",
            ]
        )
    else:
        shutil.make_archive(
            str(archive),
            "zip",
            root_dir=artifact.parent,
            base_dir=artifact.name,
        )
    return Path(f"{archive}.zip")


def platform_key() -> str:
    if sys.platform == "win32":
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    return "linux"


def main() -> None:
    parser = argparse.ArgumentParser(description="Empaqueta la aplicación para escritorio")
    parser.add_argument("--version", default=DEFAULT_VERSION)
    parser.add_argument("--console", action="store_true")
    args = parser.parse_args()
    try:
        artifact = build(args)
        archive = make_archive(artifact, args.version)
    except (RuntimeError, subprocess.CalledProcessError, OSError) as exc:
        raise SystemExit(f"Error al empaquetar: {exc}") from exc
    print(f"Artefacto: {artifact}")
    print(f"ZIP: {archive}")


if __name__ == "__main__":
    main()
