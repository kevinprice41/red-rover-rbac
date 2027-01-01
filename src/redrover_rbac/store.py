"""Catalog stores."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Protocol

from redrover_rbac.config import Settings
from redrover_rbac.evaluate import Access
from redrover_rbac.seed import SEED


class Store(Protocol):
    def ping(self) -> bool: ...
    def resolve(self, sub: str) -> Access: ...
    def list_users(self) -> list[dict[str, Any]]: ...
    def list_groups(self) -> list[dict[str, Any]]: ...
    def list_roles(self) -> list[dict[str, Any]]: ...
    def put_group(self, group_id: str, body: dict[str, Any]) -> dict[str, Any]: ...
    def put_user(self, sub: str, body: dict[str, Any]) -> dict[str, Any]: ...
    def put_role(self, role_id: str, body: dict[str, Any]) -> dict[str, Any]: ...
    def has_admin(self) -> bool: ...


class MemoryStore:
    def __init__(self, seed: dict[str, Any] | None = None) -> None:
        data = deepcopy(seed or SEED)
        self.roles: dict[str, list[str]] = {key: list(value) for key, value in data["roles"].items()}
        self.groups: dict[str, dict[str, Any]] = deepcopy(data["groups"])
        self.users: dict[str, dict[str, Any]] = deepcopy(data["users"])

    def ping(self) -> bool:
        return True

    def resolve(self, sub: str) -> Access:
        user = self.users.get(sub)
        if not user:
            return Access(sub=sub)
        grants: list[str] = list(user.get("grants") or [])
        denies: list[str] = list(user.get("denies") or [])
        actions: set[str] = set()
        for group_id in user.get("groups") or []:
            group = self.groups.get(group_id) or {}
            grants.extend(group.get("grants") or [])
            denies.extend(group.get("denies") or [])
        for role_id in user.get("roles") or []:
            actions.update(self.roles.get(role_id) or [])
        return Access(sub=sub, actions=actions, grants=_unique(grants), denies=_unique(denies))

    def list_users(self) -> list[dict[str, Any]]:
        return [{"sub": sub, **body} for sub, body in sorted(self.users.items())]

    def list_groups(self) -> list[dict[str, Any]]:
        return [{"id": group_id, **body} for group_id, body in sorted(self.groups.items())]

    def list_roles(self) -> list[dict[str, Any]]:
        return [{"id": role_id, "actions": actions} for role_id, actions in sorted(self.roles.items())]

    def put_group(self, group_id: str, body: dict[str, Any]) -> dict[str, Any]:
        current = self.groups.get(group_id) or {"name": group_id, "grants": [], "denies": []}
        current.update({key: body[key] for key in ("name", "grants", "denies") if key in body})
        self.groups[group_id] = current
        return {"id": group_id, **current}

    def put_user(self, sub: str, body: dict[str, Any]) -> dict[str, Any]:
        current = self.users.get(sub) or {"id": sub, "groups": [], "roles": [], "grants": [], "denies": []}
        current.update({key: body[key] for key in ("id", "groups", "roles", "grants", "denies") if key in body})
        self.users[sub] = current
        return {"sub": sub, **current}

    def put_role(self, role_id: str, body: dict[str, Any]) -> dict[str, Any]:
        actions = list(body.get("actions") or self.roles.get(role_id) or [])
        self.roles[role_id] = actions
        return {"id": role_id, "actions": actions}

    def has_admin(self) -> bool:
        return any("admin" in self.resolve(sub).actions for sub in self.users)


class ClickHouseStore(MemoryStore):
    def __init__(self, settings: Settings) -> None:
        super().__init__(seed={"roles": {}, "groups": {}, "users": {}})
        import clickhouse_connect

        self.client = clickhouse_connect.get_client(
            host=settings.clickhouse_host,
            port=settings.clickhouse_port,
            username=settings.clickhouse_user,
            password=settings.clickhouse_password,
        )
        self.reload()

    def ping(self) -> bool:
        self.client.query("SELECT 1")
        return True

    def reload(self) -> None:
        self.roles = {row[0]: list(row[1]) for row in self.client.query("SELECT id, actions FROM rbac.roles").result_rows}
        self.groups = {}
        for group_id, name in self.client.query("SELECT id, name FROM rbac.groups").result_rows:
            self.groups[group_id] = {"name": name, "grants": [], "denies": []}
        for group_id, label in self.client.query("SELECT group_id, label FROM rbac.group_grants").result_rows:
            self.groups.setdefault(group_id, {"name": group_id, "grants": [], "denies": []})["grants"].append(label)
        for group_id, label in self.client.query("SELECT group_id, label FROM rbac.group_denies").result_rows:
            self.groups.setdefault(group_id, {"name": group_id, "grants": [], "denies": []})["denies"].append(label)
        self.users = {}
        for sub, user_id, _status in self.client.query("SELECT sub, id, status FROM rbac.users").result_rows:
            self.users[sub] = {"id": user_id, "groups": [], "roles": [], "grants": [], "denies": []}
        for sub, group_id in self.client.query("SELECT sub, group_id FROM rbac.user_groups").result_rows:
            self.users.setdefault(sub, {"id": sub, "groups": [], "roles": [], "grants": [], "denies": []})["groups"].append(group_id)
        for sub, role_id in self.client.query("SELECT sub, role_id FROM rbac.user_roles").result_rows:
            self.users.setdefault(sub, {"id": sub, "groups": [], "roles": [], "grants": [], "denies": []})["roles"].append(role_id)
        for sub, label in self.client.query("SELECT sub, label FROM rbac.user_grants").result_rows:
            self.users.setdefault(sub, {"id": sub, "groups": [], "roles": [], "grants": [], "denies": []})["grants"].append(label)
        for sub, label in self.client.query("SELECT sub, label FROM rbac.user_denies").result_rows:
            self.users.setdefault(sub, {"id": sub, "groups": [], "roles": [], "grants": [], "denies": []})["denies"].append(label)

    def resolve(self, sub: str) -> Access:
        self.reload()
        return super().resolve(sub)

    def put_group(self, group_id: str, body: dict[str, Any]) -> dict[str, Any]:
        current = super().put_group(group_id, body)
        self.client.command("ALTER TABLE rbac.groups DELETE WHERE id = {id:String}", parameters={"id": group_id})
        self.client.command("ALTER TABLE rbac.group_grants DELETE WHERE group_id = {id:String}", parameters={"id": group_id})
        self.client.command("ALTER TABLE rbac.group_denies DELETE WHERE group_id = {id:String}", parameters={"id": group_id})
        self.client.insert("rbac.groups", [[group_id, current.get("name") or group_id]], column_names=["id", "name"])
        grants = [[group_id, label] for label in current.get("grants") or []]
        denies = [[group_id, label] for label in current.get("denies") or []]
        if grants:
            self.client.insert("rbac.group_grants", grants, column_names=["group_id", "label"])
        if denies:
            self.client.insert("rbac.group_denies", denies, column_names=["group_id", "label"])
        return current

    def put_user(self, sub: str, body: dict[str, Any]) -> dict[str, Any]:
        current = super().put_user(sub, body)
        self.client.command("ALTER TABLE rbac.users DELETE WHERE sub = {sub:String}", parameters={"sub": sub})
        self.client.command("ALTER TABLE rbac.user_groups DELETE WHERE sub = {sub:String}", parameters={"sub": sub})
        self.client.command("ALTER TABLE rbac.user_roles DELETE WHERE sub = {sub:String}", parameters={"sub": sub})
        self.client.command("ALTER TABLE rbac.user_grants DELETE WHERE sub = {sub:String}", parameters={"sub": sub})
        self.client.command("ALTER TABLE rbac.user_denies DELETE WHERE sub = {sub:String}", parameters={"sub": sub})
        self.client.insert(
            "rbac.users",
            [[sub, current.get("id") or sub, "active"]],
            column_names=["sub", "id", "status"],
        )
        groups = [[sub, group_id] for group_id in current.get("groups") or []]
        roles = [[sub, role_id] for role_id in current.get("roles") or []]
        grants = [[sub, label] for label in current.get("grants") or []]
        denies = [[sub, label] for label in current.get("denies") or []]
        if groups:
            self.client.insert("rbac.user_groups", groups, column_names=["sub", "group_id"])
        if roles:
            self.client.insert("rbac.user_roles", roles, column_names=["sub", "role_id"])
        if grants:
            self.client.insert("rbac.user_grants", grants, column_names=["sub", "label"])
        if denies:
            self.client.insert("rbac.user_denies", denies, column_names=["sub", "label"])
        return current

    def put_role(self, role_id: str, body: dict[str, Any]) -> dict[str, Any]:
        current = super().put_role(role_id, body)
        self.client.command("ALTER TABLE rbac.roles DELETE WHERE id = {id:String}", parameters={"id": role_id})
        self.client.insert("rbac.roles", [[role_id, current.get("actions") or []]], column_names=["id", "actions"])
        return current


def open_store(settings: Settings) -> Store:
    if settings.store_backend == "clickhouse" and settings.clickhouse_host:
        return ClickHouseStore(settings)
    return MemoryStore()


def _unique(values: list[str]) -> list[str]:
    seen: list[str] = []
    for value in values:
        if value not in seen:
            seen.append(value)
    return seen
