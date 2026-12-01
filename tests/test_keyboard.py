"""The window by keyboard alone, and what a keyboard or screen-reader user meets.

The main flow - import, choose a session and a lap, change the comparison, pin
a reference, walk and rename corners, change the measure, export - is driven
here with key presses only (`QTest.keyClick`), through the same shortcuts and
menus a user has. What the offscreen platform cannot do is listed in the
etapa 6 page as checked by hand.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from PySide6 import QtCore, QtGui, QtWidgets  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

from tests.conftest import settle  # noqa: E402
from lmu_telemetry.composition import build_gateways  # noqa: E402
from lmu_telemetry.infrastructure.storage import paths  # noqa: E402
from lmu_telemetry.presentation import theme  # noqa: E402
from lmu_telemetry.presentation.chart_panel import (  # noqa: E402
    CURSOR_STEP_LARGE_M, CURSOR_STEP_M, ChartStack, LapTrace, step_cursor,
)
from lmu_telemetry.presentation.chip_group import ChipGroup  # noqa: E402
from lmu_telemetry.presentation.consistency_panel import ConsistencyPanel  # noqa: E402
from lmu_telemetry.presentation.session_state import ComparisonMode  # noqa: E402
from lmu_telemetry.presentation.window_actions import PANEL_SHORTCUTS  # noqa: E402
from lmu_telemetry.shared import strings  # noqa: E402

Key = QtCore.Qt.Key
Mod = QtCore.Qt.KeyboardModifier

DEMO_FILES = sorted(
    (Path(__file__).resolve().parent.parent / "data" / "demo").glob("*.duckdb")
)
needs_demo = pytest.mark.skipif(not DEMO_FILES, reason="no demo dataset in the tree")


@pytest.fixture(scope="module")
def qt_app():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    theme.apply(app)
    return app


def _wait(condition, timeout_s: float = 30.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while not condition() and time.monotonic() < deadline:
        QtCore.QCoreApplication.processEvents()
        time.sleep(0.01)
    QtCore.QCoreApplication.processEvents()
    return condition()


def _make_window(tmp_path, monkeypatch, *, import_demo: bool):
    from lmu_telemetry.infrastructure.storage import importer
    from lmu_telemetry.presentation.main_window import MainWindow

    monkeypatch.setenv(paths.ENV_DATA_DIR, str(tmp_path / "data"))
    if import_demo:
        importer.import_session_file(DEMO_FILES[0])
    settings = QtCore.QSettings(
        str(tmp_path / "layout.ini"), QtCore.QSettings.Format.IniFormat
    )
    window = MainWindow(build_gateways(), settings)
    window.show()
    window.activateWindow()
    QTest.qWaitForWindowActive(window, 2000)
    settle(window)
    return window


@pytest.fixture
def demo_window(qt_app, tmp_path, monkeypatch):
    if not DEMO_FILES:
        pytest.skip("no demo dataset in the tree")
    window = _make_window(tmp_path, monkeypatch, import_demo=True)
    yield window
    window.close()


def _press(key, modifiers=Mod.NoModifier) -> None:
    """A key press where a user's would go: to the widget with the focus."""
    target = QtWidgets.QApplication.focusWidget() or QtWidgets.QApplication.activeWindow()
    QTest.keyClick(target, key, modifiers)
    QtCore.QCoreApplication.processEvents()


def _menu_path(*keys) -> None:
    """Open a menu with Alt+letter and walk it with mnemonic letters."""
    _press(keys[0], Mod.AltModifier)
    for key in keys[1:]:
        popup = QtWidgets.QApplication.activePopupWidget()
        assert popup is not None, f"no menu open before {key}"
        QTest.keyClick(popup, key)
        QtCore.QCoreApplication.processEvents()


def _focused():
    return QtWidgets.QApplication.focusWidget()


# --- the whole flow ------------------------------------------------------------


