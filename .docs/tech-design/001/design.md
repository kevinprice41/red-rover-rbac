# RBAC grant service

## Requirements overview

Foundation applications need a nested access overlay. Grants are user-specific. Groups bundle grants into logical sets. Roles are global actions, and those actions apply only inside the grants the user holds. Access is deny by default. A grant opens a nested label tree. A deny under that grant can close a narrower branch.

This repository is the new RBAC application. It stores the catalog, resolves a Keycloak subject into effective labels and actions, and evaluates a resource. Hub, graph, harness, and client applications call this service. They do not keep a second grant store.

Keycloak authenticates. The JWT proves `sub`. The RBAC service decides access.

## Current state

`red-rover-rbac` is an empty repository. No process, store, image, or deploy manifest exists.

Hub, graph, and harness currently authorize from JWT product claims or unsigned token payloads. Product corpus Role and Permission documents describe product-domain meaning, such as `ROL-01` Record owner. They are not the platform grant catalog.

## Access model

| Object | Stores | Example |
| --- | --- | --- |
| Grant | one nested label | `rr:product:product-a:hub:requirements` |
| Deny | one nested label that closes access | `rr:product:product-a:hub:architecture` |
| Group | grant bundle and optional deny bundle | `GRP-product-a-discovery` |
| Role | global actions | `ROL-reader` → `read`, `query` |
| User | Keycloak `sub`, groups, roles, personal grants, personal denies | Alex `user-184` |

```text
labels_granted = union of group grants and personal grants
labels_denied  = union of group denies and personal denies
actions        = union of role actions
```

A role never lists labels. `ROL-reader` means the user may `read` and `query` wherever their grants allow and their denies do not close.

```mermaid
erDiagram
  USER ||--o{ GROUP : memberOf
  USER ||--o{ ROLE : assumes
  USER ||--o{ GRANT : personal
  USER ||--o{ DENY : personal
  GROUP ||--o{ GRANT : bundles
  GROUP ||--o{ DENY : bundles
  ROLE ||--o{ ACTION : allows
  RESOURCE ||--o{ LABEL : tagged
```

### Nested match

A grant or deny covers a resource label when it equals the label or is a prefix of it.

```text
grant rr:product:product-a
  covers rr:product:product-a:hub:requirements
  covers rr:product:product-a:harness
```

### Deny by default and nested deny

For each resource label:

1. Find the longest matching grant.
2. Find the longest matching deny.
3. If no grant matches, deny.
4. If a deny match is longer than the grant match, deny.
5. If grant and deny match at the same length, deny.
6. Otherwise allow that label.

A resource is allowed for an action only when the user holds that action and every resource label is allowed.

```text
Alex grants:
  rr:product:product-a
Alex denies:
  rr:product:product-a:hub:architecture
Alex role:
  reader → read, query

requirements  allowed for read
architecture  denied, because the nested deny is longer than the product grant
write         denied, because reader does not include write
```

A later, longer grant can reopen a branch under a deny:

```text
grant rr:product:product-a
deny  rr:product:product-a:hub:architecture
grant rr:product:product-a:hub:architecture:ADR-01
```

`ADR-01` is allowed. Sibling architecture documents stay denied.

## Worked users

```text
Alex  USR-01  sub=user-184
  memberOf: GRP-product-a-discovery
  assumes:  ROL-reader
  grants:   rr:product:product-a:hub:evidence
  denies:   []

Blair USR-03  sub=user-185
  memberOf: GRP-product-a-architecture
  assumes:  ROL-reader
  grants:   []
  denies:   []
```

`GRP-product-a-discovery` bundles requirements, evidence, and `rr:class:product`. `GRP-product-a-architecture` bundles architecture and `rr:class:product`. Both users are readers. Alex can read discovery documents. Blair can read architecture. Neither can write.

## HTTP contract

Every `/v1` route verifies `Authorization: Bearer` against Keycloak JWKS. Audience is `rbac`. Missing or invalid token is 401.

| Method | Path | Who | Behavior |
| --- | --- | --- | --- |
| GET | `/healthz` `/readyz` | none | process health |
| GET | `/v1/subjects/{sub}/access` | foundation app or the same subject | effective grants, denies, actions |
| POST | `/v1/evaluate` | foundation app | `{ sub, action, labels }` → allow or deny |
| GET/PUT | `/v1/users` `/v1/groups` `/v1/roles` `/v1/grants` | admin | catalog management |

Admin routes require the caller’s resolved actions to include `admin`. Bootstrap admin subjects come from ConfigMap `RBAC_BOOTSTRAP_ADMINS` until the first admin user exists in the store.

Resolve response:

```json
{
  "sub": "user-184",
  "actions": ["read", "query"],
  "grants": [
    "rr:product:product-a:hub:requirements",
    "rr:product:product-a:hub:evidence",
    "rr:class:product"
  ],
  "denies": []
}
```

Evaluate request:

