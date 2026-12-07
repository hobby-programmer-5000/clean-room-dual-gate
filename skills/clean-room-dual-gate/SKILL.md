---
name: clean-room-dual-gate
description: >-
  Executes the empirically calibrated, model-agnostic 4-Phase Hierarchical V-Model & Clean-Room
  Dual-Gate workflow (v4.0), cross-vendor verified on Gemini 4 and Claude 5.5. Maps roles to
  universal capability tiers (T_FAST, T_BUILDER, T_FRONTIER) rather than vendor model names:
  Step 0 complexity & coupling routing (Single T_FAST B1b for 1–8 module simple/mid scopes;
  Unified-Builder T2 + isolated T_FRONTIER Judge w/ executable probes for tightly-coupled 10+
  subsystem codebases where 3-session T3 incurs 2.60x cost / 44.8% token tax; Batched T_FAST-B5 +
  SHA-256 checksum for 10–30+ independent SQL/data slices; and Full 4-Phase Role-Split V-Model for
  decoupled monolith splits, FFI migrations, and multimodal 3D/video/audio pipelines). Enforces
  the Phase 2a capability-floor rule (promote T_MINI to T_BUILDER for complex 3D/shader/DSP work),
  SHA-256 locked Phase 1 Master Blueprint, external heavy-compute isolation, Judge–Worker QA
  artifact parity, 140K+ context-reset guard, quantitative AgX look-dev telemetry, capability-driven
  audio gating (native audio or 3-panel acoustic probes), brand-new isolated T_FRONTIER L1 Judge
  with L1/L2/L3 Rollback Depth, and Phase 4 L2 Human Executive Gate. Do NOT use for simple-to-mid
  1–8 module apps where single T_FAST + local tests is 2.8x–3.9x cheaper at equal/better pass rate.
---

# Model-Agnostic 4-Phase Hierarchical V-Model & Clean-Room Dual-Gate (v4.0)

Implements the empirically calibrated **Top-Down Design -> Bottom-Up Assembly -> Context-Isolated
L1 Audit -> Human L2 Executive Gate** architecture, routed by **scope complexity, architectural
coupling, and universal model capability tiers** — verified across **both Gemini 4 and Claude 5.5**
(`std_n3`, `Tier XL T3 n=3`, `N31-v2 n=3`, `H02-B5 n=3`, `OpenAnato`, `threejs-physics-studio`,
`Glass Keyboard` Gemini `v3`/`v4`/`v4.1`, and Claude 5.5 `v5` zero-human `L1 PASS`).

## Universal Capability Tiers (Model-Agnostic Role Mapping)

Never hardcode workflows to transient model codenames. Assign each phase by **capability tier**
and map to whichever current vendor lineup is available:

| Universal Tier | Role & Cost Profile | Example Mappings (Dec 2026) | Best Fit / Empirical Capability Floor |
| :--- | :--- | :--- | :--- |
| **`T_FAST`** *(Speed / Economy)* | Fast low-cost executor for atomic code, simple apps, and parallel bulk fan-out | Gemini `Hydrogen`/`Flash`, Claude `Haiku` *(light)*, GPT-mini | `B1b` (`1–8` modules), `B5` bulk SQL/data fan-out, contract-locked pure-Python refactors (`N31-v2`). **Capability-Floor Rule:** Do NOT put an ultra-light `$0.10/M` mini tier (`T_MINI`, e.g., `Haiku 5.5`) on complex 3D shaders or audio DSP — promote Phase 2a to `T_BUILDER` (`v5` proved `Haiku` plateaued at `4–6/10` with L1 crashes; promoting to `Sonnet 5.5` immediately achieved zero-human `L1 PASS` `8/8/9/8/8/8`). |
| **`T_BUILDER`** *(Primary Integrator)* | Strong mid-high workhorse for multi-file assembly, CAD/3D/DSP, and unified `T2` builds | Gemini `Neon`/`Pro`, Claude `Sonnet`, GPT flagship workhorse | `T2` unified builder on tightly-coupled `Tier XL` repos, `N31-v2` `medium`-effort contract architect, **Phase 2a+2b complex 3D/shader/DSP/multimodal builds**. |
| **`T_FRONTIER`** *(Architect & Isolated Judge)* | Highest-reasoning flagship for top-down specs, adversarial audits, and rollback routing | Gemini `Carbon`/`Argon`, Claude `Opus`/`Fable`, GPT-pro | **Phase 1 Master Blueprint + SHA-256 contract lock**, **Phase 3 brand-new isolated Read-Only L1 Judge** with executable/visual/acoustic probes + `L1/L2/L3` Rollback Depth. |

