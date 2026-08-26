import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest


@pytest.fixture()
def tmp_root(tmp_path):
    from accounthub import paths

    paths.set_root_override(tmp_path)
    paths.ensure_runtime_dirs()
    yield tmp_path
    paths.clear_override()


@pytest.fixture()
def store(tmp_root):
    from accounthub import paths
    from accounthub.core.store import AccountStore

    account_store = AccountStore(paths.config_dir(), paths.sessions_dir())
    account_store.load()
    return account_store


@pytest.fixture()
def sessions(tmp_root):
    from accounthub import paths
    from accounthub.core.sessions import SessionManager

    return SessionManager(paths.sessions_dir())
