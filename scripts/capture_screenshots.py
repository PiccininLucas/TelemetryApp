"""Capture the documentation screenshots from the shipped demo dataset.

Runs against an isolated temporary data directory and temporary `QSettings`,
never touching the user's real catalog or saved window layout. Uses the real
platform plugin (`windows` on Windows) so text renders with real fonts.

Usage:
    python scripts/capture_screenshots.py [--output docs/screenshots]
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

if sys.platform == "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "windows")

from PySide6 import QtCore, QtWidgets  # noqa: E402

from lmu_telemetry.application import pipeline  # noqa: E402
from lmu_telemetry.composition import build_gateways  # noqa: E402
from lmu_telemetry.infrastructure.storage import paths  # noqa: E402
from lmu_telemetry.presentation import qt_translation, theme  # noqa: E402
from lmu_telemetry.presentation.main_window import MainWindow  # noqa: E402
from lmu_telemetry.presentation.session_state import ComparisonMode  # noqa: E402

DEMO_DIR = ROOT / "data" / "demo"
DEFAULT_OUTPUT = ROOT / "docs" / "screenshots"
CAPTURE_SIZE = (1900, 1061)


def _flush(app: QtWidgets.QApplication, rounds: int = 12) -> None:
    for _ in range(rounds):
        app.processEvents()


def _wait_opened(window: MainWindow, app: QtWidgets.QApplication, timeout_s: float = 30.0) -> None:
    deadline = QtCore.QElapsedTimer()
    deadline.start()
    while window.opener.is_running and deadline.elapsed() < int(timeout_s * 1000):
        app.processEvents(QtCore.QEventLoop.ProcessEventsFlag.AllEvents, 20)
    _flush(app, 12)


def _clear_focus(app: QtWidgets.QApplication) -> None:
    focused = app.focusWidget()
    if focused is not None:
        focused.clearFocus()
    _flush(app, 6)


def capture(output_dir: Path) -> list[Path]:
    """Generate `main-window.png`, `ideal-lap.png` and `consistency.png`."""
    demo_files = sorted(DEMO_DIR.glob("*.duckdb"))
    if not demo_files:
        raise FileNotFoundError(f"No .duckdb demo file found in {DEMO_DIR}")

    output_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        previous_data_dir = os.environ.get(paths.ENV_DATA_DIR)
        os.environ[paths.ENV_DATA_DIR] = str(tmp_path / "data")
        try:
            app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
            qt_translation.install_qt_translation(app)
            theme.apply(app)

            gateways = build_gateways()
            with gateways.importer.open() as batch:
                batch.import_file(demo_files[0])

            settings = QtCore.QSettings(
                str(tmp_path / "layout.ini"), QtCore.QSettings.Format.IniFormat
            )
            window = MainWindow(gateways, settings)
            window.resize(*CAPTURE_SIZE)
            window.show()
            _wait_opened(window, app)
            # Re-apply default dock proportions at the capture window size so
            # the bottom row gets its real 26% height share.
            window._arrange_docks()
            _flush(app, 12)

            current = window._current
            assert current is not None

            # 1. Main window: Lap 5 vs session best (Lap 3), cursor at the
            #    costliest corner so the table, card, map and g-g align.
            costliest = pipeline.costliest_corner(current.corner_rows)
            if costliest is not None:
                apex = current.corner_rows[costliest.position].corner.apex_distance_m
                window._on_cursor_moved(apex)
                _flush(app, 10)
            _clear_focus(app)
            main_path = output_dir / "main-window.png"
            window.grab().save(str(main_path))
            saved.append(main_path)

            # 2. Ideal lap comparison: same lap and cursor, showing speed-only
            #    ideal overlay, ideal seam markers, and reference columns hidden.
            window.set_comparison_mode(ComparisonMode.IDEAL)
            _wait_opened(window, app)
            window.resizeDocks(
                [window.dock_corners, window.dock_detail, window.dock_consistency],
                [1010, 340, 550],
                QtCore.Qt.Orientation.Horizontal,
            )
            _flush(app, 10)
            _clear_focus(app)
            ideal_path = output_dir / "ideal-lap.png"
            window.grab().save(str(ideal_path))
            saved.append(ideal_path)

            # 3. Consistency focus: back to session best, hide the corner table
            #    dock (demonstrating the dockable layout) so the consistency
            #    panel shows all seven columns - including Pattern - beside its
            #    lap-by-lap plot, with T3 selected to illustrate a braking drift.
            window.set_comparison_mode(ComparisonMode.SESSION_BEST)
            _wait_opened(window, app)
            window.dock_corners.hide()
            window.resizeDocks(
                [window.dock_detail, window.dock_consistency],
                [360, 1540],
                QtCore.Qt.Orientation.Horizontal,
            )
            window.resizeDocks(
                [window.dock_consistency],
                [360],
                QtCore.Qt.Orientation.Vertical,
            )
            table = window.consistency.table
            drift_row = 0
            for r in range(table.rowCount()):
                item = table.item(r, table.columnCount() - 1)
                if item is not None and item.text() == "deriva":
                    drift_row = r
                    break
            if table.rowCount() > 0:
                table.selectRow(drift_row)
            _flush(app, 12)
            _clear_focus(app)
            cons_path = output_dir / "consistency.png"
            window.grab().save(str(cons_path))
            saved.append(cons_path)

            # Print consistency table contents for documentation verification.
            table = window.consistency.table
            print("Consistency rows:")
            for r in range(min(table.rowCount(), 8)):
                vals = [
                    table.item(r, c).text() if table.item(r, c) else ""
                    for c in range(table.columnCount())
                ]
                print(" ", " | ".join(vals))

            window.close()
        finally:
            if previous_data_dir is None:
                os.environ.pop(paths.ENV_DATA_DIR, None)
            else:
                os.environ[paths.ENV_DATA_DIR] = previous_data_dir

    return saved


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Directory where the PNG screenshots are written.",
    )
    args = parser.parse_args()
    written = capture(args.output)
    for path in written:
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()
