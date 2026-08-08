"""Salesforce Inspector / SQL Server workbench-style desktop interface."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QFormLayout, QFrame, QHBoxLayout, QLabel,
    QLineEdit, QMainWindow, QMessageBox, QPushButton, QSplitter, QTableWidget,
    QTableWidgetItem, QTabWidget, QTextEdit, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget)

from src.app.controller import ApplicationController


class MainWindow(QMainWindow):
    def __init__(self, startup_arguments=None):
        super().__init__(); self.controller = ApplicationController(); self.setWindowTitle("SQL Migration Tool"); self.resize(1360, 860)
        self.setStyleSheet("QMainWindow{background:#f5f7fb} QFrame{background:white;border:1px solid #e1e7f0;border-radius:10px} QPushButton{background:#0176d3;color:white;border:0;border-radius:6px;padding:9px 14px;font-weight:600} QPushButton:hover{background:#0b5cab} QLineEdit,QTextEdit,QComboBox{background:white;border:1px solid #cbd5e1;border-radius:5px;padding:6px} QTableWidget,QTreeWidget{background:white;border:1px solid #e1e7f0}")
        self._build(); self._restore_salesforce_status(); self._handle_callback(startup_arguments or [])

    def _build(self):
        root = QWidget(); layout = QVBoxLayout(root); layout.setContentsMargins(18, 18, 18, 18)
        title = QLabel("SQL Migration Tool"); title.setStyleSheet("font-size:26px;font-weight:700;color:#17233b")
        subtitle = QLabel("Explore local SQL Server and Salesforce, map fields, run controlled migrations, and retain per-row outcomes in SQL Server."); subtitle.setStyleSheet("color:#64748b")
        layout.addWidget(title); layout.addWidget(subtitle)
        self.tabs = QTabWidget(); self.tabs.addTab(self._sql_server_tab(), "SQL Server Explorer"); self.tabs.addTab(self._salesforce_tab(), "Salesforce Explorer"); self.tabs.addTab(self._migration_tab(), "Migration Studio"); self.tabs.addTab(self._logs_tab(), "Migration Logs")
        layout.addWidget(self.tabs); self.setCentralWidget(root)

    def _sql_server_tab(self):
        page = QWidget(); layout = QVBoxLayout(page); card = QFrame(); form = QFormLayout(card)
        self.sql_database = QLineEdit()
        form.addRow("Server", QLabel("localhost")); form.addRow("Driver", QLabel("ODBC Driver 18 for SQL Server")); form.addRow("Authentication", QLabel("Windows Authentication (trusted connection)")); form.addRow("Database", self.sql_database)
        connect = QPushButton("Connect SQL Server"); connect.clicked.connect(self._connect_sql_server); form.addRow(connect); layout.addWidget(card)
        split = QSplitter(); self.tables = QTreeWidget(); self.tables.setHeaderLabels(["SQL Server tables"]); self.tables.itemClicked.connect(self._preview_table); split.addWidget(self.tables)
        right = QWidget(); rlayout = QVBoxLayout(right); self.sql_editor = QTextEdit("SELECT TOP (200) * FROM dbo.your_table;"); run = QPushButton("Run SQL Server Query"); run.clicked.connect(lambda: self._run_query(self.sql_editor, self.sql_result, self.controller.sql_server.execute)); rlayout.addWidget(self.sql_editor); rlayout.addWidget(run); self.sql_result = QTableWidget(); rlayout.addWidget(self.sql_result); split.addWidget(right); split.setSizes([300, 800]); layout.addWidget(split); return page

    def _salesforce_tab(self):
        page = QWidget(); layout = QVBoxLayout(page); bar = QHBoxLayout(); self.sf_status = QLabel("Not connected"); login = QPushButton("Connect Salesforce"); login.clicked.connect(self._login); refresh = QPushButton("Refresh Objects"); refresh.clicked.connect(self._refresh_objects); bar.addWidget(self.sf_status); bar.addStretch(); bar.addWidget(login); bar.addWidget(refresh); layout.addLayout(bar)
        split = QSplitter(); self.sf_objects = QTreeWidget(); self.sf_objects.setHeaderLabels(["Salesforce objects"]); self.sf_objects.itemClicked.connect(self._describe_object); split.addWidget(self.sf_objects)
        right = QWidget(); rlayout = QVBoxLayout(right); self.soql = QTextEdit("SELECT Id, Name FROM Account LIMIT 50"); run = QPushButton("Run SOQL"); run.clicked.connect(lambda: self._run_query(self.soql, self.soql_result, self.controller.salesforce.query)); rlayout.addWidget(self.soql); rlayout.addWidget(run); self.soql_result = QTableWidget(); rlayout.addWidget(self.soql_result); split.addWidget(right); split.setSizes([300, 800]); layout.addWidget(split); return page

    def _migration_tab(self):
        page = QWidget(); layout = QVBoxLayout(page); form = QFormLayout(); self.source_query = QTextEdit("SELECT TOP (100) * FROM dbo.your_sql_server_table"); self.target_object = QComboBox(); self.target_object.addItem("Account", "Account"); self.target_object.currentIndexChanged.connect(self._refresh_mapping_for_selected_object); self.operation = QComboBox(); self.operation.addItems(["insert", "update", "upsert", "delete"]); self.operation.currentIndexChanged.connect(self._refresh_mapping_for_selected_object); self.source_id = QLineEdit(); self.external_id = QLineEdit(); load_objects = QPushButton("Load Salesforce Objects"); load_objects.clicked.connect(self._load_salesforce_objects); form.addRow("SQL Server source query", self.source_query); form.addRow("Salesforce object", self.target_object); form.addRow("", load_objects); form.addRow("Operation", self.operation); form.addRow("Source Salesforce Id field", self.source_id); form.addRow("Salesforce external-ID field", self.external_id); layout.addLayout(form)
        mapping_bar = QHBoxLayout(); mapping_bar.addWidget(QLabel("Field mappings (writable fields for the selected Salesforce object)")); load_fields = QPushButton("Load Field Lists"); load_fields.clicked.connect(self._load_field_lists); mapping_bar.addStretch(); mapping_bar.addWidget(load_fields); layout.addLayout(mapping_bar)
        self.mapping = QTableWidget(5, 2); self.mapping.setHorizontalHeaderLabels(["SQL Server source field", "Salesforce target field"]); layout.addWidget(self.mapping)
        run = QPushButton("Run Migration and Write Results to SQL Server"); run.clicked.connect(self._run_migration); layout.addWidget(run); self.migration_status = QLabel(); layout.addWidget(self.migration_status); layout.addStretch(); return page

    def _logs_tab(self):
        page = QWidget(); layout = QVBoxLayout(page); refresh = QPushButton("Refresh SQL Server Migration Logs"); refresh.clicked.connect(self._logs); layout.addWidget(refresh); self.log_result = QTableWidget(); layout.addWidget(self.log_result); return page

    def _connect_sql_server(self):
        try:
            self.controller.connect_sql_server(database=self.sql_database.text().strip())
            self.tables.clear()
            for table in self.controller.sql_server.list_tables(): self.tables.addTopLevelItem(QTreeWidgetItem([table]))
            self._info("SQL Server connected with Windows Authentication.")
        except Exception as error: self._error(error)

    def _preview_table(self, item):
        try:
            table = item.text(0)
            self._populate(self.sql_result, self.controller.sql_server.preview(table))
            self.sql_editor.setText(f"SELECT TOP (200) * FROM {table};")
            self.source_query.setText(f"SELECT TOP (100) * FROM {table};")
        except Exception as error: self._error(error)

    def _login(self):
        try: self.controller.login_to_salesforce(); self.sf_status.setText("Browser opened. Complete Salesforce sign-in, then return here and click Refresh Objects.")
        except Exception as error: self._error(error)

    def _refresh_objects(self):
        try:
            self.controller.reload_salesforce_session()
            self.sf_objects.clear()
            objects = self.controller.salesforce.objects()
            for item in objects: self.sf_objects.addTopLevelItem(QTreeWidgetItem([item["name"]]))
            self._set_salesforce_object_options(objects)
            self.sf_status.setText("Salesforce connected")
        except Exception as error: self._error(error)

    def _restore_salesforce_status(self):
        if self.controller.salesforce.connected():
            self.sf_status.setText("Salesforce connected")

    def _describe_object(self, item):
        try:
            fields = self.controller.salesforce.describe(item.text(0)).get("fields", [])
            self.soql.setText(f"SELECT {', '.join(field['name'] for field in fields[:8])} FROM {item.text(0)} LIMIT 50")
        except Exception as error: self._error(error)

    def _run_query(self, editor, table, action):
        try: self._populate(table, action(editor.toPlainText()))
        except Exception as error: self._error(error)

    def _load_field_lists(self):
        try:
            if "your_sql_server_table" in self.source_query.toPlainText().lower():
                raise ValueError("Select a table in SQL Server Explorer first, or replace the example query with a real table name.")
            source_fields = self.controller.sql_server.columns(self.source_query.toPlainText())
            object_name = self._target_object_name()
            if not object_name:
                raise ValueError("Select a Salesforce object.")
            target_fields = self.controller.salesforce.describe(object_name).get("fields", [])
            target_fields = self._mappable_fields(target_fields)
            if not target_fields:
                raise ValueError(f"No mappable fields were returned for Salesforce object {object_name}.")
            for row in range(self.mapping.rowCount()):
                source_box, target_box = QComboBox(), QComboBox()
                source_box.addItem("Select SQL Server field", "")
                target_box.addItem("Select Salesforce field", "")
                for field in source_fields:
                    source_box.addItem(field, field)
                for field in sorted(target_fields, key=lambda item: item.get("label", item["name"]).lower()):
                    name, label = field["name"], field.get("label", field["name"])
                    target_box.addItem(f"{label} — {name} [{field.get('type', 'unknown')}]", name)
                self.mapping.setCellWidget(row, 0, source_box)
                self.mapping.setCellWidget(row, 1, target_box)
            self.mapping.resizeColumnsToContents()
        except Exception as error: self._error(error)

    def _load_salesforce_objects(self):
        try:
            self.controller.reload_salesforce_session()
            objects = self.controller.salesforce.objects()
            self._set_salesforce_object_options(objects)
            self.sf_status.setText("Salesforce connected")
        except Exception as error: self._error(error)

    def _refresh_mapping_for_selected_object(self):
        """Refresh mapping fields when the target object or operation changes."""
        if not hasattr(self, "mapping") or not self.controller.sql_server.engine:
            return
        if "your_sql_server_table" in self.source_query.toPlainText().lower():
            return
        self._load_field_lists()

    def _set_salesforce_object_options(self, objects):
        current = self._target_object_name()
        self.target_object.blockSignals(True); self.target_object.clear()
        for item in objects:
            name, label = item["name"], item.get("label", item["name"])
            self.target_object.addItem(f"{name} ({label})", name)
        index = self.target_object.findData(current)
        self.target_object.setCurrentIndex(index if index >= 0 else 0)
        self.target_object.blockSignals(False)
        self._refresh_mapping_for_selected_object()

    def _target_object_name(self):
        return self.target_object.currentData() or ""

    def _mappable_fields(self, fields):
        operation = self.operation.currentText()
        if operation == "insert":
            return [field for field in fields if field.get("createable")]
        if operation in {"update", "upsert"}:
            return [field for field in fields if field.get("updateable") or field.get("createable")]
        return fields

    def _run_migration(self):
        mappings = {}
        for row in range(self.mapping.rowCount()):
            source, target = self._mapping_value(row, 0), self._mapping_value(row, 1)
            if source and target: mappings[source] = target
        try:
            result = self.controller.migration.run(self.source_query.toPlainText(), self._target_object_name(), mappings, self.operation.currentText(), self.source_id.text().strip() or None, self.external_id.text().strip() or None)
            self.migration_status.setText(f"Run {result['run_id']}: {result['succeeded']} succeeded, {result['failed']} failed; all outcomes are logged in sf_migration_log.")
        except Exception as error: self._error(error)

    def _logs(self):
        try: self._populate(self.log_result, self.controller.sql_server.logs())
        except Exception as error: self._error(error)

    def _mapping_value(self, row, column):
        widget = self.mapping.cellWidget(row, column)
        if isinstance(widget, QComboBox):
            return widget.currentData() or ""
        item = self.mapping.item(row, column)
        return item.text().strip() if item else ""

    def _populate(self, table, result):
        columns, rows = result["columns"], result["rows"]; table.setColumnCount(len(columns)); table.setRowCount(len(rows)); table.setHorizontalHeaderLabels(columns)
        for r, row in enumerate(rows):
            for c, value in enumerate(row): table.setItem(r, c, QTableWidgetItem("" if value is None else str(value)))
        table.resizeColumnsToContents()

    def _handle_callback(self, arguments):
        for argument in arguments:
            if argument.lower().startswith("salesforcesqltool://oauth/callback"):
                try: self.controller.handle_oauth_callback(argument); self.sf_status.setText("Salesforce connected")
                except Exception as error: self._error(error)
                break

    def _info(self, message): QMessageBox.information(self, "SQL Migration Tool", message)
    def _error(self, error): QMessageBox.critical(self, "SQL Migration Tool", str(error))
