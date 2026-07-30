"""
Salesforce Connection Wrapper.

Manages Salesforce API sessions.
"""

from src.salesforce.session import SalesforceSession


class SalesforceConnection:
    """
    Salesforce connection manager.
    """


    def __init__(self):

        self.session = SalesforceSession()


    def connect(
        self,
        access_token,
        instance_url,
        user_id=None
    ):
        """
        Establish Salesforce session.
        """

        self.session.create_session(
            access_token,
            instance_url,
            user_id
        )


    def disconnect(self):
        """
        Close Salesforce session.
        """

        self.session.clear_session()


    def is_connected(self):

        return self.session.is_authenticated()


    def get_session(self):

        return self.session