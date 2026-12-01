"""What the window shows when something is not ready or goes wrong.

Empty, opening and failed states in every panel; the opening state painted
before the work it announces; errors that say what happened, why and what to
do, with the technical detail kept out of the sentence; the import's progress,
cancel and summary; and the etapa 5 leftovers - the card in "Volta ideal" mode
and the window's minimum height.
"""

from __future__ import annotations

import errno
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from PySide6 import QtCore, QtWidgets  # noqa: E402

from tests.conftest import settle  # noqa: E402
from lmu_telemetry.infrastructure.ingest import duckdb_reader  # noqa: E402
from lmu_telemetry.presentation import exporting, lap_view, theme  # noqa: E402
from lmu_telemetry.presentation.chart_panel import ChartStack, LapTrace  # noqa: E402
from lmu_telemetry.presentation.consistency_panel import ConsistencyPanel  # noqa: E402
from lmu_telemetry.presentation.corner_detail import CornerDetail  # noqa: E402
from lmu_telemetry.presentation.import_worker import (  # noqa: E402
    ImportOutcome, ImportRunner, summary_parts,
)
from lmu_telemetry.presentation.main_window import Showing  # noqa: E402
from lmu_telemetry.presentation.notice_banner import Severity  # noqa: E402
from lmu_telemetry.presentation.session_state import ComparisonMode  # noqa: E402
from lmu_telemetry.presentation.table_filling import filling  # noqa: E402
from lmu_telemetry.shared import strings  # noqa: E402
from lmu_telemetry.shared.errors import SessionFileError, SessionFileMissingError  # noqa: E402
from tests.test_keyboard import DEMO_FILES, _make_window, _wait, needs_demo  # noqa: E402
from tests.test_tables import _rows  # noqa: E402
from tests.test_ui import make_report  # noqa: E402
from tests.test_window_parts import _BlockingImporter  # noqa: E402

#: The panels below the header, by attribute on the window.
PANELS = ("chart", "lap_list", "corner_table", "corner_detail", "consistency",
          "track_map", "friction")


@pytest.fixture(scope="module")
def qt_app():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    theme.apply(app)
    return app


@pytest.fixture
def demo_window(qt_app, tmp_path, monkeypatch):
    if not DEMO_FILES:
        pytest.skip("no demo dataset in the tree")
    window = _make_window(tmp_path, monkeypatch, import_demo=True)
    yield window
    window.close()


@pytest.fixture
def empty_window(qt_app, tmp_path, monkeypatch):
    window = _make_window(tmp_path, monkeypatch, import_demo=False)
    yield window
    window.close()


def _state(window, name):
    return getattr(window, name).placeholder


# --- every panel says why it is empty ---------------------------------------------


@needs_demo
@pytest.mark.parametrize("showing", list(Showing))
def test_every_panel_says_why_it_is_empty(demo_window, showing):
    window = demo_window
    window._show_everywhere(showing, selection=window._selection)
    for name in PANELS:
        if showing is Showing.UNDRAWABLE and name == "lap_list":
            continue        # kept: it is the way to a lap that can be drawn
        state = _state(window, name)
        assert not state.isHidden(), name
        assert state.title.text().strip(), name
        # A screen reader landing on the panel hears the same words.
        assert state.accessibleName() == state.title.text()
    # The centre always says what to do next, not only what is missing.
    assert window.chart.placeholder.hint.text().strip()
    assert window.header.placeholder.text().strip()
    assert not window.commands.export["png"].isEnabled()


def test_with_nothing_imported_no_panel_blames_a_session(empty_window):
    """"This session did not record GPS" before any session is open was
    false; each panel now says only that nothing is open, and the centre
    offers the import."""
    window = empty_window
    titles = {name: _state(window, name).title.text() for name in PANELS}
    for blame in (strings.MAP_NO_GPS_TITLE, strings.GG_NO_DATA_TITLE,
                  strings.CONSISTENCY_UNAVAILABLE_TITLE, strings.CORNERS_EMPTY_TITLE):
        assert blame not in titles.values()
    assert titles["chart"] == strings.STATE_NO_CATALOG_TITLE
    buttons = window.chart.placeholder.buttons
    assert [button.text() for button in buttons] == [strings.BROWSER_IMPORT_FILES]
    assert window.header.placeholder.text() == strings.HEADER_EMPTY
    assert not window.commands.export["pdf"].isEnabled()


