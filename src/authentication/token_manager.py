"""Local Salesforce session token storage for the desktop application."""

from __future__ import annotations

import json
from pathlib import Path


class TokenManager:
    def __init__(self):
        self.path = Path(__file__).resolve().parents[2] / "data" / "token.json"
        self._tokens = self._load()

    def store_tokens(self, response):
        # Salesforce refresh responses commonly omit refresh_token and
        # instance_url. Preserve the existing values when that happens.
        self._tokens = {
            key: response.get(key) or self._tokens.get(key)
            for key in ("access_token", "refresh_token", "instance_url", "issued_at", "signature")
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self._tokens), encoding="utf-8")

    def get_access_token(self): return self._tokens.get("access_token")
    def get_refresh_token(self): return self._tokens.get("refresh_token")
    def get_instance_url(self): return self._tokens.get("instance_url")
    def is_authenticated(self): return bool(self.get_access_token() and self.get_instance_url())
    def clear(self):
        self._tokens = {}
        if self.path.exists(): self.path.unlink()
    def status(self): return {"authenticated": self.is_authenticated(), "instance_url": self.get_instance_url(), "has_refresh_token": bool(self.get_refresh_token())}

    def _load(self):
        try: return json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError): return {}
