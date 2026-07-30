"""
Test complete ETL Pipeline.
"""


from pprint import pprint

from src.database.pipeline import ETLPipeline



def main():

    pipeline = ETLPipeline()


    pipeline.add_mapping(
        "CustomerID",
        "External_Id__c"
    )


    pipeline.add_mapping(
        "CompanyName",
        "Name"
    )


    pipeline.add_mapping(
        "Phone",
        "Phone"
    )


    results = pipeline.run(
        "Customers"
    )


    print()

    print("ETL Pipeline Results")

    print("--------------------")


    pprint(results)



if __name__ == "__main__":

    main()