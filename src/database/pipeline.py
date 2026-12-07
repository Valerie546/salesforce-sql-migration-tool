"""
ETL Pipeline Service.

Coordinates extraction, mapping and transformation.

Legacy: superseded by src.migration.MigrationEngine (used by cli.py).
Kept for the desktop UI prototype.
"""


from src.database.extractor import DatabaseExtractor
from src.database.transformer import DatabaseTransformer
from src.database.mapping import FieldMappingService


class ETLPipeline:
    """
    Coordinates the database migration pipeline.
    """


    def __init__(self):
        """
        Initialize pipeline components.
        """

        self.extractor = DatabaseExtractor()

        self.transformer = DatabaseTransformer()

        self.mapping_service = FieldMappingService()



    def add_mapping(
        self,
        source_field,
        target_field
    ):
        """
        Add field mapping.
        """

        self.mapping_service.add_mapping(
            source_field,
            target_field
        )



    def run(
        self,
        table_name
    ):
        """
        Execute ETL pipeline.

        Parameters
        ----------
        table_name : str
            SQL Server table.

        Returns
        -------
        list
            Salesforce-ready records.
        """


        records = self.extractor.extract_table(
            table_name
        )


        mappings = self.mapping_service.get_mapping()


        transformed_records = self.transformer.transform_records(
            records,
            mappings
        )


        return transformed_records