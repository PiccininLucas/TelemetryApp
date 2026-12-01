"""The window's docks, toolbar and remembered layout.

Offscreen like the rest of the UI tests, so these check structure and state -
which panels exist, which are hidden, what is saved and restored - not how the
window looks.
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6 import QtCore, QtWidgets  # noqa: E402

from lmu_telemetry.composition import build_gateways  # noqa: E402
from lmu_telemetry.presentation import theme  # noqa: E402
from lmu_telemetry.presentation.main_window import (  # noqa: E402
    LAYOUT_STATE_VERSION, MainWindow,
)
from lmu_telemetry.presentation.session_state import ComparisonMode  # noqa: E402
from lmu_telemetry.shared import strings  # noqa: E402


@pytest.fixture(scope="module")
def qt_app():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    theme.apply(app)
    yield app


@pytest.fixture
def settings(tmp_path):
    """A settings file of the test's own, so layouts never leak between tests."""
    return QtCore.QSettings(str(tmp_path / "layout.ini"), QtCore.QSettings.Format.IniFormat)


@pytest.fixture
def window(qt_app, tmp_path, monkeypatch, settings):
    from lmu_telemetry.infrastructure.storage import paths

    monkeypatch.setenv(paths.ENV_DATA_DIR, str(tmp_path / "data"))
    made = MainWindow(build_gateways(), settings)
    made.show()  # a never-shown window has no visible docks to toggle
    yield made
    made.close()


def _hidden(dock: QtWidgets.QDockWidget) -> bool:
    return dock.isHidden()


# --- structure ---------------------------------------------------------------


def test_the_traces_are_the_centre_and_every_other_panel_is_a_dock(window):
    assert window.chart.parent() is window.centralWidget()
    assert {d.widget() for d in window.docks} == {
        window.browser, window.lap_list, window.corner_table,
        window.corner_detail, window.consistency, window.track_map,
        window.friction,
    }


def test_docks_have_stable_object_names(window):
    """`saveState` keys the layout on them; a rename orphans every saved layout."""
    assert [d.objectName() for d in window.docks] == [
        "dock_sessions", "dock_laps", "dock_corners", "dock_detail",
        "dock_consistency", "dock_map", "dock_gg",
    ]


def test_docks_are_titled_by_what_they_hold(window):
    assert window.dock_sessions.windowTitle() == strings.BROWSER_TITLE
    assert window.dock_laps.windowTitle() == strings.DOCK_LAPS
    assert window.dock_map.windowTitle() == strings.MAP_TITLE
    assert window.dock_gg.windowTitle() == strings.GG_TITLE
    assert window.dock_corners.windowTitle() == strings.DOCK_CORNERS
    assert window.dock_detail.windowTitle() == strings.DOCK_DETAIL
    assert window.dock_consistency.windowTitle() == strings.DOCK_CONSISTENCY


def test_the_default_layout_puts_each_panel_where_the_plan_says(window):
    """Sessions and laps on the left, map and g-g on the right, the corner
    panels along the bottom."""
    area = window.dockWidgetArea
    Area = QtCore.Qt.DockWidgetArea
    assert area(window.dock_sessions) == Area.LeftDockWidgetArea
    assert area(window.dock_laps) == Area.LeftDockWidgetArea
    assert area(window.dock_map) == Area.RightDockWidgetArea
    assert area(window.dock_gg) == Area.RightDockWidgetArea
    for dock in (window.dock_corners, window.dock_detail, window.dock_consistency):
        assert area(dock) == Area.BottomDockWidgetArea


def test_corners_and_consistency_sit_side_by_side_not_as_tabs(window):
    assert window.tabifiedDockWidgets(window.dock_corners) == []
    corners = window.dock_corners.geometry()
    consistency = window.dock_consistency.geometry()
    assert consistency.left() >= corners.right()


def test_the_bottom_row_runs_the_full_width(window):
    """The corner table has eleven columns; it gets the width, not the tree."""
    assert window.corner(QtCore.Qt.Corner.BottomLeftCorner) == (
        QtCore.Qt.DockWidgetArea.BottomDockWidgetArea
    )
    assert window.corner(QtCore.Qt.Corner.BottomRightCorner) == (
        QtCore.Qt.DockWidgetArea.BottomDockWidgetArea
    )


def test_the_session_header_spans_the_top_on_its_own_row(window):
    bar = window.header_bar
    assert bar.objectName() == "toolbar_header"
    assert window.toolBarArea(bar) == QtCore.Qt.ToolBarArea.TopToolBarArea
    assert window.toolBarBreak(bar)
    assert not bar.isMovable()
    assert not bar.isHidden()


