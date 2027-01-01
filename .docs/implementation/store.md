# Store

`open_store(settings)` returns `ClickHouseStore` when `STORE_BACKEND=clickhouse` and `CLICKHOUSE_HOST` is non-empty. Otherwise it returns `MemoryStore`.

Both implement `ping`, `resolve`, `list_users`, `list_groups`, `list_roles`, `put_group`, `put_user`, `put_role`, and `has_admin`.

## Memory store

`MemoryStore` deep-copies `SEED` unless the constructor receives another seed. Roles, groups, and users live in process maps.

`ping` returns true.

`resolve(sub)` returns empty `Access` when the user is missing. Otherwise it unions personal grants and denies with each group’s grants and denies, and unions actions from each role id.

List methods return sorted rows with `sub` or `id` included.

`put_group` creates a default group when the id is new, then updates `name`, `grants`, and `denies` when those keys are present.

`put_user` creates a default user when the subject is new, then updates `id`, `groups`, `roles`, `grants`, and `denies` when those keys are present. This is the path that creates users.

`put_role` writes `body.actions` when that value is truthy. An empty or missing `actions` list keeps the current role actions, or writes `[]` for a new role.

`has_admin` resolves every stored user and looks for `admin` in actions.

## ClickHouse store

`ClickHouseStore` subclasses `MemoryStore`. The constructor starts from empty roles, groups, and users, opens `clickhouse_connect` with host, port, user, and password, then `reload()`.

The process does not apply `schema/clickhouse.sql`. Tables must already exist.

### Reload

`reload()` replaces the in-memory maps from:

| Query | Map |
| --- | --- |
| `SELECT id, actions FROM rbac.roles` | `roles` |
| `SELECT id, name FROM rbac.groups` | `groups` |
| `SELECT group_id, label FROM rbac.group_grants` | group `grants` |
| `SELECT group_id, label FROM rbac.group_denies` | group `denies` |
| `SELECT sub, id, status FROM rbac.users` | `users`. Status is unused after load |
| `SELECT sub, group_id FROM rbac.user_groups` | user `groups` |
| `SELECT sub, role_id FROM rbac.user_roles` | user `roles` |
| `SELECT sub, label FROM rbac.user_grants` | user `grants` |
| `SELECT sub, label FROM rbac.user_denies` | user `denies` |

A grant or membership row whose parent id is missing creates a stub group or user.

`resolve(sub)` calls `reload()`, then `MemoryStore.resolve`. `has_admin` uses `resolve`, so it also reloads.

`list_users`, `list_groups`, and `list_roles` read the in-memory maps and do not reload.

`ping` runs `SELECT 1`. A failed query raises. `/readyz` then returns 500.

### PUT mutations

Each PUT updates memory through the parent method, then mutates ClickHouse.

Group PUT:

1. `ALTER TABLE rbac.groups DELETE WHERE id = {id:String}`
2. `ALTER TABLE rbac.group_grants DELETE WHERE group_id = {id:String}`
3. `ALTER TABLE rbac.group_denies DELETE WHERE group_id = {id:String}`
4. Insert `rbac.groups`
5. Insert grant and deny rows when those lists are non-empty

User PUT:

1. `ALTER TABLE rbac.users DELETE WHERE sub = {sub:String}`
2. `ALTER TABLE rbac.user_groups DELETE WHERE sub = {sub:String}`
3. `ALTER TABLE rbac.user_roles DELETE WHERE sub = {sub:String}`
4. `ALTER TABLE rbac.user_grants DELETE WHERE sub = {sub:String}`
5. `ALTER TABLE rbac.user_denies DELETE WHERE sub = {sub:String}`
6. Insert `rbac.users` with status `active`
7. Insert membership, role, grant, and deny rows when those lists are non-empty

Role PUT:

1. `ALTER TABLE rbac.roles DELETE WHERE id = {id:String}`
2. Insert `rbac.roles` with the current actions array

The DELETE statements are ClickHouse mutations. The client issues them with `command` and parameterized ids, then inserts. PUT does not call `reload()` after the write. The in-memory maps already hold the parent method result.

```mermaid
sequenceDiagram
  participant HTTP as PUT handler
  participant Mem as in-memory maps
  participant CH as ClickHouse

  HTTP->>Mem: put_user, put_group, or put_role
  HTTP->>CH: ALTER TABLE ... DELETE
  HTTP->>CH: INSERT new rows
  HTTP-->>HTTP: return current catalog row
```

## Schema

`schema/clickhouse.sql` creates database `rbac` and these MergeTree tables:

| Table | Columns | Order |
| --- | --- | --- |
| `rbac.users` | `sub`, `id`, `status` | `sub` |
| `rbac.groups` | `id`, `name` | `id` |
| `rbac.roles` | `id`, `actions Array(String)` | `id` |
| `rbac.group_grants` | `group_id`, `label` | `(group_id, label)` |
| `rbac.group_denies` | `group_id`, `label` | `(group_id, label)` |
| `rbac.user_groups` | `sub`, `group_id` | `(sub, group_id)` |
| `rbac.user_roles` | `sub`, `role_id` | `(sub, role_id)` |
| `rbac.user_grants` | `sub`, `label` | `(sub, label)` |
| `rbac.user_denies` | `sub`, `label` | `(sub, label)` |

The file inserts the four roles, four groups, and the group grants listed in [seed.md](seed.md). It inserts no users, no user memberships, and no group deny rows. `rbac.group_denies` is created empty.

Default ClickHouse user is `rbac_writer`. The Deployment reads the password from Secret `clickhouse-users` key `rbac_writer`.
