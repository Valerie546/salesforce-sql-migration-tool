import pytest
from src.database.gateway import SqliteGateway


@pytest.fixture
def gw():
    g = SqliteGateway(":memory:")
    g.create_table("Accounts", [("Id", "TEXT"), ("Name", "TEXT"), ("Revenue", "REAL")], primary_key="Id")
    yield g
    g.close()


def test_roundtrip_and_batches(gw):
    gw.insert_rows("Accounts", [{"Id": str(i), "Name": f"n{i}", "Revenue": i} for i in range(5)])
    assert gw.count_rows("Accounts") == 5
    batches = list(gw.read_batches("Accounts", batch_size=2))
    assert [len(b) for b in batches] == [2, 2, 1]


def test_upsert_counts(gw):
    gw.insert_rows("Accounts", [{"Id": "1", "Name": "a", "Revenue": 1}])
    ins, upd = gw.upsert_rows("Accounts", [
        {"Id": "1", "Name": "a2", "Revenue": 2}, {"Id": "2", "Name": "b", "Revenue": 3}], ["Id"])
    assert (ins, upd) == (1, 1)
    assert next(gw.read_batches("Accounts", where="Id='1'"))[0]["Name"] == "a2"


def test_rejects_unknown_table_and_column(gw):
    with pytest.raises(ValueError):
        gw.count_rows("Missing")
    with pytest.raises(ValueError):
        gw.insert_rows("Accounts", [{"Nope": 1}])


def test_rejects_injection_in_identifier(gw):
    with pytest.raises(ValueError):
        gw.count_rows("Accounts; DROP TABLE Accounts")
    assert gw.table_exists("Accounts")
