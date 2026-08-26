"""Build the portable Windows release: release/AccountHub + distribution ZIP.

Usage:
    python build.py            # full build (PyInstaller + browser + ZIP)
    python build.py --no-zip   # skip the ZIP step

Prerequisites:
    pip install -r requirements-dev.txt
    python scripts/setup-browser.py   # downloads the pinned Chromium
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
BUILD_DIR = ROOT / "build"
DIST = BUILD_DIR / "dist"
RELEASE = ROOT / "release"
APP_NAME = "AccountHub"
APP_DIR = RELEASE / APP_NAME


def app_version() -> str:
    text = (SRC / "accounthub" / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r'__version__\s*=\s*"([^"]+)"', text)
    if not match:
        raise SystemExit("Could not read __version__ from src/accounthub/__init__.py")
    return match.group(1)


def ensure_icon() -> Path:
    assets = ROOT / "assets"
    assets.mkdir(exist_ok=True)
    icon = assets / "icon.ico"
    if icon.exists():
        return icon
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    sys.path.insert(0, str(SRC))
    from PySide6.QtGui import QGuiApplication

    app = QGuiApplication([])
    from accounthub.ui.icons import write_ico

    write_ico(icon)
    app.quit()
    return icon


def version_file(version: str) -> Path:
    parts = tuple(int(p) for p in version.split(".")[:3]) + (0,)
    content = f"""# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={parts},
    prodvers={parts},
    mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', 'AccountHub'),
      StringStruct('FileDescription', 'AccountHub - Multi-Account Browser Session Manager'),
      StringStruct('FileVersion', '{version}'),
      StringStruct('InternalName', 'AccountHub'),
      StringStruct('LegalCopyright', '(c) AccountHub contributors'),
      StringStruct('OriginalFilename', 'AccountHub.exe'),
      StringStruct('ProductName', 'AccountHub'),
      StringStruct('ProductVersion', '{version}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""
    BUILD_DIR.mkdir(exist_ok=True)
    path = BUILD_DIR / "version.txt"
    path.write_text(content, encoding="utf-8")
    return path


def run_pyinstaller(icon: Path, version_path: Path) -> None:
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--onedir", "--windowed",
        "--name", APP_NAME,
        "--icon", str(icon),
        "--version-file", str(version_path),
        "--distpath", str(DIST),
        "--workpath", str(BUILD_DIR / "work"),
        "--specpath", str(BUILD_DIR),
        str(SRC / "main.py"),
    ]
    print("+ PyInstaller:", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, cwd=ROOT)


README_TXT = """AccountHub v{version} - Portable Multi-Account Browser Session Manager
=====================================================================

WHAT IS THIS?
  AccountHub gives every account you use on a website its own isolated,
  persistent browser session. Click an account, its browser opens already
  logged in - no signing out and back in to switch accounts.

QUICK START
  1. Double-click AccountHub.exe (no installation required).
  2. Click "+ Add Account", give the account a name.
  3. The account's browser window opens. Log in to your website once.
  4. Close the window whenever you like. Next time you click the account,
     the session is still there.

PORTABLE USAGE
  Keep the whole folder together (AccountHub.exe, browser/, config/,
  sessions/, logs/). You can copy it to another Windows 10/11 x64 PC and
  run it directly. Sessions live inside this folder - move the folder and
  your sessions move with it.

WHERE DATA LIVES
  browser/    bundled Chromium (do not delete)
  config/     account list + settings (no passwords are ever stored)
  sessions/   one isolated browser profile per account
  logs/       diagnostic log files

TROUBLESHOOTING
  - "The bundled browser could not be found": the browser/ folder must sit
    next to AccountHub.exe.
  - "This account's browser is currently running": close that account's
    browser window before resetting or deleting the account.
  - A site logged you out: the website invalidated the session. Open the
    account and log in again - AccountHub will preserve the new session.

VERIFY A BUILD (optional)
  AccountHub.exe --selftest   runs headless integrity checks and exits.

SECURITY NOTES
  - Session data (cookies, logins) is stored unencrypted inside sessions/,
    exactly like a normal browser profile. Protect the folder accordingly.
  - AccountHub never stores passwords and never sends data anywhere.

AccountHub v{version} - MIT License
"""


def assemble(version: str) -> None:
    browser_src = ROOT / "browser" / "chrome-win64"
    if not (browser_src / "chrome.exe").exists():
        raise SystemExit(
            "Bundled browser is missing. Run: python scripts/setup-browser.py"
        )
    if APP_DIR.exists():
        shutil.rmtree(APP_DIR)
    APP_DIR.mkdir(parents=True)
    shutil.copytree(DIST / APP_NAME, APP_DIR, dirs_exist_ok=True)
    shutil.copytree(browser_src, APP_DIR / "browser" / "chrome-win64")
    for sub in ("config", "sessions", "logs"):
        (APP_DIR / sub).mkdir(exist_ok=True)
    (APP_DIR / "README.txt").write_text(README_TXT.format(version=version), encoding="utf-8")


def make_zip(version: str) -> Path:
    zip_path = RELEASE / f"AccountHub-v{version}-Windows-x64-Portable.zip"
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
        for path in sorted(APP_DIR.rglob("*")):
            if path.is_file():
                bundle.write(path, path.relative_to(RELEASE))
    return zip_path


def main() -> int:
    version = app_version()
    print(f"Building {APP_NAME} v{version}")
    icon = ensure_icon()
    run_pyinstaller(icon, version_file(version))
    assemble(version)
    print(f"+ Assembled {APP_DIR}")
    if "--no-zip" in sys.argv:
        return 0
    zip_path = make_zip(version)
    size_mb = zip_path.stat().st_size / (1024 * 1024)
    print(f"+ Created {zip_path.name} ({size_mb:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
