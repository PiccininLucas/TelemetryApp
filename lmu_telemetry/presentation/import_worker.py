"""Importing session files off the interface thread: the worker that imports,
the runner that gives it a thread, and the progress strip the window shows
while it runs."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from PySide6 import QtCore, QtGui, QtWidgets

from lmu_telemetry.application.ports import SessionImporter
from lmu_telemetry.shared import strings
from lmu_telemetry.shared.errors import TelemetryError
from lmu_telemetry.shared.logging_config import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True, slots=True)
class ImportFailure:
    """One file that could not be imported.

    Attributes:
        name: The file's name, as the user knows it.
        cause: Why, and what to do - a sentence for the user.
        detail: The exception as raised, for the log and the dialog's details.
    """

    name: str
    cause: str
    detail: str = ""

    def line(self) -> str:
        return strings.IMPORT_FAILURE_LINE.format(name=self.name, cause=self.cause)


@dataclass(slots=True)
class ImportOutcome:
    """How a run ended, file by file."""

    total: int
    imported: int = 0
    #: Already in the catalog and unchanged: re-read from the cache.
    cached: int = 0
    failures: list[ImportFailure] = field(default_factory=list)
    cancelled: bool = False
    #: The run could not start at all - the catalog would not open.
    aborted: str = ""

    @property
    def skipped(self) -> int:
        """Files never reached, because the run was cancelled."""
        return max(self.total - self.imported - len(self.failures), 0)


class ImportWorker(QtCore.QObject):
    """Imports session files off the interface thread.

    Importing a folder hashes and opens every file, which takes seconds per
    dozen sessions. Done on the interface thread it freezes the window, and the
    wait cursor is the only sign it is not hung.

    The worker opens its own catalog connection: a DuckDB connection is not to
    be shared between threads, and nothing else touches the catalog while an
    import runs - the interface refuses to start a second one and reloads the
    browser only once this one is done.
    """

    #: `(index, total, file name)` as each file starts, counting from 1.
    file_started = QtCore.Signal(int, int, str)
    #: `(done, total, file name)` after each file.
    progress = QtCore.Signal(int, int, str)
    #: The whole run, `ImportOutcome`, just before `finished`.
    outcome = QtCore.Signal(object)
    #: `(imported, failures)` when the run ends, however it ends. Each failure
    #: is a line "file: cause".
    finished = QtCore.Signal(int, list)

    def __init__(self, paths: list[Path], importer: SessionImporter) -> None:
        super().__init__()
        self._paths = paths
        self._importer = importer
        self._cancelled = False

    def cancel(self) -> None:
        """Stop after the file being imported. A plain flag: it is only ever
        set to True, so no lock is needed."""
        self._cancelled = True

    @QtCore.Slot()
    def run(self) -> None:
        total = len(self._paths)
        result = ImportOutcome(total=total)
        try:
            with self._importer.open() as batch:
                for done, path in enumerate(self._paths, start=1):
                    if self._cancelled:
                        result.cancelled = True
                        break
                    self.file_started.emit(done, total, path.name)
                    try:
                        imported = batch.import_file(path)
                        result.imported += 1
                        if getattr(imported, "was_cached", False):
                            result.cached += 1
                    except TelemetryError as exc:
                        logger.error("Import failed for %s: %s %s",
                                     path.name, exc, exc.detail)
                        result.failures.append(ImportFailure(
                            path.name, str(exc), exc.detail or str(path)))
                    except Exception as exc:  # noqa: BLE001 - must reach the user
                        # An unexpected failure on a worker thread would end the
                        # thread without a word. Report it like any other.
                        logger.exception("Import crashed on %s", path.name)
                        result.failures.append(ImportFailure(
                            path.name, strings.IMPORT_CAUSE_UNEXPECTED,
                            f"{path}\n{type(exc).__name__}: {exc}"))
                    self.progress.emit(done, total, path.name)
        except Exception as exc:  # noqa: BLE001 - e.g. the catalog cannot be opened
            logger.exception("Import could not run")
            result.aborted = strings.IMPORT_CAUSE_CATALOG
            result.failures.append(ImportFailure(
                "", strings.IMPORT_CAUSE_CATALOG, f"{type(exc).__name__}: {exc}"))
        finally:
            if self._cancelled:
                result.cancelled = True
            self.outcome.emit(result)
            self.finished.emit(result.imported, [
                failure.line() if failure.name else failure.cause
                for failure in result.failures
            ])


class ImportRunner(QtCore.QObject):
    """Runs one import at a time on its own thread.

    The thread bookkeeping - start, refuse a second run, release both objects
    when the run ends, stop cleanly when the window closes - in one place, so
    the window only hears that an import started, progressed and finished.
    """

    #: `(index, total, file name)` as each file starts.
    file_started = QtCore.Signal(int, int, str)
    #: `(done, total, file name)` after each file.
    progress = QtCore.Signal(int, int, str)
    #: `(imported, failures)` when the run ends. `last_outcome` has the rest.
    finished = QtCore.Signal(int, list)
    #: True when a run starts, False when it ends: for disabling the actions
    #: that would start another.
    busy_changed = QtCore.Signal(bool)

    def __init__(self, importer: SessionImporter, parent: QtCore.QObject | None = None) -> None:
        super().__init__(parent)
        self._importer = importer
        self._thread: QtCore.QThread | None = None
        self._worker: ImportWorker | None = None
        #: The run that ended last, read by whoever hears `finished`.
        self.last_outcome: ImportOutcome | None = None

    @property
    def is_running(self) -> bool:
        return self._thread is not None

    def start(self, paths: list[Path]) -> bool:
        """Import `paths` in the background.

        Returns:
            False, and does nothing, while another import is running.
        """
        if self._thread is not None:
            return False

        thread = QtCore.QThread(self)
        worker = ImportWorker(paths, self._importer)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.file_started.connect(self.file_started)
        worker.progress.connect(self.progress)
        worker.outcome.connect(self._on_outcome)
        worker.finished.connect(self._on_finished)
        worker.finished.connect(thread.quit)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(worker.deleteLater)

        self._thread, self._worker = thread, worker
        self.last_outcome = None
        self.busy_changed.emit(True)
        thread.start()
        return True

    def cancel(self) -> None:
        """Ask the run to stop after the file in hand, without waiting.

        The window stays responsive; `finished` comes when that file is done,
        with `last_outcome.cancelled` set.
        """
        if self._worker is not None:
            self._worker.cancel()

    def stop(self) -> None:
        """Let the file being imported finish, then stop and wait.

        An import in flight owns a catalog connection and a file; killing the
        thread would leave both half-written.
        """
        if self._thread is not None and self._worker is not None:
            self._worker.cancel()
            self._thread.quit()
            self._thread.wait()

    def _on_outcome(self, outcome: ImportOutcome) -> None:
        self.last_outcome = outcome

    def _on_finished(self, imported: int, failures: list) -> None:
        self._thread = self._worker = None
        self.busy_changed.emit(False)
        self.finished.emit(imported, failures)


def summary_parts(outcome: ImportOutcome) -> str:
    """The non-zero counts of a run, as one phrase: "3 importada(s), 1 com falha"."""
    fresh = outcome.imported - outcome.cached
    parts = [
        template.format(n=count) for template, count in (
            (strings.IMPORT_PART_IMPORTED, fresh),
            (strings.IMPORT_PART_CACHED, outcome.cached),
            (strings.IMPORT_PART_FAILED, len(outcome.failures)),
            (strings.IMPORT_PART_SKIPPED, outcome.skipped if outcome.cancelled else 0),
        ) if count
    ]
    return strings.IMPORT_PART_SEPARATOR.join(
        parts or [strings.IMPORT_PART_IMPORTED.format(n=0)])


class ImportProgress(QtWidgets.QWidget):
    """The strip in the status bar while an import runs: "Importando 2 de 5:
    file.duckdb", a bar filled to the files done, and a cancel button.

    Determinate, because the count is known from the start: a bar that only
    spins says "busy", this one says how long. Its width is fixed and the file
    name elided, so a long name never widens the window.
    """

    #: The text's width, in characters' worth of the font: room for "Importando
    #: 12 de 40:" and a name long enough to recognise.
    TEXT_WIDTH_CHARS = 40
    BAR_WIDTH = 120
    BAR_HEIGHT = 8
    #: The status line's own height with the body font: the strip stays
    #: inside it.
    LINE_HEIGHT = 20

    cancel_requested = QtCore.Signal()

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAccessibleName(strings.IMPORT_PROGRESS_NAME)
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 8, 0)
        layout.setSpacing(8)
        self.label = QtWidgets.QLabel()
        self.label.setProperty("role", "caption")
        self.label.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored,
                                 QtWidgets.QSizePolicy.Policy.Preferred)
        self.bar = QtWidgets.QProgressBar()
        self.bar.setTextVisible(False)
        # Fixed in code, not left to the style: a hidden permanent widget
        # still counts towards the status bar's height, and an unpolished bar
        # would ask for a default one taller than the line.
        self.bar.setFixedSize(self.BAR_WIDTH, self.BAR_HEIGHT)
        self.bar.setAccessibleName(strings.IMPORT_PROGRESS_NAME)
        # A chip-sized button: a full push button is taller than the status
        # bar and would grow the window while an import runs.
        self.cancel = QtWidgets.QToolButton()
        self.cancel.setText(strings.IMPORT_CANCEL)
        self.cancel.setProperty("role", "chip")
        self.cancel.setFocusPolicy(QtCore.Qt.FocusPolicy.StrongFocus)
        self.cancel.setToolTip(strings.IMPORT_CANCEL_TOOLTIP)
        # No taller than the status line, which would otherwise grow to fit
        # it - shown or not, see `ensurePolished` below.
        self.cancel.setMaximumHeight(self.LINE_HEIGHT)
        self.cancel.clicked.connect(self._on_cancel)
        layout.addWidget(self.label)
        layout.addWidget(self.bar, alignment=QtCore.Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.cancel, alignment=QtCore.Qt.AlignmentFlag.AlignVCenter)
        self.setSizePolicy(QtWidgets.QSizePolicy.Policy.Fixed,
                           QtWidgets.QSizePolicy.Policy.Preferred)
        self._name = ""
        self.hide()
        # Styled now, though hidden: the status bar sizes its line on its
        # permanent widgets shown or not.
        self.ensurePolished()

    def begin(self, total: int) -> None:
        self.bar.setRange(0, max(total, 1))
        self.bar.setValue(0)
        self.cancel.setEnabled(True)
        self._set_text(strings.IMPORT_PROGRESS.format(index=1, total=total, name=""), "")
        self.show()

    def file_started(self, index: int, total: int, name: str) -> None:
        self._name = name
        self.bar.setRange(0, max(total, 1))
        self.bar.setValue(index - 1)
        if self.cancel.isEnabled():
            self._set_text(strings.IMPORT_PROGRESS.format(
                index=index, total=total, name=""), name)

    def file_done(self, done: int, total: int, _name: str) -> None:
        self.bar.setValue(done)

    def end(self) -> None:
        self.hide()

    def _on_cancel(self) -> None:
        # Once: the file in hand still has to finish, and saying so beats a
        # button that seems to do nothing when pressed again.
        self.cancel.setEnabled(False)
        self._set_text(strings.IMPORT_CANCELLING.format(name=""), self._name)
        self.cancel_requested.emit()

    def _set_text(self, lead: str, name: str) -> None:
        """`lead` whole - "Importando 2 de 5:" - and the file name elided in
        the middle to what is left, keeping the track and the extension."""
        metrics = QtGui.QFontMetrics(self.label.font())
        width = metrics.averageCharWidth() * self.TEXT_WIDTH_CHARS
        self.label.setFixedWidth(width)
        room = max(width - metrics.horizontalAdvance(lead), 0)
        shown = metrics.elidedText(name, QtCore.Qt.TextElideMode.ElideMiddle, room)
        self.label.setText(lead + shown)
        self.label.setToolTip(lead + name)
        self.bar.setAccessibleDescription(lead + name)

    def tab_stops(self) -> list[QtWidgets.QWidget]:
        return [] if self.isHidden() else [self.cancel]
