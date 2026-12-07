"""
Salesforce REST API client.

One place that talks HTTP to Salesforce. It adds:
- bearer authentication from the session
- one automatic token refresh on 401
- retry with back-off on rate limits and transient server errors
- readable errors that carry Salesforce's own error codes
- pagination for queries and batched writes (200 records per call)
"""

import time
from typing import Callable, Iterator, Optional

import requests

from config.settings import Config


COMPOSITE_BATCH_LIMIT = 200

RETRY_STATUS = {429, 502, 503, 504}


class SalesforceApiError(Exception):
    """
    Raised when Salesforce rejects a request.
    """

    def __init__(self, message, status_code=None, errors=None):

        super().__init__(message)

        self.status_code = status_code

        self.errors = errors or []

    @property
    def error_codes(self):

        return [
            e.get("errorCode")
            for e in self.errors
            if isinstance(e, dict)
        ]


def _parse_errors(response):
    """
    Turn a failed response into (message, errors list).
    """

    try:

        body = response.json()

    except ValueError:

        text = (response.text or "").strip()

        return (text[:500] or f"HTTP {response.status_code}", [])


    if isinstance(body, list):

        errors = [e for e in body if isinstance(e, dict)]

    elif isinstance(body, dict):

        errors = [body]

    else:

        errors = []


    parts = []

    for e in errors:

        code = e.get("errorCode") or e.get("error")

        message = e.get("message") or e.get("error_description")

        parts.append(
            f"{code}: {message}" if code else str(message)
        )


    return ("; ".join(parts) or f"HTTP {response.status_code}", errors)


