#!/usr/bin/env python3
"""Parse RBAC Kubernetes manifests."""

from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = ROOT / "deploy" / "kustomize" / "base"


def main() -> int:
    files = sorted(BASE.glob("*.yaml"))
    if not files:
        print("no base manifests", file=sys.stderr)
        return 1
    for path in files:
        text = path.read_text()
        if "kind:" not in text:
            print(f"{path} is missing kind", file=sys.stderr)
            return 1
    deployment = (BASE / "deployment.yaml").read_text()
    for required in ("JWKS_URL", "ISSUER_URL", "foundations", "rbac_writer"):
        if required not in deployment and required not in (BASE / "configmap.yaml").read_text():
            print(f"missing {required}", file=sys.stderr)
            return 1
    if "rbacWriterPassword" in deployment:
        print("deployment.yaml: ClickHouse password key must be rbac_writer", file=sys.stderr)
        return 1
    print(f"parsed {len(files)} manifests")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
