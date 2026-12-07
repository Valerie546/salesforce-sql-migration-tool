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


def _lookup_plan(**kw):
    return MigrationPlan(
        "Account", "Incoming", direction="sql_to_sf", operation="insert",
        mappings=[FieldMapping("N", "Name"),
                  FieldMapping("Parent", "ParentId", lookup_object="Account",
                               lookup_field="Legacy_Id__c")], **kw)


def _seed_lookup(gw, rows):
    gw.create_table("Incoming", [("N", "TEXT"), ("Parent", "TEXT")])
    gw.insert_rows("Incoming", rows)


def test_lookup_resolves_key_to_id(engine, gw, org):
    acme = next(a for a in org.accounts if a["Legacy_Id__c"] == "L0")
    _seed_lookup(gw, [{"N": "Child1", "Parent": "L0"}, {"N": "Orphan", "Parent": None},
                      {"N": "Child2", "Parent": " l0 "}])
    report = engine.run(_lookup_plan())
    assert report.ok and report.inserted == 3
    kids = {a["Name"]: a.get("ParentId") for a in org.accounts if a["Name"] in ("Child1", "Orphan", "Child2")}
    assert kids == {"Child1": acme["Id"], "Orphan": None, "Child2": acme["Id"]}


def test_lookup_unresolved_and_ambiguous_fail_only_that_row(engine, gw, org):
    org.add_account(Name="Dup", Legacy_Id__c="DUP")
    org.add_account(Name="Dup2", Legacy_Id__c="DUP")
    _seed_lookup(gw, [{"N": "Good", "Parent": "L1"}, {"N": "Missing", "Parent": "NOPE"},
                      {"N": "Amb", "Parent": "DUP"}])
    report = engine.run(_lookup_plan())
    assert report.written == 1 and report.failed == 2
    messages = " | ".join(e.message for e in report.errors)
    assert "no Account found" in messages and "2 Account records" in messages


def test_lookup_dry_run_still_checks_keys(engine, gw, org):
    _seed_lookup(gw, [{"N": "x", "Parent": "NOPE"}])
    before = len(org.accounts)
    report = engine.run(_lookup_plan(dry_run=True))
    assert report.failed == 1 and len(org.accounts) == before


def test_lookup_validation(engine, gw):
    _seed_lookup(gw, [{"N": "x", "Parent": "L0"}])
    bad = [
        FieldMapping("Parent", "Name", lookup_object="Account", lookup_field="Legacy_Id__c"),   # not a lookup
        FieldMapping("Parent", "ParentId", lookup_object="Contact", lookup_field="Email"),     # wrong target
        FieldMapping("Parent", "ParentId", lookup_object="Account", lookup_field="Nope__c"),   # bad key field
        FieldMapping("Parent", "ParentId", lookup_object="Account"),                           # incomplete
    ]
    for m in bad:
        with pytest.raises(ValueError):
            engine.run(MigrationPlan("Account", "Incoming", direction="sql_to_sf", operation="insert",
                                     mappings=[FieldMapping("N", "Name"), m]))


def test_lookup_batches_use_few_queries(engine, gw, org):
    _seed_lookup(gw, [{"N": f"C{i}", "Parent": "L0"} for i in range(5)])
    org.calls.clear()
    engine.run(_lookup_plan(batch_size=10))
    parent_queries = [c for c in org.calls if c[0] == "GET" and "/query" in c[1]]
    assert len(parent_queries) == 1  # one IN query for the whole batch
