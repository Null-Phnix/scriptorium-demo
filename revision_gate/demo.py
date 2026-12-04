"""Run the story: python -m revision_gate.demo"""
from .model import Forge, GateError


def main() -> None:
    forge = Forge(owner="owner")
    change = forge.propose("agent-a", "Fix keyboard mapping", {"keys.py": "MAP = {'#': 0x33}"})
    first = change.head.id
    forge.record_check(change, first, True)

    try:
        forge.approve(change, "agent-a", first)
    except GateError as e:
        print(f"refused: {e}")

    forge.approve(change, "reviewer", first)
    print(f"blockers at {first}: {forge.blockers(change) or 'none'}")

    forge.push(change, "agent-a", {"keys.py": "MAP = {'#': 0x33, '@': 0x1f}"})
    print(f"after a new push, blockers: {forge.blockers(change)}")

    second = change.head.id
    forge.record_check(change, second, True)
    forge.approve(change, "reviewer", second)
    mandate = forge.grant_mandate(change, second)
    forge.merge(change, mandate)
    print(f"merged {change.merged_revision}\n")
    print("\n".join(forge.ledger))


if __name__ == "__main__":
    main()
