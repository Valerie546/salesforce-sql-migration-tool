"""
Salesforce Browser Session Connector.

Detects Salesforce session from browser.
"""


import os
import json
from pathlib import Path



class BrowserSession:


    def __init__(self):

        self.session_file = (
            Path.home()
            /
            ".salesforce"
            /
            "browser_session.json"
        )



    def connect(self):
        """
        Connect using browser session.
        """


        if not self.session_file.exists():

            raise RuntimeError(
                """
No Salesforce browser session found.

Please login to Salesforce in your browser first.
"""
            )


        with open(
            self.session_file,
            "r"
        ) as file:

            return json.load(file)