"""
Test reading configuration.
"""

from config.settings import Config


def main():
    config = Config()

    print("Driver        :", config.sql_driver)
    print("Server        :", config.sql_server)
    print("Database      :", config.database_name)
    print("Authentication:", config.authentication)


if __name__ == "__main__":
    main()