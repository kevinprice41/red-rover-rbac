# Config

`Settings` in `src/redrover_rbac/config.py` loads from environment variables and an optional `.env` file. Extra keys are ignored. Field names populate by alias.

| Setting | Env | Default | Read by |
| --- | --- | --- | --- |
| `environment_id` | `ENVIRONMENT_ID` | `local` | Declared. No run-path read |
| `issuer_url` | `ISSUER_URL` | empty | JWT decode, issuer claim check, default JWKS URL |
| `jwks_url` | `JWKS_URL` | empty | JWKS client. Empty uses `{issuer}/protocol/openid-connect/certs` |
| `audience` | `TOKEN_AUDIENCE` | `rbac` | JWT audience. Verification is on when non-empty |
| `require_auth` | `REQUIRE_AUTH` | `false` | `authenticate`, admin gate, other-subject access check |
| `store_backend` | `STORE_BACKEND` | `memory` | `open_store` |
| `clickhouse_host` | `CLICKHOUSE_HOST` | empty | ClickHouse client. Empty host keeps the memory store |
| `clickhouse_port` | `CLICKHOUSE_PORT` | `8123` | ClickHouse client |
| `clickhouse_user` | `CLICKHOUSE_USER` | `rbac_writer` | ClickHouse client |
| `clickhouse_password` | `CLICKHOUSE_PASSWORD` | empty | ClickHouse client |
| `bootstrap_admins` | `RBAC_BOOTSTRAP_ADMINS` | empty | `admin_subjects()` for the admin gate |
| `listen_host` | `LISTEN_HOST` | `0.0.0.0` | uvicorn bind |
| `listen_port` | `LISTEN_PORT` | `8080` | uvicorn bind |

`admin_subjects()` splits `bootstrap_admins` on commas and strips whitespace.

## Source defaults

A source process with no env uses memory store, auth off, empty issuer, listen `0.0.0.0:8080`, and seed groups and roles with no users.

`open_store` uses ClickHouse only when backend is `clickhouse` and host is set.

## Cluster profile

`deploy/kustomize/base/deployment.yaml` sets:

| Env | Value |
| --- | --- |
| `REQUIRE_AUTH` | `true` |
| `ISSUER_URL` | ConfigMap `rbac` key `issuerUrl` |
| `JWKS_URL` | ConfigMap `rbac` key `jwksUrl` |
| `TOKEN_AUDIENCE` | `rbac` |
| `STORE_BACKEND` | `clickhouse` |
| `CLICKHOUSE_HOST` | ConfigMap `rbac` key `clickhouseHost` |
| `CLICKHOUSE_USER` | `rbac_writer` |
| `CLICKHOUSE_PASSWORD` | Secret `clickhouse-users` key `rbac_writer` |
| `RBAC_BOOTSTRAP_ADMINS` | ConfigMap `rbac` key `bootstrapAdmins` |

ConfigMap `rbac` currently contains:

| Key | Value |
| --- | --- |
| `issuerUrl` | `https://auth.REPLACE_WITH_ENVIRONMENT_DOMAIN/realms/red-rover` |
| `jwksUrl` | `http://keycloak.identity.svc:8080/realms/red-rover/protocol/openid-connect/certs` |
| `clickhouseHost` | `clickhouse-data.data.svc.cluster.local` |
| `bootstrapAdmins` | `user-187` |

The Deployment does not set `ENVIRONMENT_ID`, `CLICKHOUSE_PORT`, `LISTEN_HOST`, or `LISTEN_PORT`. The image sets `LISTEN_HOST=0.0.0.0` and `LISTEN_PORT=8080`. ClickHouse port uses the settings default `8123`.