@needs_demo
def test_the_main_flow_by_keyboard_only(qt_app, tmp_path, monkeypatch):
    """Import, choose, compare, pin, walk and rename corners, change the
    measure and export - without the mouse."""
    window = _make_window(tmp_path, monkeypatch, import_demo=False)
    try:
        # The window starts on the empty catalog's import button.
        assert _focused() is not None
        assert _focused().text() == strings.BROWSER_IMPORT_FILES

        # Import: Ctrl+O, the file dialog answered with the demo session.
        monkeypatch.setattr(QtWidgets.QFileDialog, "getOpenFileNames",
                            staticmethod(lambda *a, **k: ([str(DEMO_FILES[0])], "")))
        _press(Key.Key_O, Mod.ControlModifier)
        assert window.importer.is_running
        assert not window.status.import_progress.isHidden()
        assert _wait(lambda: not window.importer.is_running)
        assert window.status.import_progress.isHidden()
        settle(window)                     # its first lap opens in the background
        assert window._current is not None, "the imported session's best lap opens"

        # Choose a session and a lap: Ctrl+1 into the list, Ctrl+2 into the laps.
        _press(Key.Key_1, Mod.ControlModifier)
        assert _focused() is window.browser.tree
        _press(Key.Key_2, Mod.ControlModifier)
        assert _focused() is window.lap_list.table
        before = window._selection.lap_index
        _press(Key.Key_Up)
        assert window._selection.lap_index == before - 1
        assert _focused() is window.lap_list.table

        # Change the comparison: Exibir ▸ Comparação ▸ volta ideal.
        _menu_path(Key.Key_E, Key.Key_M, Key.Key_I)
        assert window._mode is ComparisonMode.IDEAL
        # Pin the lap on screen as the reference: Ctrl+R.
        _press(Key.Key_R, Mod.ControlModifier)
        assert window._pinned == window._selection
        assert window._mode is ComparisonMode.PINNED
        # And back to the session's best.
        _menu_path(Key.Key_E, Key.Key_M, Key.Key_M)
        assert window._mode is ComparisonMode.SESSION_BEST

        # Walk the corner table: the arrows move the window's cursor.
        _press(Key.Key_4, Mod.ControlModifier)
        assert _focused() is window.corner_table.table
        _press(Key.Key_Down)
        _press(Key.Key_Down)
        row = window.corner_table.table.currentRow()
        corner = window._current.corner_rows[row].corner
        assert window.corner_detail.shown_label == corner.label
        assert window.chart.cursor_distance == pytest.approx(corner.apex_distance_m, abs=1.0)

        # Rename it: F2, type, Enter. Stored for the track, and the keyboard
        # stays on the renamed corner.
        _press(Key.Key_F2)
        editor = _focused()
        assert isinstance(editor, QtWidgets.QLineEdit)
        editor.selectAll()
        QTest.keyClicks(editor, "Curva do teclado")
        _press(Key.Key_Return)
        names = [reference.name for reference in window._gateways.catalog.corner_references(
            window._selection.track_name)]
        assert "Curva do teclado" in names
        assert _focused() is window.corner_table.table
        assert window.corner_table.table.currentRow() == row
        assert window.corner_detail.shown_label == "Curva do teclado"

        # Enter zooms the traces onto the corner.
        zoomed = []
        window.corner_table.corner_zoomed.connect(lambda a, b: zoomed.append((a, b)))
        _press(Key.Key_Return)
        assert zoomed

        # The measure in the consistency panel: Ctrl+6 lands on the chosen
        # chip (the demo has one stint, so no stint chips), arrows change it.
        _press(Key.Key_6, Mod.ControlModifier)
        metrics = window.consistency.metric_selector
        assert _focused() is metrics.current_chip()
        _press(Key.Key_Right)
        assert metrics.current_index() == 1

        # The traces: Ctrl+3, then Page Down walks corner to corner.
        _press(Key.Key_3, Mod.ControlModifier)
        assert _focused() is window.chart.plots
        _press(Key.Key_Home)
        _press(Key.Key_PageDown)
        first = window._current.primary.corners[0]
        assert window.chart.cursor_distance == pytest.approx(first.apex_distance_m, abs=1.0)
        assert window.corner_detail.shown_label == first.label

        # Export: Arquivo ▸ Exportar ▸ PNG, the save dialog answered.
        target = tmp_path / "volta.png"
        monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName",
                            staticmethod(lambda *a, **k: (str(target), strings.DIALOG_PNG_FILTER)))
        _menu_path(Key.Key_A, Key.Key_E, Key.Key_P)
        assert target.is_file()
    finally:
        window.close()


