import pytest

from src.database.gateway import SqliteGateway
from src.migration import FieldMapping, MigrationEngine, MigrationPlan
from src.salesforce.bulk_api import BulkJobResult


class FakeBulk:
    def __init__(self, fail_first=False):
        self.calls = []
        self.fail_first = fail_first

    def ingest(self, sobject, operation, rows, columns, external_id_field=None):
        self.calls.append((sobject, operation, len(rows)))
        failed = [{"sf__Error": "BAD"}] if self.fail_first else []
        ok = rows[1:] if self.fail_first else rows
        return BulkJobResult("750", "JobComplete", len(rows), len(failed),
                             successful=[{"sf__Created": "true"} for _ in ok], failed=failed)

    def query(self, soql, **kw):
        return iter([])


@pytest.fixture
def gw():
    g = SqliteGateway(":memory:")
    yield g
    g.close()


@pytest.fixture
def engine(client, gw):
    return MigrationEngine(client, gw, bulk=FakeBulk())


def maps(*pairs):
    return [FieldMapping(a, b) for a, b in pairs]


def test_sf_to_sql_creates_table_and_loads(engine, gw):
    plan = MigrationPlan("Account", "Accounts",
                         mappings=maps(("Id", "Id"), ("Name", "Name"), ("AnnualRevenue", "Revenue")))
    report = engine.run(plan)
    assert report.ok and report.read == 5 and report.inserted == 5
    assert gw.count_rows("Accounts") == 5


def test_sf_to_sql_is_idempotent(engine, gw):
    plan = MigrationPlan("Account", "Accounts", mappings=maps(("Id", "Id"), ("Name", "Name")))
    engine.run(plan)
    second = engine.run(plan)
    assert second.inserted == 0 and second.updated == 5
    assert gw.count_rows("Accounts") == 5


def test_sf_to_sql_dry_run_writes_nothing(engine, gw):
    plan = MigrationPlan("Account", "Accounts", dry_run=True,
                         mappings=maps(("Id", "Id"), ("Name", "Name")))
    report = engine.run(plan)
    assert report.written == 5 and not gw.table_exists("Accounts")


def test_sf_to_sql_where_and_limit(engine, gw):
    plan = MigrationPlan("Account", "Accounts", where="Name = 'Acme'",
                         mappings=maps(("Id", "Id"), ("Name", "Name")))
    assert engine.run(plan).read == 1


def test_sf_to_sql_default_mappings(engine, gw):
    plan = MigrationPlan("Account", "Accounts")
    report = engine.run(plan)
    assert report.ok
    cols = {c.name for c in gw.get_columns("Accounts")}
    assert {"Id", "Name", "Legacy_Id__c"} <= cols


def test_unknown_field_and_object(engine):
    with pytest.raises(ValueError):
        engine.run(MigrationPlan("Account", "T", mappings=maps(("Id", "Id"), ("Bogus", "Bogus"))))
    with pytest.raises(ValueError):
        engine.run(MigrationPlan("Nope__c", "T"))


def test_unsafe_table_name_rejected(engine):
    with pytest.raises(ValueError):
        engine.run(MigrationPlan("Account", "x; DROP TABLE y"))


def _seed_sql(gw, rows):
    gw.create_table("Incoming", [("Name", "TEXT"), ("Legacy", "TEXT"), ("Rev", "REAL")])
    gw.insert_rows("Incoming", rows)


def test_sql_to_sf_insert(engine, gw, org):
    _seed_sql(gw, [{"Name": "N1", "Legacy": "X1", "Rev": 5}, {"Name": "N2", "Legacy": "X2", "Rev": 6}])
    plan = MigrationPlan("Account", "Incoming", direction="sql_to_sf", operation="insert",
                         mappings=maps(("Name", "Name"), ("Rev", "AnnualRevenue")))
    report = engine.run(plan)
    assert report.ok and report.inserted == 2
    assert {a["Name"] for a in org.accounts} >= {"N1", "N2"}


