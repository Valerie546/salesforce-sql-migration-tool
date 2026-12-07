"""
CSV import and export helpers.
"""

import csv
from pathlib import Path
from typing import Iterable, List, Optional


def write_csv(
    path,
    rows: Iterable[dict],
    columns: Optional[List[str]] = None
) -> int:
    """
    Write dict rows to a CSV file. Returns the number of rows written.

    Nested values (lists from SOQL sub-queries) are written as text.
    """

    rows = list(rows)

    if columns is None:

        columns = []

        for row in rows:
            for key in row:
                if key not in columns:
                    columns.append(key)

    Path(path).parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", newline="", encoding="utf-8") as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=columns,
            extrasaction="ignore"
        )

        writer.writeheader()

        for row in rows:
            writer.writerow({
                k: ("" if v is None else v)
                for k, v in row.items()
            })

    return len(rows)


def read_csv(path) -> List[dict]:
    """
    Read a CSV file into a list of dicts (utf-8, BOM tolerated).
    """

    with open(path, newline="", encoding="utf-8-sig") as handle:

        return list(csv.DictReader(handle))
