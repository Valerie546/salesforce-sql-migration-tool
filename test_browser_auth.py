from src.salesforce.browser_auth import BrowserAuth
from src.salesforce.callback_server import CallbackServer



def main():

    print(
        """
Salesforce Browser Authentication
--------------------------------
"""
    )


    callback = CallbackServer()


    auth = BrowserAuth()


    session = auth.login(
        callback
    )


    print(
        "\nAuthentication Successful"
    )


    print(
        session.to_dict()
    )


    callback.stop()



if __name__ == "__main__":

    main()