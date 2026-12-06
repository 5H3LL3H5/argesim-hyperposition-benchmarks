# Empirical Inspection: Antigravity CLI (`agy 1.5.24`) Workflow & Agent Integration

- **Status**: `ACTIVE_BINDING`
- **Mission**: ARGESIM v11.0 (M8-M14) (`WP-M10-AGY-01`)
- **Inspected Binary**: `/home/lstenzel/.local/bin/agy` (`1.5.24`)
- **Verification Date (UTC)**: `2026-12-05`
- **Authoritative Local Sources Inspected**:
  - `agy --version`, `agy --help`, `agy agent --help`, `agy help plugin`, `agy --add-dir . agents`, `agy models`
  - `/home/lstenzel/.gemini/antigravity-cli/builtin/skills/agy-customizations/SKILL.md`
  - `/home/lstenzel/.gemini/antigravity-cli/builtin/skills/agy-customizations/docs/skills.md`
  - `/home/lstenzel/.gemini/antigravity-cli/builtin/skills/agy-customizations/docs/json_configs.md`
  - `/home/lstenzel/.gemini/antigravity-cli/builtin/skills/migrate-workflows/SKILL.md`
  - `/home/lstenzel/.gemini/antigravity-cli/builtin/skills/run-workflow/SKILL.md`
  - `/home/lstenzel/.gemini/antigravity-cli/builtin/skills/antigravity_guide/SKILL.md`
  - `/home/lstenzel/.gemini/antigravity-cli/builtin/skills/antigravity_guide/references/cli.md`

---

## 1. Empirically Verified CLI Surface (`agy 1.5.24`)

1. **CLI Version**: `agy --version` -> `1.5.24`.
2. **Relevant Supported Flags** (`agy --help`):
   - `--add-dir <dir>` (repeatable workspace directory registration)
   - `--agent <name>` (select custom agent definition)
   - `-p` / `--print` (non-interactive single-turn execution)
   - `--print-timeout <duration>`
   - `--sandbox` and `--mode <accept-edits|auto|plan>` (`--sandbox --mode plan` enforces read-only execution)
   - `--model <id>` and `--effort <low|medium|high|xhigh|max>`
   - `--json-schema <json-or-path>` and `--output-format <text|json|stream-json>`
   - `--settings <json-or-path>` (ephemeral session-only settings override; never saved to `~/.gemini/antigravity-cli/settings.json`)
   - `--disable-slash-commands` (disables slash-command and skill expansion in print mode)
   - `-c` / `--continue`, `-r` / `--conversation` / `--resume`
3. **Relevant Supported Subcommands** (`agy --help`):
   - `acp`, `agent` / `agents`, `changelog`, `conversations`, `help`, `install`, `mcp`, `mic-serve`, `models`, `plugin` / `plugins`, `remote-control`, `update`, `usage`.
4. **Configuration File**:
   - `~/.gemini/antigravity-cli/settings.json` (verified read-only; NOT modified).
   - Host `settings.json` currently permits `"command(*)"` in `permissions.allow`, which means `read_file` inside headless `-p` requires either per-session `--settings '{"permissions":{"allow":["read_file(*)"]}}'` or `--dangerously-skip-permissions`.
   - Using `--sandbox --mode plan --settings '{"permissions":{"allow":["read_file(*)"]}}'` enables read-only file inspection in headless `-p` **without** mutating host settings and **without** granting write/edit permissions.

---

## 2. Empirical Discovery & Invocation Checks

All probes below were executed with disk-backed `TMPDIR` and `--sandbox --mode plan`:

1. **`.agents/skills/<name>/SKILL.md` (SUPPORTED & ACTIVE)**:
   - Built-in `migrate-workflows/SKILL.md` documents that `.agents/workflows/*.md` is deprecated and replaced by `.agents/skills/<name>/SKILL.md`, which provides first-class `/<name>` slash-command support and semantic agent discovery.
   - Empirical check (`$TMPDIR/agy_probe/.agents/skills/probe-skill/SKILL.md`, invoking `agy --add-dir "$PROBE_DIR" --sandbox --mode plan -p "/probe-skill" --output-format json`):
     - `status: "SUCCESS"`, `response: "PROBE_SKILL_LOADED\n"`, `duration_seconds: 5.47`.
     - Confirms `/<skill-name>` expands directly in `agy -p` print mode.

2. **`.agents/workflows/*.md` (DEPRECATED / UNSUPPORTED SLASH EXPANSION)**:
   - Empirical check (`$TMPDIR/agy_probe/.agents/workflows/probe_wf.md`, invoking `agy --add-dir "$PROBE_DIR" --sandbox --mode plan -p "/probe_wf" --output-format json`):
     - Did **not** expand as a native slash command; the agent attempted a manual `read_file` fallback (`denied_actions: [{"action": "read_file"}]`).

