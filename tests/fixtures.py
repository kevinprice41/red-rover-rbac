"""Review users for tests. The shipped seed has groups and roles only."""

from __future__ import annotations

from copy import deepcopy

from redrover_rbac.seed import SEED
from redrover_rbac.store import MemoryStore

REVIEW_USERS = {
    "user-184": {
        "id": "USR-01",
        "groups": ["GRP-product-a-discovery"],
        "roles": ["ROL-reader"],
        "grants": ["rr:product:product-a:hub:evidence"],
        "denies": [],
    },
    "user-185": {
        "id": "USR-03",
        "groups": ["GRP-product-a-architecture"],
        "roles": ["ROL-reader"],
        "grants": [],
        "denies": [],
    },
    "user-186": {
        "id": "USR-04",
        "groups": ["GRP-product-a-discovery"],
        "roles": ["ROL-author"],
        "grants": [],
        "denies": [],
    },
    "user-187": {
        "id": "USR-OP",
        "groups": ["GRP-foundation-operator"],
        "roles": ["ROL-operator"],
        "grants": [],
        "denies": [],
    },
    "user-188": {
        "id": "USR-RUN",
        "groups": ["GRP-product-a-runner"],
        "roles": ["ROL-runner"],
        "grants": [],
        "denies": [],
    },
}


def review_store() -> MemoryStore:
    data = deepcopy(SEED)
    data["users"] = deepcopy(REVIEW_USERS)
    return MemoryStore(seed=data)
