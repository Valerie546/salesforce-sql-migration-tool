"""
Salesforce Session Token Storage.

Stores authenticated Salesforce sessions locally.
"""


import json

from pathlib import Path



class TokenManager:


    def __init__(
        self,
        file_path
    ):

        self.file_path = Path(
            file_path
        )



    def save(
        self,
        session
    ):

        self.file_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )


        with open(
            self.file_path,
            "w"
        ) as file:

            json.dump(
                session.to_dict(),
                file,
                indent=4
            )



    def load(self):

        if not self.file_path.exists():

            return None


        with open(
            self.file_path,
            "r"
        ) as file:

            return json.load(file)



    def clear(self):

        if self.file_path.exists():

            self.file_path.unlink()