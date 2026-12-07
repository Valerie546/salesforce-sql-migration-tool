"""
Salesforce OAuth Authentication Manager.

Handles Salesforce browser based OAuth authentication.
"""

import secrets
import hashlib
import base64
import requests
import urllib.parse
import webbrowser


from config.settings import Config
from src.salesforce.session import SalesforceSession



class SalesforceOAuth:

    """
    Handles OAuth PKCE authentication.
    """


    def __init__(self):

        self.client_id = Config.sf_client_id

        self.login_url = Config.sf_login_url

        self.scopes = Config.sf_scopes

        self.session = SalesforceSession()


        self.code_verifier = None

        self.state = None



    # =====================================================
    # PKCE GENERATION
    # =====================================================

    def generate_pkce(self):

        """
        Generate OAuth PKCE values.
        """


        self.code_verifier = (
            secrets.token_urlsafe(64)
        )


        challenge = hashlib.sha256(
            self.code_verifier.encode()
        ).digest()


        code_challenge = (
            base64.urlsafe_b64encode(
                challenge
            )
            .decode()
            .replace("=", "")
        )


        return code_challenge



    # =====================================================
    # VALIDATION
    # =====================================================

    def validate_configuration(self):

        """
        Validate OAuth configuration.
        """

        if not self.client_id:

            raise RuntimeError(
                """
Salesforce OAuth is not configured.

SF_CLIENT_ID is empty.

Run Salesforce SQL Tool setup wizard.
"""
            )



    # =====================================================
    # BUILD LOGIN URL
    # =====================================================

    def build_authorization_url(
        self,
        redirect_uri
    ):

        """
        Create Salesforce OAuth URL.
        """


        self.validate_configuration()


        self.state = secrets.token_urlsafe(32)


        challenge = self.generate_pkce()



        params = {

            "response_type":
                "code",


            "client_id":
                self.client_id,


            "redirect_uri":
                redirect_uri,


            "state":
                self.state,


            "code_challenge":
                challenge,


            "code_challenge_method":
                "S256"
        }



        url = (

            f"{self.login_url}/services/oauth2/authorize?"

            +
            urllib.parse.urlencode(params)

        )


        return url



    # =====================================================
    # EXCHANGE CODE FOR TOKEN
    # =====================================================

    def exchange_code(
        self,
        code,
        redirect_uri
    ):

        """
        Exchange authorization code.
        """


        token_url = (

            f"{self.login_url}/services/oauth2/token"

        )


        payload = {

            "grant_type":
                "authorization_code",


            "client_id":
                self.client_id,


            "code":
                code,


            "redirect_uri":
                redirect_uri,


            "code_verifier":
                self.code_verifier
        }



        response = requests.post(
            token_url,
            data=payload
        )



        response.raise_for_status()


        data = response.json()



        self.session.create_session(

            access_token=data["access_token"],

            instance_url=data["instance_url"],

            user_id=data.get("id"),

            refresh_token=data.get("refresh_token"),

            identity_url=data.get("id")

        )


        return self.session



    # =====================================================
    # REFRESH ACCESS TOKEN
    # =====================================================

    def refresh_access_token(
        self,
        refresh_token=None,
        session=None
    ):

        """
        Get a new access token using the refresh token.

        Used automatically by the REST client when Salesforce
        answers 401 during a long migration.
        """

        session = session or self.session

        refresh_token = (
            refresh_token
            or session.refresh_token
        )

        if not refresh_token:

            raise RuntimeError(
                "No refresh token available. "
                "Log in to Salesforce again."
            )


        response = requests.post(

            f"{self.login_url}/services/oauth2/token",

            data={

                "grant_type":
                    "refresh_token",

                "client_id":
                    self.client_id,

                "refresh_token":
                    refresh_token

            },

            timeout=60

        )


        response.raise_for_status()

        data = response.json()


        session.update_access_token(

            data["access_token"],

            data.get("instance_url")

        )


        return session.access_token



    # =====================================================
    # OPEN BROWSER
    # =====================================================

    def open_login(
        self,
        redirect_uri
    ):

        url = self.build_authorization_url(
            redirect_uri
        )


        print("\nOpening Salesforce Login...\n")

        print(url)


        webbrowser.open(url)



        return url


# login.py and other modules import this name.
SalesforceAuth = SalesforceOAuth