def test_stint_chips_by_keyboard(qt_app):
    """The demo has one stint, so the window flow cannot show this part: the
    stint chips are one stop, and the arrows change the stint."""
    from tests.test_tables import _stints

    panel = ConsistencyPanel()
    panel.show_stints(_stints(3), current_index=0)
    panel.show()
    # Qt moves the choice only from the application's focus widget, which
    # lives in the active window.
    panel.activateWindow()
    QTest.qWaitForWindowActive(panel, 2000)
    asked = []
    panel.stint_changed.connect(asked.append)
    stops = panel.tab_stops()
    assert stops[0] is panel.stint_selector.current_chip()
    assert stops[1] is panel.metric_selector.current_chip()
    stops[0].setFocus()
    QTest.keyClick(stops[0], Key.Key_Right)
    assert asked == [1]
    panel.close()


# --- Tab order and shortcuts ------------------------------------------------------


@needs_demo
def test_tab_follows_the_reading_order(demo_window):
    window = demo_window
    stops = window.tab_stops()
    browser, chart = window.browser, window.chart
    expected_start = [browser.search, browser.track_filter, browser.car_filter,
                      browser.type_filter, browser.tree, window.lap_list.table]
    assert stops[:6] == expected_start
    rest = stops[6:]
    # The centre before the bottom row, the bottom row left to right.
    assert rest.index(chart.plots) < rest.index(window.corner_table.table)
    assert (rest.index(window.corner_table.table) < rest.index(window.corner_detail.scroll)
            < rest.index(window.consistency.metric_selector.current_chip())
            < rest.index(window.consistency.table))
    # Nothing that answers no key: no plot of the map or g-g, no scroll strip.
    assert window.track_map.plot not in stops and window.friction.plot not in stops

    # Tab walks exactly that list, and wraps.
    stops[0].setFocus()
    visited = [_focused()]
    for _ in range(len(stops)):
        _press(Key.Key_Tab)
        visited.append(_focused())
    assert visited[:-1] == stops
    assert visited[-1] is stops[0]
    # Shift+Tab goes back.
    _press(Key.Key_Backtab)
    assert _focused() is stops[-1]


@needs_demo
def test_tab_leaves_a_table_instead_of_walking_its_cells(demo_window):
    window = demo_window
    window.lap_list.table.setFocus()
    _press(Key.Key_Tab)
    assert _focused() is not window.lap_list.table


@needs_demo
@pytest.mark.parametrize("key", [key for key, _label, _shortcut in PANEL_SHORTCUTS])
def test_each_panel_shortcut_lands_inside_its_panel(demo_window, key):
    window = demo_window
    window.browser.search.setFocus()
    action = window.commands.go_to[key]
    _press(*_key_of(action.shortcut()))
    _dock, panel = window._panels()[key]
    focused = _focused()
    assert focused is not None and (focused is panel or panel.isAncestorOf(focused))


@needs_demo
def test_a_panel_shortcut_reopens_a_closed_panel(demo_window):
    window = demo_window
    window.dock_corners.close()
    window.focus_panel("corners")
    assert window.dock_corners.isVisible()
    assert _focused() is window.corner_table.table


def _key_of(sequence: QtGui.QKeySequence):
    combination = sequence[0]
    return combination.key(), combination.keyboardModifiers()


def _actions(widget: QtWidgets.QWidget) -> list[QtGui.QAction]:
    return widget.findChildren(QtGui.QAction)


@needs_demo
def test_no_two_actions_share_a_shortcut(demo_window):
    seen: dict[str, str] = {}
    for action in _actions(demo_window):
        for sequence in action.shortcuts():
            text = sequence.toString()
            if not text:
                continue
            assert text not in seen, f"{text}: {seen.get(text)} and {action.text()}"
            seen[text] = action.text()
    for _key, _label, shortcut in PANEL_SHORTCUTS:
        assert shortcut in seen


def _mnemonic(text: str) -> str | None:
    index = 0
    while (index := text.find("&", index)) != -1:
        if text[index + 1:index + 2] == "&":
            index += 2
            continue
        return text[index + 1:index + 2].lower() or None
    return None


@needs_demo
def test_no_menu_has_two_items_on_one_letter(demo_window):
    """A letter shared in a menu only cycles between the items on the
    keyboard: the second can never be chosen with one key press."""
    def check(menu: QtWidgets.QMenu | QtWidgets.QMenuBar, where: str) -> None:
        letters: dict[str, str] = {}
        for action in menu.actions():
            letter = _mnemonic(action.text())
            if letter is not None:
                assert letter not in letters, (
                    f"{where}: '{letter}' on {letters[letter]!r} and {action.text()!r}")
                letters[letter] = action.text()
            if action.menu() is not None:
                check(action.menu(), f"{where} ▸ {action.text()}")

    check(demo_window.menuBar(), "menu bar")


