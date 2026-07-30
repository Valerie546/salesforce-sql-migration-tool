"""
Salesforce Connection Manager.

Controls Salesforce connection lifecycle.
"""


from src.salesforce.session import SalesforceSession
from src.salesforce.token_manager import TokenManager



class SalesforceConnection:


    def __init__(self):

        self.session = SalesforceSession()

        self.token_manager = TokenManager(
            ".cache/salesforce_session.json"
        )



    def restore(self):

        data = self.token_manager.load()


        if data:

            self.session.from_dict(
                data
            )

            return True


        return False



    def connect(
        self,
        auth_response
    ):

        self.session.create_session(
            **auth_response
        )


        self.token_manager.save(
            self.session
        )


        return self.session



    def disconnect(self):

        self.session.clear_session()

        self.token_manager.clear()



    def is_connected(self):

        return (
            self.session.is_authenticated()
        )