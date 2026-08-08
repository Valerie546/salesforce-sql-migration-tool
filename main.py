"""Application entry point for SQL Migration Tool.

Windows starts this module with a ``salesforcesqltool://`` URL when Salesforce
redirects to the registered custom protocol.  Callback diagnostics must happen
before importing the Qt UI so a startup failure remains observable.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
STARTUP_LOG_PATH = PROJECT_ROOT / "startup_debug.log"
CALLBACK_PREFIX = "salesforcesqltool://oauth/callback"


def find_protocol_callback(arguments: list[str]) -> str | None:
    """Return the Salesforce protocol callback passed to this process, if any."""

    return next(
        (
            argument
            for argument in arguments
            if argument.lower().startswith(CALLBACK_PREFIX)
        ),
        None,
    )


def write_startup_log(arguments: list[str]) -> None:
    """Record every process launch at a stable, project-relative location."""

    display_arguments = [Path(sys.argv[0]).name, *arguments]

    with STARTUP_LOG_PATH.open("a", encoding="utf-8") as log_file:
        log_file.write(f"{datetime.now(timezone.utc).isoformat()}\n")
        log_file.write(f"{display_arguments!r}\n")


def main() -> int:
    """Start the desktop application and route an optional protocol callback."""

    startup_arguments = sys.argv[1:]
    write_startup_log(startup_arguments)

    # These imports intentionally occur after diagnostic logging.  If a UI
    # dependency is unavailable, a protocol launch is still recorded.
    from PySide6.QtWidgets import QApplication

    from src.ui.main_window import MainWindow

    app = QApplication(sys.argv)
    window = MainWindow(startup_arguments=startup_arguments)
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
