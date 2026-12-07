# Execution Pack: `Usage Mode` (Subscription Quota / `$0` Extra API)

Use this pack alongside `SKILL.md` when the user chooses **`Usage Mode`** — running inside a
subscription-backed IDE or CLI coding agent (**Antigravity**, **Claude Code**, **OpenAI Codex**,
or **Cursor**) without spending pay-per-token REST API credits.

## 1. Core Design Shift: Protect Quota & Turns (Not Per-Token Cache TTL)

| Constraint | `API Mode` Concern | `Usage Mode` Rule |
| :--- | :--- | :--- |
| **Primary Budget** | USD spend (`BudgetTracker`) | Rolling 5-hour / weekly subscription quota & turn count |
| **Session Isolation** | `isolated_session=True` in SDK | Launch a **brand-new read-only subagent** (`EnableWriteTools=False` / reviewer agent) with zero builder chat history |
| **Long Compute (`>=90s`)** | Expires short implicit cache TTL | **NEVER** keep 1–15h builds/renders attached to a polling chat loop (30-minute auto-wakeups silently drain subscription quota!). Write a resumable `.ps1`/`.sh` script and hand it off or run detached |
| **Context Bloat** | Programmatic reset at `140K–150K` tokens | Keep a concise on-disk `STATE.md` + `BUILD_MANIFEST.md`; use `/compact` or spawn a fresh worker subagent reading from disk whenever turns grow long |
| **Parallel Fan-Out** | Canary warm-up + 5–30 workers | Cap concurrent subagents to **`3–6` disjoint file-ownership scopes** to avoid hitting burst rate limits |
| **L1 Rollback Cap** | Automated `Max 5–12` rounds | Cap autonomous L1 Judge rounds at **`Max 2–3`** before escalating cleanly to Phase 4 Human L2 |

---

## 2. Native Subagent Tier Mapping by Host Agent

Map the three universal tiers (`T_FAST` / `T_BUILDER` / `T_FRONTIER`) to your host agent's built-in
subagent selector:

| Universal Tier | Antigravity (AGY) | Claude Code | OpenAI Codex / Cursor |
| :--- | :--- | :--- | :--- |
| **`T_FAST`** | `invoke_subagent(..., Model="flash")` | Fast/Haiku subagent (`Task` tool) | Fast/mini subagent or lightweight worker |
| **`T_BUILDER`** | Main session or `invoke_subagent(..., Model="inherit")` | Default primary coding session (`Sonnet`) | Default primary coding model |
| **`T_FRONTIER`** | `define_subagent(..., EnableWriteTools=False)` + `invoke_subagent(..., Model="pro")` | Fresh read-only reviewer subagent (`Opus`) | Fresh read-only frontier review session |

*Remember the Phase 2a Capability-Floor Rule:* For complex 3D shaders, WebGL engines, or audio DSP,
keep Phase 2a on **`T_BUILDER`** (`inherit`), not a fast/mini tier.

---

## 3. Step-by-Step `Usage Mode` Execution Protocol

### Phase 1: Blueprint & Zero-SDK Contract Lock
1. Create `MASTER_BLUEPRINT.md` and `MODULE_CONTRACTS.json` (plus a deterministic Golden Snapshot test suite if refactoring an existing codebase).
2. Lock both contract files with SHA-256 using the zero-dependency stdlib CLI (requires **zero** API SDKs):
   ```bash
   python scripts/contract_lock.py lock MASTER_BLUEPRINT.md MODULE_CONTRACTS.json --manifest .contract_lock.json
   ```
   *(Optional: mark files read-only via `--readonly` so builders cannot accidentally overwrite them.)*

### Phase 2: Bottom-Up Build + Detached Compute + Local Probes
1. **Tightly-coupled single codebase (`Tier XL` / WebGL app):** Build coherently in **one** `T_BUILDER` session. Do not split tightly-coupled state across 3 subagents.
2. **Decoupled monolith split / FFI migration (`2,000+` LOC):** Spawn **`3–6` parallel subagents**, each owning disjoint files listed in `MODULE_CONTRACTS.json`.
3. **Verify contract immutability & run tests:**
   ```bash
   python scripts/contract_lock.py verify --manifest .contract_lock.json
   ```