## Canonical Terminology

| Term | Meaning |
| :--- | :--- |
| **Phase 1. Top-Down Decomposition** | `T_FRONTIER` (or `T_BUILDER` `medium` for pure code contracts) locks `MASTER_BLUEPRINT.md`, `MODULE_CONTRACTS.json` (SHA-256 read-only), and the verification oracle before coding |
| **Phase 2. Bottom-Up Assembly** | Build atomic components (`T_FAST`, or `T_BUILDER` for complex 3D/DSP), assemble modules/subsystems (`T_BUILDER`), emit `BUILD_MANIFEST.md`, and run heavy compute externally |
| **Phase 3. L1 Gate — Clean-Room AI Judge** | Brand-new context-isolated read-only `T_FRONTIER` session auditing deliverables + design/assembly docs + empirical artifacts (code probes, `1:1` crops, `lookdev_metrics.json`, capability-adapted audio) |
| **Inner Refinement Loop & Rollback Depth** | On `L1 REJECT`, route back to the highest defective layer (`L1` Atomic -> Ph2a, `L2` Assembly -> Ph2b, `L3` Blueprint -> Ph1) and re-audit in a brand-new isolated `T_FRONTIER` session until **`L1 PASS`** |
| **Phase 4. L2 Gate — Human Executive Gate** | Present the L1-approved deliverable + audit report to the human reviewer for final aesthetic, sensory, and product approval (`L2 PASS` or `L2 REJECT` -> separate Feedback Router) |

## Step 0: Complexity & Coupling Routing Gate (Avoid Over-Engineering)

