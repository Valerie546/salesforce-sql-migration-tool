from src.salesforce.metadata import SalesforceMetadataService, field_from_describe, sql_type_for


def test_field_and_types(client):
    svc = SalesforceMetadataService(client)
    assert svc.object_exists("Account")
    assert not svc.object_exists("Nope__c")
    f = svc.get_field("Account", "AnnualRevenue")
    assert sql_type_for(f, "mssql").startswith("DECIMAL")
    assert sql_type_for(svc.get_field("Account", "Active__c"), "mssql") == "BIT"
    assert sql_type_for(svc.get_field("Account", "Name"), "mssql").startswith("NVARCHAR")


def test_required_and_external(client):
    svc = SalesforceMetadataService(client)
    assert [f.name for f in svc.required_fields("Account")] == ["Name"]
    assert [f.name for f in svc.external_id_fields("Account")] == ["Id", "Legacy_Id__c"]


def test_decimal_precision_never_below_scale():
    f = field_from_describe({"name": "X", "type": "double", "precision": 1, "scale": 2})
    assert "DECIMAL(3,2)" in sql_type_for(f, "mssql").replace(" ", "")
