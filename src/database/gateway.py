"""
SQL gateways.

The migration engine talks to SQL through the SqlGateway interface, so it
does not care which database sits behind it.

- SqliteGateway: standard library only. Good for demos, offline runs and tests.
- SqlAlchemyGateway: SQL Server (and anything else SQLAlchemy supports).

Safety rules used by both:
- table and column names are checked against the database's own catalogue
  before they are placed in a statement, then quoted
- values are always passed as bound parameters
- `where` fragments are trusted input from the person running the tool
"""

import sqlite3
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Iterator, List, Optional, Sequence, Tuple

from src.utils.validators import require_sql_identifier


@dataclass
class ColumnInfo:

    name: str

    data_type: str

    nullable: bool = True

    max_length: Optional[int] = None

    primary_key: bool = False


class SqlGateway(ABC):
    """
    What the migration engine needs from a SQL database.
    """

    dialect = "generic"

    # ---- discovery ----

    @abstractmethod
    def list_tables(self) -> List[str]: ...

    @abstractmethod
    def get_columns(self, table: str) -> List[ColumnInfo]: ...

    def table_exists(self, table: str) -> bool:

        return table.lower() in (
            t.lower() for t in self.list_tables()
        )

    @abstractmethod
    def count_rows(self, table: str, where: Optional[str] = None) -> int: ...

    # ---- reading ----

    @abstractmethod
    def read_batches(
        self,
        table: str,
        columns: Optional[Sequence[str]] = None,
        batch_size: int = 1000,
        where: Optional[str] = None,
        limit: Optional[int] = None
    ) -> Iterator[List[dict]]: ...

    # ---- writing ----

    @abstractmethod
    def create_table(
        self,
        table: str,
        columns: Sequence[Tuple[str, str]],
        primary_key: Optional[str] = None
    ) -> None: ...

    @abstractmethod
    def insert_rows(self, table: str, rows: List[dict]) -> int: ...

    @abstractmethod
    def upsert_rows(
        self,
        table: str,
        rows: List[dict],
        key_columns: Sequence[str]
    ) -> Tuple[int, int]:
        """
        Update rows whose key exists, insert the rest.
        Returns (inserted, updated).
        """

    @abstractmethod
    def update_rows(
        self,
        table: str,
        rows: List[dict],
        key_columns: Sequence[str]
    ) -> int:
        """
        Update non-key columns of existing rows, matched on key_columns.
        Returns the number of rows updated.
        """

    def close(self) -> None:
        pass

    # ---- shared checks ----

    def _known_table(self, table: str) -> str:

        require_sql_identifier(table)

        for name in self.list_tables():

            if name.lower() == table.lower():
                return name

        raise ValueError(f"Table not found: {table}")

    def _known_columns(
        self,
        table: str,
        columns: Sequence[str]
    ) -> List[str]:

        available: Dict[str, str] = {
            c.name.lower(): c.name for c in self.get_columns(table)
        }

        resolved = []

        for column in columns:

            if column.lower() not in available:
                raise ValueError(f"Column not found in {table}: {column}")

            resolved.append(available[column.lower()])

        return resolved


def build_mssql_url() -> str:
    """
    SQLAlchemy URL for SQL Server, built from the .env settings.
    """

    from urllib.parse import quote_plus

    from config.settings import Config

    for name, value in (
        ("DB_SERVER", Config.db_server),
        ("DB_NAME", Config.db_name),
        ("DB_DRIVER", Config.db_driver),
    ):
        if not value:
            raise ValueError(f"{name} is missing from the .env file.")

    url = (
        "mssql+pyodbc://@"
        f"{Config.db_server}/{Config.db_name}"
        f"?driver={quote_plus(Config.db_driver)}"
        f"&Encrypt={Config.db_encrypt}"
        f"&TrustServerCertificate={Config.db_trust_server_certificate}"
    )

    if str(Config.db_trusted_connection).lower() in ("yes", "true", "1"):
        url += "&trusted_connection=yes"

    return url


