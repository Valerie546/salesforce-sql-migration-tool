"""
SOQL support.

- validate and parse queries before they are sent
- run them and return tabular results (relationship fields flattened)
- build queries safely, with escaped values
- count records quickly

Only SELECT statements are accepted: SOQL has no DML, and this keeps the
SOQL console from being used to send anything else by mistake.
"""

import re
from dataclasses import dataclass, field
from typing import Iterator, List, Optional

from src.salesforce.rest_api import SalesforceRestClient


class SoqlError(ValueError):
    """
    Raised for a query that is not valid for this tool.
    """


# =========================================================
# ESCAPING
# =========================================================

_SOQL_ESCAPES = {
    "\\": "\\\\",
    "'": "\\'",
    '"': '\\"',
    "\n": "\\n",
    "\r": "\\r",
    "\t": "\\t",
    "\b": "\\b",
    "\f": "\\f",
}


def escape_soql_string(value: str) -> str:
    """
    Escape text for use inside a SOQL string literal.
    """

    return "".join(
        _SOQL_ESCAPES.get(ch, ch)
        for ch in str(value)
    )


def soql_literal(value) -> str:
    """
    Convert a Python value to a SOQL literal.
    """

    if value is None:
        return "NULL"

    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"

    if isinstance(value, (int, float)):
        return str(value)

    if hasattr(value, "isoformat"):
        # dates and datetimes are written unquoted in SOQL
        text = value.isoformat()

        if "T" in text and not text.endswith("Z") and "+" not in text:
            text += "Z"

        return text

    return f"'{escape_soql_string(value)}'"


_IDENTIFIER = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)*$")


def _identifier(name: str) -> str:

    if not _IDENTIFIER.match(name or ""):
        raise SoqlError(f"Invalid field or object name: {name!r}")

    return name


# =========================================================
# BUILDER
# =========================================================

class SoqlBuilder:
    """
    Build a SELECT query without string concatenation mistakes.

        SoqlBuilder("Account").select("Id", "Name") \
            .where_equals("Industry", "Banking").limit(10).build()
    """

    def __init__(self, sobject: str):

        self.sobject = _identifier(sobject)

        self._fields: List[str] = []

        self._where: List[str] = []

        self._order: List[str] = []

        self._limit: Optional[int] = None

        self._offset: Optional[int] = None


    def select(self, *fields):

        self._fields.extend(_identifier(f) for f in fields)

        return self


    def where(self, condition: str):
        """
        Add a raw condition. Use soql_literal() for values.
        """

        self._where.append(f"({condition})")

        return self


    def where_equals(self, field_name, value):

        self._where.append(
            f"{_identifier(field_name)} = {soql_literal(value)}"
        )

        return self


    def where_in(self, field_name, values):

        values = list(values)

        if not values:
            raise SoqlError("where_in needs at least one value")

        self._where.append(
            f"{_identifier(field_name)} IN ("
            + ", ".join(soql_literal(v) for v in values)
            + ")"
        )

        return self


    def order_by(self, field_name, descending=False):

        self._order.append(
            _identifier(field_name)
            + (" DESC" if descending else " ASC")
        )

        return self


    def limit(self, n: int):

        self._limit = int(n)

        return self


    def offset(self, n: int):

        self._offset = int(n)

        return self


    def build(self) -> str:

        if not self._fields:
            raise SoqlError("Select at least one field")

        parts = [
            f"SELECT {', '.join(self._fields)}",
            f"FROM {self.sobject}"
        ]

        if self._where:
            parts.append("WHERE " + " AND ".join(self._where))

        if self._order:
            parts.append("ORDER BY " + ", ".join(self._order))

        if self._limit is not None:
            parts.append(f"LIMIT {self._limit}")

        if self._offset is not None:
            parts.append(f"OFFSET {self._offset}")

        return " ".join(parts)


# =========================================================
# VALIDATION AND PARSING
# =========================================================

@dataclass
class ParsedSoql:

    fields: List[str]

    sobject: str

    is_aggregate: bool = False

    has_limit: bool = False


def _strip_literals(text: str) -> str:
    """
    Blank out string literals so keywords inside them are ignored.
    """

    return re.sub(r"'(?:\\.|[^'\\])*'", "''", text)


def _split_top_level(text: str) -> List[str]:
    """
    Split a select list on commas that are not inside brackets.
    """

    parts, depth, current = [], 0, []

    for ch in text:

        if ch == "(":
            depth += 1

        elif ch == ")":
            depth -= 1

        if ch == "," and depth == 0:
            parts.append("".join(current).strip())
            current = []

        else:
            current.append(ch)

    last = "".join(current).strip()

    if last:
        parts.append(last)

    return parts


_AGGREGATE = re.compile(
    r"\b(COUNT|COUNT_DISTINCT|SUM|AVG|MIN|MAX)\s*\(",
    re.IGNORECASE
)