def test_a_panel_without_its_data_says_which_data(qt_app):
    """A lap open but without what one panel needs: that panel says so, in
    its own words, and the others are unaffected."""
    from lmu_telemetry.presentation.gg_panel import FrictionPanel
    from lmu_telemetry.presentation.track_map import TrackMap

    track_map, friction, consistency = TrackMap(), FrictionPanel(), ConsistencyPanel()
    track_map.show_unavailable()
    friction.show_unavailable()
    consistency.show_unavailable()
    assert track_map.placeholder.title.text() == strings.MAP_NO_GPS_TITLE
    assert friction.placeholder.title.text() == strings.GG_NO_DATA_TITLE
    assert consistency.placeholder.title.text() == strings.CONSISTENCY_UNAVAILABLE_TITLE

    card = CornerDetail()
    card.show_rows([], comparing=False, has_ideal=False)
    assert card.placeholder.title.text() == strings.CORNERS_EMPTY_TITLE


@needs_demo
def test_the_window_starts_on_the_session_list(demo_window):
    assert QtWidgets.QApplication.focusWidget() is demo_window.browser.tree


# --- opening a session ----------------------------------------------------------------


class _GatedLoader:
    """A session loader whose files wait for a go-ahead, so an opening can be
    caught in the middle."""

    def __init__(self, loader) -> None:
        self._loader = loader
        self.release = threading.Event()
        self.loaded: list = []

    def load(self, path):
        self.release.wait(20.0)
        session = self._loader.load(path)
        self.loaded.append(session)
        return session


def _gate(window) -> _GatedLoader:
    gate = _GatedLoader(window.opener._loader)
    window.opener._loader = gate
    return gate


@needs_demo
def test_a_session_opens_off_the_interface_thread(demo_window):
    """The first lap of a session waits for the whole session's analysis -
    1.4 s at 105 laps - and the window answers meanwhile: it says what it is
    doing, its event loop runs, and the lap comes when the work is done."""
    window = demo_window
    selection = window._selection
    window._sessions.close_all()
    gate = _gate(window)
    state = window.chart.placeholder
    try:
        window.show_lap(selection)
        assert window.opener.is_running
        assert window._current is None
        assert state.isVisible() and state.title.text() == strings.STATE_OPENING_TITLE
        n = window.browser.comparable_count(selection.session_id)
        assert str(n) in state.hint.text() and selection.track_name in state.hint.text()
        assert str(n) in window.statusBar().currentMessage()
        assert window.lap_list.placeholder.title.text() == strings.STATE_OPENING_TITLE
        assert window.cursor().shape() == QtCore.Qt.CursorShape.BusyCursor
        # The interface thread is free: a timer fires, a panel can be closed.
        ticked: list[bool] = []
        QtCore.QTimer.singleShot(0, lambda: ticked.append(True))
        assert _wait(lambda: bool(ticked), 5.0)
        window.dock_gg.close()
        assert not window.dock_gg.isVisible()
        assert window.opener.is_running
    finally:
        gate.release.set()
    settle(window)
    assert window._current is not None and window._current.selection == selection
    assert state.isHidden()
    assert window.cursor().shape() != QtCore.Qt.CursorShape.BusyCursor
    assert window.status.timing.text()          # the wait is in the timing figure


