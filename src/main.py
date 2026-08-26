"""AccountHub entry point (works both as a script and as a PyInstaller target)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from accounthub.app import main

if __name__ == "__main__":
    raise SystemExit(main())