class SalesforceRestClient:
    """
    Thin, dependable wrapper around the Salesforce REST API.
    """

    def __init__(
        self,
        session,
        api_version: Optional[str] = None,
        http=None,
        refresher: Optional[Callable[[], str]] = None,
        max_retries: int = 3,
        timeout: int = 120,
        verify_ssl: Optional[bool] = None,
        sleep: Callable[[float], None] = time.sleep
    ):

        self.session = session

        self.api_version = api_version or Config.sf_api_version

        self.http = http or requests.Session()

        self.refresher = refresher

        self.max_retries = max_retries

        self.timeout = timeout

        self.verify_ssl = (
            Config.verify_ssl
            if verify_ssl is None
            else verify_ssl
        )

        self._sleep = sleep


    # =====================================================
    # URLS
    # =====================================================

    @property
    def instance_url(self):

        return self.session.get_instance_url()


    @property
    def data_url(self):

        return (
            f"{self.instance_url}"
            f"/services/data/v{self.api_version}"
        )


    def _url(self, path):
        """
        Accept a full URL, a /services/... path,
        or a path relative to the versioned data URL.
        """

        if path.startswith("http"):
            return path

        if path.startswith("/services/"):
            return f"{self.instance_url}{path}"

        return f"{self.data_url}/{path.lstrip('/')}"


    # =====================================================
    # CORE REQUEST
    # =====================================================

    def request(
        self,
        method,
        path,
        params=None,
        json=None,
        data=None,
        headers=None,
        stream=False
    ):
        """
        Send a request, refreshing the token once on 401
        and retrying transient failures.
        """

        refreshed = False

        attempt = 0

        while True:

            request_headers = {
                "Authorization":
                    f"Bearer {self.session.get_access_token()}",
                "Accept":
                    "application/json"
            }

            if json is not None:
                request_headers["Content-Type"] = "application/json"

            if headers:
                request_headers.update(headers)


            try:

                response = self.http.request(
                    method,
                    self._url(path),
                    params=params,
                    json=json,
                    data=data,
                    headers=request_headers,
                    timeout=self.timeout,
                    verify=self.verify_ssl,
                    stream=stream
                )

            except (
                requests.ConnectionError,
                requests.Timeout
            ) as error:

                if attempt >= self.max_retries:

                    raise SalesforceApiError(
                        f"Network error: {error}"
                    ) from error

                attempt += 1

                self._sleep(2 ** attempt)

                continue


            if response.status_code < 400:

                return response


            if (
                response.status_code == 401
                and self.refresher
                and not refreshed
            ):

                refreshed = True

                self.refresher()

                continue


            if (
                response.status_code in RETRY_STATUS
                and attempt < self.max_retries
            ):

                attempt += 1

                retry_after = response.headers.get("Retry-After")

                delay = (
                    float(retry_after)
                    if retry_after and retry_after.isdigit()
                    else 2 ** attempt
                )

                self._sleep(delay)

                continue


            message, errors = _parse_errors(response)

            raise SalesforceApiError(
                f"Salesforce API error "
                f"({response.status_code}): {message}",
                status_code=response.status_code,
                errors=errors
            )


    def get_json(self, path, params=None):

        return self.request("GET", path, params=params).json()


    def post_json(self, path, body):

        return self.request("POST", path, json=body).json()


    # =====================================================
    # QUERIES
    # =====================================================

    def query(
        self,
        soql: str,
        include_deleted: bool = False
    ) -> Iterator[dict]:
        """
        Run SOQL and yield every record, following pagination.
        """

        endpoint = "queryAll" if include_deleted else "query"

        page = self.get_json(endpoint, params={"q": soql})

        while True:

            for record in page.get("records", []):
                yield record

            next_url = page.get("nextRecordsUrl")

            if page.get("done", True) or not next_url:
                break

            page = self.get_json(next_url)


    def query_page(
        self,
        soql: str,
        include_deleted: bool = False
    ) -> dict:
        """
        Run SOQL and return the first raw page
        (includes totalSize).
        """

        endpoint = "queryAll" if include_deleted else "query"

        return self.get_json(endpoint, params={"q": soql})


    # =====================================================
    # DESCRIBE AND ORG INFO
    # =====================================================

    def describe_global(self) -> dict:

        return self.get_json("sobjects")


    def describe(self, sobject: str) -> dict:

        return self.get_json(f"sobjects/{sobject}/describe")


    def limits(self) -> dict:

        return self.get_json("limits")


    # =====================================================
    # RECORD WRITES (up to 200 records per call)
    # =====================================================

    @staticmethod
    def _chunks(items, size=COMPOSITE_BATCH_LIMIT):

        for start in range(0, len(items), size):
            yield items[start:start + size]


    @staticmethod
    def _with_type(sobject, record):

        body = dict(record)

        body["attributes"] = {"type": sobject}

        return body


    def insert_records(
        self,
        sobject: str,
        records: list,
        all_or_none: bool = False
    ) -> list:
        """
        Insert records. Returns one result dict per input record,
        in the same order: {"id", "success", "errors"}.
        """

        results = []

        for chunk in self._chunks(records):

            results.extend(
                self.post_json(
                    "composite/sobjects",
                    {
                        "allOrNone": all_or_none,
                        "records": [
                            self._with_type(sobject, r)
                            for r in chunk
                        ]
                    }
                )
            )

        return results


    def update_records(
        self,
        sobject: str,
        records: list,
        all_or_none: bool = False
    ) -> list:
        """
        Update records. Each record must contain "Id".
        """

        results = []

        for chunk in self._chunks(records):

            response = self.request(
                "PATCH",
                "composite/sobjects",
                json={
                    "allOrNone": all_or_none,
                    "records": [
                        self._with_type(sobject, r)
                        for r in chunk
                    ]
                }
            )

            results.extend(response.json())

        return results


    def upsert_records(
        self,
        sobject: str,
        external_id_field: str,
        records: list,
        all_or_none: bool = False
    ) -> list:
        """
        Insert or update by an external ID field.
        """

        results = []

        for chunk in self._chunks(records):

            response = self.request(
                "PATCH",
                f"composite/sobjects/{sobject}/{external_id_field}",
                json={
                    "allOrNone": all_or_none,
                    "records": [
                        self._with_type(sobject, r)
                        for r in chunk
                    ]
                }
            )

            results.extend(response.json())

        return results


    def delete_records(
        self,
        ids: list,
        all_or_none: bool = False
    ) -> list:

        results = []

        for chunk in self._chunks(ids):

            response = self.request(
                "DELETE",
                "composite/sobjects",
                params={
                    "ids": ",".join(chunk),
                    "allOrNone": str(all_or_none).lower()
                }
            )

            results.extend(response.json())

        return results
