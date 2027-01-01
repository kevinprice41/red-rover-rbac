# Seed

The shipped catalog seeds groups and roles. Users are created through the admin API.

`src/redrover_rbac/seed.py` defines `SEED`. `MemoryStore()` loads that object. `SEED["users"]` is `{}`.

`schema/clickhouse.sql` inserts the same roles, groups, and group grants. It inserts no users.

Tests that need review users use `tests/fixtures.py` `review_store()`, which copies `SEED` and adds users in memory. Those users are test fixtures.

## Roles

| Role | Actions |
| --- | --- |
| `ROL-reader` | `read`, `query` |
| `ROL-author` | `read`, `query`, `write` |
| `ROL-runner` | `read`, `query`, `run` |
| `ROL-operator` | `read`, `query`, `write`, `run`, `admin` |

## Groups

| Group | Name | Grants | Denies |
| --- | --- | --- | --- |
| `GRP-product-a-discovery` | Product A discovery | `rr:product:product-a:hub:requirements`, `rr:product:product-a:hub:evidence`, `rr:class:product` | none |
| `GRP-product-a-architecture` | Product A architecture | `rr:product:product-a:hub:architecture`, `rr:class:product` | none |
| `GRP-foundation-operator` | Foundation operator | `rr:foundation`, `rr:product:product-a`, `rr:product:product-b`, `rr:class:internal`, `rr:class:product` | none |
| `GRP-product-a-runner` | Product A runner | `rr:product:product-a`, `rr:product:product-a:harness`, `rr:product:product-a:registry:agents`, `rr:class:product` | none |

## Users

A default memory process starts with no users. `MemoryStore().resolve("user-184")` returns empty grants and empty actions.

Create a user with admin `PUT /v1/users`:

```json
{
  "sub": "user-184",
  "id": "USR-01",
  "groups": ["GRP-product-a-discovery"],
  "roles": ["ROL-reader"],
  "grants": ["rr:product:product-a:hub:evidence"],
  "denies": []
}
```

Until a stored user resolves with `admin`, subjects in `RBAC_BOOTSTRAP_ADMINS` may call the admin routes and create that first operator.

## Test review users

`REVIEW_USERS` in `tests/fixtures.py`:

| Subject | Id | Groups | Roles | Personal grants |
| --- | --- | --- | --- | --- |
| `user-184` | `USR-01` | `GRP-product-a-discovery` | `ROL-reader` | `rr:product:product-a:hub:evidence` |
| `user-185` | `USR-03` | `GRP-product-a-architecture` | `ROL-reader` | none |
| `user-186` | `USR-04` | `GRP-product-a-discovery` | `ROL-author` | none |
| `user-187` | `USR-OP` | `GRP-foundation-operator` | `ROL-operator` | none |
| `user-188` | `USR-RUN` | `GRP-product-a-runner` | `ROL-runner` | none |

HTTP and evaluation tests that mention Alex, Blair, or Casey use this fixture store.
