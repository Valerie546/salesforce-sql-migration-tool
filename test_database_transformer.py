"""
Test the Database Transformation Service.
"""

from pprint import pprint

from src.database.transformer import DatabaseTransformer


def main():
    """
    Test transforming SQL Server records into Salesforce records.
    """

    sql_records = [
        {
            "CustomerID": 1001,
            "CompanyName": "ABC Manufacturing Ltd",
            "Phone": "0241234567",
            "Website": "www.abc.com",
            "AnnualRevenue": 2500000
        },
        {
            "CustomerID": 1002,
            "CompanyName": "XYZ Bank",
            "Phone": "0559876543",
            "Website": "www.xyzbank.com",
            "AnnualRevenue": 50000000
        }
    ]

    field_mapping = {
        "CustomerID": "External_Id__c",
        "CompanyName": "Name",
        "Phone": "Phone",
        "Website": "Website",
        "AnnualRevenue": "AnnualRevenue"
    }

    transformer = DatabaseTransformer()

    transformed_records = transformer.transform_records(
        sql_records,
        field_mapping
    )

    print()

    print("Salesforce Records")

    print("------------------")

    pprint(transformed_records)


if __name__ == "__main__":
    main()