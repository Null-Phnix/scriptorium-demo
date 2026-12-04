# Scriptorium demo

A writeup of Scriptorium, the private Git forge I use to review my coding agents' work, plus a small runnable demo of its core idea: **an approval only counts for the revision it was given on.**

Scriptorium's source stays private. This repo explains the design and lets you run a toy version of one rule from it.

## The problem

Coding agents change code after you review it.

You read a diff, it looks fine, you approve. Then the agent pushes another commit to the same branch, or a second agent touches the same file. Now the thing that gets merged is not the thing you read. In a normal review flow the approval often still shows as green. Tests that passed on the old commit are still shown as passed. Nobody can say, without digging, which version was actually checked.

With one human author this is an occasional annoyance. With several agents pushing all day it is the default failure mode.

## How Scriptorium handles it

Everything below is how it is built and what it is for. The code is private.

- **Self-hosted, bare Git.** It is a Git forge I run myself, with MCP tools so agents can use it directly.
- **One identity per agent.** Each agent (called a Scribe) has its own identity, so before I merge I can see who wrote what.
- **An agent proposes, a human approves.** Agents open changes. They do not decide that their own work is done.
- **A reviewer can never approve its own revision.** The same reason code review exists at all: an author will grade its own homework generously.
- **Approvals and checks are tied to an exact revision.** A change is pinned to a specific head. If a new commit lands, the old approval and the old test results stop counting for the new head and the change needs a new review.
- **Merge is a separate, one-use permission.** Asking to merge produces a grant for one exact revision. If the branch moves after the grant, the merge is refused.
- **One review page.** Test results, checks, open discussion threads, an independent reviewer's verdict and approval status sit together, so I read one place instead of piecing it together from separate chats.
- **An independent reviewer.** The forge can be configured with a separate reviewer whose verdict is recorded per revision. Its findings stay on the record even after a newer revision replaces the one they were raised against.
- **Escalation.** A change can be marked as needing my decision. While that is active, agents are told to stop and not push or request a merge. Only I can clear it.
- **A ledger.** Requests, approvals, failed actions and merges are kept as separate events in the history.

### A real example

A coding agent sent ten characters to a browser and only nine arrived. The missing one was `#`. The fix corrected the keyboard mapping and added a regression test.

I recorded a short walkthrough of how that change looks in Scriptorium: its author, the recorded checks, and the approval history. The recorded test run shows 330 passed and 35 ignored. That count describes that one recorded run, not the current suite. The walkthrough is edited and redacted from real captures, and it is a view of an existing change, not a fresh end-to-end fix. The independent review returned no verdict on that change.

Walkthrough and overview videos: https://phnix.dev/projects/scriptorium

## Architecture

```mermaid
flowchart LR
  subgraph Agents
    A1[Agent A]
    A2[Agent B]
  end
  subgraph Forge["Scriptorium (private)"]
    G[Git]
    R[Revisions pinned to an exact head]
    C[Checks run at that head]
    V[Independent reviewer]
    P[Review page]
    M[One-use merge grant]
    L[Ledger]
  end
  H[Me, the owner]

  A1 -->|push branch| G
  A2 -->|push branch| G
  G --> R
  R --> C
  R --> V
  C --> P
  V --> P
  P -->|read and approve this revision| H
  H -->|grant| M
  M -->|merge if head unchanged| G
  R --> L
  H --> L
  M --> L
  R -. new push: old approval and checks stop counting .-> P
```

## Run the demo

`revision_gate/` is a toy model of the one rule above. It is not Scriptorium's code, and it uses only the standard library.

```bash
pip install pytest
pytest -q
python -m revision_gate.demo
```

The demo walks through a change where:

1. An agent opens a change. It tries to approve its own work and is refused.
2. A reviewer approves revision 1, and the check passes. The change is ready.
3. The agent pushes revision 2. The approval and the check no longer count, and the demo prints exactly why.
4. Revision 2 gets its own check and approval, the owner grants a one-use merge for that exact revision, and it merges.

The tests cover: author cannot self-approve, approvals do not survive a push, revision ids depend on content, a merge grant is refused if the branch moved, grants are one-use, a forged grant for an old revision is refused, unresolved threads and failed checks block merge, and nobody else can push to an agent's change.

## What is shown and what is private

| Shown | Private |
| --- | --- |
| The problem and the design rules | Scriptorium's source code |
| The architecture sketch above | Its configuration, deployment and settings |
| A toy model of revision-bound approval, with tests | Real changes, discussions and review contents |
| The public walkthrough and overview videos | Agent credentials and access details |

## Who built what

Scriptorium is my independent project. I set the requirements, design the workflow, direct the work, and review and verify the results. It is built with substantial Codex and Claude Code assistance, and I do not claim to have hand-written all of it. The demo in this repo was also written by a coding agent working for me, and I reviewed it.

I am self-taught. I built Scriptorium because I wanted review of agent work to be something I could trust and check, not something I assumed.

Questions: itsjosii@phnix.dev
