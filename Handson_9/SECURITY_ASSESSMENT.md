# Security Assessment

## Baseline (Hands-on 7)

| Area | Classification | Evidence |
| --- | --- | --- |
| Authentication | Confirmed issue | Inventory and analytics routes have no login requirement. |
| Authorization | Confirmed issue | Device registration and status updates have no role checks. |
| Validation | Requires review | Pydantic checks field lengths, but device status and IP formats are not constrained. |
| SQL queries | Already protected | SQLAlchemy expressions bind values rather than interpolating user input into SQL. |
| XSS | Already protected | React renders device values as text, without unsafe HTML rendering. |
| Error handling | Already protected | Unexpected exceptions return a generic 500 response. |
| Secrets | Requires review | No authentication signing secret exists yet; future secrets must remain local. |
| Logging | Requires review | Tracing masks selected top-level sensitive keys; nested fields still need care. |
| CORS | Requires review | No explicit cross-origin policy is configured. |

## Hands-on 9 Controls

- Argon2 hashes, generic login failures, dummy verification for unknown users, expiring HS256 tokens with required claims, and active-user checks protect authentication.
- Database-backed role checks protect reads and admin-only writes. The simulated probe is read-only. Automated isolated tests cover administrator and viewer behavior.
- Device write validation rejects invalid status and IP values. Validation responses omit submitted input; React renders values as text and SQLAlchemy uses parameterized queries.
- CORS allows only `http://localhost:5173` and `http://127.0.0.1:5173` with required methods and headers. Responses include `nosniff`, `DENY`, and `strict-origin-when-cross-origin` headers.
- Unexpected errors are generic. Request tracing logs no request bodies or authorization headers; the existing redactor covers selected top-level sensitive keys, not arbitrary nested fields.
- The local signing secret is generated into an ignored file when not supplied through the environment. `.env`, databases, backups, dependencies, and tokens are excluded from source control.
- JWTs and profiles are held in memory only. Logout aborts outstanding dashboard requests and clears the in-memory session; refresh requires login.

## Remaining Risks

Local development uses HTTP. There is no MFA, token revocation, refresh token, password reset, or production login rate limiting. A stolen token remains valid until expiry unless its user is deactivated or deleted. Production deployment requires HTTPS, managed secrets, appropriate origin configuration, and a separate security review. Login, role controls, logout, refresh, and mobile layout were browser-tested with temporary accounts and a separate test database. Verification of the persistent demo accounts requires the learner to configure local passwords first.