def parse_soql(soql: str) -> ParsedSoql:
    """
    Validate a query and extract its fields and object.

    Raises SoqlError for anything that is not a single SELECT.
    """

    text = (soql or "").strip()

    if text.endswith(";"):
        text = text[:-1].strip()

    if not text:
        raise SoqlError("The query is empty.")

    scrubbed = _strip_literals(text)

    if ";" in scrubbed:
        raise SoqlError("Only one SOQL statement is allowed.")

    if not re.match(r"^SELECT\b", scrubbed, re.IGNORECASE):
        raise SoqlError("Only SELECT queries are supported.")


    # Find the top-level FROM (not one inside a sub-query).
    depth, from_at = 0, None

    for match in re.finditer(r"\(|\)|\bFROM\b", scrubbed, re.IGNORECASE):

        token = match.group(0)

        if token == "(":
            depth += 1

        elif token == ")":
            depth -= 1

        elif depth == 0:
            from_at = match.start()
            break

    if from_at is None:
        raise SoqlError("The query has no FROM clause.")


    select_list = scrubbed[len("SELECT"):from_at].strip()

    after_from = scrubbed[from_at + len("FROM"):].strip()

    object_match = re.match(r"([A-Za-z][A-Za-z0-9_]*)", after_from)

    if not select_list or not object_match:
        raise SoqlError("Could not read the field list or object.")


    return ParsedSoql(
        fields=_split_top_level(select_list),
        sobject=object_match.group(1),
        is_aggregate=bool(_AGGREGATE.search(select_list)),
        has_limit=bool(
            re.search(r"\bLIMIT\s+\d+", scrubbed, re.IGNORECASE)
        )
    )


def validate_soql(soql: str) -> str:
    """
    Return the cleaned query or raise SoqlError.
    """

    parse_soql(soql)

    cleaned = soql.strip()

    return cleaned[:-1].strip() if cleaned.endswith(";") else cleaned


# =========================================================
# RESULT FLATTENING
# =========================================================

def flatten_record(record: dict, prefix: str = "") -> dict:
    """
    Convert a Salesforce record to a flat dict.

    {"Name": "A", "Owner": {"attributes": {...}, "Name": "Bob"}}
    becomes {"Name": "A", "Owner.Name": "Bob"}.
    Child sub-query results are kept as lists of flat dicts.
    """

    flat = {}

    for key, value in record.items():

        if key == "attributes":
            continue

        name = f"{prefix}{key}"

        if isinstance(value, dict) and "records" in value:

            flat[name] = [
                flatten_record(child)
                for child in value["records"]
            ]

        elif isinstance(value, dict):

            flat.update(flatten_record(value, prefix=f"{name}."))

        else:

            flat[name] = value

    return flat


@dataclass
class SoqlResult:

    query: str

    columns: List[str] = field(default_factory=list)

    rows: List[dict] = field(default_factory=list)

    total_size: Optional[int] = None

    @property
    def row_count(self):

        return len(self.rows)

    def as_table(self) -> List[list]:

        return [
            [row.get(c) for c in self.columns]
            for row in self.rows
        ]


# =========================================================
# RUNNER
# =========================================================

class SoqlRunner:
    """
    Run SOQL against Salesforce.
    """

    def __init__(self, client: SalesforceRestClient):

        self.client = client


    def iter_records(
        self,
        soql: str,
        include_deleted: bool = False,
        flatten: bool = True
    ) -> Iterator[dict]:

        query = validate_soql(soql)

        for record in self.client.query(query, include_deleted):

            yield flatten_record(record) if flatten else record


    def run(
        self,
        soql: str,
        include_deleted: bool = False,
        max_rows: Optional[int] = None
    ) -> SoqlResult:
        """
        Run a query and collect the rows.

        max_rows stops reading early so a console cannot pull
        millions of records into memory by accident.
        """

        query = validate_soql(soql)

        parsed = parse_soql(query)

        first_page = self.client.query_page(query, include_deleted)

        total = first_page.get("totalSize")

        rows: List[dict] = []

        # A plain COUNT() returns no records, only totalSize.
        if parsed.is_aggregate and not first_page.get("records"):

            return SoqlResult(
                query=query,
                columns=["count"],
                rows=[{"count": total}],
                total_size=total
            )


        def all_records():

            page = first_page

            while True:

                for record in page.get("records", []):
                    yield record

                next_url = page.get("nextRecordsUrl")

                if page.get("done", True) or not next_url:
                    return

                page = self.client.get_json(next_url)


        for record in all_records():

            rows.append(flatten_record(record))

            if max_rows is not None and len(rows) >= max_rows:
                break


        columns: List[str] = []

        for row in rows:

            for key in row:

                if key not in columns:
                    columns.append(key)


        return SoqlResult(
            query=query,
            columns=columns,
            rows=rows,
            total_size=total
        )


    def count(
        self,
        sobject: str,
        where: Optional[str] = None
    ) -> int:
        """
        Fast record count for an object.
        """

        query = f"SELECT COUNT() FROM {_identifier(sobject)}"

        if where:
            query += f" WHERE {where}"

        return int(
            self.client.query_page(query).get("totalSize", 0)
        )
