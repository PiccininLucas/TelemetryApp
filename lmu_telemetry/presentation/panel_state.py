"""What a panel shows when it has nothing to draw.

Every panel has moments without data: no session open yet, a session being
opened, one that failed to open, or a lap that simply lacks what this panel
needs (no GPS, no accelerations, too few laps). Each used to show a line of
grey text of its own, worded and placed differently, and some said something
false - "this session did not record GPS" before any session was open.

This is the one component for all of them, so an empty panel always reads the
same way and never like a broken one:

- a **title** that says why there is nothing ("Nenhuma volta aberta");
- a **hint** that says what to do next ("Escolha uma sessão em Sessões");
- optionally, **buttons** for that next step, stacked rather than side by
  side so a narrow panel never sets the window's minimum width.

The texts are readable (the theme gives them the text and muted colours, not
the disabled grey) and are also the widget's accessible name and description,
so a screen reader landing on the panel says the same thing.

It takes no room of its own: its size policy is ignored by the layout, so a
long hint in a short dock is clipped rather than growing the window.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from PySide6 import QtCore, QtWidgets


@dataclass(frozen=True, slots=True)
class PanelAction:
    """A button under the hint: its label and what it does."""

    label: str
    run: Callable[[], None]


@dataclass(frozen=True, slots=True)
class PanelState:
    """Why a panel is empty and what to do about it."""

    title: str
    hint: str = ""
    actions: tuple[PanelAction, ...] = ()


class EmptyState(QtWidgets.QFrame):
    """Title, hint and buttons, centred in the panel."""

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("empty_state")
        # Reached by the window's "go to panel" shortcuts, never by Tab: an
        # empty panel is not a stop on the way through the window.
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.ClickFocus)
        self.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored,
                           QtWidgets.QSizePolicy.Policy.Ignored)
        self._state = PanelState("")
        #: How many times the widget has been painted; a test reads it to tell
        #: that a "loading" state reached the screen before the work began.
        self.paint_count = 0

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)
        layout.addStretch(1)
        self.title = QtWidgets.QLabel()
        self.title.setObjectName("empty_state_title")
        self.title.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.title.setWordWrap(True)
        self.hint = QtWidgets.QLabel()
        self.hint.setObjectName("empty_state_hint")
        self.hint.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.hint.setWordWrap(True)
        layout.addWidget(self.title)
        layout.addWidget(self.hint)
        self._buttons_layout = QtWidgets.QVBoxLayout()
        self._buttons_layout.setSpacing(6)
        self._buttons_layout.setAlignment(QtCore.Qt.AlignmentFlag.AlignHCenter)
        layout.addLayout(self._buttons_layout)
        layout.addStretch(2)
        self.buttons: list[QtWidgets.QPushButton] = []

    @property
    def state(self) -> PanelState:
        return self._state

    def set_state(self, state: PanelState) -> None:
        """Show `state`. Buttons are rebuilt only when the actions change."""
        self.title.setText(state.title)
        self.hint.setText(state.hint)
        self.hint.setVisible(bool(state.hint))
        self.setAccessibleName(state.title)
        self.setAccessibleDescription(state.hint)
        if state.actions != self._state.actions:
            self._set_actions(state.actions)
        self._state = state

    def _set_actions(self, actions: Sequence[PanelAction]) -> None:
        for button in self.buttons:
            self._buttons_layout.removeWidget(button)
            button.deleteLater()
        self.buttons = []
        for action in actions:
            button = QtWidgets.QPushButton(action.label)
            button.clicked.connect(action.run)
            self._buttons_layout.addWidget(
                button, alignment=QtCore.Qt.AlignmentFlag.AlignHCenter)
            self.buttons.append(button)

    def tab_stops(self) -> list[QtWidgets.QWidget]:
        """The buttons, when shown: the only part a keyboard user acts on."""
        return [] if self.isHidden() else list(self.buttons)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt override
        self.paint_count += 1
        super().paintEvent(event)
