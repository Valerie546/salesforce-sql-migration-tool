# Salesforce SQL Migration Tool

Move an organisation's data between Salesforce and SQL (SQL Server, or SQLite for
local work), and run SOQL from the command line.

Typical use: when an implementation is finished, export the org's objects to SQL for
archive/reporting, or load cleaned legacy data from SQL into Salesforce.

## What it does

| Command | Purpose |
|---|---|
| `login` | OAuth (PKCE) sign-in; session cached in `.cache/` (git-ignored) |
| `soql "SELECT ..."` | Run a SOQL query; table / CSV / JSON output, `--out file`, `--all` for deleted rows |
| `objects`, `describe Account` | Explore the org; `describe` shows the SQL type each field maps to |
| `export Account --table Accounts` | Salesforce -> SQL. Creates the table if missing, upserts on `Id`, so re-runs are safe |
| `import Account --table Incoming --map Col=Field` | SQL -> Salesforce: insert, update or upsert (external ID) |
| `run plan.json` | Run a saved plan (see `examples/`) |

Common options: `--dry-run` (read and validate, write nothing), `--bulk` (Bulk API 2.0 for
large volumes), `--where`, `--limit`, `--batch-size`, `--report out.json`,
`--sqlite file.db` (use SQLite instead of SQL Server).
Exit code is `0` only if every row succeeded.

Safety built in:
- `soql` accepts SELECT only; identifiers and literals are validated/escaped.
- SQL table and column names are checked against the database catalogue before use;
  values are always bound parameters.
- Import validates the plan against Salesforce metadata first (unknown, non-createable or
  non-updateable fields; unmapped required fields; missing SQL columns) and stops before
  writing anything.
- Row-level errors are collected with row numbers; `max_error_rate` aborts a bad run early.

## Setup

```
pip install -r requirements.txt
copy .env.example .env      # fill in SF_CLIENT_ID and the DB_* settings
python cli.py login
```

Or skip OAuth and set `SF_ACCESS_TOKEN` and `SF_INSTANCE_URL` in the environment.
SQL Server needs the Microsoft ODBC driver named in `DB_DRIVER`.

## Examples

```
python cli.py soql "SELECT Id, Name FROM Account WHERE Industry = 'Tech' LIMIT 10"
python cli.py soql "SELECT COUNT() FROM Opportunity"
python cli.py export Account --table Accounts --fields Id,Name,Industry --dry-run
python cli.py export Contact --table Contacts --bulk
python cli.py import Account --table LegacyCustomers --operation upsert \
    --external-id Legacy_Id__c --map CustomerCode=Legacy_Id__c --map CustomerName=Name --dry-run
python cli.py run examples/accounts_import.json --report report.json
```

### Lookups (relationships) on import

A SQL column can hold a key for another record (for example a legacy customer code).
Map it to the lookup field with `SQLCOL=LookupField:Object.KeyField`:

```
python cli.py import Contact --table People --map LastName=LastName \
    --map CustCode=AccountId:Account.Legacy_Id__c --dry-run
```

Keys are resolved to Ids with batched queries before anything is written. A blank key
leaves the lookup empty; a key that matches no record, or more than one, fails only that
row. Matching is case-insensitive and trims spaces. In a plan file use `lookup_object` and
`lookup_field` on the mapping. Load parent objects before children; the tool does not
order objects for you.

Always run an import with `--dry-run` first, and try it in a sandbox before production.

## Layout

```
cli.py                    command line entry point
src/salesforce/           REST client, Bulk API 2.0, SOQL, metadata, OAuth, session
src/database/gateway.py   SQL gateways (SQLite, SQLAlchemy/SQL Server)
src/migration/            plan/report models, value transforms, migration engine
tests/                    pytest suite (fake in-memory Salesforce org)
examples/                 sample migration plans
```

`main.py`, `src/ui/`, `src/database/pipeline.py` and the root-level `test_*.py` scripts are
the earlier desktop-UI prototype and manual check scripts; they are not used by the CLI.

## Testing and current limits

`python -m pytest` runs the suite. It uses an in-memory fake of the Salesforce REST/Bulk
APIs and SQLite, so it proves the logic, not live behaviour.

Not yet verified against real systems: a live Salesforce org, and SQL Server via
SQLAlchemy/pyodbc (those packages were unavailable where this was built). Known gaps:
no automatic dependency ordering across objects, the token cache is
plain text, and the PySide6 SOQL console is not built.
