# Security Evaluation — Results

**Result: 7/7 checks passed** — PASS

| # | Check | Description | Expected | Evidence | Result |
|---|-------|-------------|----------|----------|--------|
| 1 | Unauthenticated access | GET /api/v1/documents with no Authorization header | 401 | HTTP 401 | PASS |
| 2 | Admin-only endpoint | Regular (non-admin) user requests GET /api/v1/users/ | 403 | HTTP 403 | PASS |
| 3 | System admin isolation | An admin whose company is NOT 'System' attempts PATCH /api/v1/users/{id}/role | 403 | HTTP 403 | PASS |
| 4 | Company data isolation | Company A user requests Company B's document by ID | 403 or 404 | HTTP 404 | PASS |
| 5 | Rate limiting | 6 failed logins from the same IP in a row | 429 once the per-IP failed-attempt threshold is exceeded | Blocked (HTTP 429) at attempt 5/6 | PASS |
| 6 | Rate limiting (unknown account) | 6 failed logins from the same IP for an email address that does not exist | 429 — the per-IP threshold applies regardless of whether the account exists | Unknown address blocked (HTTP 429) at attempt 6/6 | PASS |
| 7 | Password hashing | Direct DB read: user.password_hash must be a bcrypt hash, never the plaintext password | bcrypt hash ($2a$/$2b$/$2y$ prefix) | Stored value starts with '$2b$...' (bcrypt_format=True, stored_as_plaintext=False) | PASS |