3. **`.gemini/workflows/*.md` (UNSUPPORTED SLASH EXPANSION)**:
   - Empirical check (`$TMPDIR/agy_probe2/.gemini/workflows/probe_gem.md`, invoking `agy --add-dir "$PROBE_DIR" --sandbox --mode plan -p "/probe_gem" --output-format json`):
     - Did **not** expand as a native slash command; the agent attempted a manual `read_file` fallback (`denied_actions: [{"action": "read_file"}]`).

4. **`.agents/agents/*.md` Discovery & `--agent` Invocation**:
   - Without `--add-dir` outside the repo: `agy --agent reviewer_a_math ...` failed with exit error `unknown agent "reviewer_a_math" (no custom agents are available)`.
   - `agy --add-dir . agents` exited `0` with empty stdout in headless subshell.
   - With `--add-dir <repo> --agent reviewer_a_math --sandbox --mode plan`:
     - Without `--settings`: `read_file` was auto-denied in headless mode (`denied_actions: [{"action": "read_file"}]`).
     - With `--settings '{"permissions":{"allow":["read_file(*)"]}}'`: `status: "SUCCESS"`, read lines 1-10 of `book/canonical/band1/ch05_ode_explizit.tex`, returned exact German chapter title and `READ_FILE_OK` (`duration_seconds: 15.91`).

5. **Model / Effort / Plan-Mode Behavior in Print Mode (`-p`)**:
   - `--model <tier-suffixed-id>` (e.g., `gemini-4-neon-high`) conflicts with an explicit `--effort` flag (`error: --model gemini-4-neon-high conflicts with --effort=medium`). Only pass `--effort` when `--model` does not embed an effort suffix, or pass the explicit model ID alone.
   - `--mode plan` injects the system `/plan` instruction (`"permission_mode": "request-review"`, `"expanded_commands": [{"name": "plan", "type": "system"}]`). In headless read-only reviewer invocations, prompts must explicitly instruct the specialist not to create plan artifacts or ask user questions and to return the verification verdict directly; `claude-sonnet-5-5-medium` completed bounded chapter & delta reviews cleanly in `21-51 s` under `--sandbox --mode plan`.

6. **CLI Workflow Subcommands & `run_workflow` Tool**:
   - `agy --help` confirms there is **no** `agy workflow` or `agy run-workflow` CLI subcommand.
   - `/home/lstenzel/.gemini/antigravity-cli/builtin/skills/run-workflow/SKILL.md` documents `run_workflow(...)`, a Python-based interactive model tool (`agent`, `parallel`, `pipeline`, `phase`) available only inside an active agent session (not as a standalone shell subcommand).

---

## 3. Unsupported Features & Implemented Supported Alternatives

| Feature / Convention | Empirical Status in `agy 1.5.24` | Implemented Supported Alternative |
|---|---|---|
| `.agents/workflows/*.md` slash commands | Deprecated; `/<name>` does not expand | `.agents/skills/w01..w10-*/SKILL.md` + `.agents/skills/didactic-gates/SKILL.md` (first-class `/<name>` slash commands) |
| `.gemini/workflows/*.md` slash commands | Unsupported; `/<name>` does not expand | `.agents/skills/<name>/SKILL.md` + `.agents/skills.json` if external paths needed |
| `agy run-workflow` / `agy workflow` CLI subcommand | Does not exist in `agy --help` | `python3 tools/review_workflows/dispatch_workflow.py` + `w01`..`w10_*.py` + `run_didactic_gates.py` |
| `agy agents` CLI listing | Returns empty stdout in headless shell | Direct `.agents/agents/*.md` registry (`agent_registry.json`) + `agy --add-dir <repo> --agent <role>` |
| Implicit `read_file` in headless `-p` | Auto-denied under default host settings | Per-session `--settings '{"permissions":{"allow":["read_file(*)"]}}'` with `--sandbox --mode plan` (host settings untouched) |
| Nested `/run-workflow` or `/boost` CLI call | Interactive-session-only | Subprocess `agy --add-dir <repo> -p --agent <role> --sandbox --mode plan --effort xhigh --settings ...` |

---

## 4. Parameter & Contract Conventions for Native Integration

1. **Native Slash Entry Points**: `.agents/skills/<workflow-slug>/SKILL.md` using valid lowercase-hyphenated `name` and third-person `description` frontmatter, mapping directly to `tools/review_workflows/dispatch_workflow.py` with typed CLI arguments (`--workflow`, `--chapter`, `--role`, `--base`, `--head`, `--gate`, `--resume-run`, `--review-mode`, `--dry-run`, `--execute`).
2. **Fresh Specialist Contexts**: Always invoke via `agy --add-dir <repo> -p <prompt> --agent <role> --sandbox --mode plan --settings '{"permissions":{"allow":["read_file(*)"]}}' --output-format json`, propagating disk-backed `TMPDIR`, `TMP`, `TEMP` and single-thread BLAS variables.
3. **Substantive Evidence Gate**: Never treat `returncode == 0` or metadata-only payloads as review acceptance; require non-empty substantive findings/coverage or verified prose/numerical evidence (`substantive_evidence_verified: true`).
