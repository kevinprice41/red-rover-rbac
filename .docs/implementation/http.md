# HTTP

`redrover_rbac.cli:main` loads settings and runs `create_app(settings)` with uvicorn on `listen_host` and `listen_port`. The console script is `red-rover-rbac`.

`create_app` builds a FastAPI app titled `Red Rover RBAC` with `docs_url` and `redoc_url` set to `None`. Settings and the store live on `app.state`. When the caller omits them, settings come from `load_settings()` and the store comes from `open_store(settings)`.

Error mapping:

| Condition | Status |
| --- | --- |
| `AuthError` | the exception status, currently 401 |
| Missing or invalid token on a `/v1` route | 401 |
| Caller cannot resolve another subject | 403 `caller cannot resolve another subject` |
| Admin action required | 403 `admin action required` |
| `PUT /v1/users` with empty `sub` | 400 `sub is required` |
| `PUT /v1/groups` or `PUT /v1/roles` with empty `id` | 400 `id is required` |
| JWT library failure during decode | uncaught, HTTP 500 |

`/healthz` and `/readyz` do not authenticate.

## Request flow

Every `/v1` route starts with `authenticate`. Access and evaluate then resolve the target subject.

```mermaid
sequenceDiagram
  participant Caller
  participant HTTP as FastAPI
  participant Auth as authenticate
  participant Store
  participant Eval as allowed

  Caller->>HTTP: /v1 request with Authorization
  HTTP->>Auth: settings, header
  Auth-->>HTTP: Caller.subject
  alt GET /v1/subjects/{sub}/access
    HTTP->>HTTP: same subject, or caller has admin
    HTTP->>Store: resolve(sub)
    Store-->>HTTP: Access
    HTTP-->>Caller: sub, actions, grants, denies
  else POST /v1/evaluate
    HTTP->>Store: resolve(body.sub)
    Store-->>HTTP: Access
    HTTP->>Eval: access, action, labels
    Eval-->>HTTP: true or false
    HTTP-->>Caller: allowed, sub, action
  else admin GET or PUT
    HTTP->>Store: resolve(caller) and has_admin
    HTTP->>Store: list or put
    HTTP-->>Caller: catalog body
  end
```

```mermaid
flowchart TD
  Req["HTTP request"]
  Health{"health or ready"}
  Probe["healthz or readyz"]
  JWT["JWT authenticate"]
  Kind{"route"}
  Resolve["resolve subject"]
  Access["return access"]
  Eval["evaluate labels"]
  Admin["admin gate"]
  Catalog["list or put catalog"]

  Req --> Health
  Health -->|yes| Probe
  Health -->|/v1| JWT
  JWT --> Kind
  Kind -->|GET access| Resolve
  Kind -->|POST evaluate| Resolve
  Kind -->|admin| Admin
  Resolve -->|access| Access
  Resolve -->|evaluate| Eval
  Admin --> Catalog
```

## Routes

| Method | Path | Auth | Behavior |
| --- | --- | --- | --- |
| GET | `/healthz` | none | `{"status":"ok","process":"rbac"}` |
| GET | `/readyz` | none | `store.ping()`. 200 `{"status":"ready"}` or 503 `{"status":"not-ready"}` |
| GET | `/v1/subjects/{sub}/access` | bearer when `REQUIRE_AUTH=true` | `store.resolve(sub).as_dict()` |
| POST | `/v1/evaluate` | bearer when `REQUIRE_AUTH=true` | Body `sub`, `action`, `labels` (default `[]`). Returns `allowed`, `sub`, `action` |
| GET | `/v1/users` | admin | `{"users": store.list_users()}` |
| PUT | `/v1/users` | admin | Requires `sub`. `store.put_user` |
| GET | `/v1/groups` | admin | `{"groups": store.list_groups()}` |
| PUT | `/v1/groups` | admin | Requires `id`. `store.put_group` |
| GET | `/v1/roles` | admin | `{"roles": store.list_roles()}` |
| PUT | `/v1/roles` | admin | Requires `id`. `store.put_role` |
| GET | `/v1/grants` | admin | `{"groups": store.list_groups(), "users": store.list_users()}` |

`Authorization` is read from the request header. A missing header is `None`.

## Access

When `REQUIRE_AUTH` is true, the caller may read `/v1/subjects/{sub}/access` when `current.subject` equals `sub` or `local`. Any other caller must resolve with `admin` in `access.actions`. Bootstrap admin subjects do not satisfy this check unless that subject already has `admin` from the store.

When `REQUIRE_AUTH` is false, every caller is `local`, and the other-subject check is skipped.

Unknown subjects resolve to empty grants, empty denies, and empty actions.

Resolve response shape:

```json
{
  "sub": "user-184",
  "actions": ["query", "read"],
  "grants": ["rr:product:product-a:hub:requirements"],
  "denies": []
}
```

`actions` is sorted. `grants` and `denies` keep first-seen order after union.

## Evaluate

`POST /v1/evaluate` authenticates the caller, resolves `body.sub`, and returns `allowed(access, body.action, body.labels)`. The caller subject is unused after authentication. Any authenticated caller may evaluate any `sub`.

Evaluate request:

```json
{
  "sub": "user-184",
  "action": "read",
  "labels": [
    "rr:product:product-a:hub:requirements",
    "rr:class:product"
  ]
}
```

## Admin catalog

Admin routes call `require_admin`. Details are in [auth.md](auth.md).

PUT bodies are untyped dictionaries:

| Route | Required field | Fields written |
| --- | --- | --- |
| `PUT /v1/users` | `sub` | `id`, `groups`, `roles`, `grants`, `denies` when present |
| `PUT /v1/groups` | `id` | `name`, `grants`, `denies` when present |
| `PUT /v1/roles` | `id` | `actions` |

A new user starts as `{"id": sub, "groups": [], "roles": [], "grants": [], "denies": []}`. A new group starts as `{"name": group_id, "grants": [], "denies": []}`. Users enter the catalog through `PUT /v1/users`. The shipped seed has no users.

`GET /v1/grants` returns the group and user lists. There is no PUT handler for `/v1/grants`.
