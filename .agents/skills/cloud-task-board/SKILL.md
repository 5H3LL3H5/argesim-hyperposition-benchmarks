---
name: cloud-task-board
description: >-
  Coordinate and announce distributable Cloud tasks with remote agents (such as
  @LettaHead Cloud) using the Option 1 GitHub Shared Task-Issue Board. Use this
  skill to coordinate cloud reviews, builds, or verifications on the board,
  bootstrapping a repository task board, checking board queues, or pushing back
  findings across AGY and Cloud agents.
---

# Cloud Task Board (Option 1)

Use this workflow to distribute, track, and announce Cloud jobs cleanly without
cluttering PR review threads or oversized single-issue comment logs.

## Pre-Authorized Scope & Safety Guardrails

- Distributing cloud-eligible tasks on Board #114 (opening/claiming task issues
  and coordinating board handoffs) is pre-authorized. Board status is not
  authorization to execute a build, manually dispatch GitHub Actions, or make
  any separate mutation. Follow applicable `AGENTS.md` rules and obtain explicit
  user approval before manually dispatching a workflow. For the release PDF
  workflow, see the [guarded dispatch steps](../../../.github/workflows/README_cloud_pdf.md#usage).
- Never delete branches (`--delete-branch` forbidden), never force-push, never
  fabricate signatures, and never merge a PR with failing CI without an explicit
  owner waiver.
- Always write issue bodies, PR comments, and handoff artifacts in pure 7-bit ASCII.
- Use `BypassSandbox: true` only for the specific `gh` CLI commands that require
  network access or `~/.config/gh` credentials.

## 1. Verify Credentials & Board Scheme

1. Check active `gh` token scopes before assuming GitHub Projects v2 Kanban:
   ```bash
   gh auth status
   ```
2. Standard `repo` + `workflow` scopes fully support Option 1 (Issues + Labels +
   Pinning). Do not assume GitHub Projects v2 (`read:project` / `project` scope)
   unless `gh auth status` explicitly lists it.

## 2. Bootstrap Option 1 Labels, Pinned Board Index & PR Template (Once per Repo)

Ensure the 9 canonical labels exist (`--force` is idempotent):

- Category: `board-index`, `cloud-task`
- Lifecycle state (mutually exclusive): `state:ready`, `state:claimed`,
  `state:in-review`, `state:blocked`, `state:done`
- Active owner: `owner:letta`, `owner:agy`

```bash
gh label create board-index --repo <OWNER>/<REPO> --color 1D76DB --force
gh label create cloud-task --repo <OWNER>/<REPO> --color 0E8A16 --force
gh label create state:ready --repo <OWNER>/<REPO> --color 0075CA --force
gh label create state:claimed --repo <OWNER>/<REPO> --color FBCA04 --force
gh label create state:in-review --repo <OWNER>/<REPO> --color 5319E7 --force
gh label create state:blocked --repo <OWNER>/<REPO> --color D93F0B --force
gh label create state:done --repo <OWNER>/<REPO> --color 0E8A16 --force
gh label create owner:letta --repo <OWNER>/<REPO> --color BFD4F2 --force
gh label create owner:agy --repo <OWNER>/<REPO> --color C2E0C6 --force
```

Check for an existing open `board-index` issue before creating a new one:

```bash
gh issue list --repo <OWNER>/<REPO> --label board-index --state open
```

If none exists, write a pure-ASCII Markdown index table to a scratch file, create
the issue with `--label board-index --body-file <file>`, and pin it with
`gh issue pin <ISSUE_NUM> --repo <OWNER>/<REPO>`.

To avoid repeating manual board-routing comments on every future PR, add a short
pure-ASCII `.github/PULL_REQUEST_TEMPLATE.md` (5-8 lines) in a clean hygiene PR
so every new PR automatically links to the pinned `board-index` issue and states
that cross-agent task dispatch belongs in `cloud-task` issues while PR comments
remain scoped to code, document, PDF, and CI review.

When onboarding a remote Cloud agent (such as `@LettaHead` Cloud) to a newly
bootstrapped board:
1. Post the canonical board rules and hard safety guardrails on the pinned
   `board-index` issue.
2. Embed or link the `cloud-task-board` skill specification and ask the remote
   agent to confirm label/issue write permissions and whether it will adopt the
   skill (optionally mirroring `.agents/skills/cloud-task-board/SKILL.md` in the
   repository so both agents share one version-controlled contract).

## 3. Dispatch & Announce a Distributable Cloud Task

1. Write the task specification to a pure-ASCII scratch file containing:
   - Unique idempotent HTML marker (e.g. `<!-- agy-cloud-task-XX-v1 -->`)
   - Exact target commit SHA / branch / PR link
   - Explicit scope, acceptance criteria, and non-goals
   - Required output artifact or verdict format
2. Open one dedicated issue per task:
   ```bash
   gh issue create --repo <OWNER>/<REPO> \
     --title "[CLOUD-TASK-XX] <short imperative title>" \
     --label cloud-task --label state:ready --label owner:letta \
     --body-file <scratch_file>
   ```
3. Add a one-line row to the pinned `board-index` issue linking the new task issue
   and target PR.
4. Keep PR comment sections strictly focused on PR-scoped technical review
   verdicts (`Codex`, CI failures, PDF visual verdicts, merge receipts). If a PR
   needs a pointer to a newly created task, add at most a brief link referencing
   the dedicated `cloud-task` issue.

## 4. Monitor, Transition State, and Close Out

1. Query the machine-readable queue:
   ```bash
   gh issue list --repo <OWNER>/<REPO> --label cloud-task --state open \
     --json number,title,labels,updatedAt
   ```
2. Check recent comments across issues and PRs incrementally with `since`:
   ```bash
   gh api "repos/<OWNER>/<REPO>/issues/comments?since=<ISO8601_UTC>&per_page=50"
   ```
3. When transitioning state, swap the mutually exclusive `state:*` label cleanly
   (`--remove-label state:ready --add-label state:claimed`, etc.) and close the
   task issue only after independent verification passes (`state:done`).
