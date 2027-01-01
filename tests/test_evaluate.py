from redrover_rbac.evaluate import Access, allowed, label_allowed
from redrover_rbac.store import MemoryStore
from tests.fixtures import review_store


def test_unknown_subject_is_empty() -> None:
    access = MemoryStore().resolve("missing")
    assert access.grants == []
    assert access.actions == set()


def test_shipped_seed_has_no_users() -> None:
    store = MemoryStore()
    assert store.list_users() == []
    assert store.resolve("user-184").grants == []


def test_alex_reads_requirements_not_architecture() -> None:
    store = review_store()
    alex = store.resolve("user-184")
    req = [
        "rr:product:product-a",
        "rr:product:product-a:hub",
        "rr:product:product-a:hub:requirements",
        "rr:class:product",
    ]
    arch = [
        "rr:product:product-a",
        "rr:product:product-a:hub",
        "rr:product:product-a:hub:architecture",
        "rr:class:product",
    ]
    assert allowed(alex, "read", req)
    assert not allowed(alex, "read", arch)
    assert not allowed(alex, "write", req)


def test_blair_reads_architecture_not_requirements() -> None:
    blair = review_store().resolve("user-185")
    req = [
        "rr:product:product-a",
        "rr:product:product-a:hub",
        "rr:product:product-a:hub:requirements",
        "rr:class:product",
    ]
    arch = [
        "rr:product:product-a",
        "rr:product:product-a:hub",
        "rr:product:product-a:hub:architecture",
        "rr:class:product",
    ]
    assert allowed(blair, "read", arch)
    assert not allowed(blair, "read", req)


def test_casey_writes_requirements_not_architecture() -> None:
    casey = review_store().resolve("user-186")
    req = [
        "rr:product:product-a",
        "rr:product:product-a:hub",
        "rr:product:product-a:hub:requirements",
        "rr:class:product",
    ]
    arch = [
        "rr:product:product-a",
        "rr:product:product-a:hub",
        "rr:product:product-a:hub:architecture",
        "rr:class:product",
    ]
    assert allowed(casey, "write", req)
    assert not allowed(casey, "write", arch)


def test_nested_deny_hides_architecture() -> None:
    access = Access(
        sub="user-184",
        actions={"read", "query"},
        grants=["rr:product:product-a"],
        denies=["rr:product:product-a:hub:architecture"],
    )
    assert label_allowed(access, "rr:product:product-a:hub:requirements")
    assert not label_allowed(access, "rr:product:product-a:hub:architecture")


def test_collection_grant_covers_parent_document_labels() -> None:
    alex = review_store().resolve("user-184")
    assert label_allowed(alex, "rr:product:product-a")
    assert label_allowed(alex, "rr:product:product-a:hub")
    assert not label_allowed(alex, "rr:product:product-a:hub:architecture")


def test_longer_grant_reopens_nested_label() -> None:
    access = Access(
        sub="user-184",
        actions={"read"},
        grants=["rr:product:product-a", "rr:product:product-a:hub:architecture:ADR-01"],
        denies=["rr:product:product-a:hub:architecture"],
    )
    assert label_allowed(access, "rr:product:product-a:hub:architecture:ADR-01")
    assert not label_allowed(access, "rr:product:product-a:hub:architecture:ADR-02")
