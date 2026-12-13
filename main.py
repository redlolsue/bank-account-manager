"""run this to start the bank app: python main.py"""

import sys
import traceback
from pathlib import Path
from types import TracebackType

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QMessageBox

from bank import Bank
from bank_storage import BankStorage, StorageError
from bank_window import BankWindow

DATA_FOLDER: Path = Path(__file__).resolve().parent / "data"


def show_unexpected_error(error_type: type[BaseException], error: BaseException,
                          error_traceback: TracebackType | None) -> None:
    """shows a popup for any error that wasnt caught so the app doesnt just close"""
    traceback.print_exception(error_type, error, error_traceback)
    QMessageBox.critical(None, "Unexpected error", f"Something went wrong:\n{error}")


def main() -> None:
    """loads the data and opens the window"""
    application = QApplication(sys.argv)
    # windows dark mode made the text white on our light background so always use light mode (needs qt 6.8+)
    style_hints = application.styleHints()
    if hasattr(style_hints, "setColorScheme"):
        style_hints.setColorScheme(Qt.ColorScheme.Light)
    sys.excepthook = show_unexpected_error
    try:
        bank = Bank(BankStorage(DATA_FOLDER))
    except StorageError as error:
        QMessageBox.critical(None, "Could not start", str(error))
        sys.exit(1)

    window = BankWindow(bank)
    window.show()
    sys.exit(application.exec())


if __name__ == "__main__":
    main()