@needs_demo
def test_the_lap_asked_for_last_is_the_one_shown(qt_app, tmp_path, monkeypatch):
    """Two sessions picked in quick succession: the first one's opening is not
    wasted - it lands in the pool - but the second is the one on screen."""
    from lmu_telemetry.infrastructure.storage import importer
    from scripts.make_long_session import make_long_session

    window = _make_window(tmp_path, monkeypatch, import_demo=True)
    try:
        other = make_long_session(DEMO_FILES[0], tmp_path / "other", repeat=1)
        importer.import_session_file(other)
        window.reload_catalog()
        sessions = sorted(window.browser._sessions, key=lambda session: session.started_at)
        first, second = (
            window.browser._default_lap_of(session.session_id) for session in sessions)
        assert first.session_id != second.session_id
        window._sessions.close_all()
        gate = _gate(window)

        window.show_lap(first)
        window.show_lap(second)               # while the first is still opening
        assert window.opener.is_running and window.opener.selection == first
        gate.release.set()
        settle(window)
        assert window._current.selection == second
        assert window._sessions.peek(first.session_id) is not None
    finally:
        window.close()


@needs_demo
def test_closing_while_a_session_opens_closes_its_file(demo_window):
    window = demo_window
    selection = window._selection
    window._sessions.close_all()
    gate = _gate(window)
    window.show_lap(selection)
    assert window.opener.is_running
    threading.Timer(0.2, gate.release.set).start()
    window.close()                            # waits for the file in hand
    assert not window.opener.is_running
    assert len(window._sessions) == 0
    (session,) = gate.loaded
    with pytest.raises(Exception):
        session.connection.execute("SELECT 1")    # handed back closed


@needs_demo
def test_a_lap_of_an_open_session_opens_without_the_state(demo_window, monkeypatch):
    """Quick, so no flash of "Abrindo..." between two laps of one session."""
    window = demo_window
    other = next(lap for lap in window._sessions.get(window._selection).session.laps
                 if lap.is_comparable and lap.index != window._selection.lap_index)
    shown = []
    compose = lap_view.compose
    monkeypatch.setattr(lap_view, "compose", lambda *a, **k: (
        shown.append(window.chart.placeholder.isVisible()), compose(*a, **k))[1])
    window.lap_list.lap_chosen.emit(other.index)
    assert shown == [False]


@needs_demo
def test_redrawing_the_same_lap_keeps_the_cursor(demo_window):
    """Another comparison redraws the lap: the cursor, the card and the
    table's row stay where they were, instead of the table keeping an old
    row while the card went back to the first corner."""
    window = demo_window
    corner = window._current.primary.corners[5]
    window._on_cursor_moved(corner.apex_distance_m)
    window.set_comparison_mode(ComparisonMode.NONE)
    assert window.chart.cursor_distance == pytest.approx(corner.apex_distance_m, abs=1.0)
    assert window.corner_detail.shown_label == corner.label
    assert window.corner_table.table.currentRow() == 5


# --- failures --------------------------------------------------------------------------


def _imported_copy(tmp_path, monkeypatch):
    from lmu_telemetry.infrastructure.storage import importer, paths

    monkeypatch.setenv(paths.ENV_DATA_DIR, str(tmp_path / "data"))
    folder = tmp_path / "sessions"
    folder.mkdir()
    copy = folder / DEMO_FILES[0].name
    shutil.copy(DEMO_FILES[0], copy)
    importer.import_session_file(copy)
    return copy


def _open(tmp_path):
    from lmu_telemetry.composition import build_gateways
    from lmu_telemetry.presentation.main_window import MainWindow

    settings = QtCore.QSettings(str(tmp_path / "l.ini"), QtCore.QSettings.Format.IniFormat)
    window = MainWindow(build_gateways(), settings)
    window.show()
    settle(window)
    return window


def _assert_failed_with(window, message, copy):
    assert window._current is None
    assert window.notices.severity is Severity.ERROR
    assert window.notices.notes == [message]
    # The sentence is for the user; the path and the library's words are the
    # detail, on the tooltip and for screen readers.
    assert str(copy) not in message
    assert str(copy) in window.notices.detail
    assert str(copy) in window.notices.body.toolTip()
    assert window.statusBar().currentMessage() == strings.STATUS_OPEN_FAILED
    for name in PANELS:
        assert _state(window, name).title.text() == strings.STATE_FAILED_TITLE


