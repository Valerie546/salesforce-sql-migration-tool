import pytest
from src.salesforce.rest_api import SalesforceApiError


def test_query_follows_next_records_url(client, org):
    names = [r["Name"] for r in client.query("SELECT Name FROM Account")]
    assert len(names) == 5


def test_refresh_once_on_401(client, org, session):
    org.expire_token_once = True
    client.refresher = lambda: session.update_access_token("new")
    assert len(list(client.query("SELECT Name FROM Account"))) == 5
    assert session.get_access_token() == "new"


def test_401_without_refresher_raises(client, org):
    org.expire_token_once = True
    with pytest.raises(SalesforceApiError) as err:
        list(client.query("SELECT Name FROM Account"))
    assert err.value.status_code == 401


def test_insert_update_upsert(client, org):
    res = client.insert_records("Account", [{"Name": "New"}, {"Name": ""}])
    assert [r["success"] for r in res] == [True, False]
    new_id = res[0]["id"]
    assert client.update_records("Account", [{"Id": new_id, "Industry": "Retail"}])[0]["success"]
    up = client.upsert_records("Account", "Legacy_Id__c",
                               [{"Legacy_Id__c": "L0", "Name": "Acme2"},
                                {"Legacy_Id__c": "ZZ", "Name": "Fresh"}])
    assert [u["created"] for u in up] == [False, True]


def test_describe_missing_object_raises(client):
    with pytest.raises(SalesforceApiError):
        client.describe("Nope__c")
