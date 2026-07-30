"""
Database Transformation Service.

Transforms SQL Server records into Salesforce-compatible records.
"""


class DatabaseTransformer:
    """
    Transforms extracted SQL Server records.
    """

    def transform_records(
        self,
        records: list[dict],
        field_mapping: dict
    ) -> list[dict]:
        """
        Transform SQL Server records into Salesforce records.

        Parameters
        ----------
        records : list[dict]
            Records extracted from SQL Server.

        field_mapping : dict
            Mapping between SQL fields and Salesforce fields.

        Returns
        -------
        list[dict]
            Transformed Salesforce records.
        """

        transformed_records = []

        for record in records:

            transformed_record = {}

            for sql_field, salesforce_field in field_mapping.items():

                transformed_record[salesforce_field] = record.get(
                    sql_field
                )

            transformed_records.append(
                transformed_record
            )

        return transformed_records