# --- focus is visible ---------------------------------------------------------------


def _edge_colour(widget: QtWidgets.QWidget) -> str:
    """The colour at the middle of the widget's top edge, one pixel in: where
    a two-pixel ring is drawn."""
    image = widget.grab().toImage()
    return image.pixelColor(image.width() // 2, 1).name()


@needs_demo
@pytest.mark.parametrize("which", [
    "search", "combo", "tree", "laps", "chip", "plots", "corners", "detail",
    "metric", "consistency",
])
def test_focus_draws_a_ring_in_the_focus_colour(demo_window, which):
    window = demo_window
    widget = {
        "search": window.browser.search,
        "combo": window.browser.track_filter,
        "tree": window.browser.tree,
        "laps": window.lap_list.table,
        "chip": next(iter(window.chart.channel_chips.values())),
        "plots": window.chart.plots,
        "corners": window.corner_table.table,
        "detail": window.corner_detail.scroll,
        "metric": window.consistency.metric_selector.current_chip(),
        "consistency": window.consistency.table,
    }[which]
    window.status.setFocus()
    QtCore.QCoreApplication.processEvents()
    assert _edge_colour(widget) != theme.FOCUS
    widget.setFocus(QtCore.Qt.FocusReason.TabFocusReason)
    QtCore.QCoreApplication.processEvents()
    assert widget.hasFocus()
    assert _edge_colour(widget) == theme.FOCUS


@needs_demo
def test_focus_and_choice_never_look_the_same(demo_window):
    """A chosen chip is outlined in the accent; the focused one is ringed in
    the focus colour, two pixels wide."""
    chip = demo_window.consistency.metric_selector.current_chip()
    assert chip.isChecked()
    demo_window.status.setFocus()
    QtCore.QCoreApplication.processEvents()
    chosen = _edge_colour(chip)
    chip.setFocus()
    QtCore.QCoreApplication.processEvents()
    focused = _edge_colour(chip)
    assert chosen != focused == theme.FOCUS
    assert theme.FOCUS != theme.ACCENT


@needs_demo
def test_the_ring_takes_no_room(demo_window):
    """Tables and the traces get their ring over them, so focus moves nothing
    and the window's minimum size does not change with it."""
    window = demo_window
    window.status.setFocus()
    QtCore.QCoreApplication.processEvents()
    before = (window.minimumSizeHint(), window.lap_list.table.viewport().size())
    window.lap_list.table.setFocus()
    QtCore.QCoreApplication.processEvents()
    after = (window.minimumSizeHint(), window.lap_list.table.viewport().size())
    assert before == after


# --- accessible names ------------------------------------------------------------------

#: Focusable widgets allowed without a name of their own, and why. Empty: every
#: widget the keyboard can reach is named. Add here, with the reason, only a
#: widget whose name a screen reader takes from elsewhere.
UNNAMED_ALLOWED: dict[str, str] = {}


def _spoken_name(widget: QtWidgets.QWidget) -> str:
    interface = QtGui.QAccessible.queryAccessibleInterface(widget)
    name = interface.text(QtGui.QAccessible.Text.Name) if interface is not None else ""
    return (name or widget.accessibleName() or "").strip()


@needs_demo
def test_every_focusable_widget_has_a_name(demo_window):
    """Windows' accessibility tree (UI Automation, what NVDA and Narrator
    read) lists as focusable every widget whose focus policy is not NoFocus -
    by Tab or only by click, with a focus proxy or not. A focusable widget
    without a name is a blank stop for a screen reader; checked against the
    real tree on 01/12/2026, where the plots' drawing surfaces were six such.

    What is on screen, as the tree has it: a hidden empty state has no title
    until it is given one, and `test_states` holds that every shown one is
    named by its title."""
    window = demo_window
    missing, checked = [], 0
    for widget in window.findChildren(QtWidgets.QWidget):
        if widget.window() is not window or not widget.isVisible():
            continue
        if widget.focusPolicy() == QtCore.Qt.FocusPolicy.NoFocus:
            continue
        if widget.objectName() in UNNAMED_ALLOWED:
            continue
        checked += 1
        if not _spoken_name(widget):
            missing.append(f"{type(widget).__name__} {widget.objectName()!r} "
                           f"in {type(widget.parentWidget()).__name__}")
    assert missing == []
    # Not vacuous: the filters, lists, tables, chips, traces, card and buttons.
    assert checked >= 20


@needs_demo
def test_the_main_widgets_are_named_and_described(demo_window):
    window = demo_window
    named = {
        "dock_sessions": window.dock_sessions, "dock_laps": window.dock_laps,
        "dock_corners": window.dock_corners, "dock_detail": window.dock_detail,
        "dock_consistency": window.dock_consistency, "dock_map": window.dock_map,
        "dock_gg": window.dock_gg, "laps": window.lap_list.table,
        "corners": window.corner_table.table, "consistency": window.consistency.table,
        "consistency plot": window.consistency.plot, "traces": window.chart.plots,
        "map": window.track_map.plot, "g-g": window.friction.plot,
        "card": window.corner_detail.scroll, "header": window.header,
        "dismiss": window.notices.dismiss, "search": window.browser.search,
    }
    for label, widget in named.items():
        assert widget.accessibleName().strip(), label
    # Where the name is not enough, the description says how to use it.
    for widget in (window.chart.plots, window.corner_table.table, window.lap_list.table):
        assert widget.accessibleDescription().strip()
    # The header and the card speak what they show.
    assert window.header.track.text() in window.header.accessibleDescription()
    assert window.corner_detail.title.text() in window.corner_detail.scroll.accessibleDescription()


# --- the cursor from the keyboard ------------------------------------------------------


@pytest.mark.parametrize("key, large, current, expected", [
    (Key.Key_Right, False, 100.0, 100.0 + CURSOR_STEP_M),
    (Key.Key_Left, False, 100.0, 100.0 - CURSOR_STEP_M),
    (Key.Key_Right, True, 100.0, 100.0 + CURSOR_STEP_LARGE_M),
    (Key.Key_Left, False, 5.0, 0.0),               # never before the start
    (Key.Key_Right, True, 990.0, 1000.0),          # never past the end
    (Key.Key_Home, False, 500.0, 0.0),
    (Key.Key_End, False, 500.0, 1000.0),
    (Key.Key_PageDown, False, 300.0, 400.0),       # the next apex
    (Key.Key_PageUp, False, 300.0, 200.0),         # the previous apex
    (Key.Key_PageDown, False, None, 200.0),        # no cursor: the first apex
    (Key.Key_Right, False, None, 0.0),             # no cursor: the start
])
def test_step_cursor(key, large, current, expected):
    assert step_cursor(key, large=large, current_m=current, end_m=1000.0,
                       apexes_m=[200.0, 400.0, 800.0]) == pytest.approx(expected)


def test_keys_that_do_not_move_the_cursor_are_left_alone():
    assert step_cursor(Key.Key_A, large=False, current_m=1.0, end_m=10.0, apexes_m=[]) is None
    assert step_cursor(Key.Key_PageDown, large=False, current_m=900.0, end_m=1000.0,
                       apexes_m=[200.0]) is None


def test_the_arrows_move_the_cursor_through_the_window_signal(qt_app):
    stack = ChartStack()
    grid = np.arange(0.0, 1000.0)
    stack.show_laps(LapTrace("Volta 1", grid, grid / 50.0, {"Ground Speed": grid * 0 + 50.0}))
    stack.set_corner_markers([300.0, 700.0], ["T1", "T2"])
    moved = []
    stack.cursor_moved.connect(moved.append)
    stack.show()
    stack.plots.setFocus()
    for key in (Key.Key_PageDown, Key.Key_Right, Key.Key_PageDown, Key.Key_End):
        QTest.keyClick(stack.plots, key)
    assert moved == pytest.approx([300.0, 310.0, 700.0, 999.0])
    assert stack.cursor_distance == pytest.approx(999.0)
    stack.close()


def test_a_chip_row_is_one_stop_on_its_chosen_chip(qt_app):
    group = ChipGroup("x")
    group.set_options(["a", "b", "c"], current=2)
    assert group.current_chip() is group.chips()[2]
    empty = ChipGroup("y")
    assert empty.current_chip() is None
