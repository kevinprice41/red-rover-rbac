# RBAC implementation

Current state of `red-rover-rbac`, taken from source, schema, tests, and deploy manifests in this working tree. Prior design documents were not used as the source of truth.

The service stores the grant catalog, resolves a Keycloak subject into effective grants, denies, and actions, and evaluates a resource. One image starts one process: `red-rover-rbac`. Listen address is `LISTEN_HOST:LISTEN_PORT` (default `0.0.0.0:8080`).

This repository owns the process image, the HTTP contract, the evaluation rule, the ClickHouse schema file, and the Kubernetes base manifests. Cluster GitOps and the laptop profile live in companion repositories.

## Pages

| Page | Contents |
| --- | --- |
| [http.md](http.md) | Process entry, every HTTP route, status code, and auth requirement |
| [auth.md](auth.md) | JWT verification, caller subject, admin gate, and bootstrap admins |
| [evaluate.md](evaluate.md) | Longest grant and deny, `grant_for` parent labels, deny by default |
| [store.md](store.md) | Memory store, ClickHouse store, resolve, and PUT mutations |
| [seed.md](seed.md) | Shipped groups and roles. Users are created through the admin API |
| [config.md](config.md) | Every setting, default, and whether the run path reads it |
| [deploy.md](deploy.md) | Image, Kubernetes base, probes, and schema apply |
| [tests.md](tests.md) | What the pytest suite covers and the current check results |

## Logical breakdown

| Path | What it is |
| --- | --- |
| `src/redrover_rbac/` | CLI, settings, JWT auth, HTTP API, evaluation, stores, and seed |
| `schema/clickhouse.sql` | Database `rbac`, nine MergeTree tables, role and group inserts |
| `deploy/docker/Dockerfile` | `python:3.12-slim` image. Command `red-rover-rbac` |
| `deploy/kustomize/base/` | ServiceAccount, ConfigMap, Deployment, Service in namespace `foundations` |
| `tests/` | Pytest suite. Current run: 13 passed |
| `scripts/check-manifests.py` | Parses the five base YAML files and checks required keys |

`open_store()` returns `ClickHouseStore` when `STORE_BACKEND=clickhouse` and `CLICKHOUSE_HOST` is set. Otherwise it returns `MemoryStore` loaded from `SEED`.

## How it works

Keycloak authenticates. The JWT proves `sub`. This service decides access.

```mermaid
sequenceDiagram
  participant Caller as Hub, graph, harness, or admin
  participant RBAC as rbac
  participant KC as Keycloak JWKS
  participant Store as Memory or ClickHouse

  Caller->>RBAC: Authorization Bearer JWT
  RBAC->>KC: RS256 key for the token
  KC-->>RBAC: signing key
  RBAC->>RBAC: decode JWT, read sub
  RBAC->>Store: resolve(sub)
  Store-->>RBAC: grants, denies, actions
  alt GET /v1/subjects/{sub}/access
    RBAC-->>Caller: effective access
  else POST /v1/evaluate
    RBAC->>RBAC: allowed(access, action, labels)
    RBAC-->>Caller: allowed true or false
  end
```

```mermaid
flowchart LR
  JWT["JWT"]
  Auth["authenticate"]
  Sub["caller.sub"]
  Resolve["store.resolve"]
  Access["grants, denies, actions"]
  Route{"route"}
  AccessBody["GET /access body"]
  Eval["allowed"]
  Decision["allow or deny"]

  JWT --> Auth
  Auth --> Sub
  Sub --> Resolve
  Resolve --> Access
  Access --> Route
  Route -->|access| AccessBody
  Route -->|evaluate| Eval
  Eval --> Decision
```

Resolve unions personal grants and denies with group grants and denies, and unions role actions. Evaluation is deny by default. A grant opens a nested label tree. A deny under that grant can close a narrower branch. `grant_for` also treats a nested grant as covering a parent document label.

The shipped seed and ClickHouse inserts contain groups and roles. Users are created through `PUT /v1/users`. Until the store has a user whose resolved actions include `admin`, subjects listed in `RBAC_BOOTSTRAP_ADMINS` may call admin routes.

## Data and dependencies

| Store | Current behavior |
| --- | --- |
| Catalog | Memory by default. ClickHouse database `rbac` when `STORE_BACKEND=clickhouse` and `CLICKHOUSE_HOST` is set |
| Schema | `schema/clickhouse.sql`. The process does not create tables |
| Identity | JWT `sub` from Keycloak when `REQUIRE_AUTH=true`. Caller `local` when auth is off |
| Seed | Groups and roles. `users` is empty |

ClickHouse writes use `rbac_writer`. PUT deletes the existing rows with `ALTER TABLE ... DELETE`, then inserts the new catalog row.

## Checks

Current working tree:

- `ruff check src tests scripts` passes
- `pytest -q` passes 13 tests
- `python3 scripts/check-manifests.py` parses 5 manifests

This repository has no GitHub workflow files.

## Current limits

- `ENVIRONMENT_ID` is declared and unused on the run path.
- `GET /v1/grants` is implemented. There is no `PUT /v1/grants`.
- The process connects as `CLICKHOUSE_USER` (default `rbac_writer`). `rbac_reader` is unused.
- ClickHouse `list_users`, `list_groups`, and `list_roles` read the in-memory cache. Only `resolve` and `has_admin` reload from ClickHouse.
- `PyJWKClient` and `jwt.decode` errors are not mapped to `AuthError`. A bad signature or audience currently surfaces as HTTP 500.
- `POST /v1/evaluate` authenticates the caller and then evaluates `body.sub`. The caller subject is unused after authentication.
- Bootstrap admin applies to admin routes. `GET /v1/subjects/{sub}/access` for another subject requires `admin` on the caller’s resolved actions.
- The Dockerfile sets `USER 65532` and does not create that user.
- The image does not copy `schema/clickhouse.sql`.