| Task Scope & Coupling | Pattern | Verified Basis (`Standard Paid Tier`) |
| :--- | :--- | :--- |
| **Simple to Mid** (`1–8` modules, `Tier S/M/L`, low coupling) | **Skip Multi-Agent — Single `T_FAST` (`B1b`) + deterministic local tests** | `std_n3` (`n=3`, 12 runs): `B1b` matched/beat static `T2` (`Tier M` `100%` vs `83.3%/81.0%`, `3.9x` cheaper, `3.5x` faster; `Tier L` tied, `2.8x` cheaper) |
| **Tightly-Coupled Complex Code** (`Tier XL` `10+` shared-state subsystems, dense invariants, single-file UI/WebGL apps) | **Unified-Builder Dual-Gate (`T2`)**: Single `T_FAST`/`T_BUILDER` session + **Phase 3 Isolated `T_FRONTIER` L1 Judge w/ executable tamper/counterexample probes** + Phase 4 L2 *(do NOT split builders across 3 sessions)* | `Tier XL`: `T2` (`$2.95`, `1,829s`, `84.2%->94.4%`) beat both Swarm `B3-v2` (`$6.82`) and 3-session `T3` (`n=3`: `$7.66 +/- $0.93`, `3,727s`, `78.4%->81.5%`, `44.8%` token / `65%` cost tax); `threejs-physics-studio` (`13/13` fixed, `L2 PASS`) |
| **Decoupled Monolith Split / FFI Migration** (`2,000+` LOC, `N31`, `C16`, `OpenAnato`) | **Contract-Locked Parallel V-Model** (Golden Snapshot -> `T_BUILDER` `medium` SHA-256 contract lock -> canary-warmed parallel `T_FAST` workers -> Clean-Room verifier) | `N31-v2` (`n=3`: `$0.9696 +/- $0.0752` [`-16.4%`], `1.44x` faster, `77.0%` cache, `3/3` `22/22`); `OpenAnato` (`2,413L->41L`, `-63.8%` cold load) |
| **Bulk Independent Analysis** (`10–30+` slices, SQL/DW) | **Batched `T_FAST-B5` Fan-Out** (`5` slices/worker + `1` synth) + **Dual-Query SHA-256 Checksum Gate** | `H02-B5` (`n=3`): `$0.2937 +/- $0.0263` (**`-55.3%`** vs 30-way `$0.6567`), `65.4 +/- 4.0s`, warm cache **`53.3%` (`17.2x` lift)**, **`3/3 GATE PASS`** (`3/3` recall, `0` FP) |
| **Multimodal 3D / Video / Audio Pipelines** (`Glass Keyboard`) | **Full 4-Phase V-Model Dual-Gate** (`T_FRONTIER` Ph1 Blueprint -> `T_BUILDER` Ph2a+2b [or `T_FAST` only if `>=` mid-tier] -> External GPU/Probe runner -> Isolated `T_FRONTIER` Ph3 Judge w/ `lookdev_metrics` + Capability-Driven Audio Gate + `L1/L2/L3` Rollback -> Ph4 L2) | Cross-vendor verified: **Gemini 4 `v4`** (`$28.54`, `9/10` direct-listening audio & sizzle, `6/10` AgX -> L2 polish `v4.1` `96 spp` `$0` API); **Claude 5.5 `v5`** (**`$20.72`**, `91.54%` 1h cache, **zero-human `L1 PASS` `8/8/9/8/8/8`** incl. `AgX 8/10`, `mean lap_p95=41.99`, `max_clip=1.12%`, `-16.2 LUFS / -2.2 dBTP`, **`6.75x` cheaper** than `$139.87` baseline) |

## End-to-End Architecture Flow

```text
[Step 0: Complexity & Coupling Routing Gate]
  · Simple / Mid (1–8 modules)         ──▶ Single T_FAST (B1b) + local tests ──▶ Done
  · Bulk Independent SQL/Data (10–30+) ──▶ Batched T_FAST-B5 + SHA-256 Checksum ──▶ Done
  · Tightly-Coupled Complex (Tier XL)  ──▶ Unified Builder (T2) -> Ph3 T_FRONTIER L1 (Probes) -> Ph4 L2
  · Decoupled Large / Multimodal 3D    ──▶ Full 4-Phase Role-Split Pipeline below

[Phase 1: Top-Down Decomposition]                 [Phase 2: Bottom-Up Assembly]

  (1) T_FRONTIER (or T_BUILDER medium for code):     (4) T_BUILDER:
      Master Blueprint + Module Contracts +     ◀───     Assemble Modules / Subsystems +
      Verification Oracle (SHA-256 locked)               Write BUILD_MANIFEST.md + Run Tests
          │                                                       ▲
          ▼                                                       │
  (2) Atomic Component Specs (single locked     ──▶  (3) T_FAST (promote to T_BUILDER for 3D/DSP):
      contract pack; no serial bloat)                    Build Atomic Components against locked
                                                         contracts (canary-warmed parallel if large)
                                                         + External Non-LLM Runner (builds/GPU/probes)

                                    │
                                    ▼ Submission Package: Deliverable + Phase 1 Design Docs
                                      + Phase 2 BUILD_MANIFEST + Empirical Verification Artifacts
                                      (Probes / 1:1 crops / lookdev_metrics / sizzle / Audio Gate)

                ┌─────────────────────────────────────────────────┐
                │  [Phase 3: L1 Gate — Clean-Room AI Judge]       │
                │  Brand-New Isolated T_FRONTIER (Read-Only)      │
                └──────────────┬────────────────────────┬─────────┘
                     [REJECT]  │                        │  [L1 PASS + Audit Report]
                               ▼                        ▼
              Inner Refinement Loop                ┌────────────────────────────────────┐
              Route by Rollback Depth:             │  [Phase 4: L2 Gate — Human Review] │
              · L1 Atomic Component → Ph.2a        │  Final Executive Approval (HITL)   │
              · L2 Module/Assembly  → Ph.2b        └──────────────┬──────────────┬──────┘
              · L3 Master Blueprint → Ph.1              [REJECT]  │              │  [L2 PASS]
              Re-audit in brand-new T_FRONTIER                    ▼              ▼
              (Escalate only on Max Iterations cap)     Outer Revision Loop   [Release]
                                                        Separate Feedback Router ->
                                                        Ph.1/2 -> Fresh T_FRONTIER L1 -> L2
```

