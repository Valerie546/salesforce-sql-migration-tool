"""
OAuth Configuration.

Application-level Salesforce OAuth settings.
"""


class OAuthConfig:


    CLIENT_NAME = (
        "Salesforce SQL Migration Tool"
    )


    AUTHORIZATION_URL = (
        "https://login.salesforce.com"
        "/services/oauth2/authorize"
    )


    TOKEN_URL = (
        "https://login.salesforce.com"
        "/services/oauth2/token"
    )


    SCOPES = [

        "api",

        "refresh_token",

        "offline_access"

    ]


    CALLBACK_HOST = "localhost"

    CALLBACK_PORT = 0