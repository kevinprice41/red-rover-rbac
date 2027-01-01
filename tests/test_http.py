from fastapi.testclient import TestClient

from redrover_rbac.config import Settings
from redrover_rbac.http import create_app
from redrover_rbac.store import MemoryStore
from tests.fixtures import review_store


def test_health() -> None:
    client = TestClient(create_app(Settings(require_auth=False), MemoryStore()))
    assert client.get("/healthz").json()["process"] == "rbac"
    assert client.get("/readyz").status_code == 200


def test_resolve_alex() -> None:
    client = TestClient(create_app(Settings(require_auth=False), review_store()))
    body = client.get("/v1/subjects/user-184/access").json()
    assert "read" in body["actions"]
    assert "rr:product:product-a:hub:requirements" in body["grants"]


def test_evaluate_alex_architecture_denied() -> None:
    client = TestClient(create_app(Settings(require_auth=False), review_store()))
    body = client.post(
        "/v1/evaluate",
        json={
            "sub": "user-184",
            "action": "read",
            "labels": ["rr:product:product-a:hub:architecture", "rr:class:product"],
        },
    ).json()
    assert body["allowed"] is False


def test_missing_token_is_401() -> None:
    client = TestClient(create_app(Settings(require_auth=True, issuer_url="https://issuer.example/realms/red-rover"), MemoryStore()))
    assert client.post("/v1/evaluate", json={"sub": "user-184", "action": "read", "labels": []}).status_code == 401
    assert client.get("/v1/subjects/user-184/access").status_code == 401


def test_non_admin_cannot_put_group(monkeypatch) -> None:
    settings = Settings(require_auth=True, issuer_url="https://issuer.example/realms/red-rover")
    app = create_app(settings, review_store())

    def fake_auth(_settings, authorization):
        from redrover_rbac.auth import AuthError, Caller

        if not authorization:
            raise AuthError(401, "missing bearer token")
        return Caller(subject="user-184")

    monkeypatch.setattr("redrover_rbac.http.authenticate", fake_auth)
    client = TestClient(app)
    response = client.put("/v1/groups", headers={"Authorization": "Bearer test"}, json={"id": "GRP-x", "grants": []})
    assert response.status_code == 403
