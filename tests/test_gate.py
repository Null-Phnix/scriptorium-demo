import pytest

from revision_gate import Forge, GateError, Mandate


def proposed(forge=None):
    forge = forge or Forge()
    change = forge.propose("agent", "fix", {"a.py": "x = 1"})
    return forge, change


def ready(forge, change):
    rev = change.head.id
    forge.record_check(change, rev, True)
    forge.approve(change, "reviewer", rev)
    return rev


def test_happy_path_merges():
    forge, change = proposed()
    rev = ready(forge, change)
    forge.merge(change, forge.grant_mandate(change, rev))
    assert change.merged_revision == rev


def test_author_cannot_approve_own_revision():
    forge, change = proposed()
    with pytest.raises(GateError, match="own revision"):
        forge.approve(change, "agent", change.head.id)


def test_approval_does_not_survive_a_new_push():
    forge, change = proposed()
    ready(forge, change)
    forge.push(change, "agent", {"a.py": "x = 2"})
    blockers = forge.blockers(change)
    assert any("no approval on the current revision" in b for b in blockers)
    assert any("no passing check" in b for b in blockers)


def test_revision_id_depends_on_content():
    forge, change = proposed()
    first = change.head.id
    forge.push(change, "agent", {"a.py": "x = 2"})
    assert change.head.id != first


def test_same_content_gives_same_id():
    forge = Forge()
    a = forge.propose("agent", "one", {"a.py": "x = 1"})
    b = forge.propose("agent", "two", {"a.py": "x = 1"})
    assert a.head.id == b.head.id


def test_mandate_is_refused_if_branch_moved():
    forge, change = proposed()
    rev = ready(forge, change)
    mandate = forge.grant_mandate(change, rev)
    forge.push(change, "agent", {"a.py": "x = 2"})
    with pytest.raises(GateError, match="branch moved"):
        forge.merge(change, mandate)


def test_mandate_is_one_use():
    forge, change = proposed()
    rev = ready(forge, change)
    mandate = forge.grant_mandate(change, rev)
    forge.merge(change, mandate)
    with pytest.raises(GateError, match="already used"):
        forge.merge(change, mandate)


def test_forged_mandate_for_stale_revision_is_refused():
    forge, change = proposed()
    old = ready(forge, change)
    forge.push(change, "agent", {"a.py": "x = 2"})
    with pytest.raises(GateError):
        forge.merge(change, Mandate(change.id, old, "owner"))


def test_unresolved_threads_block_merge():
    forge, change = proposed()
    rev = ready(forge, change)
    change.open_threads = 1
    with pytest.raises(GateError, match="unresolved"):
        forge.grant_mandate(change, rev)


def test_failed_check_blocks_merge():
    forge, change = proposed()
    rev = change.head.id
    forge.approve(change, "reviewer", rev)
    forge.record_check(change, rev, False)
    with pytest.raises(GateError, match="passing check"):
        forge.grant_mandate(change, rev)


def test_only_the_owner_agent_can_push_to_its_change():
    forge, change = proposed()
    with pytest.raises(GateError, match="does not own"):
        forge.push(change, "someone-else", {"a.py": "x = 3"})


def test_cannot_push_after_merge():
    forge, change = proposed()
    rev = ready(forge, change)
    forge.merge(change, forge.grant_mandate(change, rev))
    with pytest.raises(GateError, match="already merged"):
        forge.push(change, "agent", {"a.py": "x = 4"})
