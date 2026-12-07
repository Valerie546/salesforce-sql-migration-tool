"""
Salesforce Bulk API 2.0.

Use this for large loads and extracts (thousands to millions of rows).
For small jobs the REST client is faster to start and simpler.

Ingest (insert / update / upsert / delete):
    create job -> upload CSV -> close -> poll -> read result files
Query:
    create job -> poll -> read result pages (Sforce-Locator paging)
"""

import csv
import io
import time
from dataclasses import dataclass, field
from typing import Callable, Iterator, List, Optional

from src.salesforce.rest_api import (
    SalesforceApiError,
    SalesforceRestClient
)


TERMINAL_STATES = {"JobComplete", "Failed", "Aborted"}

# Bulk API 2.0 treats an empty cell as "leave this field alone".
# This value tells Salesforce to set the field to null.
NULL_MARKER = "#N/A"

INGEST_OPERATIONS = {"insert", "update", "upsert", "delete", "hardDelete"}


@dataclass
class BulkJobResult:

    job_id: str

    state: str

    records_processed: int = 0

    records_failed: int = 0

    successful: List[dict] = field(default_factory=list)

    failed: List[dict] = field(default_factory=list)

    unprocessed: List[dict] = field(default_factory=list)

    error_message: Optional[str] = None

    @property
    def ok(self):

        return self.state == "JobComplete"


def rows_to_csv(
    rows: List[dict],
    columns: List[str],
    null_as_marker: bool = False
) -> str:
    """
    Serialise rows to CSV text (LF line endings, as the job requests).

    null_as_marker: write None as #N/A so update/upsert clears the
    field instead of ignoring it. Insert leaves it blank.
    """

    buffer = io.StringIO()

    writer = csv.writer(buffer, lineterminator="\n")

    writer.writerow(columns)

    for row in rows:

        values = []

        for column in columns:

            value = row.get(column)

            if value is None:
                values.append(NULL_MARKER if null_as_marker else "")

            elif isinstance(value, bool):
                values.append("true" if value else "false")

            else:
                values.append(value)

        writer.writerow(values)

    return buffer.getvalue()


def parse_csv(text: str) -> List[dict]:

    if not text or not text.strip():
        return []

    return list(csv.DictReader(io.StringIO(text)))


class SalesforceBulkClient:
    """
    Bulk API 2.0 jobs.
    """

    def __init__(
        self,
        client: SalesforceRestClient,
        poll_interval: float = 5.0,
        timeout: float = 3600.0,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic
    ):

        self.client = client

        self.poll_interval = poll_interval

        self.timeout = timeout

        self._sleep = sleep

        self._clock = clock


    # =====================================================
    # SHARED
    # =====================================================

    def _wait(self, path: str) -> dict:
        """
        Poll a job until it reaches a final state.
        """

        started = self._clock()

        while True:

            info = self.client.get_json(path)

            if info.get("state") in TERMINAL_STATES:
                return info

            if self._clock() - started > self.timeout:

                raise SalesforceApiError(
                    f"Bulk job did not finish within "
                    f"{int(self.timeout)} seconds "
                    f"(last state: {info.get('state')})."
                )

            self._sleep(self.poll_interval)


    def _get_text(self, path: str) -> str:

        response = self.client.request(
            "GET",
            path,
            headers={"Accept": "text/csv"}
        )

        return response.text


    # =====================================================
    # INGEST
    # =====================================================

    def ingest(
        self,
        sobject: str,
        operation: str,
        rows: List[dict],
        columns: List[str],
        external_id_field: Optional[str] = None
    ) -> BulkJobResult:
        """
        Load rows into Salesforce and return per-row outcomes.

        The successful and failed lists contain the original columns
        plus sf__Id / sf__Created (success) or sf__Error (failure).
        """

        if operation not in INGEST_OPERATIONS:
            raise ValueError(f"Unsupported operation: {operation}")

        if operation == "upsert" and not external_id_field:
            raise ValueError("Upsert needs an external ID field.")

        if not rows:
            return BulkJobResult(job_id="", state="JobComplete")


        body = {
            "object": sobject,
            "operation": operation,
            "contentType": "CSV",
            "lineEnding": "LF"
        }

        if external_id_field:
            body["externalIdFieldName"] = external_id_field

        job = self.client.post_json("jobs/ingest", body)

        job_id = job["id"]

        path = f"jobs/ingest/{job_id}"

        csv_text = rows_to_csv(
            rows,
            columns,
            null_as_marker=operation in ("update", "upsert")
        )

        self.client.request(
            "PUT",
            f"{path}/batches",
            data=csv_text.encode("utf-8"),
            headers={"Content-Type": "text/csv"}
        )

        self.client.request(
            "PATCH",
            path,
            json={"state": "UploadComplete"}
        )

        info = self._wait(path)


        result = BulkJobResult(
            job_id=job_id,
            state=info.get("state", "Unknown"),
            records_processed=info.get("numberRecordsProcessed", 0),
            records_failed=info.get("numberRecordsFailed", 0),
            error_message=info.get("errorMessage")
        )

        if result.state in ("JobComplete", "Failed"):

            result.successful = parse_csv(
                self._get_text(f"{path}/successfulResults")
            )

            result.failed = parse_csv(
                self._get_text(f"{path}/failedResults")
            )

            result.unprocessed = parse_csv(
                self._get_text(f"{path}/unprocessedrecords")
            )

        return result


    def abort_ingest(self, job_id: str):

        self.client.request(
            "PATCH",
            f"jobs/ingest/{job_id}",
            json={"state": "Aborted"}
        )


    # =====================================================
    # QUERY
    # =====================================================

    def query(
        self,
        soql: str,
        include_deleted: bool = False,
        max_records_per_page: int = 50000
    ) -> Iterator[dict]:
        """
        Run a Bulk API query and yield rows.

        Values arrive as text (CSV), so callers should convert types
        using the object's field metadata.
        """

        job = self.client.post_json(
            "jobs/query",
            {
                "operation": "queryAll" if include_deleted else "query",
                "query": soql,
                "contentType": "CSV",
                "lineEnding": "LF"
            }
        )

        job_id = job["id"]

        path = f"jobs/query/{job_id}"

        info = self._wait(path)

        if info.get("state") != "JobComplete":

            raise SalesforceApiError(
                f"Bulk query ended in state "
                f"{info.get('state')}: {info.get('errorMessage', '')}"
            )


        locator = None

        while True:

            params = {"maxRecords": max_records_per_page}

            if locator:
                params["locator"] = locator

            response = self.client.request(
                "GET",
                f"{path}/results",
                params=params,
                headers={"Accept": "text/csv"}
            )

            for row in parse_csv(response.text):
                yield row

            locator = response.headers.get("Sforce-Locator")

            if not locator or locator == "null":
                break
