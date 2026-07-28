"""
Application controller for Salesforce SQL Migration Tool.
"""

from src.app.services import ApplicationService


class ApplicationController:
    """
    Controls communication between UI and services.
    """

    def __init__(self):
        """
        Initialize controller.
        """

        self.service = ApplicationService()

    def handle_navigation_selection(self, item_name):
        """
        Handle navigation selection.
        """

        message = self.service.test_service()

        print(
            f"Selected: {item_name}"
        )

        print(
            message
        )