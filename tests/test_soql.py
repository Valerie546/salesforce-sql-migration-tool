import pytest
from src.salesforce.soql import (
    SoqlBuilder, SoqlError, SoqlRunner, escape_soql_string, flatten_record,
    soql_literal, validate_soql,
)


def test_escape_quotes_and_backslash():
    assert escape_soql_string("O'Brien") == "O\\'Brien"
    assert escape_soql_string("a\\b") == "a\\\\b"


def test_literals():
    assert soql_literal(None) == "NULL"
    assert soql_literal(True) == "TRUE"
    assert soql_literal(5) == "5"
    assert soql_literal("x'y") == "'x\\'y'"


def test_builder():
    q = (SoqlBuilder("Account").select("Id", "Name")
         .where_equals("Name", "Acme").order_by("Name", descending=True).limit(5).build())
    assert q == "SELECT Id, Name FROM Account WHERE Name = 'Acme' ORDER BY Name DESC LIMIT 5"


def test_builder_rejects_bad_identifier():
    with pytest.raises(SoqlError):
        SoqlBuilder("Account; DROP").select("Id").build()


@pytest.mark.parametrize("bad", ["DELETE FROM Account", "SELECT Id FROM Account; DELETE", "", "UPDATE Account SET x=1"])
def test_validate_rejects_non_select(bad):
    with pytest.raises(SoqlError):
        validate_soql(bad)


def test_validate_accepts_select():
    assert validate_soql("  SELECT Id FROM Account  ").startswith("SELECT")


def test_flatten():
    rec = {"attributes": {}, "Name": "A", "Owner": {"attributes": {}, "Name": "Bob"}}
    assert flatten_record(rec) == {"Name": "A", "Owner.Name": "Bob"}


def test_runner_paginates(client):
    rows = list(SoqlRunner(client).iter_records("SELECT Id, Name FROM Account"))
    assert [r["Name"] for r in rows] == ["Acme", "Globex", "Initech", "Umbrella", "Hooli"]


def test_runner_run_and_max_rows(client):
    result = SoqlRunner(client).run("SELECT Name FROM Account", max_rows=3)
    assert result.row_count == 3
    assert result.columns == ["Name"]
