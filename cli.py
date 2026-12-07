"""
Command line interface.

  python cli.py login
  python cli.py soql "SELECT Id, Name FROM Account LIMIT 10" [--format table|csv|json] [--out file]
  python cli.py soql "SELECT COUNT() FROM Account"
  python cli.py objects [--filter acc]
  python cli.py describe Account
  python cli.py export Account --table Accounts [--fields Id,Name] [--where "..."] [--sqlite db.sqlite]
  python cli.py import Account --table Incoming --operation upsert --external-id Legacy_Id__c \
        --map Name=Name --map Legacy=Legacy_Id__c [--dry-run] [--bulk]
  python cli.py import Contact --table People --map Name=LastName --map CustCode=AccountId:Account.Legacy_Id__c
        (a lookup: the SQL value is matched to Account.Legacy_Id__c and replaced with that Account's Id)
  python cli.py run plan.json [--dry-run]

SQL target: SQL Server from .env by default, or --sqlite FILE for a local SQLite file.
Salesforce session: SF_ACCESS_TOKEN + SF_INSTANCE_URL, or the cached login from `login`.
"""

import argparse
import csv
import io
import json
import os
import sys
from pathlib import Path

CACHE = Path(".cache/salesforce_session.json")


def _client():
    from src.salesforce.auth import SalesforceOAuth
    from src.salesforce.rest_api import SalesforceRestClient
    from src.salesforce.session import SalesforceSession
    from src.salesforce.token_manager import TokenManager

    session = SalesforceSession()
    token, url = os.getenv("SF_ACCESS_TOKEN"), os.getenv("SF_INSTANCE_URL")
    refresher = None
    if token and url:
        session.create_session(token, url)
    else:
        data = TokenManager(CACHE).load()
        if not data or not session.from_dict(data):
            sys.exit("Not logged in. Run `python cli.py login`, or set "
                     "SF_ACCESS_TOKEN and SF_INSTANCE_URL.")
        if session.refresh_token:
            auth = SalesforceOAuth()

            def refresher():
                auth.refresh_access_token(session=session)
                TokenManager(CACHE).save(session)
    return SalesforceRestClient(session, refresher=refresher)


def _gateway(args):
    from src.database.gateway import SqlAlchemyGateway, SqliteGateway
    if getattr(args, "sqlite", None):
        return SqliteGateway(args.sqlite)
    return SqlAlchemyGateway.from_config()


def _render(columns, rows, fmt):
    if fmt == "json":
        return json.dumps([dict(zip(columns, r)) for r in rows], indent=2, default=str)
    if fmt == "csv":
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(columns)
        w.writerows(rows)
        return buf.getvalue()
    table = [columns] + [["" if v is None else str(v) for v in r] for r in rows]
    widths = [max(len(r[i]) for r in table) for i in range(len(columns))]
    lines = ["  ".join(c.ljust(w) for c, w in zip(r, widths)) for r in table]
    lines.insert(1, "  ".join("-" * w for w in widths))
    return "\n".join(lines)


def cmd_login(args):
    from src.salesforce.login import SalesforceLogin
    from src.salesforce.token_manager import TokenManager
    session = SalesforceLogin().login()
    TokenManager(CACHE).save(session)
    print(f"Saved session to {CACHE} (keep this file private).")


def cmd_soql(args):
    from src.salesforce.soql import SoqlRunner
    result = SoqlRunner(_client()).run(args.query, include_deleted=args.all, max_rows=args.max_rows)
    text = _render(result.columns, result.as_table(), args.format)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"{result.row_count} rows written to {args.out}")
    else:
        print(text)
        print(f"\n{result.row_count} rows (total {result.total_size})")


def cmd_objects(args):
    from src.salesforce.metadata import SalesforceMetadataService
    for o in SalesforceMetadataService(_client()).list_objects(name_contains=args.filter):
        print(f"{o['name']}  ({o['label']})")


def cmd_describe(args):
    from src.salesforce.metadata import SalesforceMetadataService, sql_type_for
    svc = SalesforceMetadataService(_client())
    rows = [[f.name, f.type, f.length or "", "Y" if f.createable else "", "Y" if f.updateable else "",
             "Y" if f.required_on_create else "", sql_type_for(f, "mssql")]
            for f in svc.fields(args.sobject)]
    print(_render(["Field", "Type", "Len", "Create", "Update", "Req", "SQL type"], rows, "table"))


def _progress(report):
    print(f"  read {report.read}, written {report.written}, failed {report.failed}", flush=True)


