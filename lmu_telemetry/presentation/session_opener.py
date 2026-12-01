"""Opening a session off the interface thread.

The first lap of a session waits for the file to be read and for every
comparable lap of it to be analysed - the corner table's "A ganhar" column and
the consistency panel need the whole session. That was 1.4 s on a 105-lap
session, with the window frozen. Here it runs on a thread of its own, and the
window stays usable: its event loop keeps running, another session can be
picked, the panels closed or moved.

**Nothing is shared between threads.** A DuckDB connection must not be used by
two threads at once, so the worker opens the file itself - its own `Session`,
its own connection (`session_state.open_source`) - analyses it, and hands the
`OpenSession` over through a queued signal. From then on it never touches it
again, and the window's `SessionPool` is its only user. What the opening needs
from the catalog (track length, corner names) is read on the interface thread
beforehand and travels as plain values (`SessionSource`).

One run at a time. A request made while one runs is not queued here: the
window looks at what is wanted now when the run ends, and asks again if that
is still something not open.
"""

from __future__ import annotations

from PySide6 import QtCore

from lmu_telemetry.application.ports import SessionLoader
from lmu_telemetry.presentation.session_browser import LapSelection
from lmu_telemetry.presentation.session_state import OpenJob, OpenSession, open_source
from lmu_telemetry.shared.errors import TelemetryError
from lmu_telemetry.shared.logging_config import get_logger

logger = get_logger(__name__)


class _OpenWorker(QtCore.QObject):
    """Opens and analyses the jobs' files; lives on the opener's thread."""

    #: `[OpenSession]`, opened and analysed; handed over, never touched again.
    opened = QtCore.Signal(list)
    #: The exception that stopped the first job - the lap's own session.
    failed = QtCore.Signal(object)

    def __init__(self, loader: SessionLoader, jobs: tuple[OpenJob, ...]) -> None:
        super().__init__()
        self._loader = loader
        self._jobs = jobs

    @QtCore.Slot()
    def run(self) -> None:
        done: list[OpenSession] = []
        for position, job in enumerate(self._jobs):
            try:
                opened = open_source(self._loader, job.source)
            except Exception as exc:  # noqa: BLE001 - reported, never lost on this thread
                if position == 0:
                    if not isinstance(exc, TelemetryError):
                        logger.exception("Opening %s crashed", job.source.path)
                    for session in done:
                        session.close()
                    self.failed.emit(exc)
                    return
                # A reference that cannot be opened is not an error: the lap is
                # shown on its own, as `lap_view` does when it opens one itself.
                logger.warning("Could not open the reference session %s: %s",
                               job.source.path, exc)
                continue
            try:
                opened.analysis_for(job.lap_index)
                if job.whole_session:
                    opened.session_analysis()
            except Exception as exc:  # noqa: BLE001 - as above
                opened.close()
                if position == 0:
                    if not isinstance(exc, TelemetryError):
                        logger.exception("Analysing %s crashed", job.source.path)
                    for session in done:
                        session.close()
                    self.failed.emit(exc)
                    return
                logger.warning("Could not analyse the reference session %s: %s",
                               job.source.path, exc)
                continue
            done.append(opened)
        self.opened.emit(done)


class SessionOpener(QtCore.QObject):
    """Runs one opening at a time on its own thread.

    The window asks `open(selection, jobs)` and hears back `opened(selection,
    sessions)` or `failed(selection, exception)`, both on its own thread.
    """

    #: `(LapSelection, [OpenSession])`: the sessions, for the window's pool.
    opened = QtCore.Signal(object, list)
    #: `(LapSelection, Exception)`: the asked lap's session could not open.
    failed = QtCore.Signal(object, object)
    #: True when a run starts, False when it ends.
    busy_changed = QtCore.Signal(bool)

    def __init__(self, loader: SessionLoader, parent: QtCore.QObject | None = None) -> None:
        super().__init__(parent)
        self._loader = loader
        self._thread: QtCore.QThread | None = None
        self._worker: _OpenWorker | None = None
        self._selection: LapSelection | None = None
        self._closing = False

    @property
    def is_running(self) -> bool:
        return self._thread is not None

    @property
    def selection(self) -> LapSelection | None:
        """The lap the running opening was asked for."""
        return self._selection

    def open(self, selection: LapSelection, jobs: list[OpenJob]) -> bool:
        """Open and analyse `jobs` in the background for `selection`.

        Returns:
            False, and does nothing, while another opening runs or once the
            opener has been stopped.
        """
        if self._thread is not None or self._closing or not jobs:
            return False
        thread = QtCore.QThread(self)
        worker = _OpenWorker(self._loader, tuple(jobs))
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.opened.connect(self._on_opened)
        worker.failed.connect(self._on_failed)
        worker.opened.connect(thread.quit)
        worker.failed.connect(thread.quit)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(worker.deleteLater)
        self._thread, self._worker, self._selection = thread, worker, selection
        self.busy_changed.emit(True)
        thread.start()
        return True

    def stop(self) -> None:
        """Wait for the running opening, and close what it opened.

        Called when the window closes: the file being read cannot be
        interrupted halfway, and the sessions it hands over have nowhere to go.
        """
        self._closing = True
        thread = self._thread
        if thread is not None:
            # Quit asked from here: the worker's own request to quit is queued
            # for this thread, which is about to block in `wait`. The loop
            # ends once the file in hand is done.
            thread.quit()
            thread.wait()
            # Its result is already queued for this thread: take it now, while
            # there is still someone to close the sessions.
            QtCore.QCoreApplication.sendPostedEvents(self)

    def _finish(self) -> LapSelection | None:
        selection = self._selection
        self._thread = self._worker = self._selection = None
        self.busy_changed.emit(False)
        return selection

    def _on_opened(self, sessions: list) -> None:
        selection = self._finish()
        if self._closing:
            for opened in sessions:
                opened.close()
            return
        self.opened.emit(selection, sessions)

    def _on_failed(self, exc: object) -> None:
        selection = self._finish()
        if not self._closing:
            self.failed.emit(selection, exc)
