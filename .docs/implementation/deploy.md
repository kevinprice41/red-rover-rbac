# Deploy

This repository builds the RBAC image and holds the Kubernetes base. Cluster GitOps and the laptop profile live outside this repository.

## Image

`deploy/docker/Dockerfile`:

- Base `python:3.12-slim`
- Workdir `/app`
- Copies `pyproject.toml`, `README.md`, and `src/`
- `pip install --no-cache-dir .`
- `LISTEN_HOST=0.0.0.0`, `LISTEN_PORT=8080`
- Exposes `8080`
- `USER 65532`
- Command `red-rover-rbac`

The image does not copy `schema/clickhouse.sql`. The process does not create ClickHouse tables.

## Kubernetes base

`deploy/kustomize/base/kustomization.yaml` lists ServiceAccount, ConfigMap, Deployment, and Service. All four objects use namespace `foundations`.

| Object | Name | Notes |
| --- | --- | --- |
| ServiceAccount | `rbac` | No annotations |
| ConfigMap | `rbac` | Issuer, JWKS, ClickHouse host, bootstrap admins |
| Deployment | `rbac` | One replica. Image `red-rover/rbac:pin-at-release` |
| Service | `rbac` | Port 8080 to targetPort `http`. ClusterIP by default |

Deployment pod spec:

- `serviceAccountName: rbac`
- Container port `8080` named `http`
- Readiness `GET /readyz`
- Liveness `GET /healthz`
- Env listed in [config.md](config.md)

Callers reach `http://rbac.foundations.svc:8080`.

```mermaid
flowchart LR
  Callers["foundation callers"]
  Svc["Service rbac:8080"]
  Pod["Deployment rbac"]
  KC["Keycloak JWKS"]
  CH["ClickHouse data"]

  Callers --> Svc
  Svc --> Pod
  Pod --> KC
  Pod --> CH
```

## Schema apply

`schema/clickhouse.sql` is the table and seed file. This repository does not ship a migrate Job. Whoever installs ClickHouse for the environment applies that SQL before the process serves resolve and evaluate against `STORE_BACKEND=clickhouse`.

## Manifest check

`scripts/check-manifests.py` reads every `deploy/kustomize/base/*.yaml` file, requires a `kind:` line, and requires `JWKS_URL`, `ISSUER_URL`, `foundations`, and `rbac_writer` in the Deployment or ConfigMap. It fails if the Deployment contains `rbacWriterPassword`. Current run: `parsed 5 manifests`.

## CI

This working tree has no `.github/workflows/` files.
