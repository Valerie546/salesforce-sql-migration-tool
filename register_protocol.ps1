$protocol="salesforcesqltool"

$appPath="C:\Users\valde\OneDrive\Documents\SalesforceSQLTool\main.py"


New-Item `
-Path "HKCU:\Software\Classes\$protocol" `
-Force


Set-ItemProperty `
-Path "HKCU:\Software\Classes\$protocol" `
-Name "(Default)" `
-Value "URL:Salesforce SQL Tool Protocol"


Set-ItemProperty `
-Path "HKCU:\Software\Classes\$protocol" `
-Name "URL Protocol" `
-Value ""


New-Item `
-Path "HKCU:\Software\Classes\$protocol\shell\open\command" `
-Force


Set-ItemProperty `
-Path "HKCU:\Software\Classes\$protocol\shell\open\command" `
-Name "(Default)" `
-Value "python $appPath '%1'"