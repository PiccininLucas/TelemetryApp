"""A focus ring drawn over a widget, taking no room in any layout.

Buttons, chips and fields draw their own ring: the theme swaps one pixel of
padding for one of border, so they keep their size. A table, a list, the
traces or the corner card cannot - a border on a scroll area is space taken
from its contents, and a two-pixel border kept for the ring's sake on every
table cost the window 19 px of minimum height.

So these get a `FocusRing`: a frame laid over the widget's edge, shown while
the widget has the keyboard and hidden when it leaves. It is a child of the
widget, so it moves and resizes with it, ignores the mouse, and is never in a
layout. The theme styles it (`QFrame#focus_ring`) like every other ring.
"""

from __future__ import annotations

from PySide6 import QtCore, QtWidgets

_SHOW = (QtCore.QEvent.Type.FocusIn,)
_HIDE = (QtCore.QEvent.Type.FocusOut, QtCore.QEvent.Type.Hide)
_FOLLOW = (QtCore.QEvent.Type.Resize, QtCore.QEvent.Type.Show)


class FocusRing(QtWidgets.QFrame):
    """Shows a ring over `target` while `target` has the keyboard focus."""

    def __init__(self, target: QtWidgets.QWidget) -> None:
        super().__init__(target)
        self.setObjectName("focus_ring")
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        self._target = target
        self.hide()
        target.installEventFilter(self)

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 - Qt override
        if watched is self._target:
            kind = event.type()
            if kind in _SHOW:
                self._cover()
                self.show()
            elif kind in _HIDE:
                self.hide()
            elif kind in _FOLLOW and self._target.hasFocus():
                self._cover()
        return False

    def _cover(self) -> None:
        self.setGeometry(self._target.rect())
        # Above the viewport and the scroll bars a scroll area holds.
        self.raise_()