## Phase 1: Top-Down Decomposition (Blueprint & Contract Lock)

- **Owner:** `T_FRONTIER` (`effort`/`thinking_level = "medium"`, or `T_BUILDER` `medium` for pure code-contract refactors; never `xhigh`/`max` for contract emission alone — `N31` showed `-60.4%` cost savings at equal `22/22` pass).
- **Pre-Refactor Safety Gate (for refactors/migrations):** Lock a zero-dependency automated test suite and numerical **Golden Snapshot** (`< 1e-6` or bit-exact tolerance) before editing production code.
- **Mandatory Deliverables (Frozen via SHA-256 read-only lock before Phase 2):**
  1. `MASTER_BLUEPRINT.md`: Architecture, global invariants, quality/style/AgX targets, and timeline/shot/audio plan.
  2. `MODULE_CONTRACTS.json`: Exact file ownership, public API signatures (`@staticmethod`/`@classmethod`, return/exception types), cross-module interfaces, and atomic specs.
  3. **Verification Oracle:** Exact automated checks (`pytest`/`npm test`, tamper probes, `lookdev_metrics.json` bounds, visual sharpness/sizzle thresholds, audio collision/loudness targets).

## Phase 2: Bottom-Up Assembly (Atomic Build -> Module Integration)

- **Atomic Component Build (`T_FAST`, or `T_BUILDER` for complex 3D/shader/DSP modules):**
  - Implement atomic modules strictly against SHA-256 locked `MODULE_CONTRACTS.json`.
  - For large multi-file scopes, finish Turn 0 of 1 canary worker before releasing parallel disjoint-scope workers to warm prefix cache (`N31-v2`: `77.0%` cache hit).
- **Module / Subsystem Assembly (`T_BUILDER`, `medium` effort):**
  - Integrate atomic modules, resolve cross-module interfaces, run local syntax/unit tests until green, and emit `BUILD_MANIFEST.md`.
- **External Compute Isolation & Resilient Harness:**
  - Never run `90s+` builds, Blender renders, or heavy FFmpeg/GPU workloads inside an active multi-turn LLM session (prevents short implicit cache TTL expiry; use 1-hour explicit TTL caching when provider supports it).
  - Always wrap tool dispatchers (`sandbox.dispatch_tool`) in `try/except` returning structured `is_error=True` tool results so security/path errors never crash a multi-iteration run, and persist `pending_rollback` across resumes.
- **Judge–Worker QA Parity & Auto Context-Reset Guard:**
  - On every revision (`it > 1`), attach **every visual/QA diagnostic artifact and JSON telemetry file the L1 Judge sees** (`hero_grid`, `1:1` crops, `checkpoint1_corners.png`, `sizzle_15f_strip.png`, `lookdev_metrics.json`, `audio_diag_3panel.png`) to Phase 2 workers too.
  - Auto-reset persistent Phase 2 session history when total input tokens exceed `~140K–150K` on `it >= 4` so workers read live code from disk cleanly (`14.7x` leaner Turn-0 input in Gemini `v4`; `91.5%+` cache efficiency in Claude `v5`).

