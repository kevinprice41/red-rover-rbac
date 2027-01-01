"""Longest-prefix grant and deny evaluation. Deny by default."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Access:
    sub: str
    actions: set[str] = field(default_factory=set)
    grants: list[str] = field(default_factory=list)
    denies: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "sub": self.sub,
            "actions": sorted(self.actions),
            "grants": list(self.grants),
            "denies": list(self.denies),
        }


def covers(rule: str, label: str) -> bool:
    return label == rule or label.startswith(rule + ":")


def longest_match(rules: list[str], label: str) -> str | None:
    matched = [rule for rule in rules if covers(rule, label)]
    if not matched:
        return None
    return max(matched, key=len)


def grant_for(grants: list[str], label: str) -> str | None:
    covering = longest_match(grants, label)
    nested = [grant for grant in grants if grant == label or grant.startswith(label + ":")]
    nested_grant = max(nested, key=len) if nested else None
    if covering and nested_grant:
        return covering if len(covering) >= len(nested_grant) else nested_grant
    return covering or nested_grant


def label_allowed(access: Access, label: str) -> bool:
    grant = grant_for(access.grants, label)
    deny = longest_match(access.denies, label)
    if not grant:
        return False
    if deny and len(deny) >= len(grant):
        return False
    return True


def allowed(access: Access, action: str, labels: list[str]) -> bool:
    if action not in access.actions:
        return False
    return all(label_allowed(access, label) for label in labels)
