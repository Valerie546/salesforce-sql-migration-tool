"""
Windows OAuth Callback Listener

Receives:

salesforcesqltool://oauth/callback
"""


import threading


class OAuthCallbackListener:


    def __init__(self):

        self.event = threading.Event()

        self.callback_url = None



    def start(self):

        print(
            "OAuth callback listener ready"
        )



    def receive(
        self,
        url
    ):

        print(
            "OAuth callback received:"
        )

        print(
            url
        )


        self.callback_url = url


        self.event.set()



    def wait(
        self
    ):

        self.event.wait(
            timeout=300
        )


        return self.callback_url