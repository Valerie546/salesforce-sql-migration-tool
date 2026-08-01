"""
Salesforce SQL Migration Tool

Module:
    pkce.py

Purpose:
    Implements OAuth 2.0 PKCE (Proof Key for Code Exchange)
    based on RFC 7636.

Responsibilities:
    - Generate OAuth code verifier
    - Generate OAuth code challenge
    - Generate OAuth state value
    - Generate OAuth nonce value

Does NOT handle:
    - Salesforce communication
    - Browser authentication
    - Token exchange
    - Sessions
"""


from __future__ import annotations

import base64
import hashlib
import secrets



class PKCE:
    """
    Enterprise PKCE generator.
    """


    DEFAULT_VERIFIER_LENGTH = 96
    DEFAULT_STATE_LENGTH = 32
    DEFAULT_NONCE_LENGTH = 32



    @staticmethod
    def generate_code_verifier(
        length: int = DEFAULT_VERIFIER_LENGTH
    ) -> str:
        """
        Generates RFC 7636 compliant verifier.
        """

        verifier = secrets.token_urlsafe(length)

        # RFC 7636:
        # minimum 43 characters
        # maximum 128 characters

        return verifier[:128]



    @staticmethod
    def generate_code_challenge(
        verifier: str
    ) -> str:
        """
        Creates S256 PKCE challenge.

        verifier
            |
            SHA256
            |
            Base64 URL Encode
        """

        if not verifier:
            raise ValueError(
                "PKCE verifier cannot be empty"
            )


        digest = hashlib.sha256(
            verifier.encode("utf-8")
        ).digest()


        challenge = base64.urlsafe_b64encode(
            digest
        ).decode("utf-8")


        return challenge.rstrip("=")



    @staticmethod
    def generate_state(
        length: int = DEFAULT_STATE_LENGTH
    ) -> str:
        """
        Generates OAuth CSRF protection state.
        """

        return secrets.token_urlsafe(length)



    @staticmethod
    def generate_nonce(
        length: int = DEFAULT_NONCE_LENGTH
    ) -> str:
        """
        Generates replay protection nonce.
        """

        return secrets.token_urlsafe(length)



    @staticmethod
    def generate_pkce_pair() -> dict:
        """
        Generates complete PKCE transaction values.
        """

        verifier = (
            PKCE.generate_code_verifier()
        )


        challenge = (
            PKCE.generate_code_challenge(
                verifier
            )
        )


        return {

            "verifier": verifier,

            "challenge": challenge
        }