@needs_demo
def test_a_corrupt_session_says_it_is_not_a_recording(qt_app, tmp_path, monkeypatch):
    copy = _imported_copy(tmp_path, monkeypatch)
    copy.write_bytes(b"not a database" * 100)
    window = _open(tmp_path)
    try:
        _assert_failed_with(window, strings.ERR_FILE_NOT_DUCKDB, copy)
    finally:
        window.close()


@needs_demo
def test_a_session_held_by_the_game_says_to_close_it(qt_app, tmp_path, monkeypatch):
    """The game keeps a session open, for writing, while it records."""
    copy = _imported_copy(tmp_path, monkeypatch)
    holder = subprocess.Popen(
        [sys.executable, "-c",
         "import duckdb, sys, time\n"
         f"connection = duckdb.connect({str(copy)!r})\n"
         "print('held', flush=True)\n"
         "time.sleep(60)\n"],
        stdout=subprocess.PIPE, text=True,
    )
    try:
        assert holder.stdout.readline().strip() == "held"
        window = _open(tmp_path)
        try:
            _assert_failed_with(window, strings.ERR_FILE_LOCKED, copy)
        finally:
            window.close()
    finally:
        holder.kill()
        holder.wait()
        holder.stdout.close()


@pytest.mark.parametrize("words, expected", [
    ('IO Error: Cannot open file "x.duckdb": The process cannot access the file '
     'because it is being used by another process.', strings.ERR_FILE_LOCKED),
    ('IO Error: Could not set lock on file "x.duckdb": Conflicting lock is held',
     strings.ERR_FILE_LOCKED),
    ('IO Error: The file "x.duckdb" exists, but it is not a valid DuckDB database '
     'file!', strings.ERR_FILE_NOT_DUCKDB),
    ('IO Error: Could not read file "x.duckdb" (error in ReadFile(location: 1, '
     'nr_bytes: 2)): Reached the end of the file.', strings.ERR_FILE_TRUNCATED),
    ("IO Error: something new", strings.ERR_FILE_UNREADABLE),
])
def test_duckdb_s_words_name_the_cause(words, expected):
    assert duckdb_reader.open_failure_message(words) == expected


def test_a_missing_file_keeps_its_path_out_of_the_sentence(tmp_path):
    path = tmp_path / "gone.duckdb"
    with pytest.raises(SessionFileMissingError) as raised:
        duckdb_reader.open_session(path)
    assert str(raised.value) == strings.ERR_FILE_NOT_FOUND
    assert raised.value.detail == str(path)


def test_a_file_that_is_not_a_database_says_so(tmp_path):
    path = tmp_path / "x.duckdb"
    path.write_bytes(b"garbage")
    with pytest.raises(SessionFileError) as raised:
        duckdb_reader.open_session(path)
    assert str(raised.value) == strings.ERR_FILE_NOT_DUCKDB
    assert str(path) in raised.value.detail and "not a valid" in raised.value.detail


def _error_sentences() -> dict[str, str]:
    return {
        name: value for name, value in vars(strings).items()
        if isinstance(value, str)
        and (name.startswith(("ERR_", "EXPORT_CAUSE_", "IMPORT_CAUSE_")))
        and name not in ("ERR_DETAIL", "ERR_EXPORT_FAILED")
    }


@pytest.mark.parametrize("name", sorted(_error_sentences()))
def test_every_error_says_what_why_and_what_next(name):
    """Two sentences at least - what happened and its cause, then what to do
    - and no technical detail: no path, no exception text."""
    text = _error_sentences()[name]
    assert "{path}" not in text and "{detail}" not in text
    sentences = [part for part in text.replace("\n", " ").split(". ") if part.strip()]
    assert len(sentences) >= 2, text
    assert text.rstrip().endswith((".", ":")), text


@pytest.mark.parametrize("exc, expected", [
    (PermissionError(13, "denied"), strings.EXPORT_CAUSE_PERMISSION),
    (FileNotFoundError(2, "no folder"), strings.EXPORT_CAUSE_NO_FOLDER),
    (OSError(errno.ENOSPC, "full"), strings.EXPORT_CAUSE_DISK_FULL),
    (ValueError("matplotlib had a bad day"), strings.EXPORT_CAUSE_UNEXPECTED),
])
def test_an_export_failure_names_its_cause(exc, expected):
    assert exporting.failure_cause(exc) == expected


