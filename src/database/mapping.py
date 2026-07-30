"""
Field Mapping Service.

Manages SQL Server to Salesforce field mappings.
"""


class FieldMappingService:
    """
    Handles creation and retrieval of field mappings.
    """

    def __init__(self):
        """
        Initialize the mapping storage.
        """

        self.mappings = {}

    def add_mapping(
        self,
        source_field: str,
        target_field: str
    ) -> None:
        """
        Add a field mapping.

        Parameters
        ----------
        source_field : str
            SQL Server field name.

        target_field : str
            Salesforce field name.
        """

        self.mappings[source_field] = target_field


    def get_mapping(self) -> dict:
        """
        Return current mappings.

        Returns
        -------
        dict
            Field mappings.
        """

        return self.mappings


    def remove_mapping(
        self,
        source_field: str
    ) -> None:
        """
        Remove a field mapping.

        Parameters
        ----------
        source_field : str
            Field to remove.
        """

        if source_field in self.mappings:

            del self.mappings[source_field]