# =========================================================
# SQLITE
# =========================================================

class SqliteGateway(SqlGateway):
    """
    SQLite database file (or ':memory:').
    """

    dialect = "sqlite"

    def __init__(self, path: str = ":memory:"):

        self.path = path

        self.connection = sqlite3.connect(path)

        self.connection.row_factory = sqlite3.Row

    @staticmethod
    def _q(name: str) -> str:

        return '"' + name.replace('"', '""') + '"'

    def list_tables(self) -> List[str]:

        rows = self.connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name NOT LIKE 'sqlite_%' "
            "ORDER BY name"
        ).fetchall()

        return [r["name"] for r in rows]

    def get_columns(self, table: str) -> List[ColumnInfo]:

        table = self._known_table(table)

        rows = self.connection.execute(
            f"PRAGMA table_info({self._q(table)})"
        ).fetchall()

        return [
            ColumnInfo(
                name=r["name"],
                data_type=(r["type"] or "TEXT"),
                nullable=not r["notnull"],
                primary_key=bool(r["pk"])
            )
            for r in rows
        ]

    def count_rows(self, table, where=None) -> int:

        table = self._known_table(table)

        sql = f"SELECT COUNT(*) FROM {self._q(table)}"

        if where:
            sql += f" WHERE {where}"

        return self.connection.execute(sql).fetchone()[0]

    def read_batches(
        self,
        table,
        columns=None,
        batch_size=1000,
        where=None,
        limit=None
    ):

        table = self._known_table(table)

        cols = (
            self._known_columns(table, columns)
            if columns
            else [c.name for c in self.get_columns(table)]
        )

        sql = (
            f"SELECT {', '.join(self._q(c) for c in cols)} "
            f"FROM {self._q(table)}"
        )

        if where:
            sql += f" WHERE {where}"

        if limit is not None:
            sql += f" LIMIT {int(limit)}"

        cursor = self.connection.execute(sql)

        while True:

            batch = cursor.fetchmany(batch_size)

            if not batch:
                return

            yield [dict(row) for row in batch]

    def create_table(self, table, columns, primary_key=None):

        require_sql_identifier(table)

        parts = []

        for name, sql_type in columns:

            require_sql_identifier(name)

            pk = (
                " PRIMARY KEY"
                if primary_key and name.lower() == primary_key.lower()
                else ""
            )

            parts.append(f"{self._q(name)} {sql_type}{pk}")

        self.connection.execute(
            f"CREATE TABLE {self._q(table)} ({', '.join(parts)})"
        )

        self.connection.commit()

    def insert_rows(self, table, rows) -> int:

        if not rows:
            return 0

        table = self._known_table(table)

        columns = self._known_columns(table, list(rows[0].keys()))

        sql = (
            f"INSERT INTO {self._q(table)} "
            f"({', '.join(self._q(c) for c in columns)}) "
            f"VALUES ({', '.join('?' for _ in columns)})"
        )

        self.connection.executemany(
            sql,
            [[self._adapt(r.get(c)) for c in columns] for r in rows]
        )

        self.connection.commit()

        return len(rows)

    def upsert_rows(self, table, rows, key_columns):

        if not rows:
            return (0, 0)

        table = self._known_table(table)

        keys = self._known_columns(table, key_columns)

        updated = self.update_rows(table, rows, keys)

        # Rows that matched nothing are inserted.
        to_insert = [
            r for r in rows
            if not self._exists(table, keys, r)
        ]

        inserted = self.insert_rows(table, to_insert)

        return (inserted, updated)

    def _exists(self, table, keys, row) -> bool:

        where = " AND ".join(f"{self._q(k)} = ?" for k in keys)

        found = self.connection.execute(
            f"SELECT 1 FROM {self._q(table)} WHERE {where} LIMIT 1",
            [self._adapt(row.get(k)) for k in keys]
        ).fetchone()

        return found is not None

    def update_rows(self, table, rows, key_columns) -> int:

        if not rows:
            return 0

        table = self._known_table(table)

        keys = self._known_columns(table, key_columns)

        value_cols = [
            c for c in self._known_columns(table, list(rows[0].keys()))
            if c not in keys
        ]

        if not value_cols:
            return 0

        sql = (
            f"UPDATE {self._q(table)} SET "
            + ", ".join(f"{self._q(c)} = ?" for c in value_cols)
            + " WHERE "
            + " AND ".join(f"{self._q(k)} = ?" for k in keys)
        )

        changed = 0

        for row in rows:

            cursor = self.connection.execute(
                sql,
                [self._adapt(row.get(c)) for c in value_cols]
                + [self._adapt(row.get(k)) for k in keys]
            )

            changed += cursor.rowcount

        self.connection.commit()

        return changed

    @staticmethod
    def _adapt(value):
        """
        SQLite stores numbers, text and bytes; make everything else text.
        """

        if value is None or isinstance(value, (int, float, str, bytes)):
            return value

        return str(value)

    def close(self):

        self.connection.close()


