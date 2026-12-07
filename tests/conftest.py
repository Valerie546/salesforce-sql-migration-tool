"""Shared fakes: an in-memory Salesforce org that speaks the REST API."""

import re
import pytest

from src.salesforce.rest_api import SalesforceRestClient
from src.salesforce.session import SalesforceSession


class FakeResponse:
    def __init__(self, status=200, body=None, text=None, headers=None):
        self.status_code = status
        self._body = body
        self.text = text if text is not None else ("" if body is None else str(body))
        self.headers = headers or {}

    def json(self):
        return self._body


ACCOUNT_DESCRIBE = {
    "name": "Account",
    "fields": [
        {"name": "Id", "type": "id", "length": 18, "nillable": False,
         "createable": False, "updateable": False},
        {"name": "Name", "type": "string", "length": 255, "nillable": False,
         "createable": True, "updateable": True},
        {"name": "Industry", "type": "picklist", "length": 40, "nillable": True,
         "createable": True, "updateable": True},
        {"name": "AnnualRevenue", "type": "currency", "precision": 18, "scale": 0,
         "nillable": True, "createable": True, "updateable": True},
        {"name": "Active__c", "type": "boolean", "nillable": False,
         "createable": True, "updateable": True, "defaultedOnCreate": True},
        {"name": "Legacy_Id__c", "type": "string", "length": 50, "nillable": True,
         "createable": True, "updateable": True, "externalId": True, "custom": True},
        {"name": "ParentId", "type": "reference", "referenceTo": ["Account"], "nillable": True,
         "createable": True, "updateable": True},
        {"name": "CreatedDate", "type": "datetime", "nillable": False,
         "createable": False, "updateable": False},
    ],
}


class FakeOrg:
    """Implements just enough of the REST API for the tests."""

    PAGE = 2

    def __init__(self):
        self.accounts = []
        self.calls = []
        self.expire_token_once = False
        self.fail_names = set()
        self._next = 1

    def add_account(self, **fields):
        rec = {"Id": f"001{self._next:015d}", **fields}
        self._next += 1
        self.accounts.append(rec)
        return rec

    # --- http interface used by SalesforceRestClient ---
    def request(self, method, url, params=None, json=None, **kw):
        self.calls.append((method, url))
        if self.expire_token_once:
            self.expire_token_once = False
            return FakeResponse(401, [{"errorCode": "INVALID_SESSION_ID", "message": "expired"}])
        path = url.split("/services/data/")[-1]
        path = re.sub(r"^v[\d.]+/", "", path)
        if method == "GET" and path.startswith("sobjects/Account/describe"):
            return FakeResponse(200, ACCOUNT_DESCRIBE)
        if method == "GET" and path.startswith("sobjects/") and path.endswith("/describe"):
            return FakeResponse(404, [{"errorCode": "NOT_FOUND", "message": "missing"}])
        if method == "GET" and path.startswith("query"):
            return self._query(path, params or {})
        if path.startswith("composite/sobjects"):
            return self._composite(method, path, json)
        return FakeResponse(404, [{"errorCode": "NOT_FOUND", "message": path}])

    def _query(self, path, params):
        if "?" in path:  # nextRecordsUrl
            offset = int(path.split("offset=")[1])
            soql = self._last_soql
        else:
            soql = params["q"]
            self._last_soql = soql
            offset = 0
        m = re.match(r"SELECT (.+?) FROM (\w+)(?: WHERE (.+?))?(?: LIMIT (\d+))?$", soql, re.I)
        if not m:
            return FakeResponse(400, [{"errorCode": "MALFORMED_QUERY", "message": soql}])
        fields = [f.strip() for f in m.group(1).split(",")]
        rows = list(self.accounts)
        if m.group(3):
            wm = re.match(r"\(?(\w+)\s*=\s*'(.*)'\)?$", m.group(3))
            im = re.match(r"\(?(\w+) IN \((.*)\)\)?$", m.group(3))
            if wm:
                rows = [r for r in rows if r.get(wm.group(1)) == wm.group(2)]
            elif im:
                wanted = {v.strip().strip("'").lower() for v in im.group(2).split(",")}
                rows = [r for r in rows if str(r.get(im.group(1))).lower() in wanted]
        if m.group(4):
            rows = rows[:int(m.group(4))]
        chunk = rows[offset:offset + self.PAGE]
        out = [{"attributes": {"type": "Account"}, **{f: r.get(f) for f in fields}} for r in chunk]
        body = {"totalSize": len(rows), "done": offset + self.PAGE >= len(rows), "records": out}
        if not body["done"]:
            body["nextRecordsUrl"] = f"/services/data/v64.0/query/01g-1?offset={offset + self.PAGE}"
        return FakeResponse(200, body)

    def _composite(self, method, path, body):
        results = []
        for rec in body["records"]:
            rec = {k: v for k, v in rec.items() if k != "attributes"}
            if rec.get("Name") in self.fail_names:
                results.append({"success": False, "errors": [
                    {"statusCode": "DUPLICATE_VALUE", "message": "duplicate"}]})
                continue
            if method == "POST":
                if not rec.get("Name"):
                    results.append({"success": False, "errors": [
                        {"statusCode": "REQUIRED_FIELD_MISSING", "message": "Name"}]})
                    continue
                created = self.add_account(**rec)
                results.append({"id": created["Id"], "success": True, "errors": []})
            elif path.count("/") >= 3:  # upsert by external id
                ext = path.split("/")[-1]
                found = next((a for a in self.accounts if a.get(ext) == rec.get(ext)), None)
                if found:
                    found.update(rec)
                    results.append({"id": found["Id"], "success": True, "created": False, "errors": []})
                else:
                    created = self.add_account(**rec)
                    results.append({"id": created["Id"], "success": True, "created": True, "errors": []})
            else:
                found = next((a for a in self.accounts if a["Id"] == rec.get("Id")), None)
                if not found:
                    results.append({"success": False, "errors": [
                        {"statusCode": "ENTITY_IS_DELETED", "message": "no such Id"}]})
                else:
                    found.update(rec)
                    results.append({"id": found["Id"], "success": True, "errors": []})
        return FakeResponse(200, results)


@pytest.fixture
def org():
    o = FakeOrg()
    for i, name in enumerate(["Acme", "Globex", "Initech", "Umbrella", "Hooli"]):
        o.add_account(Name=name, Industry="Tech" if i % 2 == 0 else None,
                      AnnualRevenue=1000.0 * (i + 1), Active__c=True,
                      Legacy_Id__c=f"L{i}", CreatedDate="2024-01-01T00:00:00.000+0000")
    return o


@pytest.fixture
def session():
    s = SalesforceSession()
    s.create_session("tok", "https://example.my.salesforce.com", refresh_token="r")
    return s


@pytest.fixture
def client(org, session):
    return SalesforceRestClient(session, api_version="64.0", http=org,
                                verify_ssl=True, sleep=lambda s: None)
