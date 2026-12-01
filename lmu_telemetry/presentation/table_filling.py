"""Filling a table without measuring it once per cell.

A column sized to its contents (`QHeaderView.ResizeToContents`) is measured
again every time a cell changes: filling the corner table's 11 columns by 16
rows measured the name column's delegate about three thousand times and took
~200 ms - a fifth of a second of every lap opened, on the interface thread.
Switching the columns to a fixed width while the cells go in, and back once
they are all there, measures each column once: ~3 ms, the same widths.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from PySide6 import QtWidgets

_RESIZE = QtWidgets.QHeaderView.ResizeMode


@contextmanager
def filling(table: QtWidgets.QTableView) -> Iterator[None]:
    """Measure `table`'s content-sized columns once, after the block."""
    header = table.horizontalHeader()
    sized = [column for column in range(header.count())
             if header.sectionResizeMode(column) is _RESIZE.ResizeToContents]
    every = len(sized) == header.count()
    # One call for the whole header when every column is content-sized, which
    # is the usual case: one call re-measures once, eleven would eleven times.
    if every:
        header.setSectionResizeMode(_RESIZE.Fixed)
    else:
        for column in sized:
            header.setSectionResizeMode(column, _RESIZE.Fixed)
    try:
        yield
    finally:
        if every:
            header.setSectionResizeMode(_RESIZE.ResizeToContents)
        else:
            for column in sized:
                header.setSectionResizeMode(column, _RESIZE.ResizeToContents)
