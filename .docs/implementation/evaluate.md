# Evaluation

`src/redrover_rbac/evaluate.py` holds the longest-prefix grant and deny rule. Access is deny by default.

`Access` carries `sub`, `actions`, `grants`, and `denies`. `as_dict()` sorts actions and leaves grant and deny order unchanged.

## Cover and longest match

A rule covers a label when the label equals the rule or starts with `rule + ":"`.

```text
grant rr:product:product-a
  covers rr:product:product-a
  covers rr:product:product-a:hub:requirements
```

`longest_match(rules, label)` returns the longest covering rule, or `None`.

## grant_for

`grant_for(grants, label)` returns the grant used for that label:

1. `covering` is the longest grant that covers the label.
2. `nested` is every grant that equals the label or starts with `label + ":"`.
3. `nested_grant` is the longest nested grant, or `None`.
4. When both exist, return the longer of `covering` and `nested_grant`.
5. Otherwise return whichever exists.

A collection grant such as `rr:product:product-a:hub:requirements` therefore covers the parent document labels `rr:product:product-a` and `rr:product:product-a:hub`. Tests assert that Alex is allowed those parent labels.

```mermaid
flowchart TD
  Label["resource label"]
  Cover["longest grant that covers the label"]
  Nested["longest grant under the label"]
  Pick["longer of covering and nested"]
  Deny["longest deny that covers the label"]
  NoGrant{"grant present"}
  DenyWins{"deny length >= grant length"}
  Allow["label allowed"]
  Refuse["label denied"]

  Label --> Cover
  Label --> Nested
  Cover --> Pick
  Nested --> Pick
  Label --> Deny
  Pick --> NoGrant
  NoGrant -->|no| Refuse
  NoGrant -->|yes| DenyWins
  Deny --> DenyWins
  DenyWins -->|yes| Refuse
  DenyWins -->|no| Allow
```

## Label rule

`label_allowed(access, label)`:

1. `grant = grant_for(access.grants, label)`
2. `deny = longest_match(access.denies, label)`
3. No grant: deny
4. Deny present and `len(deny) >= len(grant)`: deny
5. Otherwise allow

Equal length denies. A longer deny closes a granted tree. A later, longer grant reopens only that nested label.

```text
grants: rr:product:product-a
denies: rr:product:product-a:hub:architecture

rr:product:product-a:hub:requirements     allowed
rr:product:product-a:hub:architecture     denied

grants also: rr:product:product-a:hub:architecture:ADR-01

ADR-01                                    allowed
ADR-02                                    denied
```

Deny matching uses `longest_match` only. A deny under a parent label does not close that parent through the nested-grant path.

## Resource rule

`allowed(access, action, labels)` is true only when `action` is in `access.actions` and every label is allowed.

A role never lists labels. `ROL-reader` means the user may `read` and `query` wherever grants allow and denies do not close.

Empty `labels` is allowed when the user holds the action, because `all([])` is true.

## Resolve union

Stores build `Access` as:

```text
grants  = personal grants, then each group grant
denies  = personal denies, then each group deny
actions = union of role actions
```

`_unique` keeps first-seen grant and deny strings. Unknown subjects return empty grants, denies, and actions.

Callers that filter lists load `/v1/subjects/{sub}/access` and can apply the same functions locally. Single-resource checks may call `/v1/evaluate`.
