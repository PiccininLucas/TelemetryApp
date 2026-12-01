"""Time opening a lap, and how long it holds the window.

    .venv\\Scripts\\python.exe scripts\\bench_open_lap.py [--repeat 5] [--runs 3]

The first lap shown of a session pays for opening the file and for analysing
**every comparable lap** of it (the corner table's "A ganhar" column and the
consistency panel need the whole session); that runs on `session_opener`'s
thread, and the window draws the lap when it is done. Later laps of the same
session reuse it and are drawn at once. This measures both,
on the demo and on a session `--repeat` times as long built from it by
`make_long_session.py`, in a throwaway data directory - never the user's.

Reported, as the median of `--runs` cold opens:

- **open**: reading the file - catalog tables, registry, time base, laps;
- **lap**: analysing the lap shown;
- **session**: analysing every other comparable lap, the ideal lap and the
  consistency report;
- **compose**: the rest of `lap_view.compose` (benchmark, delta, figures);
- **draw**: handing the view to the panels and painting the window;
- **notice**: putting every panel in its "opening" state, which `show_lap`
  does while the session opens;
- **cold**: from `show_lap` on a session not yet open to the lap drawn;
- **held**: the longest the interface thread was busy during that - the
  longest the window could not answer a click;
- **warm**: `show_lap` on another lap of the session once it is open (drawn
  on the interface thread, so held all along).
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
    # The default lap opens in the background; let it land before measuring.
    while window.opener.is_running:
        app.processEvents(QtCore.QEventLoop.ProcessEventsFlag.AllEvents, 5)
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
                                "cold", "held", "warm")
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

            # End to end, as the user meets it: the event loop runs while the
            # session opens, and each turn of it is timed - a long turn is the
            # window not answering.
            window._sessions.close_all()
            start = time.perf_counter()
            window.show_lap(first)
            held = _ms(start)
            while window.opener.is_running or window._current is None:
                turn = time.perf_counter()
                app.processEvents(QtCore.QEventLoop.ProcessEventsFlag.AllEvents, 5)
                held = max(held, _ms(turn))
            turn = time.perf_counter()
            window.repaint()
            held = max(held, _ms(turn))
            stages["cold"].append(_ms(start))
            stages["held"].append(held)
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
