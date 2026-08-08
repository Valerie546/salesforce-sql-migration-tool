"""SQL Server-to-Salesforce migration with per-row outcome logging."""

from __future__ import annotations

import json
from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4


class MigrationService:
    def __init__(self, sql_server, salesforce):
        self.sql_server, self.salesforce = sql_server, salesforce

    def run(self, source_query, object_name, mappings, operation, source_id=None, external_field=None):
        if not mappings:
            raise ValueError("Add at least one field mapping.")
        if operation in {"update", "delete"} and not source_id:
            raise ValueError("Select the SQL Server source field containing the Salesforce Id.")
        if operation == "upsert" and not external_field:
            raise ValueError("Enter the Salesforce external-ID field for upsert.")
        run_id, rows, logs, succeeded = str(uuid4()), self.sql_server.records(source_query), [], 0
        for index, source in enumerate(rows, 1):
            payload = {target: source.get(field) for field, target in mappings.items()}
            try:
                if operation == "insert": result = self.salesforce.create(object_name, payload)
                elif operation == "update": result = self.salesforce.update(object_name, str(source[source_id]), payload)
                elif operation == "upsert": result = self.salesforce.upsert(object_name, external_field, str(payload.get(external_field)), payload)
                else: result = self.salesforce.delete(object_name, str(source[source_id]))
                succeeded += 1; error = None
            except Exception as caught:
                result, error = {}, caught
            logs.append({"run_id": run_id, "source_reference": f"row:{index}", "target_object": object_name, "operation": operation, "status": "SUCCESS" if error is None else "FAILED", "salesforce_id": result.get("id"), "error_code": None if error is None else type(error).__name__, "error_message": None if error is None else str(error), "payload_json": json.dumps(payload, default=self._json_value)})
        self.sql_server.log(logs)
        return {"run_id": run_id, "processed": len(rows), "succeeded": succeeded, "failed": len(rows) - succeeded}

    @staticmethod
    def _json_value(value):
        if isinstance(value, (date, datetime, Decimal)): return str(value)
        raise TypeError(type(value).__name__)
