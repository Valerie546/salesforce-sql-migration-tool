import json
import sqlite3

import pytest

import cli


@pytest.fixture(autouse=True)
def fake_client(monkeypatch, client):
    monkeypatch.setattr(cli, "_client", lambda: client)


def run(*argv):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(list(argv))
    return exit_info.value.code


def test_soql_table_and_csv(capsys, tmp_path):
    cli.main(["soql", "SELECT Name FROM Account"])
    out = capsys.readouterr().out
    assert "Acme" in out and "5 rows" in out
    target = tmp_path / "out.csv"
    cli.main(["soql", "SELECT Name FROM Account", "--format", "csv", "--out", str(target)])
    assert target.read_text().splitlines()[:2] == ["Name", "Acme"]


def test_soql_rejects_write(capsys):
    assert "Error" in str(run("soql", "DELETE FROM Account"))


def test_export_then_import_roundtrip(tmp_path, org):
    db = str(tmp_path / "t.db")
    assert run("export", "Account", "--table", "Accounts", "--fields", "Id,Name", "--sqlite", db) == 0
    con = sqlite3.connect(db)
    assert con.execute("SELECT COUNT(*) FROM Accounts").fetchone()[0] == 5
    con.execute("CREATE TABLE Incoming (N TEXT)")
    con.execute("INSERT INTO Incoming VALUES ('From SQL')")
    con.commit()
    before = len(org.accounts)
    assert run("import", "Account", "--table", "Incoming", "--map", "N=Name", "--sqlite", db) == 0
    assert len(org.accounts) == before + 1


def test_import_exit_code_nonzero_on_failures(tmp_path, org):
    db = str(tmp_path / "t.db")
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE Incoming (N TEXT)")
    con.execute("INSERT INTO Incoming VALUES ('dup')")
    con.commit()
    org.fail_names = {"dup"}
    report = tmp_path / "r.json"
    assert run("import", "Account", "--table", "Incoming", "--map", "N=Name",
               "--sqlite", db, "--report", str(report)) == 1
    assert json.loads(report.read_text())["failed"] == 1


def test_run_plan_dry_run(tmp_path, org):
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"sobject": "Account", "table": "Accts",
                                "mappings": [{"source": "Id", "target": "Id"}]}))
    db = str(tmp_path / "t.db")
    assert run("run", str(plan), "--sqlite", db, "--dry-run") == 0
    assert not sqlite3.connect(db).execute("SELECT name FROM sqlite_master").fetchall()


def test_example_plans_parse():
    from src.migration import MigrationPlan
    for name in ("accounts_export", "accounts_import"):
        assert MigrationPlan.from_file(f"examples/{name}.json").mappings


def test_mssql_url_from_config():
    from src.database.gateway import build_mssql_url
    url = build_mssql_url()
    assert url.startswith("mssql+pyodbc://@") and "driver=" in url


def test_cli_lookup_mapping_syntax(tmp_path, org):
    db = str(tmp_path / "t.db")
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE Incoming (N TEXT, P TEXT)")
    con.execute("INSERT INTO Incoming VALUES ('Kid', 'L2')")
    con.commit()
    assert run("import", "Account", "--table", "Incoming", "--map", "N=Name",
               "--map", "P=ParentId:Account.Legacy_Id__c", "--sqlite", db) == 0
    kid = next(a for a in org.accounts if a["Name"] == "Kid")
    assert kid["ParentId"] == next(a["Id"] for a in org.accounts if a["Legacy_Id__c"] == "L2")


def test_cli_bad_lookup_syntax():
    assert "Bad lookup" in str(run("import", "Account", "--table", "T", "--map", "P=ParentId:Account"))
