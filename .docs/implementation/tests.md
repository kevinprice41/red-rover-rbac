# Tests

Pytest suite under `tests/`. `pythonpath` is `src` and `.`. Current run: **13 passed**.

`tests/fixtures.py` builds `review_store()` from `SEED` plus `REVIEW_USERS`. The shipped seed itself has no users.

## Coverage

| File | Tests | What they prove |
| --- | --- | --- |
| `test_evaluate.py` | 8 | Unknown subject is empty. Shipped seed has no users. Alex reads requirements and is denied architecture and write. Blair reads architecture and is denied requirements. Casey writes requirements and is denied architecture write. Nested deny hides architecture. Collection grants cover parent document labels. A longer grant reopens only the named nested label |
| `test_http.py` | 5 | Health and ready. Alex resolve includes `read` and the requirements grant. Evaluate denies Alex architecture. Missing token on evaluate and access is 401. Non-admin `PUT /v1/groups` is 403 |

HTTP tests that resolve or evaluate Alex use `require_auth=False` and `review_store()`. The 401 test sets `require_auth=True` and an issuer URL. The admin refusal test stubs `authenticate` to return `user-184`.

## Gaps

The suite does not cover:

- ClickHouse store reload or `ALTER TABLE ... DELETE` on PUT
- JWT verify against a live JWKS
- Bootstrap admin allow and the transition after the first admin user exists
- Other-subject `/access` 403
- `PUT /v1/users` creating a user
- `GET /v1/grants`
- `/readyz` 503
- Evaluate of a caller subject other than the token subject

## Current check results

```text
ruff check src tests scripts
  All checks passed!

pytest -q
  13 passed, 1 warning

python3 scripts/check-manifests.py
  parsed 5 manifests
```

The pytest warning is Starlette `TestClient` deprecation for `httpx`.
