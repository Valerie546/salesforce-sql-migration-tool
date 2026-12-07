"""
Salesforce object metadata.

Reads object and field definitions from the org and answers the
questions a migration needs:
- which objects exist
- which fields can be written, which are required
- which fields can be used as an external ID for upserts
- what SQL column type each field should become
"""

from dataclasses import dataclass
from typing import Dict, List, Optional

from src.salesforce.rest_api import SalesforceRestClient


# Field types that have no sensible single-column SQL form.
UNSUPPORTED_TYPES = {"address", "location", "base64", "complexvalue"}


@dataclass
class FieldInfo:

    name: str

    label: str

    type: str

    length: int = 0

    precision: int = 0

    scale: int = 0

    nillable: bool = True

    createable: bool = False

    updateable: bool = False

    external_id: bool = False

    unique: bool = False

    custom: bool = False

    has_default: bool = False

    reference_to: Optional[List[str]] = None

    picklist_values: Optional[List[str]] = None

    restricted_picklist: bool = False

    calculated: bool = False

    compound_field_name: Optional[str] = None

    @property
    def required_on_create(self) -> bool:
        """
        True when an insert must supply this field.
        """

        return (
            self.createable
            and not self.nillable
            and not self.has_default
        )

    @property
    def migratable(self) -> bool:

        return (
            self.type not in UNSUPPORTED_TYPES
            and not self.compound_field_name
        )


def field_from_describe(raw: dict) -> FieldInfo:

    picklist = [
        p["value"]
        for p in raw.get("picklistValues", [])
        if p.get("active", True)
    ]

    return FieldInfo(
        name=raw["name"],
        label=raw.get("label", raw["name"]),
        type=raw.get("type", "string"),
        length=raw.get("length", 0) or 0,
        precision=raw.get("precision", 0) or 0,
        scale=raw.get("scale", 0) or 0,
        nillable=bool(raw.get("nillable", True)),
        createable=bool(raw.get("createable", False)),
        updateable=bool(raw.get("updateable", False)),
        external_id=bool(raw.get("externalId", False)),
        unique=bool(raw.get("unique", False)),
        custom=bool(raw.get("custom", False)),
        has_default=bool(raw.get("defaultedOnCreate", False)),
        reference_to=raw.get("referenceTo") or None,
        picklist_values=picklist or None,
        restricted_picklist=bool(raw.get("restrictedPicklist", False)),
        calculated=bool(raw.get("calculated", False)),
        compound_field_name=raw.get("compoundFieldName")
    )


# =========================================================
# TYPE MAPPING
# =========================================================

def sql_type_for(field_info: FieldInfo, dialect: str = "mssql") -> str:
    """
    Choose a SQL column type for a Salesforce field.

    dialect: "mssql" (SQL Server) or "sqlite".
    """

    t = field_info.type

    if dialect == "sqlite":

        if t in ("boolean", "int"):
            return "INTEGER"

        if t in ("double", "currency", "percent"):
            return "REAL"

        return "TEXT"


    if t == "boolean":
        return "BIT"

    if t == "int":
        return "INT"

    if t in ("double", "currency", "percent"):

        precision = field_info.precision or 18

        scale = field_info.scale

        # Salesforce reports precision as the total number of digits.
        precision = min(38, max(precision, scale + 1))

        return f"DECIMAL({precision},{scale})"

    if t == "date":
        return "DATE"

    if t == "datetime":
        return "DATETIME2"

    if t == "time":
        return "TIME"

    if t in ("id", "reference"):
        return "NVARCHAR(18)"

    if t in ("textarea", "encryptedstring") and (
        field_info.length == 0 or field_info.length > 4000
    ):
        return "NVARCHAR(MAX)"

    length = field_info.length

    if t == "textarea" and length:
        return f"NVARCHAR({min(length, 4000)})"

    if length and length <= 4000:
        return f"NVARCHAR({length})"

    return "NVARCHAR(MAX)"


# =========================================================
# SERVICE
# =========================================================

class SalesforceMetadataService:
    """
    Cached access to Salesforce object definitions.
    """

    def __init__(self, client: SalesforceRestClient):

        self.client = client

        self._describe_cache: Dict[str, dict] = {}

        self._fields_cache: Dict[str, List[FieldInfo]] = {}


    # -----------------------------------------------------
    # OBJECTS
    # -----------------------------------------------------

    def list_objects(
        self,
        queryable_only: bool = True,
        custom_only: bool = False,
        name_contains: Optional[str] = None
    ) -> List[dict]:
        """
        List objects in the org: name, label, custom, queryable.
        """

        objects = []

        for raw in self.client.describe_global().get("sobjects", []):

            if queryable_only and not raw.get("queryable"):
                continue

            if custom_only and not raw.get("custom"):
                continue

            if (
                name_contains
                and name_contains.lower() not in raw["name"].lower()
                and name_contains.lower() not in raw.get("label", "").lower()
            ):
                continue

            objects.append({
                "name": raw["name"],
                "label": raw.get("label", raw["name"]),
                "custom": bool(raw.get("custom")),
                "queryable": bool(raw.get("queryable")),
                "createable": bool(raw.get("createable"))
            })

        return sorted(objects, key=lambda o: o["name"])


    def describe(self, sobject: str) -> dict:

        if sobject not in self._describe_cache:

            self._describe_cache[sobject] = self.client.describe(sobject)

        return self._describe_cache[sobject]


    def object_exists(self, sobject: str) -> bool:

        try:

            self.describe(sobject)

            return True

        except Exception:

            return False


    # -----------------------------------------------------
    # FIELDS
    # -----------------------------------------------------

    def fields(self, sobject: str) -> List[FieldInfo]:

        if sobject not in self._fields_cache:

            self._fields_cache[sobject] = [
                field_from_describe(raw)
                for raw in self.describe(sobject).get("fields", [])
            ]

        return self._fields_cache[sobject]


    def field_map(self, sobject: str) -> Dict[str, FieldInfo]:
        """
        Fields by name, looked up case-insensitively.
        """

        return {f.name.lower(): f for f in self.fields(sobject)}


    def get_field(self, sobject: str, name: str) -> Optional[FieldInfo]:

        return self.field_map(sobject).get(name.lower())


    def createable_fields(self, sobject: str) -> List[FieldInfo]:

        return [
            f for f in self.fields(sobject)
            if f.createable and f.migratable
        ]


    def updateable_fields(self, sobject: str) -> List[FieldInfo]:

        return [
            f for f in self.fields(sobject)
            if f.updateable and f.migratable
        ]


    def required_fields(self, sobject: str) -> List[FieldInfo]:

        return [
            f for f in self.fields(sobject)
            if f.required_on_create
        ]


    def external_id_fields(self, sobject: str) -> List[FieldInfo]:
        """
        Fields usable as an upsert key (Id is always allowed).
        """

        return [
            f for f in self.fields(sobject)
            if f.external_id or f.name == "Id"
        ]


    def child_relationship_count(self, sobject: str) -> int:

        return len(
            self.describe(sobject).get("childRelationships", [])
        )
