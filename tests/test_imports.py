"""Import-completeness: every module must import cleanly.

This catches bad cross-module imports (e.g. classes moved between Qt
packages) that unit tests may never exercise — exactly what froze the first
packaged build.
"""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import importlib


def test_all_application_modules_import():
    modules = [
        "accounthub",
        "accounthub.paths",
        "accounthub.log_setup",
        "accounthub.singleinstance",
        "accounthub.selftest",
        "accounthub.app",
        "accounthub.core.launcher",
        "accounthub.core.models",
        "accounthub.core.sessions",
        "accounthub.core.settings",
        "accounthub.core.store",
        "accounthub.ui.card",
        "accounthub.ui.dialogs",
        "accounthub.ui.flow",
        "accounthub.ui.icons",
        "accounthub.ui.main_window",
        "accounthub.ui.theme",
        "accounthub.ui.titlebar",
        "accounthub.utils.timefmt",
    ]
    for name in modules:
        assert importlib.import_module(name) is not None


def test_singleinstance_key():
    from pathlib import Path

    from accounthub.singleinstance import instance_key

    key = instance_key(Path(temp_root := __import__("tempfile").mkdtemp()))
    assert key.startswith("AccountHub-")
