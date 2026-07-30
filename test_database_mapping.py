"""
Test Field Mapping Service.
"""

from src.database.mapping import FieldMappingService


def main():
    """
    Test field mapping operations.
    """

    mapping_service = FieldMappingService()


    mapping_service.add_mapping(
        "CustomerID",
        "External_Id__c"
    )


    mapping_service.add_mapping(
        "CompanyName",
        "Name"
    )


    mapping_service.add_mapping(
        "Phone",
        "Phone"
    )


    mappings = mapping_service.get_mapping()


    print()

    print("Current Field Mapping")

    print("--------------------")


    for source, target in mappings.items():

        print(
            f"{source}  --->  {target}"
        )


if __name__ == "__main__":

    main()