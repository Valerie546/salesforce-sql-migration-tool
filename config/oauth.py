"""
Internal Salesforce OAuth Application Configuration.

This belongs to SalesforceSQLTool.
Users never edit this file.
"""


class OAuthApplication:


    def __init__(self):

        self.client_id = (
            self._load_client_id()
        )

        self.client_secret = (
            self._load_client_secret()
        )



    def _load_client_id(self):

        """
        Internal OAuth client identifier.

        In production this is packaged
        with the application.
        """

        return (
            "SALESFORCESQLTOOL_CLIENT_ID"
        )



    def _load_client_secret(self):

        return (
            "SALESFORCESQLTOOL_CLIENT_SECRET"
        )