# Auth

`authenticate(settings, authorization)` in `src/redrover_rbac/auth.py` returns a `Caller` with `subject` and optional `token`.

1. If `REQUIRE_AUTH` is false, return caller `subject=local`.
2. If the header is missing or does not start with `bearer ` (case-insensitive), raise `AuthError(401, "missing bearer token")`.
3. Decode the token.
4. If `ISSUER_URL` is set and the `iss` claim, with a trailing slash stripped, is not equal to the issuer with a trailing slash stripped, raise `AuthError(401, "issuer mismatch")`.
5. Return `Caller` with `subject` from `sub`, or `unknown` when `sub` is missing.

HTTP maps `AuthError` to `HTTPException(exc.status, exc.message)`.

## Token decode

`_decode` requires `ISSUER_URL`. An empty issuer raises `AuthError(401, "issuer is required")`.

JWKS URL is `JWKS_URL` when set, otherwise `{issuer}/protocol/openid-connect/certs` after stripping a trailing slash from the issuer.

Decode uses `PyJWKClient`, RS256, audience `TOKEN_AUDIENCE` (default `rbac`), and issuer equal to `ISSUER_URL` with a trailing slash stripped. Audience verification is on when audience is non-empty.

`jwt` exceptions from key fetch or decode are not wrapped in `AuthError`.

```mermaid
flowchart TD
  Header["Authorization header"]
  Off{"REQUIRE_AUTH"}
  Local["Caller subject local"]
  Bearer{"bearer prefix"}
  Missing["401 missing bearer token"]
  Decode["JWKS RS256 decode"]
  Iss{"iss matches ISSUER_URL"}
  Mismatch["401 issuer mismatch"]
  Caller["Caller subject from sub"]

  Header --> Off
  Off -->|false| Local
  Off -->|true| Bearer
  Bearer -->|no| Missing
  Bearer -->|yes| Decode
  Decode --> Iss
  Iss -->|no| Mismatch
  Iss -->|yes| Caller
```

## Admin gate

`require_admin` in `src/redrover_rbac/http.py`:

1. Authenticate the caller.
2. If `REQUIRE_AUTH` is false, return the caller.
3. Resolve the caller subject.
4. Allow when `admin` is in the resolved actions.
5. Allow when the store has no admin user and the caller subject is in `RBAC_BOOTSTRAP_ADMINS`.
6. Otherwise raise 403 `admin action required`.

`Settings.admin_subjects()` splits `RBAC_BOOTSTRAP_ADMINS` on commas and drops empty items.

`store.has_admin()` is true when any stored user resolves with `admin` in actions. `ROL-operator` includes `admin`.

Bootstrap applies only while `has_admin()` is false. After the first operator user exists, bootstrap subjects need `admin` from the catalog like any other caller.

The cluster ConfigMap sets `bootstrapAdmins: user-187`. The Deployment maps that key to `RBAC_BOOTSTRAP_ADMINS`.

## Other-subject access

`GET /v1/subjects/{sub}/access` uses a separate check. With auth on, a caller whose subject is neither `sub` nor `local` must resolve with `admin`. Bootstrap membership is unused on this route.

## Cluster and local

The Deployment sets `REQUIRE_AUTH=true`, `ISSUER_URL` from ConfigMap `issuerUrl`, `JWKS_URL` from ConfigMap `jwksUrl`, and `TOKEN_AUDIENCE=rbac`.

Source defaults are `REQUIRE_AUTH=false` and an empty issuer. Tests that need a 401 set `require_auth=True` and an issuer URL. The non-admin PUT test replaces `authenticate` with a stub that returns `user-184`.
