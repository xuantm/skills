# Security and Compliance Checklist

For auth, authorization, data protection, and compliance. Document boundaries and
sources; never capture secret values.

## Inspect
- auth middleware/filter/guard setup; OAuth/OIDC/JWT/session/cookie config;
- permission/role/scope checks; secret/config loading; CORS/CSRF settings;
- encryption/key-management references; audit logging; PII handling/masking;
- file upload/download rules; external-integration credentials (names only).

## Authentication context
Capture: login flow; token/session issuance; refresh/logout behavior; cookie
flags/token storage; frontend auth interceptor/guard; backend validation
middleware; external IdP config **source** (no secret values).

## Authorization context
| Permission/Role/Scope | Enforced at | Applies to | Source |
|---|---|---|---|

## Secret-handling rules
- Never copy real secrets into context. Use env-var **names** only.
- Unknown source → `⚠️ Verify`.
- Document a secret-manager **path pattern** only if it is not itself sensitive.
- Never include certificates, private keys, or tokens.

## Compliance / audit context
Capture: audit event/entity/table names; actor/user tracking; approval workflow;
PII fields and masking rules; retention/deletion policy; sensitive-log rules.

## Threat-model template
| Asset | Entry point | Trust boundary | Risk | Existing control | Gap |
|---|---|---|---|---|---|
