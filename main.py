"""
Salesforce SQL Migration Tool

Application entry point.

Responsibilities:
    - Register Windows OAuth protocol
    - Start desktop application
    - Maintain single application process
"""

import sys

from PySide6.QtWidgets import QApplication

from src.ui.main_window import MainWindow
from src.authentication.protocol_handler import ProtocolHandler


def main():
    """
    Start Salesforce SQL Migration Tool.
    """

    # Register:
    # salesforcesqltool://oauth/callback

    ProtocolHandler.register()


    app = QApplication(sys.argv)


    window = MainWindow()

    window.show()


    sys.exit(
        app.exec()
    )


if __name__ == "__main__":
    main()