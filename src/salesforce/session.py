"""
Salesforce Session Manager.

Stores OAuth authentication information.
"""


class SalesforceSession:


    def __init__(self):

        self.access_token = None

        self.instance_url = None

        self.user_id = None

        self.organization_id = None

        self.signature = None

        self.connected = False



    def create_session(
            self,
            access_token,
            instance_url,
            user_id=None,
            organization_id=None,
            signature=None
    ):

        self.access_token = access_token

        self.instance_url = instance_url

        self.user_id = user_id

        self.organization_id = organization_id

        self.signature = signature

        self.connected = True



    def clear_session(self):

        self.access_token = None

        self.instance_url = None

        self.user_id = None

        self.organization_id = None

        self.signature = None

        self.connected = False



    def is_authenticated(self):

        return self.connected



    def get_access_token(self):

        if not self.connected:

            raise RuntimeError(
                "Salesforce session is not authenticated."
            )

        return self.access_token



    def get_instance_url(self):

        if not self.connected:

            raise RuntimeError(
                "Salesforce session is not authenticated."
            )

        return self.instance_url



    def get_headers(self):

        return {

            "Authorization":
                f"Bearer {self.get_access_token()}",

            "Content-Type":
                "application/json"

        }



    def to_dict(self):

        return {

            "access_token":
                self.access_token,

            "instance_url":
                self.instance_url,

            "user_id":
                self.user_id,

            "organization_id":
                self.organization_id,

            "signature":
                self.signature

        }