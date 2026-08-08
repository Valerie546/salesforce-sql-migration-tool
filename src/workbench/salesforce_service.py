"""Salesforce REST API access for the workbench."""

from __future__ import annotations

import requests

from src.authentication.auth_config import AuthConfig
from src.authentication.oauth_client import OAuthClient
from src.authentication.token_manager import TokenManager


class SalesforceService:
    def __init__(self):
        self.config = AuthConfig()
        self.tokens = TokenManager()

    def connected(self):
        return self.tokens.is_authenticated()

    def objects(self):
        return sorted(self._request("GET", "/sobjects/").get("sobjects", []), key=lambda item: item["name"].lower())

    def describe(self, object_name):
        return self._request("GET", f"/sobjects/{object_name}/describe")

    def query(self, soql):
        payload = self._request("GET", "/query", params={"q": soql})
        records = payload.get("records", [])
        columns = []
        for record in records:
            columns.extend(key for key in record if key != "attributes" and key not in columns)
        return {"columns": columns, "rows": [[record.get(column) for column in columns] for record in records], "row_count": len(records)}

    def create(self, object_name, values):
        return self._request("POST", f"/sobjects/{object_name}/", json=values)

    def update(self, object_name, record_id, values):
        self._request("PATCH", f"/sobjects/{object_name}/{record_id}", json=values)
        return {"id": record_id}

    def upsert(self, object_name, external_field, external_value, values):
        self._request("PATCH", f"/sobjects/{object_name}/{external_field}/{external_value}", json=values)
        return {"id": external_value}

    def delete(self, object_name, record_id):
        self._request("DELETE", f"/sobjects/{object_name}/{record_id}")
        return {"id": record_id}

    def _request(self, method, path, **kwargs):
        token, instance = self.tokens.get_access_token(), self.tokens.get_instance_url()
        if not token or not instance:
            raise RuntimeError("Connect to Salesforce first.")
        response = self._send(method, path, token, instance, **kwargs)
        if response.status_code == 401 and self.tokens.get_refresh_token():
            refreshed = OAuthClient(self.config).refresh_token(self.tokens.get_refresh_token())
            self.tokens.store_tokens(refreshed)
            response = self._send(
                method,
                path,
                self.tokens.get_access_token(),
                self.tokens.get_instance_url(),
                **kwargs,
            )
        if response.status_code >= 400:
            try:
                payload = response.json()
                first = payload[0] if isinstance(payload, list) and payload else payload
                raise RuntimeError(f"{first.get('errorCode', 'SALESFORCE_ERROR')}: {first.get('message', first)}")
            except (ValueError, AttributeError):
                raise RuntimeError(response.text)
        return response.json() if response.content else {}

    def _send(self, method, path, token, instance, **kwargs):
        return requests.request(
            method,
            f"{instance.rstrip('/')}/services/data/v{self.config.api_version}{path}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=45,
            **kwargs,
        )