@needs_demo
def test_a_failed_export_says_why_and_keeps_the_exception_behind_details(
    demo_window, tmp_path, monkeypatch
):
    window = demo_window
    target = tmp_path / "locked.png"
    monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName",
                        staticmethod(lambda *a, **k: (str(target), strings.DIALOG_PNG_FILTER)))

    def refuse(*_args, **_kwargs):
        raise PermissionError(13, "Permission denied", str(target))

    monkeypatch.setattr(window.exporter._exporter, "lap_charts", refuse)
    shown = []
    monkeypatch.setattr(exporting, "show_failure",
                        lambda parent, title, message, detail: shown.append((message, detail)))
    window.exporter.export_png()
    message, detail = shown[0]
    assert message == strings.ERR_EXPORT_FAILED.format(
        name=target.name, cause=strings.EXPORT_CAUSE_PERMISSION)
    assert "Permission denied" not in message
    assert "PermissionError" in detail and str(target) in detail
    assert window.statusBar().currentMessage() == message
    assert QtWidgets.QApplication.overrideCursor() is None


# --- importing ---------------------------------------------------------------------------


class _Result:
    def __init__(self, was_cached: bool) -> None:
        self.was_cached = was_cached


class _CountingImporter(_BlockingImporter):
    """Files named "cached*" are already in the catalog; "bad*" fail."""

    def import_file(self, path: Path):
        from lmu_telemetry.shared.errors import SessionFileError

        super().import_file(path)
        if path.name.startswith("bad"):
            raise SessionFileError(strings.ERR_FILE_NOT_DUCKDB, detail=f"{path}\nIO Error")
        return _Result(path.name.startswith("cached"))


def test_each_file_is_announced_before_it_is_imported(qt_app):
    importer = _CountingImporter()
    importer.release.set()
    runner = ImportRunner(importer)
    events = []
    runner.file_started.connect(lambda i, n, name: events.append(("start", i, name)))
    runner.progress.connect(lambda i, n, name: events.append(("done", i, name)))
    runner.start([Path("a.duckdb"), Path("cached.duckdb"), Path("bad.duckdb")])
    assert _wait(lambda: not runner.is_running)
    assert events == [("start", 1, "a.duckdb"), ("done", 1, "a.duckdb"),
                      ("start", 2, "cached.duckdb"), ("done", 2, "cached.duckdb"),
                      ("start", 3, "bad.duckdb"), ("done", 3, "bad.duckdb")]
    outcome = runner.last_outcome
    assert (outcome.imported, outcome.cached, len(outcome.failures)) == (2, 1, 1)
    failure = outcome.failures[0]
    assert failure.line() == f"bad.duckdb: {strings.ERR_FILE_NOT_DUCKDB}"
    assert "IO Error" in failure.detail and "IO Error" not in failure.line()
    assert summary_parts(outcome) == strings.IMPORT_PART_SEPARATOR.join([
        strings.IMPORT_PART_IMPORTED.format(n=1), strings.IMPORT_PART_CACHED.format(n=1),
        strings.IMPORT_PART_FAILED.format(n=1)])


def test_cancel_lets_the_file_in_hand_finish_without_blocking(qt_app):
    importer = _CountingImporter()
    runner = ImportRunner(importer)
    started = []
    runner.file_started.connect(lambda i, n, name: started.append(i))
    runner.start([Path("a.duckdb"), Path("b.duckdb"), Path("c.duckdb")])
    assert _wait(lambda: started == [1])

    begun = time.monotonic()
    runner.cancel()
    assert time.monotonic() - begun < 0.5       # the window is not held
    assert runner.is_running                    # the file in hand finishes
    importer.release.set()
    assert _wait(lambda: not runner.is_running)
    outcome = runner.last_outcome
    assert outcome.cancelled and outcome.imported == 1 and outcome.skipped == 2
    assert strings.IMPORT_PART_SKIPPED.format(n=2) in summary_parts(outcome)


