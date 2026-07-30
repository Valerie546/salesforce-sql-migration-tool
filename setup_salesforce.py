"""
Launch Salesforce setup wizard.
"""


from src.salesforce.setup_wizard import SalesforceSetupWizard



def main():

    wizard = SalesforceSetupWizard()

    wizard.run()



if __name__ == "__main__":

    main()