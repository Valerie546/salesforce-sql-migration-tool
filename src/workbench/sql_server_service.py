"""SQL Server connection, exploration, querying, and migration logging."""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal
from urllib.parse import quote_plus

from sqlalchemy import create_engine, inspect, text


class SQLServerService:
    """Own the active Windows-authenticated SQL Server workbench connection."""

    _identifier = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]*$")
    DRIVER = "ODBC Driver 18 for SQL Server"
    SERVER = "localhost"

    def __init__(self):
        self.engine = None

    def connect(self, database):
        if not database:
            raise ValueError("SQL Server database name is required.")
        connection = (
            f"DRIVER={{{self.DRIVER}}};SERVER={self.SERVER};DATABASE={database};"
            "Trusted_Connection=yes;TrustServerCertificate=yes"
        )
        engine = create_engine(
            f"mssql+pyodbc:///?odbc_connect={quote_plus(connection)}",
            pool_pre_ping=True,
            future=True,
        )
        with engine.connect() as sql_connection:
            sql_connection.execute(text("SELECT 1"))
        self.disconnect()
        self.engine = engine

    def disconnect(self):
        if self.engine:
            self.engine.dispose()
        self.engine = None

    def list_tables(self):
        inspector = inspect(self._engine())
        return [
            f"{schema}.{table}" if schema else table
            for schema in inspector.get_schema_names()
            for table in inspector.get_table_names(schema=schema)
        ]

    def list_columns(self, table):
        schema, name = self._split_table(table)
        return inspect(self._engine()).get_columns(name, schema=schema)

    def preview(self, table, limit=200):
        schema, name = self._split_table(table)
        safe_table = f"[{schema}].[{name}]" if schema else f"[{name}]"
        return self.execute(f"SELECT TOP ({max(1, min(int(limit), 5000))}) * FROM {safe_table}")

    def execute(self, query):
        if not query or not query.strip():
            raise ValueError("Enter a SQL Server query.")
        with self._engine().begin() as connection:
            result = connection.execute(text(query))
            if not result.returns_rows:
                return {"columns": [], "rows": [], "row_count": result.rowcount}
            columns = list(result.keys())
            rows = [[self._value(value) for value in row] for row in result.fetchall()]
        return {"columns": columns, "rows": rows, "row_count": len(rows)}

    def records(self, query):
        with self._engine().connect() as connection:
            result = connection.execute(text(query))
            if not result.returns_rows:
                raise ValueError("The migration source query must return rows.")
            return [dict(row._mapping) for row in result]

    def columns(self, query):
        """Return the output column names for a migration source query."""
        if not query or not query.strip():
            raise ValueError("Enter a SQL Server source query.")
        with self._engine().connect() as connection:
            result = connection.execute(text(query))
            if not result.returns_rows:
                raise ValueError("The migration source query must return columns.")
            return list(result.keys())

    def ensure_log_table(self):
        statement = """
        IF OBJECT_ID(N'dbo.sf_migration_log', N'U') IS NULL
        BEGIN
            CREATE TABLE dbo.sf_migration_log (
                id BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
                run_id UNIQUEIDENTIFIER NOT NULL,
                source_reference NVARCHAR(255) NULL,
                target_object NVARCHAR(80) NOT NULL,
                operation NVARCHAR(16) NOT NULL,
                status NVARCHAR(16) NOT NULL,
                salesforce_id NVARCHAR(18) NULL,
                error_code NVARCHAR(100) NULL,
                error_message NVARCHAR(MAX) NULL,
                payload_json NVARCHAR(MAX) NULL,
                created_at DATETIME2 NOT NULL CONSTRAINT DF_sf_migration_log_created_at DEFAULT SYSUTCDATETIME()
            );
            CREATE INDEX IX_sf_migration_log_run ON dbo.sf_migration_log (run_id);
            CREATE INDEX IX_sf_migration_log_status ON dbo.sf_migration_log (status);
        END
        """
        with self._engine().begin() as connection:
            connection.execute(text(statement))

    def log(self, entries):
        if not entries:
            return
        self.ensure_log_table()
        statement = text("""INSERT INTO dbo.sf_migration_log
            (run_id,source_reference,target_object,operation,status,salesforce_id,error_code,error_message,payload_json)
            VALUES (:run_id,:source_reference,:target_object,:operation,:status,:salesforce_id,:error_code,:error_message,:payload_json)""")
        with self._engine().begin() as connection:
            connection.execute(statement, entries)

    def logs(self):
        with self._engine().connect() as connection:
            log_exists = connection.execute(
                text("SELECT OBJECT_ID(N'dbo.sf_migration_log', N'U')")
            ).scalar()
        if not log_exists:
            return {
                "columns": ["created_at", "run_id", "source_reference", "target_object", "operation", "status", "salesforce_id", "error_code", "error_message"],
                "rows": [],
                "row_count": 0,
            }
        return self.execute("""SELECT TOP (500) created_at,run_id,source_reference,target_object,operation,status,salesforce_id,error_code,error_message
            FROM dbo.sf_migration_log ORDER BY id DESC""")

    def _engine(self):
        if self.engine is None:
            raise RuntimeError("Connect to SQL Server first.")
        return self.engine

    def _split_table(self, value):
        parts = value.split(".", 1)
        if len(parts) == 2:
            schema, name = parts
        else:
            schema, name = "dbo", parts[0]
        if not self._identifier.fullmatch(schema) or not self._identifier.fullmatch(name):
            raise ValueError("Invalid SQL Server table name.")
        return schema, name

    @staticmethod
    def _value(value):
        return str(value) if isinstance(value, (date, datetime, Decimal)) else value
