"""Validation and parsing for Salesforce custom-protocol OAuth callbacks."""

from __future__ import annotations

from urllib.parse import parse_qs, urlparse


class OAuthCallback:
    """Parse the callback URL received from the Windows protocol handler."""

    SCHEME = "salesforcesqltool"
    HOST = "oauth"
    PATH = "/callback"

    def process(self, callback_url: str) -> dict[str, str | None]:
        """Validate and parse an authorization callback.

        The method deliberately does not exchange the authorization code or
        persist tokens; those responsibilities remain in the OAuth flow.
        """

        if not callback_url:
            raise ValueError("OAuth callback URL is required")

        parsed = urlparse(callback_url)
        if (
            parsed.scheme.lower() != self.SCHEME
            or parsed.netloc.lower() != self.HOST
            or parsed.path != self.PATH
        ):
            raise ValueError("Invalid Salesforce OAuth callback")

        parameters = parse_qs(parsed.query, keep_blank_values=True)
        error = self._first_value(parameters, "error")
        if error:
            description = self._first_value(parameters, "error_description")
            raise ValueError(
                f"Salesforce authorization failed: {error}"
                + (f" ({description})" if description else "")
            )

        code = self._first_value(parameters, "code")
        if not code:
            raise ValueError("OAuth callback missing authorization code")

        return {
            "code": code,
            "state": self._first_value(parameters, "state"),
        }

    @staticmethod
    def _first_value(parameters: dict[str, list[str]], name: str) -> str | None:
        """Return the first non-empty value for an OAuth query parameter."""

        values = parameters.get(name, [])
        return values[0] if values and values[0] else None
