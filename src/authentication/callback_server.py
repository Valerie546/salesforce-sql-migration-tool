"""
Salesforce SQL Migration Tool

Module:
    callback_server.py

Purpose:
    Receives Windows protocol OAuth callback.

Callback:
    salesforcesqltool://oauth/callback
"""


from __future__ import annotations


import threading
import time



class CallbackServer:
    """
    Handles OAuth callback reception.

    The Windows URL protocol launches
    the application with the callback URL.
    """



    _callback_url = None



    def start(self):

        print(
            "Callback listener started."
        )



    def receive(
        self,
        url: str
    ):

        print(
            "OAuth callback received:"
        )


        print(
            url
        )


        CallbackServer._callback_url = url



    def wait(
        self
    ):


        timeout = 120


        elapsed = 0



        while (
            CallbackServer._callback_url
            is None
        ):


            time.sleep(1)


            elapsed += 1


            if elapsed > timeout:

                raise TimeoutError(
                    "Salesforce OAuth callback timeout."
                )



        return (
            CallbackServer._callback_url
        )