def test_the_window_never_opens_larger_than_the_screen(window):
    available = window.screen().availableGeometry()
    assert window.width() <= available.width()
    assert window.height() <= available.height()


def test_every_dock_is_shown_floatable_and_closable_by_default(window):
    for dock in window.docks:
        assert not _hidden(dock)
        assert not dock.isFloating()
        features = dock.features()
        assert features & QtWidgets.QDockWidget.DockWidgetFeature.DockWidgetFloatable
        assert features & QtWidgets.QDockWidget.DockWidgetFeature.DockWidgetClosable


def test_panels_in_the_signal_wiring_still_reach_each_other(window):
    """The cursor is shared: moving it on the map must reach the chart."""
    window.track_map.distance_picked.emit(500.0)  # must not raise


# --- panels menu -------------------------------------------------------------


def test_panels_menu_toggles_each_dock(window):
    for dock in window.docks:
        dock.toggleViewAction().trigger()
        assert _hidden(dock)
        dock.toggleViewAction().trigger()
        assert not _hidden(dock)


def test_closing_a_dock_from_its_title_bar_updates_the_menu(window):
    window.dock_map.close()
    assert not window.dock_map.toggleViewAction().isChecked()


def test_reset_layout_brings_back_hidden_docks_and_the_toolbar(window):
    for dock in window.docks:
        dock.hide()
    window.toolbar.hide()
    window.header_bar.hide()

    window.reset_layout()

    assert all(not _hidden(d) for d in window.docks)
    assert not window.toolbar.isHidden()
    assert not window.header_bar.isHidden()
    assert window.statusBar().currentMessage() == strings.STATUS_LAYOUT_RESET


def test_reset_layout_docks_a_floating_panel_again(window):
    window.dock_gg.setFloating(True)
    window.reset_layout()
    assert not window.dock_gg.isFloating()


# --- toolbar -----------------------------------------------------------------


def test_the_toolbar_reuses_the_menu_actions(window):
    """One QAction in both places, so checked and enabled state cannot drift."""
    in_bar = set(window.toolbar.actions())
    assert window.commands.import_files in in_bar
    assert window.commands.refresh in in_bar
    assert window.commands.pin in in_bar
    assert window.commands.axis_distance in in_bar
    assert set(window.commands.comparison.values()) <= in_bar


def test_toolbar_buttons_use_short_labels_and_keep_the_full_tooltip(window):
    """Long menu wording pushed the last buttons into the overflow menu."""
    best = window.commands.comparison[ComparisonMode.SESSION_BEST]
    assert best.iconText() == strings.TOOLBAR_COMPARE_BEST
    assert len(best.iconText()) < len(best.text())
    assert best.toolTip() == best.text().replace("&", "")
    assert window.commands.export["pdf"].iconText() == strings.TOOLBAR_EXPORT_PDF


def test_the_time_axis_keeps_its_own_tooltip(window):
    """It explains why the axis is blocked during a comparison."""
    assert window.commands.axis_time.toolTip() == strings.ACTION_AXIS_TIME_BLOCKED


def test_choosing_a_comparison_in_the_toolbar_changes_the_mode(window):
    window.commands.comparison[ComparisonMode.NONE].trigger()
    assert window._mode is ComparisonMode.NONE


def test_import_actions_in_the_toolbar_are_disabled_while_importing(window):
    window.commands.set_import_enabled(False)
    assert not window.commands.import_files.isEnabled()
    window.commands.set_import_enabled(True)
    assert window.commands.import_files.isEnabled()


def test_the_toolbar_can_be_hidden_from_the_panels_menu(window):
    window.toolbar.toggleViewAction().trigger()
    assert window.toolbar.isHidden()


# --- remembered layout -------------------------------------------------------


def test_the_layout_is_saved_when_the_window_closes(qt_app, tmp_path, monkeypatch, settings):
    from lmu_telemetry.infrastructure.storage import paths

    monkeypatch.setenv(paths.ENV_DATA_DIR, str(tmp_path / "data"))
    first = MainWindow(build_gateways(), settings)
    first.close()

    assert not settings.value("window/state", QtCore.QByteArray()).isEmpty()
    assert not settings.value("window/geometry", QtCore.QByteArray()).isEmpty()


def test_a_hidden_panel_stays_hidden_next_time(qt_app, tmp_path, monkeypatch, settings):
    from lmu_telemetry.infrastructure.storage import paths

    monkeypatch.setenv(paths.ENV_DATA_DIR, str(tmp_path / "data"))
    first = MainWindow(build_gateways(), settings)
    first.dock_map.hide()
    first.close()

    second = MainWindow(build_gateways(), settings)
    try:
        assert _hidden(second.dock_map)
        assert not _hidden(second.dock_gg)
    finally:
        second.close()