def test_sql_to_sf_collects_row_errors(engine, gw, org):
    _seed_sql(gw, [{"Name": "ok", "Legacy": "1", "Rev": 1}, {"Name": "dup", "Legacy": "2", "Rev": 2}])
    org.fail_names = {"dup"}
    plan = MigrationPlan("Account", "Incoming", direction="sql_to_sf", operation="insert",
                         mappings=maps(("Name", "Name")))
    report = engine.run(plan)
    assert report.written == 1 and report.failed == 1
    assert report.errors[0].row_number == 2 and "DUPLICATE" in report.errors[0].message


def test_sql_to_sf_upsert_on_external_id(engine, gw, org):
    _seed_sql(gw, [{"Name": "Acme v2", "Legacy": "L0", "Rev": 1}, {"Name": "Brand new", "Legacy": "NEW", "Rev": 2}])
    plan = MigrationPlan("Account", "Incoming", direction="sql_to_sf", operation="upsert",
                         external_id_field="Legacy_Id__c",
                         mappings=maps(("Name", "Name"), ("Legacy", "Legacy_Id__c")))
    report = engine.run(plan)
    assert (report.inserted, report.updated) == (1, 1)
    assert any(a["Name"] == "Acme v2" for a in org.accounts)


def test_sql_to_sf_dry_run(engine, gw, org):
    _seed_sql(gw, [{"Name": "D", "Legacy": "1", "Rev": 1}])
    before = len(org.accounts)
    plan = MigrationPlan("Account", "Incoming", direction="sql_to_sf", operation="insert",
                         dry_run=True, mappings=maps(("Name", "Name")))
    report = engine.run(plan)
    assert report.written == 1 and len(org.accounts) == before


def test_sql_to_sf_validation(engine, gw):
    _seed_sql(gw, [{"Name": "x", "Legacy": "1", "Rev": 1}])
    # Id can't be inserted, required Name missing, CreatedDate not createable
    for mappings, op in [
        (maps(("Rev", "AnnualRevenue")), "insert"),            # Name required
        (maps(("Name", "CreatedDate")), "insert"),             # not createable
        (maps(("Name", "Name")), "update"),                    # no Id
    ]:
        with pytest.raises(ValueError):
            engine.run(MigrationPlan("Account", "Incoming", direction="sql_to_sf",
                                     operation=op, mappings=mappings))
    with pytest.raises(ValueError):  # upsert without external id
        engine.run(MigrationPlan("Account", "Incoming", direction="sql_to_sf",
                                 operation="upsert", mappings=maps(("Name", "Name"))))


def test_sql_to_sf_missing_sql_column(engine, gw):
    _seed_sql(gw, [{"Name": "x", "Legacy": "1", "Rev": 1}])
    with pytest.raises(ValueError, match="missing"):
        engine.run(MigrationPlan("Account", "Incoming", direction="sql_to_sf", operation="insert",
                                 mappings=maps(("NoSuchCol", "Name"))))


def test_bulk_path(client, gw):
    bulk = FakeBulk(fail_first=True)
    eng = MigrationEngine(client, gw, bulk=bulk)
    _seed_sql(gw, [{"Name": "a", "Legacy": "1", "Rev": 1}, {"Name": "b", "Legacy": "2", "Rev": 2}])
    report = eng.run(MigrationPlan("Account", "Incoming", direction="sql_to_sf", operation="insert",
                                   use_bulk=True, mappings=maps(("Name", "Name"))))
    assert bulk.calls == [("Account", "insert", 2)]
    assert report.written == 1 and report.failed == 1


def test_abort_on_error_rate(engine, gw, org):
    _seed_sql(gw, [{"Name": "bad", "Legacy": str(i), "Rev": 1} for i in range(4)])
    org.fail_names = {"bad"}
    plan = MigrationPlan("Account", "Incoming", direction="sql_to_sf", operation="insert",
                         batch_size=2, max_error_rate=0.5, mappings=maps(("Name", "Name")))
    report = engine.run(plan)
    assert report.aborted and report.read == 2 and not report.ok


def test_plan_from_dict_roundtrip():
    plan = MigrationPlan.from_dict({"sobject": "Account", "table": "T",
                                    "mappings": [{"source": "Id", "target": "Id", "transform": "trim"}]})
    assert plan.mappings[0].transform == "trim"
    assert MigrationPlan.from_dict(plan.to_dict()).to_dict() == plan.to_dict()
