# Implementation plan: 001 RBAC grant service

This plan executes [`design.md`](design.md). It does not replace that design.

Branch: `tech-design/001`

## Order

1. Create the service skeleton, settings, and in-memory store.
2. Implement nested grant and deny evaluation.
3. Implement JWT verification and the HTTP contract.
4. Add the ClickHouse store and seed rows.
5. Add the image and Kubernetes manifests.
6. Add tests and lint checks from the design.

Do this repository before hub, graph, and harness enforcement, because those callers need the resolve contract.

## Work

### Service

Create a single process that listens on `8080`.

| Path | Purpose |
| --- | --- |
| process entry | start HTTP server |
| settings | `REQUIRE_AUTH`, `ISSUER_URL`, `JWKS_URL`, `TOKEN_AUDIENCE=rbac`, ClickHouse, `RBAC_BOOTSTRAP_ADMINS` |
| `evaluate` module | longest-prefix grant and deny rule from the design |
| auth module | verify RS256 JWT against JWKS when `REQUIRE_AUTH=true` |
| memory store | local `REQUIRE_AUTH=false` path |
| ClickHouse store | `rbac_writer` / `rbac_reader` |

Evaluation rules to implement exactly:

1. Longest matching grant
2. Longest matching deny
3. No grant → deny
4. Deny longer than grant → deny
5. Equal length → deny
6. Resource allowed only when the action is held and every label is allowed

### HTTP

| Route | Implementation |
| --- | --- |
| `GET /healthz` `/readyz` | no auth |
| `GET /v1/subjects/{sub}/access` | resolve union of group and personal grants and denies, plus role actions |
| `POST /v1/evaluate` | `{ sub, action, labels }` |
| `GET/PUT /v1/users` `/v1/groups` `/v1/roles` `/v1/grants` | admin action required |

Missing token on `/v1` is 401. Non-admin `PUT /v1/groups` is 403. Bootstrap admins from config until the store has an admin user.

Unknown subject resolves to empty grants, denies, and actions.

### Store and seed

Create ClickHouse tables named in the design. Seed:

- Alex `user-184` / `GRP-product-a-discovery` / `ROL-reader`
- Blair `user-185` / `GRP-product-a-architecture` / `ROL-reader`
- Casey `user-186` / `GRP-product-a-discovery` / `ROL-author`
- operator `user-187` / `GRP-foundation-operator` / `ROL-operator`

Role actions: reader `read,query`; author `read,query,write`; runner `read,query,run`; operator `read,query,write,run,admin`.

Group bundles: discovery gets requirements, evidence, `rr:class:product`; architecture gets architecture and `rr:class:product`.

### Deploy artifacts

Add Dockerfile, ServiceAccount `rbac`, Deployment, Service, and ConfigMap shape that GitOps and local will install. Namespace `foundations`. Port `8080`.

## Tests

Implement the eight design tests, including nested deny, longer re-grant, 401, and admin refusal.

## Checks

- Unit tests for evaluation
- HTTP tests for resolve, evaluate, and admin refusal
- Parse deploy manifests

## Close-out

After implementation: grill, update `.docs/implementation/`, then open the pull request with sequence `001`, date `2027-01-01`, and title `RBAC grant service`.
