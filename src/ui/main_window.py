"""
Main application window for Salesforce SQL Migration Tool.
"""

from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QListWidget,
    QSplitter,
    QMessageBox
)

from src.app.controller import ApplicationController


class MainWindow(QMainWindow):
    """
    Main window of the application.
    """

    def __init__(self):
        """
        Initialize the main application window.
        """

        super().__init__()

        self.controller = ApplicationController()

        self.setWindowTitle(
            "Salesforce SQL Migration Tool"
        )

        self.resize(
            1200,
            800
        )

        self.create_menu()

        self.create_central_widget()

    def create_menu(self):
        """
        Create the application menu bar.
        """

        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu(
            "File"
        )

        exit_action = file_menu.addAction(
            "Exit"
        )

        exit_action.triggered.connect(
            self.close
        )

        help_menu = menu_bar.addMenu(
            "Help"
        )

        about_action = help_menu.addAction(
            "About"
        )

        about_action.triggered.connect(
            self.show_about
        )

    def create_central_widget(self):
        """
        Create the main application workspace.
        """

        central_widget = QWidget()

        main_layout = QHBoxLayout()

        splitter = QSplitter()

        navigation_panel = self.create_navigation_panel()

        workspace_panel = self.create_workspace_panel()

        splitter.addWidget(
            navigation_panel
        )

        splitter.addWidget(
            workspace_panel
        )

        main_layout.addWidget(
            splitter
        )

        central_widget.setLayout(
            main_layout
        )

        self.setCentralWidget(
            central_widget
        )

    def create_navigation_panel(self):
        """
        Create the left explorer panel.
        """

        navigation = QListWidget()

        navigation.addItem(
            "SQL Server"
        )

        navigation.addItem(
            "Salesforce"
        )

        navigation.addItem(
            "Metadata Explorer"
        )

        navigation.addItem(
            "Migration Logs"
        )

        navigation.itemClicked.connect(
            self.navigation_clicked
        )

        return navigation

    def navigation_clicked(self, item):
        """
        Handle navigation item clicks.

        Parameters:
            item:
                Selected navigation item.
        """

        item_name = item.text()

        self.controller.handle_navigation_selection(
            item_name
        )

    def create_workspace_panel(self):
        """
        Create the main working area.
        """

        workspace = QWidget()

        layout = QVBoxLayout()

        label = QLabel(
            "Workspace"
        )

        layout.addWidget(
            label
        )

        workspace.setLayout(
            layout
        )

        return workspace

    def show_about(self):
        """
        Display application information.
        """

        QMessageBox.information(
            self,
            "About",
            "Salesforce SQL Migration Tool\nVersion 1.0"
        )