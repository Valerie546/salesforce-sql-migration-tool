"""
Salesforce SQL Migration Tool

Module:
    protocol_handler.py

Purpose:
    Windows custom URL protocol receiver.

Handles:
    salesforcesqltool://oauth/callback

Responsibilities:
    - Register Windows URL protocol
    - Receive Salesforce OAuth callback
    - Extract authorization code
    - Extract state parameter
    - Forward callback to application

Does NOT:
    - Exchange tokens
    - Store sessions
    - Call Salesforce APIs
"""


from __future__ import annotations

import sys
import os
import winreg

from urllib.parse import urlparse, parse_qs


class ProtocolHandler:

    SCHEME = "salesforcesqltool"

    APP_NAME = (
        "Salesforce SQL Migration Tool"
    )


    # -----------------------------------------
    # Windows Registration
    # -----------------------------------------

    @staticmethod
    def register():

        command = (
            f'"{sys.executable}" '
            f'"{os.path.abspath(__file__)}" '
            '"%1"'
        )


        key_path = (
            rf"Software\Classes\{ProtocolHandler.SCHEME}"
        )


        with winreg.CreateKey(
            winreg.HKEY_CURRENT_USER,
            key_path
        ) as key:

            winreg.SetValue(
                key,
                "",
                winreg.REG_SZ,
                f"URL:{ProtocolHandler.APP_NAME}"
            )


            winreg.SetValueEx(
                key,
                "URL Protocol",
                0,
                winreg.REG_SZ,
                ""
            )


        with winreg.CreateKey(
            winreg.HKEY_CURRENT_USER,
            key_path + r"\shell\open\command"
        ) as command_key:

            winreg.SetValue(
                command_key,
                "",
                winreg.REG_SZ,
                command
            )


        print(
            "Salesforce SQL Tool protocol registered."
        )



    # -----------------------------------------
    # Parse Callback
    # -----------------------------------------

    @staticmethod
    def parse_callback(
        url: str
    ):

        parsed = urlparse(url)


        query = parse_qs(
            parsed.query
        )


        return {

            "code":
                query.get(
                    "code",
                    [None]
                )[0],


            "state":
                query.get(
                    "state",
                    [None]
                )[0]

        }



    # -----------------------------------------
    # Handle Callback
    # -----------------------------------------

    @staticmethod
    def handle_callback(
        url: str
    ):

        data = (
            ProtocolHandler
            .parse_callback(url)
        )


        if not data["code"]:

            raise RuntimeError(
                "OAuth authorization code missing."
            )


        return data



    # -----------------------------------------
    # Application Entry Point
    # -----------------------------------------

    @staticmethod
    def receive(
        url: str
    ):

        return (
            ProtocolHandler
            .handle_callback(url)
        )



if __name__ == "__main__":


    if len(sys.argv) > 1:

        callback_url = sys.argv[1]


        result = (
            ProtocolHandler
            .receive(
                callback_url
            )
        )


        print(
            result
        )


    else:

        ProtocolHandler.register()