```json
{
  "sub": "user-184",
  "action": "read",
  "labels": [
    "rr:product:product-a",
    "rr:product:product-a:hub:requirements",
    "rr:class:product"
  ]
}
```

List filtering in hub, graph, and harness loads `/access` once per request and applies the same longest-prefix rule locally. Single-resource checks may call `/evaluate`.

```mermaid
sequenceDiagram
  participant App as Hub Graph Harness or client
  participant KC as Keycloak
  participant RBAC as rbac
  participant Store as ClickHouse rbac

  App->>KC: verify JWT
  App->>RBAC: GET /v1/subjects/{sub}/access
  RBAC->>Store: load user, groups, roles
  Store-->>RBAC: grants, denies, actions
  RBAC-->>App: effective access
  App->>App: filter resources deny by default
```

## Store

ClickHouse database `rbac` in namespace `data`, matching the other foundation stores.

| Table | Contents |
| --- | --- |
| `rbac.users` | `sub`, user id, status |
| `rbac.groups` | group id, name |
| `rbac.roles` | role id, actions |
| `rbac.group_grants` | group id, label |
| `rbac.group_denies` | group id, label |
| `rbac.user_groups` | sub, group id |
| `rbac.user_roles` | sub, role id |
| `rbac.user_grants` | sub, label |
| `rbac.user_denies` | sub, label |

Users are `rbac_writer` and `rbac_reader`. The service writes with `rbac_writer` and may read with `rbac_reader`.

Seed rows for the review environment:

| User | Groups | Roles |
| --- | --- | --- |
| `user-184` Alex | `GRP-product-a-discovery` | `ROL-reader` |
| `user-185` Blair | `GRP-product-a-architecture` | `ROL-reader` |
| `user-186` Casey | `GRP-product-a-discovery` | `ROL-author` |
| `user-187` operator | `GRP-foundation-operator` | `ROL-operator` |

`ROL-author` actions: `read`, `query`, `write`. `ROL-operator` actions: `read`, `query`, `write`, `run`, `admin`. `ROL-runner` actions: `read`, `query`, `run`.

## Process shape

One image, one process, listen `8080`. Namespace `foundations`. Service `rbac`. ServiceAccount `rbac`.

Settings:

| Env | Purpose |
| --- | --- |
| `REQUIRE_AUTH` | verify JWT |
| `ISSUER_URL` | Keycloak issuer |
| `JWKS_URL` | in-cluster certs |
| `TOKEN_AUDIENCE` | `rbac` |
| `CLICKHOUSE_HOST` | `clickhouse-data.data.svc.cluster.local` |
| `RBAC_BOOTSTRAP_ADMINS` | comma-separated subjects |

Local source runs may set `REQUIRE_AUTH=false` and use an in-memory store.

## Deployment

GitOps companion `003` installs the Deployment, Service, ConfigMap, ClickHouse migrations, and NetworkPolicy. Local companion `003` installs the laptop copy for the auth-on profile.

Foundations pods call `http://rbac.foundations.svc:8080`. Client applications call the same Service. Client namespace egress to foundations therefore includes `rbac` as well as `document-hub`.

## New and enhanced

### New

- RBAC application, image, HTTP API, and ClickHouse schema
- User, group, role, grant, and deny catalog
- Nested grant and deny evaluation
- Seed review users

### Enhanced

- None in this empty repository

### Unchanged

- Keycloak remains the identity provider
- Product world Role and Permission documents remain product-domain content

## References needed for implementation

| Artifact | Why |
| --- | --- |
| Hub `001` design | Resource labels and hub enforcement |
| Graph `001` design | Query filtering |
| Harness `001` design | Agent and registry intersection |
| GitOps `003` design | Cluster deploy, ClickHouse, NetworkPolicy |
| Local `003` design | Laptop auth-on profile |
| [`STACK-ACCESS-MGMT`](/Users/kevinprice41/Development/RedRover/red-rover-hub/corpus/documentation/foundation/2026.12/stack/STACK-ACCESS-MGMT.md) | Foundation capability the hub docs will describe |

## Tests

1. Unknown subject resolves to empty grants and empty actions.
2. Alex can `read` requirements and cannot `read` architecture.
3. Blair can `read` architecture and cannot `read` requirements.
4. Casey can `write` requirements and cannot `write` architecture.
5. Grant `rr:product:product-a` plus deny `rr:product:product-a:hub:architecture` hides architecture and keeps requirements.
6. A longer grant under that deny reopens only the named nested label.
7. Missing token on `/v1/evaluate` is 401.
8. A non-admin token cannot `PUT /v1/groups`.

## Lint and related checks

- Unit tests for longest-prefix grant and deny
- HTTP tests for resolve, evaluate, and admin refusal
- Parse deploy manifests
- Keep evaluation in one module so hub, graph, and harness can copy the same rule or call `/evaluate`

The useful check is that access is deny by default, a nested deny closes a granted tree, and two readers in different groups see different documents.
