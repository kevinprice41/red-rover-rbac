"""HTTP API."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from redrover_rbac.auth import AuthError, authenticate
from redrover_rbac.config import Settings, load_settings
from redrover_rbac.evaluate import allowed
from redrover_rbac.store import Store, open_store


class EvaluateBody(BaseModel):
    sub: str
    action: str
    labels: list[str] = Field(default_factory=list)


def create_app(settings: Settings | None = None, store: Store | None = None) -> FastAPI:
    settings = settings or load_settings()
    store = store or open_store(settings)
    app = FastAPI(title="Red Rover RBAC", docs_url=None, redoc_url=None)
    app.state.settings = settings
    app.state.store = store

    def caller(authorization: str | None):
        try:
            return authenticate(settings, authorization)
        except AuthError as exc:
            raise HTTPException(exc.status, exc.message) from exc

    def require_admin(authorization: str | None):
        current = caller(authorization)
        if not settings.require_auth:
            return current
        access = store.resolve(current.subject)
        if "admin" in access.actions or (not store.has_admin() and current.subject in settings.admin_subjects()):
            return current
        raise HTTPException(403, "admin action required")

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok", "process": "rbac"}

    @app.get("/readyz")
    def readyz() -> JSONResponse:
        ready = bool(store.ping())
        return JSONResponse({"status": "ready" if ready else "not-ready"}, status_code=200 if ready else 503)

    @app.get("/v1/subjects/{sub}/access")
    def subject_access(sub: str, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        current = caller(authorization)
        if settings.require_auth and current.subject not in {sub, "local"}:
            access = store.resolve(current.subject)
            if "admin" not in access.actions:
                raise HTTPException(403, "caller cannot resolve another subject")
        return store.resolve(sub).as_dict()

    @app.post("/v1/evaluate")
    def evaluate(body: EvaluateBody, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        caller(authorization)
        access = store.resolve(body.sub)
        return {"allowed": allowed(access, body.action, body.labels), "sub": body.sub, "action": body.action}

    @app.get("/v1/users")
    def users(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_admin(authorization)
        return {"users": store.list_users()}

    @app.put("/v1/users")
    def put_user(body: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_admin(authorization)
        sub = str(body.get("sub") or "")
        if not sub:
            raise HTTPException(400, "sub is required")
        return store.put_user(sub, body)

    @app.get("/v1/groups")
    def groups(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_admin(authorization)
        return {"groups": store.list_groups()}

    @app.put("/v1/groups")
    def put_group(body: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_admin(authorization)
        group_id = str(body.get("id") or "")
        if not group_id:
            raise HTTPException(400, "id is required")
        return store.put_group(group_id, body)

    @app.get("/v1/roles")
    def roles(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_admin(authorization)
        return {"roles": store.list_roles()}

    @app.put("/v1/roles")
    def put_role(body: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_admin(authorization)
        role_id = str(body.get("id") or "")
        if not role_id:
            raise HTTPException(400, "id is required")
        return store.put_role(role_id, body)

    @app.get("/v1/grants")
    def grants(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_admin(authorization)
        return {"groups": store.list_groups(), "users": store.list_users()}

    return app
