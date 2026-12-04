"""A toy model of revision-bound approval.

This is not Scriptorium's code. It is a small, self-contained sketch of one
idea from it: an approval or a passing check is a fact about one exact
revision. When the branch moves, the old facts stop counting.

Standard library only.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field


class GateError(Exception):
    """Raised when an action is refused. The message says which gate failed."""


@dataclass(frozen=True)
class Revision:
    """One immutable snapshot of a change. The id is a hash of the content."""

    number: int
    author: str
    files: tuple[tuple[str, str], ...]

    @property
    def id(self) -> str:
        h = hashlib.sha256()
        for path, text in sorted(self.files):
            h.update(path.encode())
            h.update(b"\0")
            h.update(text.encode())
            h.update(b"\0")
        return h.hexdigest()[:12]


@dataclass(frozen=True)
class Mandate:
    """A one-use permission to merge one exact revision."""

    change_id: int
    revision_id: str
    granted_by: str


@dataclass
class Change:
    id: int
    title: str
    author: str
    revisions: list[Revision] = field(default_factory=list)
    approvals: list[tuple[str, str]] = field(default_factory=list)  # (reviewer, revision id)
    checks: dict[str, bool] = field(default_factory=dict)  # revision id -> passed
    open_threads: int = 0
    merged_revision: str | None = None

    @property
    def head(self) -> Revision:
        return self.revisions[-1]


class Forge:
    """Tracks changes and decides what may merge."""

    def __init__(self, owner: str = "owner") -> None:
        self.owner = owner
        self._changes: dict[int, Change] = {}
        self._spent: set[tuple[int, str]] = set()
        self.ledger: list[str] = []

    def _log(self, line: str) -> None:
        self.ledger.append(line)

    def propose(self, author: str, title: str, files: dict[str, str]) -> Change:
        """An agent proposes a change. It cannot merge it."""
        change = Change(id=len(self._changes) + 1, title=title, author=author)
        self._changes[change.id] = change
        self._push(change, author, files)
        return change

    def push(self, change: Change, author: str, files: dict[str, str]) -> Revision:
        """Push a new revision. Earlier approvals and checks do not carry over."""
        if change.merged_revision is not None:
            raise GateError("change is already merged")
        if author != change.author:
            raise GateError(f"{author} does not own change {change.id}")
        return self._push(change, author, files)

    def _push(self, change: Change, author: str, files: dict[str, str]) -> Revision:
        rev = Revision(number=len(change.revisions) + 1, author=author, files=tuple(files.items()))
        change.revisions.append(rev)
        self._log(f"change {change.id}: revision {rev.number} ({rev.id}) pushed by {author}")
        return rev

    def record_check(self, change: Change, revision_id: str, passed: bool) -> None:
        change.checks[revision_id] = passed
        self._log(f"change {change.id}: check on {revision_id} {'passed' if passed else 'failed'}")

    def approve(self, change: Change, reviewer: str, revision_id: str) -> None:
        """Approve one exact revision. An author cannot approve its own work."""
        if reviewer == change.author:
            raise GateError(f"{reviewer} cannot approve its own revision")
        if revision_id not in {r.id for r in change.revisions}:
            raise GateError(f"unknown revision {revision_id}")
        change.approvals.append((reviewer, revision_id))
        self._log(f"change {change.id}: {reviewer} approved {revision_id}")

    def blockers(self, change: Change) -> list[str]:
        """Why this change cannot merge right now. Empty means it can."""
        head = change.head.id
        out: list[str] = []
        if not any(rev == head and who != change.author for who, rev in change.approvals):
            stale = [rev for _, rev in change.approvals if rev != head]
            out.append(
                "no approval on the current revision"
                + (f" (approved {stale[-1]}, head is {head})" if stale else "")
            )
        if change.checks.get(head) is not True:
            out.append("no passing check on the current revision")
        if change.open_threads:
            out.append(f"{change.open_threads} unresolved review thread(s)")
        return out

    def grant_mandate(self, change: Change, revision_id: str) -> Mandate:
        """The owner grants a one-use merge for an exact revision, if gates are clear."""
        if revision_id != change.head.id:
            raise GateError(f"{revision_id} is not the current revision ({change.head.id})")
        blockers = self.blockers(change)
        if blockers:
            raise GateError("; ".join(blockers))
        self._log(f"change {change.id}: {self.owner} granted merge of {revision_id}")
        return Mandate(change.id, revision_id, self.owner)

    def merge(self, change: Change, mandate: Mandate) -> None:
        """Merge only if the mandate names the head as it is right now, and is unspent."""
        if (mandate.change_id, mandate.revision_id) in self._spent:
            raise GateError("mandate already used")
        if mandate.change_id != change.id or mandate.revision_id != change.head.id:
            raise GateError("branch moved since the mandate was granted")
        blockers = self.blockers(change)
        if blockers:
            raise GateError("; ".join(blockers))
        self._spent.add((mandate.change_id, mandate.revision_id))
        change.merged_revision = mandate.revision_id
        self._log(f"change {change.id}: merged {mandate.revision_id}")