4. **Heavy compute (`>=90s` renders/compiles):** Launch a standalone resumable script (`.ps1` / `.sh`) or cloud GPU pod outside the chat turn; never spin a busy-wait polling loop.
5. **Multimodal / Visual QA Probes (Zero-SDK):** Generate deterministic telemetry before Phase 3 so BOTH builders and the Clean-Room Judge inspect identical evidence:
   ```bash
   python scripts/run_probes.py lookdev --workspace <workspace_dir>
   python scripts/run_probes.py audio-3panel --workspace <workspace_dir>
   ```

### Phase 3: Brand-New Read-Only Clean-Room L1 Subagent
Spawn a **fresh read-only subagent** (`EnableWriteTools=False`, or `research` subagent with no write permissions) using this exact isolation brief:

```text
ROLE: Read-Only Clean-Room L1 Judge (Zero Builder History)
STRICT RULES:
1. Do NOT modify any files. You are strictly read-only.
2. Inspect ONLY the 4-item Submission Package:
   - Authoritative Spec / Prompt
   - Phase 1: MASTER_BLUEPRINT.md, MODULE_CONTRACTS.json (+ .contract_lock.json verify output)
   - Phase 2: BUILD_MANIFEST.md + workspace source files
   - Empirical Artifacts: test results, executable tamper/counterexample outputs, live browser QA screenshots or 1:1 crops, qa/lookdev_metrics.json, qa/audio_diag_3panel.png
3. Check for False-Pass traps: staticmethod/classmethod signatures, tampered audit chains, GPU .dispose() leaks, multi-viewport layout collisions (1440x900 & 1180x760), or visual/audio regressions.
4. Return a structured verdict:
   - VERDICT: PASS (0 BLOCKING/MAJOR defects) or REJECT
   - ROLLBACK_LAYER: L1 (Atomic) | L2 (Assembly) | L3 (Blueprint) | NONE
   - DEFECTS: exact file:line, empirical evidence, and numeric fix target.
```

- If `L1 REJECT`: route fixes to the target layer (`L1` / `L2` / `L3`), re-run probes/tests, and launch **another brand-new read-only subagent** for re-audit.
- Stop after **`Max 2–3` L1 rounds**; if unresolved, escalate transparently to Phase 4 Human L2 with the remaining defects rather than exhausting the user's rolling quota.

### Phase 4: Human L2 Executive Gate
Present clickable `file:///` links to deliverables, L1 Judge audit summary, test/probe results, and live preview or media files for final **`L2 PASS`** / **`L2 REJECT`**.

---

## 4. Verified `$0`-API `Usage Mode` Production Benchmarks

| Project / Pilot | Scope | `Usage Mode` Pattern Used | Verified Outcome (`$0.00` Extra API) |
| :--- | :--- | :--- | :--- |
| **`C16`** (C++17 -> Rust) | 4-module telemetry parser (`1,181 -> 2,497` LOC) | Native `g++` Golden Oracle + SHA-256 FFI lock + 4 parallel workers + read-only `@verifier` | **`42/42` (100%) debug & `--release` bit-exact**, `0` domain `unsafe` |
| **`OpenAnato`** | `AnatomicalRigBuilder.ts` (`2,413` LOC WebGL2 app) | Pre-refactor Golden Snapshot (`<1e-6`) + contract lock + 4 parallel subagents + Chrome CDP profiling | **`2,413L -> 41L` + 5 pure modules**, `30/30` CI tests, **HTTP cold load `-63.8%`** |
| **`threejs-physics-studio`** | `7,959`-line single-file 3D physics studio | Unified builder (`T2`) + Dual-Track read-only Clean-Room audit + `1440x900`/`1180x760` × 5-locale live browser QA | **13/13 defects fixed** (`6 HIGH`, `7 MEDIUM`), `0/50` errors, **`L2 PASS`** |
| **`Glass Keyboard v2.1 & v4.1`** | 1,680-frame Cycles 3D optical & framing polish | 28s `1 fps` host audit + zero-API code patch + detached `.ps1`/RunPod `96 spp` render script | **28/28s sharper** (`mean lap_p95 19.22 -> 24.92`, `t=19.5s 5.03x`), `0/1,680` glitches, **`L2 PASS`** |
