"""Single-instance guard built on a local IPC socket."""

from __future__ import annotations

import logging

from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

logger = logging.getLogger("accounthub.singleinstance")


def instance_key(app_root) -> str:
    import hashlib

    digest = hashlib.sha1(str(app_root).encode("utf-8")).hexdigest()[:12]
    return f"AccountHub-{digest}"


class SingleInstance(QObject):
    activated = Signal()

    def __init__(self, key: str, parent=None) -> None:
        super().__init__(parent)
        self.already_running = False
        self._server: QLocalServer | None = None

        probe = QLocalSocket()
        probe.connectToServer(key)
        if probe.waitForConnected(300):
            probe.write(b"activate\n")
            probe.flush()
            probe.waitForBytesWritten(300)
            probe.disconnectFromServer()
            self.already_running = True
            return

        QLocalServer.removeServer(key)  # clear a stale server after a crash
        self._server = QLocalServer(self)
        if self._server.listen(key):
            self._server.newConnection.connect(self._on_new_connection)
        else:
            # Cannot bind (unusual). Fail open rather than blocking the user.
            logger.warning("Single-instance server could not listen: %s",
                           self._server.errorString())

    def _on_new_connection(self) -> None:
        connection = self._server.nextPendingConnection() if self._server else None
        if connection is not None:
            connection.readyRead.connect(lambda: connection.readAll())
            connection.disconnected.connect(connection.deleteLater)
            connection.close()
        self.activated.emit()
