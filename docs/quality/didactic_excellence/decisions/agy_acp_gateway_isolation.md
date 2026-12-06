# Architectural Decision: AGY ACP Gateway Isolation (`WP-INFRA-ACP-01`)

- **Status**: `ACTIVE_BINDING`
- **Work Package**: `WP-INFRA-ACP-01`
- **Target Deliverable Path**: `/home/lstenzel/teamwork_projects/agy_acp_gateway/`
- **Execution Dependency**: `WP-M14-02` (Completed M14 Release Acceptance)
- **Protected Session ID**: `0dbe011b-0a8d-44f6-bc33-d209d252a3b0` (strictly non-touch)

---

## 1. Repository & Timeline Isolation

1. **Separate Deliverable Path**:
   - `WP-INFRA-ACP-01` MUST be implemented exclusively in the isolated project directory `/home/lstenzel/teamwork_projects/agy_acp_gateway/`.
   - No runtime gateway daemon code, ACP transport adapters, or gateway state files may be mixed into `/home/lstenzel/teamwork_projects/argesim_hyperposition_benchmarks/`.
2. **Post-M14 Scheduling Dependency**:
   - In `docs/quality/didactic_excellence/execution_plan.yaml`, `WP-INFRA-ACP-01` depends explicitly on `WP-M14-02` (final M14 release acceptance).
   - `WP-INFRA-ACP-01` MUST NOT block, delay, or gate any textbook milestone (`M10` through `M14`) or PDF/release verification.

---

## 2. Strict Non-Touch Safeguard (`0dbe011b-0a8d-44f6-bc33-d209d252a3b0`)

1. `WP-INFRA-ACP-01` and all test harnesses in `/home/lstenzel/teamwork_projects/agy_acp_gateway/` MUST **strictly never attach to, resume, intercept, signal, or mutate** conversation/session `0dbe011b-0a8d-44f6-bc33-d209d252a3b0` or live Teamwork run `b992c7f5-4a8b-4222-8eae-148b47762895`.
2. Automated tests MUST run against synthetic mock stdio processes or freshly provisioned ephemeral test sessions inside disk-backed `TMPDIR`, with an explicit denylist guard rejecting any attachment attempt targeting `0dbe011b-0a8d-44f6-bc33-d209d252a3b0`.

---

## 3. Authorization Boundaries for `agy acp --stdio --dangerously-skip-permissions`

Because `agy acp --stdio --dangerously-skip-permissions` bypasses interactive tool-approval prompts inside the spawned child process, the gateway MUST enforce compensating containment boundaries at the gateway layer:

1. **Fail-Closed Explicit Opt-In**:
   - `--dangerously-skip-permissions` is NEVER enabled by default. It requires an explicit signed/configured workspace policy flag plus a narrow per-session capability manifest.
2. **Workspace & Filesystem Containment**:
   - Spawned ACP processes are pinned to an explicitly allowlisted project root (`--add-dir` / isolated `cwd`) with canonical path traversal checks rejecting escapes outside the authorized root and rejecting writes to protected governance/session directories.
3. **Process, Resource & Non-Recursive Limits**:
   - Subprocesses inherit `TMPDIR`/`TMP`/`TEMP` on disk-backed storage (never RAM-backed `/tmp`), enforce bounded memory/timeout/concurrency quotas, and prohibit recursive self-spawning of unconstrained gateway instances.
4. **Structured Audit Logging**:
   - Every ACP session start, capability grant, stdio frame metadata, and termination status is logged with UTC timestamps and caller identity (without leaking credentials or raw secrets).

---

## 4. Dual-Consumer, Cursor, and Security Acceptance Requirements

Before `WP-INFRA-ACP-01` can pass acceptance verification (`Reviewer F` + `Auditor`), it MUST satisfy:

1. **Dual-Consumer Fan-Out Isolation**:
   - Multiple concurrent consumers (e.g., primary UI client and secondary observer/telemetry consumer) MUST read independent event streams without mutating or starving each other's delivery state.
   - Slow or disconnected consumers MUST be bounded by finite ring/cursor buffers and clean eviction rather than blocking the primary producer or leaking unbounded memory.
2. **Monotonic Cursor & Replay Semantics**:
   - Every ACP event carries a strictly monotonic sequence cursor `(session_id, seq_id)`.
   - Reconnecting with `after_seq` replays missed events deterministically with zero silent gaps and zero duplicate delivery for already-acked sequences; out-of-window cursors fail explicitly with a structured `cursor_expired` error.
3. **Security & Boundary Acceptance Tests**:
   - Reject unauthenticated or cross-tenant session attach attempts (including explicit negative test for `0dbe011b-0a8d-44f6-bc33-d209d252a3b0`).
   - Reject path-traversal, disallowed tool/command escapes, oversized stdio frames, and unauthorized `--dangerously-skip-permissions` invocations.
   - Pass pure 7-bit ASCII, lint, and full unit/integration test suites inside `/home/lstenzel/teamwork_projects/agy_acp_gateway/`.
