"""
Salesforce OAuth Callback Server.

Creates a temporary local HTTP server
to receive Salesforce authorization responses.
"""


from http.server import HTTPServer, BaseHTTPRequestHandler
import socket


class OAuthCallbackHandler(BaseHTTPRequestHandler):
    """
    Handles Salesforce OAuth redirect.
    """


    authorization_code = None



    def do_GET(self):

        if "code=" in self.path:

            code = (
                self.path
                .split("code=")[1]
                .split("&")[0]
            )


            OAuthCallbackHandler.authorization_code = code


            self.send_response(200)

            self.send_header(
                "Content-type",
                "text/html"
            )

            self.end_headers()


            self.wfile.write(
                b"""
                <html>
                    <body>
                        <h2>
                        Salesforce authentication successful.
                        </h2>

                        <p>
                        You can close this window.
                        </p>
                    </body>
                </html>
                """
            )


        else:

            self.send_response(400)

            self.end_headers()



    def log_message(
        self,
        format,
        *args
    ):
        """
        Disable default HTTP logs.
        """

        return





class CallbackServer:
    """
    Local OAuth callback server.
    """


    def __init__(
        self,
        host="localhost"
    ):

        self.host = host

        self.port = self._find_available_port()

        self.server = HTTPServer(
            (
                self.host,
                self.port
            ),
            OAuthCallbackHandler
        )



    def _find_available_port(self):
        """
        Find free localhost port automatically.
        """


        with socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM
        ) as sock:

            sock.bind(
                (
                    self.host,
                    0
                )
            )

            return sock.getsockname()[1]



    def start(self):
        """
        Start callback listener.

        Returns:
            redirect URI
        """


        print()

        print(
            "OAuth Callback Server"
        )

        print(
            "---------------------"
        )

        print(
            f"Listening on port: {self.port}"
        )


        return self.get_redirect_uri()



    def get_redirect_uri(self):
        """
        Return Salesforce OAuth redirect URL.
        """

        return (
            f"http://{self.host}:{self.port}/callback"
        )



    def wait_for_code(self):
        """
        Wait for Salesforce authorization code.
        """


        print()

        print(
            "Waiting for authorization..."
        )


        while (
            OAuthCallbackHandler.authorization_code
            is None
        ):

            self.server.handle_request()


        return (
            OAuthCallbackHandler.authorization_code
        )



    def stop(self):
        """
        Shutdown server.
        """

        self.server.server_close()


        OAuthCallbackHandler.authorization_code = None