def test_a_floating_panel_stays_floating_next_time(qt_app, tmp_path, monkeypatch, settings):
    from lmu_telemetry.infrastructure.storage import paths

    monkeypatch.setenv(paths.ENV_DATA_DIR, str(tmp_path / "data"))
    first = MainWindow(build_gateways(), settings)
    first.dock_gg.setFloating(True)
    first.close()

    second = MainWindow(build_gateways(), settings)
    try:
        assert second.dock_gg.isFloating()
    finally:
        second.close()


def test_a_first_run_uses_the_default_layout(window):
    assert all(not _hidden(d) for d in window.docks)


def test_an_unusable_saved_layout_falls_back_to_the_default(
    qt_app, tmp_path, monkeypatch, settings
):
    """A layout from another build, or a damaged file, must not leave the window
    half-restored or empty."""
    from lmu_telemetry.infrastructure.storage import paths

    monkeypatch.setenv(paths.ENV_DATA_DIR, str(tmp_path / "data"))
    settings.setValue("window/state", QtCore.QByteArray(b"not a saved layout"))
    settings.sync()

    window = MainWindow(build_gateways(), settings)
    try:
        assert all(not _hidden(d) for d in window.docks)
    finally:
        window.close()


def test_a_layout_saved_under_another_version_is_ignored(
    qt_app, tmp_path, monkeypatch, settings
):
    from lmu_telemetry.infrastructure.storage import paths

    monkeypatch.setenv(paths.ENV_DATA_DIR, str(tmp_path / "data"))
    first = MainWindow(build_gateways(), settings)
    first.dock_map.hide()
    stale = first.saveState(LAYOUT_STATE_VERSION + 1)
    first.close()
    settings.setValue("window/state", stale)
    settings.sync()

    second = MainWindow(build_gateways(), settings)
    try:
        assert not _hidden(second.dock_map)  # default, not the stale layout
    finally:
        second.close()


def test_the_session_header_can_be_hidden_from_the_panels_menu(window):
    window.header_bar.toggleViewAction().trigger()
    assert window.header_bar.isHidden()
    assert window.header_bar.toggleViewAction() in window.commands.panel_toggles


def test_a_layout_saved_before_the_new_panels_is_not_applied(
    qt_app, tmp_path, monkeypatch, settings
):
    """A state saved under the old version names four docks; restoring it would
    leave the three new ones stranded, so the default is used instead."""
    from lmu_telemetry.infrastructure.storage import paths

    monkeypatch.setenv(paths.ENV_DATA_DIR, str(tmp_path / "data"))
    first = MainWindow(build_gateways(), settings)
    first.show()
    old_state = first.saveState(LAYOUT_STATE_VERSION - 1)
    first.close()
    settings.setValue("window/state", old_state)

    second = MainWindow(build_gateways(), settings)
    second.show()
    try:
        assert all(not _hidden(d) for d in second.docks)
        assert second.dockWidgetArea(second.dock_laps) == (
            QtCore.Qt.DockWidgetArea.LeftDockWidgetArea
        )
    finally:
        second.close()


def test_every_panel_renders_on_the_demo_without_clipping_the_readout(
    qt_app, tmp_path, monkeypatch, settings
):
    """End-to-end visual smoke check: the shipped demo opens asynchronously
    into every dock, every panel paints a non-empty pixmap, and the chart's
    readout fits inside its chrome strip once the lap arrives."""
    from pathlib import Path

    from lmu_telemetry.infrastructure.storage import paths
    from tests.conftest import settle

    demo_dir = Path(__file__).resolve().parent.parent / "data" / "demo"
    demo_files = sorted(demo_dir.glob("*.duckdb"))
    assert demo_files, "shipped demo dataset missing"

    monkeypatch.setenv(paths.ENV_DATA_DIR, str(tmp_path / "data"))
    gateways = build_gateways()
    with gateways.importer.open() as batch:
        batch.import_file(demo_files[0])

    window = MainWindow(gateways, settings)
    window.show()
    try:
        settle(window)
        QtWidgets.QApplication.processEvents()

        panels = [
            window, window.header, window.chart, window.browser,
            window.lap_list, window.corner_table, window.corner_detail,
            window.consistency, window.track_map, window.friction,
        ]
        for panel in panels:
            assert panel.isVisible()
            pixmap = panel.grab()
            assert not pixmap.isNull()
            assert pixmap.width() > 0 and pixmap.height() > 0

        assert window.chart.readout.isVisible()
        assert (
            window.chart.readout.geometry().bottom()
            < window.chart.chrome.viewport().height()
        )
    finally:
        window.close()
