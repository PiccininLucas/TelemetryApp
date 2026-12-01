"""Build a long synthetic session by repeating a recorded one.

    .venv\\Scripts\\python.exe scripts\\make_long_session.py OUT_DIR [--repeat 5]
        [--source data/demo/<file>.duckdb]

The demo session is a 12-minute race with five comparable laps. Opening the
first lap of a session analyses every comparable lap of it, so the cost of
that first open grows with the session - and a practice hour has thirty or
more laps. This writes a session `--repeat` times as long, made of the source
played back to back, so that cost can be measured without the game's folder:

- **continuous channels** (no `ts` column) are repeated row for row; their time
  is implicit in the row index, so a repeated table is simply a longer one;
- **`GPS Time`**, the clock the time base is validated against, is shifted by
  one recording span per copy, so it stays uniform and monotonic across the
  joins and the time base validates as it does on the source;
- **event channels** (`ts`, value...) are shifted by the same span, and the
  `Lap` counter carries on from where the previous copy ended.

Each copy starts in the pit lane, as the source does, so the result has one
stint per copy. Nothing else is altered: the laps are the source's laps again,
which is what the analysis costs are about.

The output name follows the game's pattern with a date a day later per extra
copy, so it imports as a session of its own and never replaces the source.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import duckdb  # noqa: E402

from lmu_telemetry.domain.models import parse_session_filename  # noqa: E402
from lmu_telemetry.infrastructure.ingest.duckdb_reader import quote_ident  # noqa: E402

DEMO_DIR = Path(__file__).resolve().parent.parent / "data" / "demo"
CLOCK = "GPS Time"
LAP = "Lap"


def default_source() -> Path:
    files = sorted(DEMO_DIR.glob("*.duckdb"))
    if not files:
        raise SystemExit(f"No demo session in {DEMO_DIR}")
    return files[0]


def output_name(source: Path, repeat: int) -> str:
    """The source's name with the start moved on by `repeat` days."""
    track, code, started = parse_session_filename(source)
    started = (started or datetime(2026, 1, 1, tzinfo=timezone.utc)) + timedelta(days=repeat)
    return f"{track}_{code}_{started.strftime('%Y-%m-%dT%H_%M_%SZ')}.duckdb"


def make_long_session(source: Path, out_dir: Path, repeat: int = 5) -> Path:
    """Write `source` played `repeat` times back to back; returns the new file."""
    if repeat < 1:
        raise ValueError("repeat must be at least 1")
    out_dir.mkdir(parents=True, exist_ok=True)
    destination = out_dir / output_name(source, repeat)
    if destination.exists():
        destination.unlink()

    con = duckdb.connect(str(destination))
    try:
        con.execute(f"ATTACH '{source.as_posix()}' AS src (READ_ONLY)")
        tables = [row[0] for row in con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_catalog = 'src' ORDER BY table_name"
        ).fetchall()]
        first, last, count = con.execute(
            f"SELECT min(value), max(value), count(*) FROM src.{quote_ident(CLOCK)}"
        ).fetchone()
        # One sample period past the last reading: the next copy's first
        # reading lands where the clock would have ticked next.
        span = (last - first) + (last - first) / max(count - 1, 1)
        laps_per_copy = con.execute(
            f"SELECT max(value) + 1 FROM src.{quote_ident(LAP)}"
        ).fetchone()[0]

        for table in tables:
            name = quote_ident(table)
            columns = [row[0] for row in con.execute(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_catalog = 'src' AND table_name = ? ORDER BY ordinal_position",
                [table],
            ).fetchall()]
            con.execute(f"CREATE TABLE {name} AS SELECT * FROM src.{name} LIMIT 0")
            for copy in range(repeat):
                select = []
                for column in columns:
                    quoted = quote_ident(column)
                    if column == "ts" or (table == CLOCK and column == "value"):
                        select.append(f"{quoted} + {copy * span!r}")
                    elif table == LAP and column == "value":
                        select.append(f"{quoted} + {copy * laps_per_copy}")
                    else:
                        select.append(quoted)
                con.execute(
                    f"INSERT INTO {name} SELECT {', '.join(select)} FROM src.{name}"
                )
    finally:
        con.close()
    return destination


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out_dir", type=Path, help="Where to write the new session")
    parser.add_argument("--repeat", type=int, default=5,
                        help="How many times the source is played (default: 5)")
    parser.add_argument("--source", type=Path, default=None,
                        help="Session to repeat (default: the demo)")
    arguments = parser.parse_args(argv)
    path = make_long_session(arguments.source or default_source(),
                             arguments.out_dir, arguments.repeat)
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
