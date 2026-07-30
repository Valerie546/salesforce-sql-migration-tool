"""
Enterprise Connection Manager.

Central manager for all external system connections.

Supported Connections:
- SQL Server
- Salesforce
"""


from src.connections.sql_connection import SQLConnection
from src.connections.salesforce_connection import SalesforceConnection



class ConnectionManager:
    """
    Controls creation, storage, and lifecycle
    of application connections.
    """


    def __init__(self):
        """
        Initialize connection manager.
        """

        self.sql_connection = None

        self.salesforce_connection = None



    # =====================================================
    # SQL SERVER CONNECTION
    # =====================================================


    def connect_sql(self) -> bool:
        """
        Create SQL Server connection.
        """

        self.sql_connection = SQLConnection()

        return self.sql_connection.connect()



    def get_sql_connection(self):
        """
        Return SQL connection object.
        """

        return self.sql_connection



    def get_sql_engine(self):
        """
        Return SQLAlchemy engine.
        """

        if self.sql_connection is None:

            raise RuntimeError(
                "SQL Server connection does not exist."
            )


        return self.sql_connection.get_engine()



    def is_sql_connected(self) -> bool:
        """
        Check SQL connection status.
        """

        return (
            self.sql_connection is not None
            and self.sql_connection.is_connected()
        )



    def disconnect_sql(self):
        """
        Close SQL connection.
        """

        if self.sql_connection:

            self.sql_connection.disconnect()

            self.sql_connection = None



    # =====================================================
    # SALESFORCE CONNECTION
    # =====================================================


    def connect_salesforce(
        self,
        access_token,
        instance_url,
        user_id=None
    ):
        """
        Create Salesforce connection.

        Parameters:
            access_token:
                Salesforce OAuth token

            instance_url:
                Salesforce org URL

            user_id:
                Salesforce user ID
        """


        self.salesforce_connection = (
            SalesforceConnection()
        )


        self.salesforce_connection.connect(
            access_token,
            instance_url,
            user_id
        )



    def get_salesforce_connection(self):
        """
        Return Salesforce connection.
        """

        return self.salesforce_connection



    def get_salesforce_session(self):
        """
        Return Salesforce session.
        """


        if self.salesforce_connection is None:

            raise RuntimeError(
                "Salesforce connection does not exist."
            )


        return (
            self.salesforce_connection.get_session()
        )



    def is_salesforce_connected(self) -> bool:
        """
        Check Salesforce connection status.
        """

        return (
            self.salesforce_connection is not None
            and self.salesforce_connection.is_connected()
        )



    def disconnect_salesforce(self):
        """
        Close Salesforce connection.
        """

        if self.salesforce_connection:

            self.salesforce_connection.disconnect()

            self.salesforce_connection = None



    # =====================================================
    # GENERAL CONNECTION MANAGEMENT
    # =====================================================


    def disconnect_all(self):
        """
        Disconnect every active connection.
        """

        self.disconnect_sql()

        self.disconnect_salesforce()