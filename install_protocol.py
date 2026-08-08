"""Register the Salesforce SQL Migration Tool Windows callback protocol."""

from __future__ import annotations

from pathlib import Path

import win32api
import win32con


APP_NAME = "Salesforce SQL Migration Tool"
PROTOCOL = "salesforcesqltool"
PROJECT_ROOT = Path(__file__).resolve().parent


def install_protocol() -> None:
    """Register ``salesforcesqltool://`` for the current Windows user.

    Project paths are resolved from this installer rather than the current
    directory, so the registration is correct regardless of where it is run.
    """

    python_executable = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
    application_entry_point = PROJECT_ROOT / "main.py"

    if not python_executable.is_file():
        raise FileNotFoundError(
            f"Virtual-environment Python was not found: {python_executable}"
        )
    if not application_entry_point.is_file():
        raise FileNotFoundError(
            f"Application entry point was not found: {application_entry_point}"
        )

    command = f'"{python_executable}" "{application_entry_point}" "%1"'
    protocol_key_path = rf"Software\Classes\{PROTOCOL}"

    protocol_key = win32api.RegCreateKey(win32con.HKEY_CURRENT_USER, protocol_key_path)
    try:
        win32api.RegSetValue(
            protocol_key,
            "",
            win32con.REG_SZ,
            f"URL:{APP_NAME}",
        )
        win32api.RegSetValueEx(
            protocol_key,
            "URL Protocol",
            0,
            win32con.REG_SZ,
            "",
        )

        command_key = win32api.RegCreateKey(protocol_key, r"shell\open\command")
        try:
            win32api.RegSetValue(command_key, "", win32con.REG_SZ, command)
        finally:
            win32api.RegCloseKey(command_key)
    finally:
        win32api.RegCloseKey(protocol_key)

    print("Windows OAuth protocol installed.")
    print(f"{PROTOCOL}://oauth/callback")


if __name__ == "__main__":
    install_protocol()