def _print_report(report, args):
    print(report.summary())
    for note in report.notes:
        print("  note:", note)
    for e in report.errors[:20]:
        print(f"  row {e.row_number}: {e.message}")
    if len(report.errors) > 20:
        print(f"  ... {len(report.errors) - 20} more errors")
    if getattr(args, "report", None):
        Path(args.report).write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
    sys.exit(0 if report.ok else 1)


def _engine(args):
    from src.migration import MigrationEngine
    return MigrationEngine(_client(), _gateway(args), progress=_progress)


def _parse_maps(items):
    from src.migration import FieldMapping
    out = []
    for item in items or []:
        src, _, dst = item.partition("=")
        dst, _, lookup = (dst or src).partition(":")
        mapping = FieldMapping(src.strip(), dst.strip())
        if lookup:
            obj, _, field = lookup.partition(".")
            if not obj or not field:
                sys.exit(f"Bad lookup in --map {item!r}: use SQLCOL=LookupField:Object.KeyField")
            mapping.lookup_object, mapping.lookup_field = obj.strip(), field.strip()
        out.append(mapping)
    return out


def cmd_export(args):
    from src.migration import MigrationPlan
    mappings = _parse_maps(f"{f}={f}" for f in args.fields.split(",")) if args.fields else []
    plan = MigrationPlan(args.sobject, args.table, "sf_to_sql", mappings, where=args.where,
                         limit=args.limit, use_bulk=args.bulk, dry_run=args.dry_run,
                         batch_size=args.batch_size)
    _print_report(_engine(args).run(plan), args)


def cmd_import(args):
    from src.migration import MigrationPlan
    plan = MigrationPlan(args.sobject, args.table, "sql_to_sf", _parse_maps(args.map),
                         operation=args.operation, external_id_field=args.external_id,
                         where=args.where, limit=args.limit, use_bulk=args.bulk,
                         dry_run=args.dry_run, batch_size=args.batch_size,
                         max_error_rate=args.max_error_rate)
    _print_report(_engine(args).run(plan), args)


def cmd_run(args):
    from src.migration import MigrationPlan
    plan = MigrationPlan.from_file(args.plan)
    if args.dry_run:
        plan.dry_run = True
    _print_report(_engine(args).run(plan), args)


def build_parser():
    p = argparse.ArgumentParser(prog="cli.py", description=__doc__.split("\n")[1])
    sub = p.add_subparsers(dest="command", required=True)

    def sql_opts(sp):
        sp.add_argument("--sqlite", help="Use this SQLite file instead of SQL Server")
        sp.add_argument("--report", help="Write a JSON report to this file")
        sp.add_argument("--dry-run", action="store_true", help="Read and validate; write nothing")
        sp.add_argument("--bulk", action="store_true", help="Use Bulk API 2.0")
        sp.add_argument("--where")
        sp.add_argument("--limit", type=int)
        sp.add_argument("--batch-size", type=int, default=200)

    sub.add_parser("login").set_defaults(func=cmd_login)

    s = sub.add_parser("soql", help="Run a SOQL SELECT")
    s.add_argument("query")
    s.add_argument("--format", choices=["table", "csv", "json"], default="table")
    s.add_argument("--out")
    s.add_argument("--all", action="store_true", help="Include deleted/archived rows")
    s.add_argument("--max-rows", type=int)
    s.set_defaults(func=cmd_soql)

    s = sub.add_parser("objects", help="List Salesforce objects")
    s.add_argument("--filter")
    s.set_defaults(func=cmd_objects)

    s = sub.add_parser("describe", help="Show an object's fields and SQL types")
    s.add_argument("sobject")
    s.set_defaults(func=cmd_describe)

    s = sub.add_parser("export", help="Salesforce -> SQL")
    s.add_argument("sobject")
    s.add_argument("--table", required=True)
    s.add_argument("--fields", help="Comma-separated; default is every migratable field")
    sql_opts(s)
    s.set_defaults(func=cmd_export)

    s = sub.add_parser("import", help="SQL -> Salesforce")
    s.add_argument("sobject")
    s.add_argument("--table", required=True)
    s.add_argument("--operation", choices=["insert", "update", "upsert"], default="insert")
    s.add_argument("--external-id")
    s.add_argument("--map", action="append", required=True, metavar="SQLCOL=SFFIELD")
    s.add_argument("--max-error-rate", type=float, default=1.0)
    sql_opts(s)
    s.set_defaults(func=cmd_import)

    s = sub.add_parser("run", help="Run a saved plan (JSON)")
    s.add_argument("plan")
    sql_opts(s)
    s.set_defaults(func=cmd_run)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        args.func(args)
    except SystemExit:
        raise
    except Exception as exc:
        sys.exit(f"Error: {exc}")


if __name__ == "__main__":
    main()
