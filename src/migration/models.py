"""Plain data objects describing a migration and its outcome."""

import json
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional

SF_TO_SQL = "sf_to_sql"
SQL_TO_SF = "sql_to_sf"


@dataclass
class FieldMapping:
    source: str
    target: str
    transform: Optional[str] = None  # trim | upper | lower | none_if_blank
    # SQL -> Salesforce lookups: the SQL value is a key on another object
    # (e.g. a legacy customer code); it is resolved to that record's Id.
    lookup_object: Optional[str] = None   # e.g. "Account"
    lookup_field: Optional[str] = None    # e.g. "Legacy_Id__c" (or "Name")


@dataclass
class MigrationPlan:
    sobject: str
    table: str
    direction: str = SF_TO_SQL
    mappings: List[FieldMapping] = field(default_factory=list)
    operation: str = "upsert"        # insert | update | upsert (SQL -> SF)
    external_id_field: Optional[str] = None  # SQL->SF upsert key (SF field)
    key_column: str = "Id"           # SQL key column for SF -> SQL upsert
    where: Optional[str] = None      # SOQL where (SF->SQL) or SQL where
    batch_size: int = 200
    limit: Optional[int] = None
    use_bulk: bool = False
    create_table: bool = True
    dry_run: bool = False
    max_error_rate: float = 1.0      # abort when failures/processed exceeds

    @classmethod
    def from_dict(cls, data: dict) -> "MigrationPlan":
        data = dict(data)
        data["mappings"] = [FieldMapping(**m) for m in data.get("mappings", [])]
        return cls(**data)

    @classmethod
    def from_file(cls, path: str) -> "MigrationPlan":
        with open(path, encoding="utf-8") as handle:
            return cls.from_dict(json.load(handle))

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class RowError:
    row_number: int
    message: str
    record_id: Optional[str] = None


@dataclass
class MigrationReport:
    direction: str
    sobject: str
    table: str
    dry_run: bool = False
    read: int = 0
    written: int = 0
    inserted: int = 0
    updated: int = 0
    failed: int = 0
    aborted: bool = False
    errors: List[RowError] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)
    seconds: float = 0.0

    @property
    def ok(self) -> bool:
        return self.failed == 0 and not self.aborted

    def summary(self) -> str:
        mode = " (dry run)" if self.dry_run else ""
        text = (f"{self.direction}{mode}: {self.sobject} <-> {self.table}: "
                f"read {self.read}, written {self.written}, "
                f"failed {self.failed} in {self.seconds:.1f}s")
        if self.aborted:
            text += " [ABORTED]"
        return text

    def to_dict(self) -> dict:
        data = asdict(self)
        data["ok"] = self.ok
        return data
