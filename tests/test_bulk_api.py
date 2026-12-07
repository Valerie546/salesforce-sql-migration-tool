import pytest

from src.salesforce.bulk_api import NULL_MARKER, SalesforceBulkClient, parse_csv, rows_to_csv
from src.salesforce.rest_api import SalesforceApiError, SalesforceRestClient
from tests.conftest import FakeResponse


class ScriptedHttp:
    """Returns canned responses keyed by (method, path-suffix)."""

    def __init__(self, routes):
        self.routes = routes
        self.log = []

    def request(self, method, url, params=None, json=None, data=None, headers=None, **kw):
        self.log.append((method, url.split("/jobs/")[-1], json, data, params))
        for (m, suffix), responses in self.routes.items():
            if m == method and url.endswith(suffix):
                r = responses.pop(0) if len(responses) > 1 else responses[0]
                return r
        return FakeResponse(404, [{"errorCode": "NOT_FOUND", "message": url}])


def bulk_for(http, **kw):
    from src.salesforce.session import SalesforceSession
    s = SalesforceSession()
    s.create_session("t", "https://x.my.salesforce.com")
    client = SalesforceRestClient(s, api_version="64.0", http=http, verify_ssl=True, sleep=lambda x: None)
    return SalesforceBulkClient(client, poll_interval=0, sleep=lambda x: None, **kw)


def test_csv_null_handling():
    assert rows_to_csv([{"a": None, "b": True}], ["a", "b"]) == "a,b\n,true\n"
    assert rows_to_csv([{"a": None}], ["a"], null_as_marker=True) == f"a\n{NULL_MARKER}\n"
    assert parse_csv("a,b\n1,2\n") == [{"a": "1", "b": "2"}]
    assert parse_csv("") == []


def test_ingest_success_and_failures():
    http = ScriptedHttp({
        ("POST", "/jobs/ingest"): [FakeResponse(200, {"id": "750A"})],
        ("PUT", "/batches"): [FakeResponse(201, None)],
        ("PATCH", "/jobs/ingest/750A"): [FakeResponse(200, {})],
        ("GET", "/jobs/ingest/750A"): [
            FakeResponse(200, {"state": "InProgress"}),
            FakeResponse(200, {"state": "JobComplete", "numberRecordsProcessed": 2, "numberRecordsFailed": 1})],
        ("GET", "/successfulResults"): [FakeResponse(200, text="sf__Id,sf__Created,Name\n001A,true,a\n")],
        ("GET", "/failedResults"): [FakeResponse(200, text="sf__Id,sf__Error,Name\n,REQUIRED,b\n")],
        ("GET", "/unprocessedrecords"): [FakeResponse(200, text="")],
    })
    result = bulk_for(http).ingest("Account", "insert", [{"Name": "a"}, {"Name": "b"}], ["Name"])
    assert result.ok and len(result.successful) == 1 and result.failed[0]["sf__Error"] == "REQUIRED"
    # the job was created with an LF CSV definition and the CSV was uploaded
    created = next(l for l in http.log if l[0] == "POST")[2]
    assert created["operation"] == "insert" and created["lineEnding"] == "LF"
    assert next(l for l in http.log if l[0] == "PUT")[3] == b"Name\na\nb\n"


def test_ingest_validation():
    b = bulk_for(ScriptedHttp({}))
    with pytest.raises(ValueError):
        b.ingest("Account", "merge", [{"a": 1}], ["a"])
    with pytest.raises(ValueError):
        b.ingest("Account", "upsert", [{"a": 1}], ["a"])
    assert b.ingest("Account", "insert", [], ["a"]).state == "JobComplete"


def test_ingest_timeout():
    ticks = iter(range(0, 10000, 100))
    http = ScriptedHttp({
        ("POST", "/jobs/ingest"): [FakeResponse(200, {"id": "7"})],
        ("PUT", "/batches"): [FakeResponse(201, None)],
        ("PATCH", "/jobs/ingest/7"): [FakeResponse(200, {})],
        ("GET", "/jobs/ingest/7"): [FakeResponse(200, {"state": "InProgress"})],
    })
    b = bulk_for(http, timeout=250, clock=lambda: next(ticks))
    with pytest.raises(SalesforceApiError, match="did not finish"):
        b.ingest("Account", "insert", [{"Name": "a"}], ["Name"])


def test_query_pages_with_locator():
    http = ScriptedHttp({
        ("POST", "/jobs/query"): [FakeResponse(200, {"id": "750Q"})],
        ("GET", "/jobs/query/750Q"): [FakeResponse(200, {"state": "JobComplete"})],
        ("GET", "/results"): [
            FakeResponse(200, text="Id\n1\n2\n", headers={"Sforce-Locator": "LOC2"}),
            FakeResponse(200, text="Id\n3\n", headers={"Sforce-Locator": "null"})],
    })
    assert [r["Id"] for r in bulk_for(http).query("SELECT Id FROM Account")] == ["1", "2", "3"]


def test_query_failed_job():
    http = ScriptedHttp({
        ("POST", "/jobs/query"): [FakeResponse(200, {"id": "9"})],
        ("GET", "/jobs/query/9"): [FakeResponse(200, {"state": "Failed", "errorMessage": "boom"})],
    })
    with pytest.raises(SalesforceApiError, match="boom"):
        list(bulk_for(http).query("SELECT Id FROM Account"))