# =========================================================
# SQLALCHEMY (SQL SERVER AND OTHERS)
# =========================================================

class SqlAlchemyGateway(SqlGateway):
    """
    Any database SQLAlchemy supports, SQL Server in particular.

    Pass an Engine, or build one with from_config().
    """

    def __init__(self, engine):

        # Imported here so the SQLite path works without SQLAlchemy.
        from sqlalchemy import inspect

        self.engine = engine

        self._inspect = inspect

        self.dialect = (
            "mssql"
            if engine.dialect.name == "mssql"
            else engine.dialect.name
        )

    @classmethod
    def from_config(cls):
        """
        Build a SQL Server gateway from the .env settings.
        """

        from sqlalchemy import create_engine

        return cls(
            create_engine(
                build_mssql_url(), pool_pre_ping=True, fast_executemany=True
            )
        )

    def _q(self, name: str) -> str:

        return self.engine.dialect.identifier_preparer.quote(name)

    def _qt(self, table: str) -> str:
        """
        Quote a table that may be schema-qualified (dbo.Customers).
        """

        return ".".join(self._q(p) for p in table.split("."))

    def _split(self, table: str):

        if "." in table:
            schema, name = table.split(".", 1)
            return schema, name

        return None, table

    def list_tables(self) -> List[str]:

        inspector = self._inspect(self.engine)

        return sorted(inspector.get_table_names())

    def _known_table(self, table: str) -> str:

        require_sql_identifier(table)

        schema, name = self._split(table)

        inspector = self._inspect(self.engine)

        for existing in inspector.get_table_names(schema=schema):

            if existing.lower() == name.lower():
                return f"{schema}.{existing}" if schema else existing

        raise ValueError(f"Table not found: {table}")

    def get_columns(self, table: str) -> List[ColumnInfo]:

        table = self._known_table(table)

        schema, name = self._split(table)

        inspector = self._inspect(self.engine)

        pk = set(
            inspector.get_pk_constraint(name, schema=schema)
            .get("constrained_columns", [])
        )

        return [
            ColumnInfo(
                name=c["name"],
                data_type=str(c["type"]),
                nullable=bool(c.get("nullable", True)),
                primary_key=c["name"] in pk
            )
            for c in inspector.get_columns(name, schema=schema)
        ]

    def count_rows(self, table, where=None) -> int:

        from sqlalchemy import text

        table = self._known_table(table)

        sql = f"SELECT COUNT(*) FROM {self._qt(table)}"

        if where:
            sql += f" WHERE {where}"

        with self.engine.connect() as connection:

            return int(connection.execute(text(sql)).scalar())

    def read_batches(
        self,
        table,
        columns=None,
        batch_size=1000,
        where=None,
        limit=None
    ):

        from sqlalchemy import text

        table = self._known_table(table)

        cols = (
            self._known_columns(table, columns)
            if columns
            else [c.name for c in self.get_columns(table)]
        )

        select = ", ".join(self._q(c) for c in cols)

        top = (
            f"TOP {int(limit)} "
            if limit is not None and self.dialect == "mssql"
            else ""
        )

        sql = f"SELECT {top}{select} FROM {self._qt(table)}"

        if where:
            sql += f" WHERE {where}"

        if limit is not None and self.dialect != "mssql":
            sql += f" LIMIT {int(limit)}"

        with self.engine.connect() as connection:

            result = connection.execution_options(
                stream_results=True
            ).execute(text(sql))

            while True:

                batch = result.mappings().fetchmany(batch_size)

                if not batch:
                    return

                yield [dict(row) for row in batch]

    def create_table(self, table, columns, primary_key=None):

        from sqlalchemy import text

        require_sql_identifier(table)

        parts = []

        for name, sql_type in columns:

            require_sql_identifier(name)

            is_pk = (
                primary_key
                and name.lower() == primary_key.lower()
            )

            nullability = " NOT NULL PRIMARY KEY" if is_pk else ""

            parts.append(f"{self._q(name)} {sql_type}{nullability}")

        with self.engine.begin() as connection:

            connection.execute(
                text(f"CREATE TABLE {self._qt(table)} ({', '.join(parts)})")
            )

    def insert_rows(self, table, rows) -> int:

        from sqlalchemy import text

        if not rows:
            return 0

        table = self._known_table(table)

        columns = self._known_columns(table, list(rows[0].keys()))

        sql = (
            f"INSERT INTO {self._qt(table)} "
            f"({', '.join(self._q(c) for c in columns)}) "
            f"VALUES ({', '.join(f':p{i}' for i in range(len(columns)))})"
        )

        params = [
            {f"p{i}": r.get(c) for i, c in enumerate(columns)}
            for r in rows
        ]

        with self.engine.begin() as connection:

            connection.execute(text(sql), params)

        return len(rows)

    def update_rows(self, table, rows, key_columns) -> int:

        from sqlalchemy import text

        if not rows:
            return 0

        table = self._known_table(table)

        keys = self._known_columns(table, key_columns)

        value_cols = [
            c for c in self._known_columns(table, list(rows[0].keys()))
            if c not in keys
        ]

        if not value_cols:
            return 0

        sets = ", ".join(
            f"{self._q(c)} = :v{i}" for i, c in enumerate(value_cols)
        )

        conditions = " AND ".join(
            f"{self._q(k)} = :k{i}" for i, k in enumerate(keys)
        )

        sql = f"UPDATE {self._qt(table)} SET {sets} WHERE {conditions}"

        changed = 0

        with self.engine.begin() as connection:

            for row in rows:

                params = {
                    f"v{i}": row.get(c) for i, c in enumerate(value_cols)
                }

                params.update(
                    {f"k{i}": row.get(k) for i, k in enumerate(keys)}
                )

                changed += connection.execute(text(sql), params).rowcount

        return changed

    def upsert_rows(self, table, rows, key_columns):

        from sqlalchemy import text

        if not rows:
            return (0, 0)

        table = self._known_table(table)

        keys = self._known_columns(table, key_columns)

        existing_sql = (
            f"SELECT 1 FROM {self._qt(table)} WHERE "
            + " AND ".join(f"{self._q(k)} = :k{i}" for i, k in enumerate(keys))
        )

        to_insert = []

        to_update = []

        with self.engine.connect() as connection:

            for row in rows:

                params = {f"k{i}": row.get(k) for i, k in enumerate(keys)}

                found = connection.execute(
                    text(existing_sql), params
                ).first()

                (to_update if found else to_insert).append(row)

        updated = self.update_rows(table, to_update, keys)

        inserted = self.insert_rows(table, to_insert)

        return (inserted, updated)

    def close(self):

        self.engine.dispose()
