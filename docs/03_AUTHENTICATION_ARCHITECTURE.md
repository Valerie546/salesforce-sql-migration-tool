# Salesforce SQL Migration Tool
# Authentication Architecture

## 1. Overview

The Salesforce SQL Migration Tool uses OAuth 2.0 authentication to securely connect users to Salesforce environments.

The authentication design follows Salesforce enterprise security principles:

- No username/password storage
- No hardcoded credentials
- OAuth-based authorization
- Token lifecycle management
- Support for both standard users and enterprise customers

---

# 2. Authentication Flow

The primary authentication flow is OAuth 2.0 Authorization Code Flow with PKCE.

Flow:

User
 |
 |
Salesforce SQL Migration Tool
 |
 |
Generate OAuth Authorization Request
 |
 |
Salesforce Login Page
 |
 |
User Authentication
 |
 |
Salesforce Authorization Server
 |
 |
Authorization Code Returned
 |
 |
Exchange Code For Access Token
 |
 |
Create Salesforce Session
 |
 |
API Access Enabled

---

# 3. OAuth Client Ownership Model

The application supports two authentication models.

---

# 3.1 Vendor Managed Connected App (Default)

This is the default commercial model.

The Salesforce SQL Migration Tool maintains its own Salesforce Connected App.

Architecture:

Customer User
  |
  |
Salesforce SQL Migration Tool
  |
  |
Vendor Managed Connected App
  |
  |
Salesforce OAuth Platform
  |
  |
Customer Salesforce Org

Benefits:

- Simple user onboarding
- No Salesforce administration required
- Similar experience to Salesforce Inspector
- Suitable for individual users and small teams


User Experience:

Download Tool
  ↓
Click Connect Salesforce
  ↓
Login with Salesforce
  ↓
Approve Access
  ↓
Connected

---

# 3.2 Customer Managed Connected App (Enterprise Mode)

Enterprise customers may require their own OAuth application.

Example customers:

- Banks
- Insurance companies
- Government institutions
- Regulated industries


Architecture:

Customer Salesforce Admin
      |
      |
Create Connected App
      |
      |
Provide Client ID
      |
      |
Salesforce SQL Migration Tool
      |
      |
Customer Salesforce Org

Benefits:

- Customer controls OAuth policies
- Customer controls permissions
- Customer controls security reviews
- Supports enterprise compliance requirements


Configuration:

Authentication Settings
OAuth Mode:
( ) Vendor Managed Application
( ) Customer Managed Connected App

---

# 4. OAuth Security Controls

The application implements:

## PKCE

Proof Key for Code Exchange.

Purpose:

- Prevent authorization code interception
- Protect desktop applications


## State Validation

Every authentication request generates a unique state value.

Purpose:

- Prevent CSRF attacks


## Token Security

Tokens are:

- Never stored in source code
- Stored securely locally
- Encrypted where possible
- Automatically refreshed


---

# 5. Supported Salesforce Environments

The authentication service supports:

## Production

https://login.salesforce.com


## Sandbox

https://test.salesforce.com


## Custom Domains

Example:

https://company.my.salesforce.com


---

# 6. Permission Requirements

The Connected App requires:

Access and manage your data (api)
Perform requests at any time (refresh_token)
Access unique user identifiers (openid)
Access basic information (profile,email)

---

# 7. Future Authentication Enhancements

Planned:

- Multi-org connection profiles
- Named connections
- OAuth token vault
- SSO support
- Enterprise identity provider integration
- Audit logging