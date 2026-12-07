"""
Migration engine: moves records between Salesforce and SQL.

Salesforce -> SQL  : SOQL query, create table if needed, upsert on key column.
SQL -> Salesforce  : read batches, insert/update/upsert via REST collections
                     or Bulk API 2.0, with per-row error capture.
Both honour dry_run (reads and validates, writes nothing).
"""

import time
from typing import Callable, List, Optional

from src.database.gateway import SqlGateway
from src.migration.models import (
    FieldMapping, MigrationPlan, MigrationReport, RowError,
    SF_TO_SQL, SQL_TO_SF,
)
from src.migration.transform import apply_transform, to_sf_value, to_sql_value
from src.salesforce.bulk_api import SalesforceBulkClient
from src.salesforce.metadata import SalesforceMetadataService, sql_type_for
from src.salesforce.rest_api import SalesforceRestClient
from src.salesforce.soql import SoqlBuilder, SoqlRunner
from src.utils.logger import get_logger
from src.utils.validators import require_salesforce_name, require_sql_identifier

logger = get_logger(__name__)

ProgressFn = Callable[[MigrationReport], None]


class MigrationEngine:

    def __init__(
        self,
        client: SalesforceRestClient,
        gateway: SqlGateway,
        bulk: Optional[SalesforceBulkClient] = None,
        progress: Optional[ProgressFn] = None
    ):
        self.client = client
        self.gateway = gateway
        self.bulk = bulk or SalesforceBulkClient(client)
        self.metadata = SalesforceMetadataService(client)
        self.runner = SoqlRunner(client)
        self.progress = progress
        self._lookups = {}

    # ------------------------------------------------------------------
    # planning helpers
    # ------------------------------------------------------------------

    def suggest_mappings(self, sobject: str, migratable_only=True) -> List[FieldMapping]:
        """Every readable, non-compound field mapped to a same-named column."""
        fields = self.metadata.fields(sobject)
        result = []
        for f in fields:
            if f.type in ("address", "location", "base64"):
                continue
            if f.compound_field_name and f.name != f.compound_field_name:
                # components of compound fields (e.g. BillingStreet) are fine
                pass
            if migratable_only and not f.migratable:
                continue
            result.append(FieldMapping(source=f.name, target=f.name))
        return result

    def run(self, plan: MigrationPlan) -> MigrationReport:
        require_salesforce_name(plan.sobject)
        require_sql_identifier(plan.table)
        if not self.metadata.object_exists(plan.sobject):
            raise ValueError(f"Salesforce object not found: {plan.sobject}")
        if not plan.mappings:
            plan.mappings = self.suggest_mappings(plan.sobject)
        if plan.direction == SF_TO_SQL:
            return self.salesforce_to_sql(plan)
        if plan.direction == SQL_TO_SF:
            return self.sql_to_salesforce(plan)
        raise ValueError(f"Unknown direction: {plan.direction}")

    # ------------------------------------------------------------------
    # Salesforce -> SQL
    # ------------------------------------------------------------------

    def salesforce_to_sql(self, plan: MigrationPlan) -> MigrationReport:
        started = time.monotonic()
        report = MigrationReport(SF_TO_SQL, plan.sobject, plan.table, plan.dry_run)

        field_map = _CaseInsensitive(self.metadata.field_map(plan.sobject))
        for m in plan.mappings:
            require_sql_identifier(m.target)
            if m.source not in field_map:
                raise ValueError(f"{plan.sobject} has no field {m.source}")

        key_target = next(
            (m.target for m in plan.mappings if m.source.lower() == plan.key_column.lower()),
            None)
        if key_target is None:
            raise ValueError(f"Key column {plan.key_column} must be in the mappings.")

        if not self.gateway.table_exists(plan.table):
            if not plan.create_table:
                raise ValueError(f"SQL table {plan.table} does not exist.")
            columns = [
                (m.target, sql_type_for(field_map[m.source], self.gateway.dialect))
                for m in plan.mappings]
            report.notes.append(f"Table {plan.table} will be created.")
            if not plan.dry_run:
                self.gateway.create_table(plan.table, columns, primary_key=key_target)

        builder = SoqlBuilder(plan.sobject).select(*[m.source for m in plan.mappings])
        if plan.where:
            builder.where(plan.where)
        if plan.limit:
            builder.limit(plan.limit)
        soql = builder.build()
        report.notes.append(f"Query: {soql}")

        if plan.use_bulk:
            records = self.bulk.query(soql)
        else:
            records = self.runner.iter_records(soql)

        batch: List[dict] = []
        for record in records:
            report.read += 1
            try:
                batch.append(self._sf_row_to_sql(record, plan, field_map))
            except Exception as exc:  # bad value: record it, keep going
                self._fail(report, report.read, str(exc), record.get("Id"))
            if len(batch) >= plan.batch_size:
                self._flush_sql(plan, batch, key_target, report)
                batch = []
                if self._too_many_errors(plan, report):
                    break
        if batch and not report.aborted:
            self._flush_sql(plan, batch, key_target, report)

        report.seconds = time.monotonic() - started
        return report

    def _sf_row_to_sql(self, record, plan, field_map) -> dict:
        row = {}
        for m in plan.mappings:
            value = record.get(m.source)
            if plan.use_bulk and value == "":
                value = None  # Bulk CSV: blank means null
            if value is not None and plan.use_bulk:
                value = _from_text(value, field_map[m.source].type)
            value = to_sql_value(value, field_map[m.source].type)
            row[m.target] = apply_transform(m.transform, value)
        return row

    def _flush_sql(self, plan, batch, key_target, report):
        if plan.dry_run:
            report.written += len(batch)
        else:
            try:
                inserted, updated = self.gateway.upsert_rows(plan.table, batch, [key_target])
                report.inserted += inserted
                report.updated += updated
                report.written += inserted + updated
            except Exception as exc:
                for i in range(len(batch)):
                    self._fail(report, report.read - len(batch) + i + 1, str(exc))
        self._tick(report)

    # ------------------------------------------------------------------
    # SQL -> Salesforce
    # ------------------------------------------------------------------

    def sql_to_salesforce(self, plan: MigrationPlan) -> MigrationReport:
        started = time.monotonic()
        report = MigrationReport(SQL_TO_SF, plan.sobject, plan.table, plan.dry_run)

        if plan.operation not in ("insert", "update", "upsert"):
            raise ValueError(f"Unsupported operation: {plan.operation}")
        if plan.operation == "upsert" and not plan.external_id_field:
            raise ValueError("Upsert needs external_id_field.")

        field_map = _CaseInsensitive(self.metadata.field_map(plan.sobject))
        problems = self._validate_sf_targets(plan, field_map)
        if problems:
            raise ValueError("; ".join(problems))

        if not self.gateway.table_exists(plan.table):
            raise ValueError(f"SQL table {plan.table} does not exist.")
        source_cols = [m.source for m in plan.mappings]
        columns_present = {c.name.lower() for c in self.gateway.get_columns(plan.table)}
        missing = [c for c in source_cols if c.lower() not in columns_present]
        if missing:
            raise ValueError(f"Columns missing in {plan.table}: {', '.join(missing)}")

        row_number = 0
        for sql_batch in self.gateway.read_batches(
                plan.table, source_cols, plan.batch_size, plan.where, plan.limit):
            records, numbers = [], []
            self._prefetch_lookups(plan, sql_batch)
            for row in sql_batch:
                row_number += 1
                report.read += 1
                try:
                    records.append(self._sql_row_to_sf(row, plan, field_map))
                    numbers.append(row_number)
                except Exception as exc:
                    self._fail(report, row_number, str(exc))
            if records:
                if plan.dry_run:
                    report.written += len(records)
                else:
                    self._send(plan, records, numbers, report)
            self._tick(report)
            if self._too_many_errors(plan, report):
                break

        report.seconds = time.monotonic() - started
        return report

    def _validate_sf_targets(self, plan, field_map) -> List[str]:
        problems = []
        for m in plan.mappings:
            info = field_map.get(m.target)
            if info is None:
                problems.append(f"{plan.sobject} has no field {m.target}")
            elif m.target == "Id":
                if plan.operation != "update":
                    problems.append("Id may only be mapped for update")
            elif plan.operation in ("insert", "upsert") and not info.createable:
                problems.append(f"{m.target} is not createable")
            elif plan.operation in ("update", "upsert") and not info.updateable:
                problems.append(f"{m.target} is not updateable")
        for m in plan.mappings:
            if m.lookup_object or m.lookup_field:
                problems.extend(self._validate_lookup(m, field_map))
        if plan.operation == "update" and not any(m.target == "Id" for m in plan.mappings):
            problems.append("Update needs a mapping to the Id field")
        if plan.operation in ("insert", "upsert"):
            mapped = {m.target for m in plan.mappings}
            for f in self.metadata.required_fields(plan.sobject):
                if f.name not in mapped:
                    problems.append(f"Required field not mapped: {f.name}")
        return problems

    # ------------------------------------------------------------------
    # lookups
    # ------------------------------------------------------------------

    def _validate_lookup(self, m, field_map) -> List[str]:
        if not (m.lookup_object and m.lookup_field):
            return [f"{m.target}: lookup needs both lookup_object and lookup_field"]
        info = field_map.get(m.target)
        if info is None:
            return []  # already reported as missing
        if info.type != "reference":
            return [f"{m.target} is not a lookup field"]
        if m.lookup_object not in (info.reference_to or []):
            return [f"{m.target} points to {', '.join(info.reference_to or [])}, "
                    f"not {m.lookup_object}"]
        if not self.metadata.object_exists(m.lookup_object):
            return [f"Salesforce object not found: {m.lookup_object}"]
        if self.metadata.get_field(m.lookup_object, m.lookup_field) is None:
            return [f"{m.lookup_object} has no field {m.lookup_field}"]
        return []

    def _lookup_key(self, m, value):
        """Value as it should appear in the SOQL IN list."""
        info = self.metadata.get_field(m.lookup_object, m.lookup_field)
        if info.type in ("int", "long"):
            return int(float(value))
        if info.type in ("double", "currency", "percent"):
            return float(value)
        return str(value).strip()

    def _prefetch_lookups(self, plan, sql_batch):
        """Resolve every lookup key in the batch with a few IN queries."""
        for m in plan.mappings:
            if not m.lookup_object:
                continue
            cache = self._lookups.setdefault((m.lookup_object, m.lookup_field), {})
            wanted = []
            for row in sql_batch:
                value = apply_transform(m.transform, row.get(m.source))
                if value is None or (isinstance(value, str) and not value.strip()):
                    continue
                key = self._lookup_key(m, value)
                if str(key).lower() not in cache and key not in wanted:
                    wanted.append(key)
            for start in range(0, len(wanted), 100):
                chunk = wanted[start:start + 100]
                for key in chunk:
                    cache.setdefault(str(key).lower(), [])
                soql = (SoqlBuilder(m.lookup_object)
                        .select("Id", m.lookup_field)
                        .where_in(m.lookup_field, chunk).build())
                for rec in self.runner.iter_records(soql):
                    found = rec.get(m.lookup_field)
                    if found is not None:
                        cache.setdefault(str(found).lower(), [])
                        cache[str(found).lower()].append(rec["Id"])

    def _resolve_lookup(self, m, value):
        cache = self._lookups.get((m.lookup_object, m.lookup_field), {})
        ids = cache.get(str(self._lookup_key(m, value)).lower(), [])
        if not ids:
            raise ValueError(
                f"{m.target}: no {m.lookup_object} found with {m.lookup_field} = {value}")
        if len(ids) > 1:
            raise ValueError(
                f"{m.target}: {len(ids)} {m.lookup_object} records have "
                f"{m.lookup_field} = {value}; cannot choose one")
        return ids[0]

    def _sql_row_to_sf(self, row, plan, field_map) -> dict:
        record = {}
        for m in plan.mappings:
            value = apply_transform(m.transform, row.get(m.source))
            if m.lookup_object:
                if value is None or (isinstance(value, str) and not value.strip()):
                    record[m.target] = None
                else:
                    record[m.target] = self._resolve_lookup(m, value)
            else:
                record[m.target] = to_sf_value(value, field_map[m.target].type)
        return record

    def _send(self, plan, records, numbers, report):
        try:
            if plan.use_bulk:
                self._send_bulk(plan, records, numbers, report)
            else:
                self._send_rest(plan, records, numbers, report)
        except Exception as exc:
            for n in numbers:
                self._fail(report, n, str(exc))

    def _send_rest(self, plan, records, numbers, report):
        if plan.operation == "insert":
            results = self.client.insert_records(plan.sobject, records)
        elif plan.operation == "update":
            results = self.client.update_records(plan.sobject, records)
        else:
            results = self.client.upsert_records(
                plan.sobject, plan.external_id_field, records)
        for n, rec, res in zip(numbers, records, results):
            if res.get("success"):
                report.written += 1
                if plan.operation == "update":
                    report.updated += 1
                elif plan.operation == "insert" or res.get("created"):
                    report.inserted += 1
                else:
                    report.updated += 1
            else:
                msg = "; ".join(
                    f"{e.get('statusCode', '')}: {e.get('message', '')}"
                    for e in res.get("errors", [])) or "Unknown error"
                self._fail(report, n, msg, rec.get("Id"))

    def _send_bulk(self, plan, records, numbers, report):
        columns = list(records[0].keys())
        job = self.bulk.ingest(
            plan.sobject, plan.operation, records, columns, plan.external_id_field)
        if not job.ok:
            raise RuntimeError(job.error_message or f"Bulk job {job.state}")
        ok = len(job.successful)
        report.written += ok
        report.inserted += sum(
            1 for r in job.successful if str(r.get("sf__Created", "")).lower() == "true")
        report.updated += ok - sum(
            1 for r in job.successful if str(r.get("sf__Created", "")).lower() == "true")
        for i, bad in enumerate(job.failed):
            n = numbers[i] if i < len(numbers) else 0
            self._fail(report, n, bad.get("sf__Error", "Unknown error"))
        for _ in job.unprocessed:
            self._fail(report, 0, "Not processed by Salesforce")

    # ------------------------------------------------------------------

    def _fail(self, report, row_number, message, record_id=None):
        report.failed += 1
        if len(report.errors) < 1000:
            report.errors.append(RowError(row_number, message, record_id))

    def _too_many_errors(self, plan, report) -> bool:
        if report.read and report.failed / report.read > plan.max_error_rate:
            report.aborted = True
            report.notes.append("Aborted: error rate above max_error_rate.")
            return True
        return False

    def _tick(self, report):
        if self.progress:
            self.progress(report)


class _CaseInsensitive(dict):
    """Dict keyed by lower-case Salesforce field name, looked up any case."""

    def __getitem__(self, key):
        return super().__getitem__(key.lower())

    def __contains__(self, key):
        return super().__contains__(key.lower())

    def get(self, key, default=None):
        return super().get(key.lower(), default)


def _from_text(value, sf_type):
    """Bulk query returns text; convert to the Python type for the field."""
    if isinstance(value, str):
        if sf_type == "boolean":
            return value.lower() == "true"
        if sf_type in ("int", "long"):
            return int(value)
        if sf_type in ("double", "currency", "percent"):
            return float(value)
    return value