def test_a_run_that_cannot_start_says_why(qt_app):
    class Broken:
        def open(self):
            raise OSError("catalog locked")

    runner = ImportRunner(Broken())
    runner.start([Path("a.duckdb")])
    assert _wait(lambda: not runner.is_running)
    assert runner.last_outcome.aborted == strings.IMPORT_CAUSE_CATALOG


@needs_demo
def test_the_window_shows_the_run_and_ends_with_a_summary(empty_window, tmp_path):
    """File n of N with its name while it runs; at the end a summary, and the
    files that failed one per line with their cause."""
    window = empty_window
    broken = tmp_path / "Broken Track_R_2026-01-01T00_00_00Z.duckdb"
    broken.write_bytes(b"garbage")
    progress = window.status.import_progress
    seen = []
    window.importer.file_started.connect(
        lambda i, n, name: seen.append((progress.isVisible(), progress.label.toolTip())))
    dialogs = []
    window._exec_dialog = dialogs.append
    line_height = window.status.minimumSizeHint().height()

    window.import_files([DEMO_FILES[0], broken])
    assert progress.isVisible() and progress.bar.maximum() == 2
    assert window.status.minimumSizeHint().height() == line_height    # no jump
    window.import_files([DEMO_FILES[0]])
    assert window.statusBar().currentMessage() == strings.STATUS_IMPORT_BUSY
    assert _wait(lambda: not window.importer.is_running)

    assert seen == [
        (True, strings.IMPORT_PROGRESS.format(index=1, total=2, name=DEMO_FILES[0].name)),
        (True, strings.IMPORT_PROGRESS.format(index=2, total=2, name=broken.name)),
    ]
    assert progress.isHidden()
    assert window.statusBar().currentMessage() == strings.STATUS_IMPORT_DONE.format(
        parts=strings.IMPORT_PART_SEPARATOR.join([
            strings.IMPORT_PART_IMPORTED.format(n=1), strings.IMPORT_PART_FAILED.format(n=1)]))
    (box,) = dialogs
    assert box.text() == strings.IMPORT_FAILED_SUMMARY.format(n=1, total=2)
    assert box.informativeText() == f"{broken.name}: {strings.ERR_FILE_NOT_DUCKDB}"
    assert "not a valid DuckDB" in box.detailedText()
    settle(window)                                 # the imported session opens
    assert window._current is not None


def test_cancel_from_the_status_bar_asks_once(qt_app):
    from lmu_telemetry.presentation.import_worker import ImportProgress

    strip = ImportProgress()
    asked = []
    strip.cancel_requested.connect(lambda: asked.append(True))
    strip.begin(3)
    strip.file_started(1, 3, "Fuji.duckdb")
    strip.cancel.click()
    strip.cancel.click()
    assert asked == [True] and not strip.cancel.isEnabled()
    assert strip.label.toolTip() == strings.IMPORT_CANCELLING.format(name="Fuji.duckdb")


def test_a_folder_without_sessions_says_what_was_expected(empty_window, tmp_path, monkeypatch):
    monkeypatch.setattr(QtWidgets.QFileDialog, "getExistingDirectory",
                        staticmethod(lambda *a, **k: str(tmp_path)))
    empty_window.import_folder()
    assert empty_window.statusBar().currentMessage() == strings.STATUS_IMPORT_NOTHING
    assert not empty_window.importer.is_running


# --- the corner card against the ideal lap (from etapa 5) ---------------------------------


def test_against_the_ideal_lap_the_card_drops_the_reference_section(qt_app):
    """It said "Sem comparação ativa" there, which was false: the lap is
    compared - with the ideal lap, whose section is below. The table hides
    its reference columns as a block in this mode; the card hides that
    section the same way."""
    card = CornerDetail()
    rows = _rows(gains=[0.0, 0.05, 0.10])
    card.show_rows(rows, comparing=False, has_ideal=True, against_ideal=True)
    assert not card.reference_section.isVisibleTo(card)
    assert not card.not_comparing.isVisibleTo(card)
    assert card.ideal_section.isVisibleTo(card)

    # No comparison at all: the section stays and says so.
    card.show_rows(rows, comparing=False, has_ideal=True)
    assert card.reference_section.isVisibleTo(card)
    assert card.not_comparing.isVisibleTo(card)


