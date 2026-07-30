"""
Salesforce OAuth Setup Wizard.

Handles first-time Salesforce connection setup.
"""


import webbrowser
from pathlib import Path
import os



class SalesforceSetupWizard:
    """
    Guides first-time OAuth configuration.
    """



    CONNECTED_APP_URL = (
        "https://login.salesforce.com/"
        "lightning/setup/ConnectedApplication/home"
    )



    def __init__(self):

        self.env_file = (
            Path(".env")
        )



    def run(self):

        print()

        print(
            "====================================="
        )

        print(
            " Salesforce SQL Tool Setup Wizard"
        )

        print(
            "====================================="
        )

        print()


        print(
            "Opening Salesforce Connected App Setup..."
        )


        self.open_salesforce_setup()


        print()

        print(
            "After creating the Connected App:"
        )

        print()

        print(
            "1. Copy the Consumer Key"
        )

        print(
            "2. Save it as SF_CLIENT_ID in .env"
        )

        print()



    def open_salesforce_setup(self):

        webbrowser.open(
            self.CONNECTED_APP_URL
        )