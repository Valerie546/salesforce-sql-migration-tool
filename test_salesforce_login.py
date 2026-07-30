from src.salesforce.login import SalesforceLogin



def main():

    login = SalesforceLogin()

    session = login.login()


    print()

    print("Session Details")
    print("----------------")

    print(
        session.to_dict()
    )


if __name__ == "__main__":

    main()