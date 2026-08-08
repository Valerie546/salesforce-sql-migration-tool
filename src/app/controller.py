"""Application facade for the desktop workbench."""

from src.authentication.auth_service import AuthService
from src.workbench.sql_server_service import SQLServerService
from src.workbench.salesforce_service import SalesforceService
from src.workbench.migration_service import MigrationService


class ApplicationController:
    def __init__(self):
        self.authentication_service = AuthService()
        self.sql_server = SQLServerService()
        self.salesforce = SalesforceService()
        self.migration = MigrationService(self.sql_server, self.salesforce)

    def login_to_salesforce(self): return self.authentication_service.login()
    def reload_salesforce_session(self):
        """Reload tokens written by the OAuth callback process."""
        self.salesforce = SalesforceService()
        self.migration = MigrationService(self.sql_server, self.salesforce)
        return self.salesforce.connected()
    def handle_oauth_callback(self, url):
        status = self.authentication_service.complete_callback(url)
        # The callback is handled by a new Windows-launched process. Recreate
        # the API facade so it reads the session just persisted to disk.
        self.reload_salesforce_session()
        return status
    def connect_sql_server(self, database): return self.sql_server.connect(database)