## Phase 3: L1 Gate — Clean-Room AI Judge (Read-Only `T_FRONTIER`)

- **Isolation Contract:** Launch a **brand-new isolated `T_FRONTIER` session** (zero builder chat history, zero prior Judge turns, `allow_write=False`).
- **Mandatory Submission Package:** ONLY (a) authoritative spec, (b) Phase 1 `MASTER_BLUEPRINT.md` + `MODULE_CONTRACTS.json`, (c) Phase 2 `BUILD_MANIFEST.md` + current workspace code, and (d) fresh empirical artifacts (executable tamper probes, `1:1` crops, `lookdev_metrics.json`, `sizzle_15f_strip`, and capability-adapted audio).
- **Anti-False-Pass & Hard-Gate Floor:**
  - Run **executable tamper/counterexample probes** (static code reading misses tampered audit chains and method-binding bugs).
  - Pair the LLM Judge verdict with **deterministic hard-metric floors** (e.g., `min_score >= 8`, `zero_gap_collisions == 0`, `true_peak <= -1.5 dBTP`, `sizzle_d2 <= 16.5`, `max_pct_clipped_white <= 15%`, `watermark_safe_margin_pass != False`) that automatically convert a premature `PASS` into `REJECT`.
  - **Capability-Driven Audio Gate:** Use native audio input (`type="audio"`) when supported by the provider; otherwise require deterministic acoustic profiling + 3-panel high-res spectrogram/zoomed-waveform/RMS-ducking PNG + collision/EBU R128 checks (never approve audio from a 1-panel spectrogram + LUFS JSON alone).
- **Verdict & Inner Refinement Loop:**
  - Output `PASS` (`0` blocking/major defects, all dimensions `>= 8/10`) or `REJECT` with `rollback_layer` (`L1` -> Ph2a, `L2` -> Ph2b, `L3` -> Ph1) and re-audit in another brand-new isolated `T_FRONTIER` session.
  - Never rubber-stamp a fake `PASS` to avoid escalation; escalate cleanly to Phase 4 L2 only if `Max Iterations` is exhausted.

## Phase 4: L2 Gate — Human Executive Gate & Outer Revision Loop

1. Upon `L1 PASS`, present the **L2 Approval Package**: clickable `file:///` links to deliverables & QA evidence, verbatim L1 Judge audit summary, independent host verification metrics (`ffprobe`, EBU R128, 28s timeline / test outputs), and explicit limitations.
2. Human reviewer issues **`L2 PASS`** (release) or **`L2 REJECT`** with feedback (routed via a separate Feedback Router -> Phase 1/2 -> fresh isolated `T_FRONTIER` L1 re-audit -> L2).

## Domain & Infrastructure Reference Packs

Load the matching reference module only when the task requires it:
- **Multi-Provider API Guardrails & Cross-Vendor Benchmarks:** [references/api-and-benchmark.md](./references/api-and-benchmark.md) (Gemini Interactions API & Anthropic Claude 5.5 Messages API harness rules, 1h TTL prompt caching, exact pricing/telemetry, and full cross-vendor benchmark tables)
- **UI / WebGL / Full-Stack QA Pack:** [references/domain-webgl-ui.md](./references/domain-webgl-ui.md) (Dual-Track read-only audit, `1440x900` & `1180x760` live browser QA, Chrome CDP load profiling)
- **3D / Video / Audio Multimodal Pack:** [references/domain-3d-multimodal.md](./references/domain-3d-multimodal.md) (Cycles AgX look-dev guardrails, `lookdev_metrics.json`, `1:1` native crops, 15f temporal sizzle pre-flight, capability-driven audio gate, and RunPod/cloud GPU offloading)
