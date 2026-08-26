"""Download the pinned Chromium build into browser/ (development helper).

The release build bundles this browser; it is never committed to git.
"""

from __future__ import annotations

import sys
import urllib.request
import zipfile
from pathlib import Path

CHROME_VERSION = "152.0.7977.64"
BASE_URL = (
    "https://storage.googleapis.com/chrome-for-testing-public/"
    f"{CHROME_VERSION}/win64/chrome-win64.zip"
)

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "vendor"
BROWSER = ROOT / "browser" / "chrome-win64"


def main() -> int:
    exe = BROWSER / "chrome.exe"
    if exe.exists():
        print(f"Browser already present: {exe}")
        return 0
    VENDOR.mkdir(exist_ok=True)
    archive = VENDOR / "chrome-win64.zip"
    print(f"Downloading Chromium {CHROME_VERSION} ...")
    urllib.request.urlretrieve(BASE_URL, archive)
    with zipfile.ZipFile(archive) as bundle:
        bundle.extractall(ROOT / "browser")
    if not exe.exists():
        print("ERROR: extraction finished but chrome.exe was not found", file=sys.stderr)
        return 1
    print(f"Extracted to {BROWSER}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