@needs_demo
def test_in_ideal_mode_card_and_table_hide_the_same_group(demo_window):
    from lmu_telemetry.presentation.corner_table import COMPARISON_COLUMNS, _INDEX_OF

    window = demo_window
    window.set_comparison_mode(ComparisonMode.IDEAL)
    table = window.corner_table.table
    assert all(table.isColumnHidden(_INDEX_OF[key]) for key in COMPARISON_COLUMNS)
    card = window.corner_detail
    assert not card.reference_section.isVisibleTo(card)
    assert card.ideal_section.isVisibleTo(card)


# --- minimum height (from etapa 5) and drawing cost ------------------------------------------


def test_left_out_laps_do_not_add_a_line(qt_app):
    """The laps left out of the measurement join the summary's paragraph
    instead of a line of their own: the consistency panel sets the bottom
    row's minimum height."""
    plain, excluded = ConsistencyPanel(), ConsistencyPanel()
    plain.show_report(make_report(), [2, 3, 4, 8, 9])
    excluded.show_report(make_report(excluded=True), [2, 3, 4, 8, 9])
    assert excluded.minimumSizeHint().height() == plain.minimumSizeHint().height()


@pytest.mark.parametrize("every", [True, False])
def test_filling_measures_once_and_ends_where_it_would_have(qt_app, every):
    Resize = QtWidgets.QHeaderView.ResizeMode

    def table():
        widget = QtWidgets.QTableWidget(12, 4)
        header = widget.horizontalHeader()
        header.setSectionResizeMode(Resize.ResizeToContents)
        if not every:
            header.setSectionResizeMode(3, Resize.Stretch)
        return widget

    def fill(widget):
        for row in range(12):
            for column in range(4):
                widget.setItem(row, column, QtWidgets.QTableWidgetItem("x" * (row + column)))

    plain, quick = table(), table()
    fill(plain)
    with filling(quick):
        fill(quick)
    for widget in (plain, quick):
        widget.resize(600, 300)
        widget.show()
    QtWidgets.QApplication.processEvents()
    header = quick.horizontalHeader()
    assert [plain.columnWidth(c) for c in range(4)] == [quick.columnWidth(c) for c in range(4)]
    assert [header.sectionResizeMode(c) for c in range(3)] == [Resize.ResizeToContents] * 3
    for widget in (plain, quick):
        widget.close()


def test_markers_are_drawn_on_the_rows_on_screen_only(qt_app):
    stack = ChartStack()
    grid = np.arange(0.0, 1000.0)
    # Speed only: the pedal and steering rows have nothing to show.
    stack.show_laps(LapTrace("Volta 1", grid, grid / 50.0, {"Ground Speed": grid * 0 + 50.0}))
    stack.set_corner_markers([300.0, 700.0], ["T1", "T2"])
    visible = set(stack.visible_rows())
    for key, row in stack._rows.items():
        assert len(row.markers) == (2 if key in visible else 0), key
    assert visible


def test_unchanged_seams_are_not_redrawn(qt_app, monkeypatch):
    stack = ChartStack()
    grid = np.arange(0.0, 1000.0)
    stack.show_laps(LapTrace("Volta 1", grid, grid / 50.0, {"Ground Speed": grid * 0 + 50.0}))
    rebuilt = []
    monkeypatch.setattr(stack, "_rebuild_markers", lambda: rebuilt.append(True))
    stack.set_seam_markers([])
    assert rebuilt == []
    stack.set_seam_markers([400.0])
    assert rebuilt == [True]


def test_an_outcome_with_nothing_done_still_reads(qt_app):
    assert summary_parts(ImportOutcome(total=0)) == strings.IMPORT_PART_IMPORTED.format(n=0)
