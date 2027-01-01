# 001 RBAC grant service

| Field | Value |
| --- | --- |
| sequence | `001` |
| date | 2027-01-01 |
| title | RBAC grant service |
| supersedes | none |
| baseline | empty repository |
| repository | `red-rover-rbac` |
| status | implemented |

Repository history: [`../README.md`](../README.md).

## Requirements artifacts

- User request, 2027-01-01: protect foundation components with nested labels and JWT claims; manage grants in a separate RBAC application
- User clarification, 2027-01-01: grants are user-specific; groups bundle grants; roles are global actions scoped to those grants; deny by default with nested deny under a grant
- Reference Architecture and Foundation Structure tabs of [`red-rover-foundation/.docs/red-rover-foundation.drawio`](/Users/kevinprice41/Development/RedRover/red-rover-foundation/.docs/red-rover-foundation.drawio)
- Companion designs in hub, graph, harness, gitops, and local

## Documents

| Document | Contents |
| --- | --- |
| [design.md](design.md) | Access model, store, HTTP contract, evaluation, deployment shape, tests, lint |
| [plan.md](plan.md) | Execution order for this design |

Companion enhancements for the same change:

- `red-rover-hub/.docs/tech-design/001/`
- `red-rover-graph/.docs/tech-design/001/`
- `red-rover-agent-harness/.docs/tech-design/001/`
- `red-rover-gitops/.docs/tech-design/003/`
- `red-rover-local/.docs/tech-design/003/`

This repository owns the RBAC application: users, groups, roles, grants, denies, and access evaluation.
