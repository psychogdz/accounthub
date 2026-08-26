"""Application bootstrap."""

from __future__ import annotations

import logging
import sys

from . import __version__, log_setup, paths
from .core.launcher import BrowserLauncher
from .core.sessions import SessionManager
from .core.settings import load_settings
from .core.store import AccountStore
from .singleinstance import SingleInstance, instance_key

logger = logging.getLogger("accounthub")


def main(argv=None) -> int:
    argv = list(sys.argv if argv is None else argv)
    if "--selftest" in argv:
        from . import selftest

        paths.ensure_runtime_dirs()
        log_setup.setup_logging(paths.logs_dir())
        return selftest.run()

    paths.ensure_runtime_dirs()
    log_file = log_setup.setup_logging(paths.logs_dir())
    logger.info(
        "AccountHub %s starting (frozen=%s, root=%s)",
        __version__, paths.is_frozen(), paths.app_root(),
    )

    from PySide6.QtWidgets import QApplication

    app = QApplication(argv[:1])
    app.setApplicationName("AccountHub")
    app.setApplicationVersion(__version__)
    app.setOrganizationName("AccountHub")

    from .ui.icons import app_icon
    from .ui.theme import apply_theme

    apply_theme(app)
    app.setWindowIcon(app_icon())

    guard = SingleInstance(instance_key(paths.app_root()))
    if guard.already_running:
        logger.info("Another instance is already running; it has been activated.")
        return 0

    log_setup.install_excepthook()

    store = AccountStore(paths.config_dir(), paths.sessions_dir())
    store.load()
    settings = load_settings(paths.config_dir())
    sessions = SessionManager(paths.sessions_dir())
    launcher = BrowserLauncher(sessions, paths.browser_dir())

    from .ui.main_window import MainWindow
    from .ui.titlebar import apply_dark_titlebar

    window = MainWindow(store, sessions, launcher, settings, log_file)
    guard.activated.connect(window.bring_to_front)
    window.show()
    apply_dark_titlebar(window)

    exit_code = app.exec()
    logger.info("AccountHub exited with code %s", exit_code)
    return exit_code
