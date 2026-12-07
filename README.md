# `clean-room-dual-gate` (v4.1, Dual-Mode & Model-Agnostic)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Agent Skill](https://img.shields.io/badge/Agent_Skill-v4.1_Dual--Mode-10b981)](./skills/clean-room-dual-gate/SKILL.md)
[![Cross-Vendor Verified](https://img.shields.io/badge/Verified-Gemini_4_%2B_Claude_5.5-6366f1)](#cross-vendor-multimodal-3d-results-glass-keyboard)
[![Co-authored with Gemini](https://img.shields.io/badge/Co--authored_with-Antigravity_%2F_Gemini-4285F4?logo=googlegemini&logoColor=white)](#contributors--role-division)

**[English](./README.md)** · **[한국어](./README.ko.md)**

A **dual-mode, model-agnostic 4-Phase Hierarchical V-Model & Clean-Room Dual-Gate Agent Skill (v4.1)** paired with **zero-SDK CLI tools for subscription agents (`Usage Mode`)** and a reusable **multi-provider Python reference harness (`API Mode`)** for Anthropic Claude 5.x and Google Gemini 4. Cross-vendor benchmarks cover **both Google Gemini 4 and Anthropic Claude 5.5**, including `$0`-API subscription transfers (`OpenAnato`, `threejs-physics-studio`, `C16`, `Glass Keyboard v4.1`) and a **zero-human `L1 PASS`** on a 1,680-frame Blender Cycles 3D + real-Foley video pipeline at **`$20.72`** API spend (**`6.75×` cheaper** than the `$139.87` reference baseline).

---

## Two Execution Modes: `Usage Mode` vs. `API Mode`

At **Step 0a**, the skill asks whether you want to run in **`Usage Mode`** or **`API Mode`** (unless you already specified one in your prompt) and loads only the matching playbook:

| Mode | Best For | Mechanics & Budget Guardrails |
| :--- | :--- | :--- |
| **`Usage Mode`** *(Subscription Quota · `$0` Extra API)* | Interactive engineering inside **Antigravity, Claude Code, Codex, or Cursor** (`OpenAnato`, `threejs-physics-studio`, `C16`, `Glass Keyboard v4.1`) | Uses native subagent tiers (`T_FAST` / `T_BUILDER` / `T_FRONTIER`), spawns a fresh **read-only subagent** for Clean-Room L1, caps autonomous L1 rounds at **`Max 2–3`** to protect rolling 5h/weekly quotas, detaches `>=90s` renders/builds to standalone `.ps1`/`.sh` scripts (zero polling wakeups), and runs zero-SDK local CLI probes (`scripts/contract_lock.py`, `scripts/run_probes.py`). See [references/mode-usage.md](./skills/clean-room-dual-gate/references/mode-usage.md). |
| **`API Mode`** *(Pay-Per-Token SDK & Harness)* | Automated overnight loops, reproducible `n=3` cost/variance benchmarks (`std_n3`, `N31-v2`, `H02-B5`), or headless RunPod GPU jobs (`Glass Keyboard v3/v4/v5`) | Runs the multi-provider Python harness (`harness/claude_client.py`, `harness/gemini_client.py`) with explicit per-tier `model_id`, programmatic `isolated_session=True` + `allow_write=False`, `5m`/`1h` prompt caching (`91.5%+` hit), `BudgetTracker` hard USD caps, and `Max 5–12` automated L1 rollback rounds. See [references/api-and-benchmark.md](./skills/clean-room-dual-gate/references/api-and-benchmark.md). |

---

## Why Model-Agnostic Capability Tiers?

Frontier model lineups turn over quickly (`Hydrogen`/`Neon`/`Carbon`, `Haiku`/`Sonnet`/`Opus`, and future generations). Hardcoding workflows to transient codenames makes architectures brittle. `clean-room-dual-gate` v4.0 assigns every phase by **universal capability tier** (`T_FAST`, `T_BUILDER`, `T_FRONTIER`) and routes execution by **scope complexity and architectural coupling** so you only pay for multi-agent coordination when empirical benchmarks prove it pays off:

| Universal Tier | Role & Cost Profile | Example Mappings (Dec 2026) | Empirical Fit & Capability-Floor Rule |
| :--- | :--- | :--- | :--- |
| **`T_FAST`** *(Speed / Economy)* | Fast low-cost executor for atomic code, simple apps, and parallel bulk fan-out | Gemini `Hydrogen`/`Flash`, Claude `Haiku` *(light)*, GPT-mini | `B1b` (`1–8` modules), `B5` batched SQL/DW fan-out, contract-locked pure-Python refactors (`N31-v2`). **Capability-Floor Rule:** Do NOT put ultra-light `$0.10/M` mini tiers (`T_MINI`, e.g., `Haiku 5.5`) on complex 3D shaders or audio DSP. Promote Phase 2a to `T_BUILDER`. |
| **`T_BUILDER`** *(Primary Integrator)* | Strong mid-high workhorse for multi-file integration, CAD/3D/DSP, and unified `T2` builds | Gemini `Neon`/`Pro`, Claude `Sonnet`, GPT flagship workhorse | `T2` unified builder on tightly-coupled `Tier XL` codebases, `N31-v2` `medium`-effort contract architect, **Phase 2a+2b complex 3D/shader/DSP pipelines**. |
| **`T_FRONTIER`** *(Architect & Isolated Judge)* | Highest-reasoning flagship for top-down specs, adversarial probes, and rollback routing | Gemini `Carbon`/`Argon`, Claude `Opus`/`Fable`, GPT-pro | **Phase 1 Master Blueprint + SHA-256 contract lock**, **Phase 3 brand-new isolated Read-Only L1 Judge** with executable/visual/acoustic probes + `L1/L2/L3` Rollback Depth. |

---

## Architecture Overview

```mermaid
flowchart TD
    S0["Step 0: Complexity & Coupling Routing Gate"]
    S0 -->|"Simple/Mid (1-8 mod)"| B1["Single T_FAST (B1b) + local tests"]
    S0 -->|"Bulk SQL/Data (10-30+ slices)"| B5["Batched T_FAST-B5 + SHA-256 Checksum"]
    S0 -->|"Tightly-Coupled Complex (Tier XL)"| T2["Unified T_BUILDER + Isolated T_FRONTIER L1 Judge (Probes)"]
    S0 -->|"Decoupled Split / Multimodal 3D"| P1

    subgraph VModel["Full 4-Phase V-Model & Clean-Room Dual-Gate"]
        P1["Phase 1: Top-Down Decomposition (T_FRONTIER)<br/>MASTER_BLUEPRINT.md + SHA-256 MODULE_CONTRACTS.json"]
        P2A["Phase 2a: Atomic Components<br/>(T_FAST, or T_BUILDER for 3D/DSP)"]
        P2B["Phase 2b: Subsystem Assembly (T_BUILDER)<br/>+ External Non-LLM Compute & Probes"]
        P3["Phase 3: L1 Gate — Brand-New Isolated T_FRONTIER<br/>(Read-Only, 0 Builder History, Hard-Metric Floors)"]
        P4["Phase 4: L2 Gate — Human Executive Approval"]

        P1 --> P2A --> P2B --> P3
        P3 -->|"L1 REJECT (L1 Atomic)"| P2A
        P3 -->|"L1 REJECT (L2 Assembly)"| P2B
        P3 -->|"L1 REJECT (L3 Blueprint)"| P1
        P3 -->|"L1 PASS + Audit Report"| P4
        P4 -->|"L2 PASS"| REL["Release"]
        P4 -->|"L2 REJECT (Feedback Router)"| P1
    end
```

---

## Installation & Quickstart

### 1. Install the Standalone Agent Skill (`v4.1`)

```bash
# Option A: Install via Agent Skills CLI
npx skills add hobby-programmer-5000/clean-room-dual-gate

# Option B: Copy directly into your agent's global skills directory
git clone https://github.com/hobby-programmer-5000/clean-room-dual-gate.git
# Copy skills/clean-room-dual-gate/ to one of:
#   ~/.gemini/config/skills/clean-room-dual-gate
#   ~/.agents/skills/clean-room-dual-gate
#   ~/.claude/skills/clean-room-dual-gate
```

### 2. Usage Mode Quickstart (`$0` Extra API, Zero API SDK Required)

```bash
# Lock Phase 1 contracts with SHA-256 (Python 3.10+ standard library only)
python -X utf8 -B scripts/contract_lock.py lock MASTER_BLUEPRINT.md MODULE_CONTRACTS.json --readonly

# Verify immutability before Phase 3 Clean-Room read-only subagent review
python -X utf8 -B scripts/contract_lock.py verify

# Optional: run deterministic visual/audio QA probes locally (requires pillow/numpy/scipy)
python -X utf8 -B scripts/run_probes.py lookdev --workspace ./my_scene --json
```

### 3. API Mode Quickstart (Multi-Provider Reference Harness)

```bash
pip install -e ".[claude,multimodal]"   # Anthropic Claude 5.x + AgX/Audio probes
pip install -e ".[gemini,multimodal]"   # Google Gemini 4 Interactions API + probes
pip install -e ".[all]"                 # Both providers

# Validate skill & run zero-network unit tests
python -X utf8 -B scripts/validate_skill.py
python -X utf8 -B -m unittest discover -s tests -v
```

---

## Empirical Validation Summary

### 1. Code, Refactoring, Data & WebGL Pilots (`n=3` Variance Verified on Gemini 4 Paid Tier)

| Pilot / Benchmark | Pattern | Verified Empirical Outcome |
| :--- | :--- | :--- |
| **`std_n3` Tier M/L** (`12` runs, `$8.78`) | **Single `T_FAST` (`B1b`)** vs static `T2` | **`B1b` won/tied** (`Tier M` `100%` vs `83.3%/81.0%`, `3.9×` cheaper, `3.5×` faster; `Tier L` tied, `2.8×` cheaper) -> skip multi-agent on 1–8 module apps. |
| **`Tier XL` Exchange** (`10` subsystems) | **Unified `T2`** vs 3-session `T3` (`n=3`) | **`T2` (`$2.95`, `84.2%→94.4%`) beat 3-session `T3` (`$7.66 ± $0.93`, `78.4%→81.5%`, `44.8%` token / `65%` cost tax)** -> never split builders on tightly-coupled shared-state repos. |
| **`N31-v2`** (`30`-file refactor, `n=3`) | `T_BUILDER(medium)` SHA-256 contract lock + canary-warmed parallel `T_FAST` | **`$0.9696 ± $0.0752` · `317.2 ± 38.5s` · `3/3` `22/22` (`100%`)**, `77.0%` cache (`-16.4%` cost & `1.44×` faster vs `Single T_BUILDER(high)`). |
| **`H02-B5`** (`30`-hypothesis SQL, `n=3`) | Batched `T_FAST-B5` (`5` slices/worker) + SHA-256 SQL checksum | **`$0.2937 ± $0.0263` · `65.4 ± 4.0s` · `3/3 GATE PASS`** (`-55.3%` cost & `17.2×` cache lift to `53.3%` vs 30-way stateless). |
| **`OpenAnato` & `threejs-physics-studio`** | Golden Snapshot + contract lock + Dual-Track L1 + Live Browser QA | `OpenAnato`: `2,413L→41L` + 5 modules, `30/30` tests, HTTP cold load **`-63.8%`**. `threejs-physics-studio`: **13/13 defects fixed**, `0/50` errors, **`L2 PASS`**. |

### 2. Cross-Vendor Multimodal 3D Results (`Glass Keyboard`, RunPod RTX 4090)

| Benchmark Run | Provider & Tier Mapping | API Spend (Cache Hit) | Final `64–96 spp` Render | Autonomy & Independent Host Audit (`1080×1350 60fps BT.709`) |
| :--- | :--- | :---: | :---: | :--- |
| **[`@MrTacticalX`](https://x.com/MrTacticalX/status/2121671659371585638)** *([Prompt](https://x.com/MrTacticalX/status/2121675876177723500))* | Claude Fable 5.2 + 3× Opus 5.5 | **`$139.87`** | `7h 02m` total | Reference quality (`lap_p95 41–111`). |
| **Gemini 4 `v3`** *(2-Tier)* | `Neon` + isolated `Carbon` | **`$7.72`** (`84.75%`, `84` calls) | `64.3m` (`64 spp`) | 1× L2 feedback -> `L1 PASS (9/8/9/9/9)`; post-hoc ear check exposed spectrogram-only audio blind spot. |
| **Gemini 4 `v4`** *(4-Phase Audio)* | `Carbon` (ear audition) + `Hydrogen` + `Neon` + `Carbon` (`type="audio"`) | **`$28.54`** (`72.76%`, `215` calls) | `101.8m` (`64 spp`) | Autonomous `9/10` audio (`0` collisions, `-16.2 LUFS`) & `9/10` sizzle (`2.65`), plateaued at **`6/10` AgX** -> L2 polish (`mean lap_p95 19.22`). |
| **Gemini 4 `v4.1`** *(`$0` API Polish)* | Human-directed 28s optical & framing polish on `v4` | **`$0.00`** | `134.2m` (`96 spp` `CRF 13`) | Sharper on **28/28s** (`mean lap_p95 19.22→24.92`, `t=19.5s 5.03×`), `-16.2 LUFS / -2.5 dBTP`, **`L2 PASS`**. |
| **Claude 5.5 `v5`** *(Skill v4.0)* | `Opus 5.5` Ph1/3 + `Haiku 5.5` Ph2a (Iter 1–12, `$12.36`) -> **promoted `Sonnet 5.5` Ph2a+2b** (Iter 13–19, `0%` human edits) | **`$20.72`** (**`91.54%`** 1h cache, `322` calls) | `76.4m` (`64 spp`) | **Zero-Human `L1 PASS` (Iter 19: `8/8/9/8/8/8`)!** Broke AgX ceiling autonomously: **`1,680/1,680`f**, `22.98 Mbps`, **28s `mean lap_p95 = 41.99` (`min 24.93`, `max 80.31`)**, **`max_clip = 1.12%`**, `sizzle_d2 = 6.343`, watermark `18.36/18.89`, audio **`0` collisions · `-16.2 LUFS / -2.2 dBTP`** (**`6.75×` cheaper API**). |

---

## Repository Layout

```text
clean-room-dual-gate/
├── skills/clean-room-dual-gate/       # Standalone v4.1 Dual-Mode Agent Skill
│   ├── SKILL.md                       # Step 0a mode gate (Usage/API), Step 0b router & 4-Phase protocol
│   └── references/
│       ├── mode-usage.md              # Usage Mode playbook (subscription quota, read-only subagents, detached compute)
│       ├── api-and-benchmark.md       # API Mode guardrails (Claude 5.x / Gemini 4) + cross-vendor tables
│       ├── domain-3d-multimodal.md    # Cycles AgX telemetry, 15f sizzle & capability-driven audio gate
│       └── domain-webgl-ui.md         # Dual-track WebGL/UI audit & dual-viewport live browser QA
├── harness/                           # Reusable multi-provider Python harness (API Mode)
│   ├── claude_client.py               # Anthropic Messages API (adaptive thinking, 1h cache, Decimal pricing)
│   ├── gemini_client.py               # Gemini Interactions API (native audio, background polling)
│   ├── probes_multimodal.py           # AgX look-dev telemetry + acoustic profiler + 3-panel PNG probe
│   ├── sandbox.py                     # Workspace-jailed tool dispatcher & Blender/FFmpeg runners
│   ├── schemas.py                     # Pydantic v2 structured reports & L1/L2/L3 rollback schema
│   └── prompts_agnostic.py            # Model-agnostic 4-Phase & Clean-Room prompts
├── scripts/
│   ├── contract_lock.py               # Zero-dep stdlib SHA-256 contract lock & tamper verifier (Usage & API)
│   ├── run_probes.py                  # Zero-API-SDK CLI runner for lookdev & 3-panel audio probes (Usage & API)
│   ├── validate_skill.py              # Deterministic frontmatter, dual-mode & link validator
│   └── run_multimodal_v5.py           # End-to-end multimodal 4-Phase reference orchestrator (API Mode)
├── tests/
│   └── test_harness_and_skill.py      # Zero-network unit tests (pricing, isolation, probes, CLI locks, skill)
├── .github/workflows/ci.yml           # Linux / Windows / macOS CI (Python 3.10 & 3.12)
├── CONTRIBUTORS.md                    # Explicit human–AI role division
├── LICENSE                            # MIT License
├── README.md                          # English documentation
└── README.ko.md                       # Korean documentation
```

---

## Contributors & Role Division

See [CONTRIBUTORS.md](./CONTRIBUTORS.md) for full details.

| Contributor | Role & Responsibilities |
| :--- | :--- |
| <img src="https://avatars.githubusercontent.com/u/350819703?v=4&s=24" width="20" height="20" valign="middle" /> **[@hobby-programmer-5000](https://github.com/hobby-programmer-5000)** | **Project Owner, Workflow Architect & L2 Executive Reviewer.** Conceived the Clean-Room Dual-Gate & 4-Phase V-Model research agenda and mandated the model-agnostic capability-tier generalization (`T_FAST` / `T_BUILDER` / `T_FRONTIER`). Directed the cross-vendor Gemini 4 + Claude 5.5 RunPod RTX 4090 validation protocol, API budget governance, key-handling hygiene, L2 sensory reviews, and final open-source sign-off. |
| <img src="https://avatars.githubusercontent.com/u/189421977?v=4&s=24" width="20" height="20" valign="middle" /> **Antigravity / Gemini ([@gemini-code-assist-user](https://github.com/gemini-code-assist-user))** | **AI Co-Author & Harness / Verification Engineer.** Authored `SKILL.md` v4.0 and the 3 progressive-disclosure reference packs. Implemented the multi-provider harness (`claude_client.py`, `gemini_client.py`, `probes_multimodal.py`, `sandbox.py`, `schemas.py`, `prompts_agnostic.py`, `run_multimodal_v5.py`), ran `n=3` pilots and RunPod multimodal evaluations, and built the AgX look-dev telemetry, capability-driven audio probes, unit tests, CI, and documentation. |

---

## Acknowledgments & Inspiration

This architecture and benchmark suite grew out of two concrete ideas:

1. **Custom-PC Design vs. Assembly Analogy (Core Architecture Origin):** A manufacturer designs **top-down** (finished-product blueprint → subsystems → atomic parts), while a customer builds **bottom-up** (atomic parts → subsystems → finished product). Applying that split to multi-tier AI agents, then adding a brand-new, context-isolated AI manager audit (`L1 Gate`, read-only to avoid confirmation bias) before human executive approval (`L2 Gate`), formed the 4-Phase V-Model & Clean-Room Dual-Gate workflow. We later generalized the roles into vendor-agnostic capability tiers (`T_FAST` / `T_BUILDER` / `T_FRONTIER`) so the workflow outlives any single model generation.
2. **Real-World Cost & Time Efficiency Hypothesis (`@MrTacticalX` on X):** Outside synthetic code benchmarks, we used a public community 3D showcase to test a direct hypothesis: *if our architecture is efficient, reproducing the same specification from scratch with our skill should require less API spend and wall-clock time than the `$139.87 / 7h 02m` reference run.*
   - **Original "Glass Keyboard" Showcase (`@MrTacticalX`):** https://x.com/MrTacticalX/status/2121671659371585638 (Claude Fable 5.2 + 3× Opus 5.5 on RTX 4090, `7h 02m`, `$139.87` API).
   - **Verbatim 2-Image Prompt Thread (`@MrTacticalX`):** https://x.com/MrTacticalX/status/2121675876177723500 (reused word-for-word for our clean-slate Gemini 4 and Claude 5.5 evaluations, confirming `6.75×–18.13×` lower API spend and a zero-human `L1 PASS` at `$20.72` on Claude 5.5).

**Open-Licensed Media & Companion Work:**

- **Media Assets:** [Poly Haven](https://polyhaven.com) (CC0 studio `.exr` HDRIs, including [`studio_small_09`](https://polyhaven.com/a/studio_small_09)), [Freesound](https://freesound.org) (CC0 mechanical/glass Foley recordings and Solar01's CC0 [*"Minimal Techno Beats 1.WAV"*](https://freesound.org/s/671819/)), and [Incompetech / Kevin MacLeod](https://incompetech.com) (CC BY 4.0 audition tracks).
- **Companion Write-Up & Production Transfers:** Full empirical report with side-by-side playable videos at [hobby-programmer-5000.github.io/articles/gemini4-multi-agent-pilots](https://hobby-programmer-5000.github.io/articles/gemini4-multi-agent-pilots/), plus production transfers in [open-anato](https://github.com/hobby-programmer-5000/open-anato) and [threejs-physics-studio](https://github.com/hobby-programmer-5000/threejs-physics-studio).

---

## License

Released under the [MIT License](./LICENSE).
