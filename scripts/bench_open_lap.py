"""Time how long opening a lap blocks the window.

    .venv\\Scripts\\python.exe scripts\\bench_open_lap.py [--repeat 5] [--runs 3]

`MainWindow.show_lap` runs on the interface thread. The first lap shown of a
session pays for opening the file and for analysing **every comparable lap**
of it (the corner table's "A ganhar" column and the consistency panel need the
whole session); later laps of the same session reuse that. This measures both,
on the demo and on a session `--repeat` times as long built from it by
`make_long_session.py`, in a throwaway data directory - never the user's.

Reported, as the median of `--runs` cold opens:

- **open**: reading the file - catalog tables, registry, time base, laps;
- **lap**: analysing the lap shown;
- **session**: analysing every other comparable lap, the ideal lap and the
  consistency report;
- **compose**: the rest of `lap_view.compose` (benchmark, delta, figures);
- **draw**: handing the view to the panels and painting the window;
- **notice**: putting every panel in its "opening" state and painting it,
  which `show_lap` does before the work when the session is not open;
- **cold**: `show_lap` end to end on a session not yet open;
- **warm**: `show_lap` on another lap of the session once it is open.
"""

from __future__ import annotations

import argparse
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def _ms(start: float) -> float:
    return (time.perf_counter() - start) * 1000.0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repeat", type=int, default=5,
                        help="Length of the long session, in copies of the demo")
    parser.add_argument("--runs", type=int, default=3, help="Cold opens per session")
    arguments = parser.parse_args(argv)

    work = Path(tempfile.mkdtemp(prefix="lmu-bench-"))
    os.environ["LMU_TELEMETRY_DATA_DIR"] = str(work / "data")

    from PySide6 import QtCore, QtWidgets

    from lmu_telemetry.composition import build_gateways
    from lmu_telemetry.infrastructure.storage import importer
    from lmu_telemetry.presentation import lap_view, theme
    from lmu_telemetry.presentation.main_window import MainWindow
    from lmu_telemetry.shared.logging_config import setup_logging
    from scripts.make_long_session import default_source, make_long_session

    setup_logging()
    demo = default_source()
    long_session = make_long_session(demo, work / "sessions", arguments.repeat)
    for path in (demo, long_session):
        importer.import_session_file(path)

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    theme.apply(app)
    settings = QtCore.QSettings(str(work / "layout.ini"), QtCore.QSettings.Format.IniFormat)
    window = MainWindow(build_gateways(), settings)
    window.show()
    app.processEvents()

    browser = window.browser
    for session in sorted(browser._sessions, key=lambda s: s.started_at):
        laps = browser._laps[session.session_id]
        comparable = [lap for lap in laps if lap.is_comparable]
        best = min(comparable, key=lambda lap: lap.time_s)
        other = next(lap for lap in comparable if lap.lap_index != best.lap_index)
        first = browser._selection_for(session.session_id, best.lap_index)
        second = browser._selection_for(session.session_id, other.lap_index)

        stages: dict[str, list[float]] = {
            key: [] for key in ("open", "lap", "session", "compose", "draw", "notice",
                                "cold", "warm")
        }
        for _run in range(arguments.runs):
            # Stage by stage, on a pool with nothing open.
            window._sessions.close_all()
            start = time.perf_counter()
            opened = window._sessions.get(first)
            stages["open"].append(_ms(start))
            start = time.perf_counter()
            opened.analysis_for(first.lap_index)
            stages["lap"].append(_ms(start))
            start = time.perf_counter()
            opened.session_analysis()
            stages["session"].append(_ms(start))
            start = time.perf_counter()
            view = lap_view.compose(window._sessions, first, window._mode, window._pinned)
            stages["compose"].append(_ms(start))
            start = time.perf_counter()
            window._show(view)
            window.repaint()
            stages["draw"].append(_ms(start))
            start = time.perf_counter()
            window._show_opening(first)
            stages["notice"].append(_ms(start))

            # End to end, as the user meets it.
            window._sessions.close_all()
            start = time.perf_counter()
            window.show_lap(first)
            window.repaint()
            stages["cold"].append(_ms(start))
            start = time.perf_counter()
            window.show_lap(second)
            window.repaint()
            stages["warm"].append(_ms(start))

        name = Path(session.source_path).name
        print(f"\n{name}: {len(laps)} laps, {len(comparable)} comparable, "
              f"QT_QPA_PLATFORM={os.environ['QT_QPA_PLATFORM']}")
        for key, values in stages.items():
            print(f"  {key:<8} {statistics.median(values):7.0f} ms"
                  f"   (min {min(values):.0f}, max {max(values):.0f})")

    window.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
