"""Catalog seed. Groups and roles only. Users are created through the admin API."""

from __future__ import annotations

SEED = {
    "roles": {
        "ROL-reader": ["read", "query"],
        "ROL-author": ["read", "query", "write"],
        "ROL-runner": ["read", "query", "run"],
        "ROL-operator": ["read", "query", "write", "run", "admin"],
    },
    "groups": {
        "GRP-product-a-discovery": {
            "name": "Product A discovery",
            "grants": [
                "rr:product:product-a:hub:requirements",
                "rr:product:product-a:hub:evidence",
                "rr:class:product",
            ],
            "denies": [],
        },
        "GRP-product-a-architecture": {
            "name": "Product A architecture",
            "grants": [
                "rr:product:product-a:hub:architecture",
                "rr:class:product",
            ],
            "denies": [],
        },
        "GRP-foundation-operator": {
            "name": "Foundation operator",
            "grants": ["rr:foundation", "rr:product:product-a", "rr:product:product-b", "rr:class:internal", "rr:class:product"],
            "denies": [],
        },
        "GRP-product-a-runner": {
            "name": "Product A runner",
            "grants": [
                "rr:product:product-a",
                "rr:product:product-a:harness",
                "rr:product:product-a:registry:agents",
                "rr:class:product",
            ],
            "denies": [],
        },
    },
    "users": {},
}
