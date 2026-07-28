"""
Main entry point for the Salesforce SQL Migration Tool.
"""

import sys

from PySide6.QtWidgets import QApplication

from src.ui.main_window import MainWindow


def main():
    """
    Start the application.
    """

    app = QApplication(sys.argv)

    window = MainWindow()

    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()