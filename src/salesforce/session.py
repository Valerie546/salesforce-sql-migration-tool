"""
Salesforce Session Manager.

Stores OAuth authentication information, including the refresh token
that lets long-running migrations renew an expired access token.
"""


class SalesforceSession:

    def __init__(self):

        self.access_token = None

        self.refresh_token = None

        self.instance_url = None

        self.identity_url = None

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
        signature=None,
        refresh_token=None,
        identity_url=None
    ):

        self.access_token = access_token

        self.refresh_token = refresh_token

        self.instance_url = (
            instance_url.rstrip("/")
            if instance_url
            else instance_url
        )

        self.identity_url = identity_url

        self.user_id = user_id

        self.organization_id = organization_id

        self.signature = signature

        self.connected = True

    def update_access_token(self, access_token, instance_url=None):
        """
        Replace the access token after a refresh.
        """

        self.access_token = access_token

        if instance_url:
            self.instance_url = instance_url.rstrip("/")

    def clear_session(self):

        self.access_token = None

        self.refresh_token = None

        self.instance_url = None

        self.identity_url = None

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

            "refresh_token":
                self.refresh_token,

            "instance_url":
                self.instance_url,

            "identity_url":
                self.identity_url,

            "user_id":
                self.user_id,

            "organization_id":
                self.organization_id,

            "signature":
                self.signature

        }

    def from_dict(self, data):
        """
        Restore a session saved by TokenManager.
        """

        if not data or not data.get("access_token"):
            return False

        self.create_session(
            access_token=data["access_token"],
            instance_url=data.get("instance_url"),
            user_id=data.get("user_id"),
            organization_id=data.get("organization_id"),
            signature=data.get("signature"),
            refresh_token=data.get("refresh_token"),
            identity_url=data.get("identity_url")
        )

        return True
