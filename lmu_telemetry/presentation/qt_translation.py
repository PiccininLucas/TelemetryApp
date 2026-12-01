"""Qt's own words in Portuguese.

Every string the application writes is in `shared/strings.py`, in Portuguese.
The words Qt writes itself are not: the buttons of a message box ("Show
Details...", "Cancel"), the context menu of a text field ("Copy", "Select
All"), a dock's "Close". Without a translation they stay in English, which in
a Portuguese interface reads as a bug - most visibly behind every error dialog.

Qt ships the translations (`qtbase_pt_BR.qm`) with PySide6. They are loaded for
pt-BR whatever the system's language, because the interface is in Portuguese
whatever the system's language.
"""

from __future__ import annotations

from pathlib import Path

from PySide6 import QtCore

from lmu_telemetry.shared.logging_config import get_logger

logger = get_logger(__name__)

#: The interface's language, for Qt's own words.
LOCALE = "pt_BR"
CATALOG = "qtbase"


def translation_folders() -> list[Path]:
    """Where Qt's translations may be, most likely first.

    Qt's own idea of the folder is right in a source checkout. In the packaged
    build the files are collected next to the PySide6 package, which is the
    second place looked.
    """
    import PySide6

    folders = [
        Path(QtCore.QLibraryInfo.path(QtCore.QLibraryInfo.LibraryPath.TranslationsPath)),
        Path(PySide6.__file__).resolve().parent / "translations",
    ]
    return list(dict.fromkeys(folders))


def install_qt_translation(app: QtCore.QCoreApplication) -> QtCore.QTranslator | None:
    """Install Qt's Portuguese translation on `app`.

    Returns:
        The installed translator, or None when no translation was found - the
        interface then keeps Qt's English words and says so in the log.
    """
    for folder in translation_folders():
        translator = QtCore.QTranslator(app)
        if translator.load(QtCore.QLocale(LOCALE), CATALOG, "_", str(folder)):
            app.installTranslator(translator)
            logger.info("Qt translation loaded from %s", translator.filePath())
            return translator
    logger.warning("No Qt translation for %s found; Qt's own words stay in English", LOCALE)
    return None
