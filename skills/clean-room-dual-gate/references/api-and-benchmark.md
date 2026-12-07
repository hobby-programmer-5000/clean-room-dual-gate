# Execution Pack: `API Mode` Guardrails & Cross-Vendor Benchmarks (v4.1)

Use this pack alongside `SKILL.md` when the user chooses **`API Mode`** (pay-per-token programmatic
SDK execution via Anthropic Messages API or Google Gemini Interactions API), or when checking the
full cross-vendor empirical benchmark tables.

## 1. Code & Data Benchmarks (Gemini 4 Standard Paid Tier, `medium` effort)

### 1a. Baseline Sweep (`vmodel-bench`, `n=1`) & `std_n3` Reproducibility (`n=3`, 12 cells, `$8.7833`)
| Tier | Architecture (`Universal Tier`) | Track A Pass | Track B Pass | Total Wall-Clock (A+B) | Total Cost (A+B) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Tier S** (1 mod, `n=1`) | `B1b` (`Single T_FAST`) | `100%` | — | `78s` | `$0.0924` |
| **Tier M** (4 mod, `n=3`) | **`B1b`** (`Single T_FAST`) | **`100.0 +/- 0.0%`** (`3/3`) | **`100.0 +/- 0.0%`** (`3/3`) | **`187.8 +/- 17.5s`** | **`$0.2820 +/- $0.0175`** |
| **Tier M** (4 mod, `n=3`) | `T2` (`Unified + Isolated T_FRONTIER`) | `83.3 +/- 14.4%` (`1/3`) | `81.0 +/- 16.5%` (`1/3`) | `663.4 +/- 65.5s` | `$1.1055 +/- $0.0806` |
| **Tier L** (8 comp, `n=3`) | **`B1b`** (`Single T_FAST`) | `91.7 +/- 14.4%` (`2/3`) | `94.4 +/- 9.6%` (`2/3`) | **`288.2 +/- 12.2s`** | **`$0.4011 +/- $0.0015`** |
| **Tier L** (8 comp, `n=3`) | `T2` (`Unified + Isolated T_FRONTIER`) | `91.7 +/- 14.4%` (`2/3`) | `94.4 +/- 9.6%` (`2/3`) | `644.3 +/- 109.3s` | `$1.1392 +/- $0.2222` |
| **Tier XL** (10 subsys, `n=1`) | **`T2`** (`Unified + Isolated T_FRONTIER`) | **`84.2%`** (`16/19`) | **`94.4%`** (`17/18`) | **`1,829s`** | **`$2.9493`** |
| **Tier XL** (10 subsys, `n=3`) | `T3` (3-session role-split) | `78.4 +/- 3.4%` | `81.5 +/- 6.4%` | `3,727 +/- 427s` | `$7.6561 +/- $0.9311` (`44.8%` tok / `65%` cost tax — honest loss vs `T2`) |

### 1b. Decoupled Parallel & Production Transfers (`n=3` Pilots + Real Apps)
| Pilot / System | Verified Pattern | Key Empirical Outcome |
| :--- | :--- | :--- |
| **`N31-v2`** (30-file Python refactor, `n=3`) | `T_BUILDER(medium)` contract-only + SHA-256 lock + 1-worker canary + parallel `T_FAST` | **`$0.9696 +/- $0.0752` · `317.2 +/- 38.5s` · `3/3` `22/22` (`100%`)**, `77.0%` cache (`-16.4%` cost & `1.44x` faster vs `Single T_BUILDER(high)` `$1.1595`). |
| **`H02-B5`** (30-hypothesis DW SQL, `n=3`) | Batched `T_FAST-B5` (`5` slices/worker, `6` workers + `1` synth) + SHA-256 SQL checksum | **`$0.2937 +/- $0.0263` · `65.4 +/- 4.0s` · `3/3 GATE PASS`** (`-55.3%` cost & `17.2x` cache lift to `53.3%` vs 30-way `$0.6567`; caught `1–2` silent SQL bugs/run). |
| **`C16` + `OpenAnato`** | Golden Snapshot (`<1e-6` / bit-exact) + contract lock + parallel workers + CI/CDP opt | C++->Rust `42/42` bit-exact; `AnatomicalRigBuilder.ts` `2,413L->41L` + 5 modules, `30/30` tests, HTTP cold load **`-63.8%`**, `$0` extra API. |
| **`threejs-physics-studio`** | Dual-Track Clean-Room Audit + `1440x900`/`1180x760` Live Browser QA | Caught & fixed **13/13 defects** (`6 HIGH`, `7 MEDIUM`), `0/50` errors, **`L2 PASS`**, `$0` extra API. |

## 2. Cross-Vendor Multimodal 3D Head-to-Head (`Glass Keyboard` on RunPod RTX 4090)

| Benchmark Run | Provider & Tier Mapping | API Cost (Cache Hit) | GPU Cost & Render Time | Autonomy & Final Quality (`1080x1350 60fps BT.709`) |
| :--- | :--- | :---: | :---: | :--- |
| **[`@MrTacticalX`](https://x.com/MrTacticalX/status/2121671659371585638)** *([Prompt](https://x.com/MrTacticalX/status/2121675876177723500))* | Claude Fable 5.2 + 3x Opus 5.5 | **`$139.87`** | RTX 4090 (`7h 02m` total) | Reference quality (`lap_p95 41–111`). |
| **Gemini 4 `v3`** *(Clean 2-Tier)* | `Neon` + isolated `Carbon` (spectrogram-only) | **`$7.72`** (`84.75%`, `84` calls) | `$2.86` (`64.3m` `64 spp`) | 1x human L2 intervention -> `L1 PASS (9/8/9/9/9)`, `13.23x` cheaper all-in (`$10.58`), `3.14x` faster (`2h 14m`); post-hoc audio audit exposed 5-screw collision blind spot. |
| **Gemini 4 `v4`** *(4-Phase Audio)* | `Carbon` Ph1 (7-track ear audition) -> `Hydrogen` Ph2a -> `Neon` Ph2b -> `Carbon` Ph3 (`type="audio"`) | **`$28.54`** (`72.76%`, `215` calls) | `$5.70` (`101.8m` `64 spp`) | Autonomous Iter 1–7 hit `9/10` direct-listening audio (`0` collisions, `-16.2 LUFS`), `9/10` anti-sizzle (`sizzle_d2=2.65`, `-84.6%`), `9/10` CAD, plateaued at **`6/10` AgX look-dev** -> Phase 4 L2 polish (`$0` API) -> `L2 PASS` (`mean lap_p95 19.22`). |
| **Gemini 4 `v4.1`** *(Zero-API Polish)* | Human/subscription 28s `1 fps` optical & framing polish on `v4` | **`$0.00`** | `$2.54` (`134.2m` `96 spp` `CRF 13`) | Encoded MP4 sharper on **28/28s** (`mean lap_p95 19.22->24.92`, `t=19.5s 5.03x`), `sizzle_d2=2.553`, `wm_pass=True`, `0/1,680` glitches, `-16.2 LUFS / -2.5 dBTP`. |
| **Claude 5.5 `v5`** *(Skill v4.0 Cross-Vendor)* | `Opus 5.5` Ph1/Ph3 + `Haiku 5.5` Ph2a (Iter 1–12, `$12.36`, `6/4/8/6/5/4`) -> **promoted `Sonnet 5.5` Ph2a+2b** (Iter 13–19, `0%` human code edits) | **`$20.72`** (**`91.54%`** 1h cache, `322` calls; `$0` out-of-pocket promo) | `~$4.80` (`76.4m` `64 spp` final render) | **ZERO-HUMAN `L1 PASS` (Iter 19: `mech=8 sharp=8 sizz=9 agx=8 cam=8 aud=8`)!** Shattered `AgX` look-dev ceiling autonomously: **`1,680/1,680`f**, `22.98 Mbps`, **28s encoded `mean lap_p95 = 41.99` (`min 24.93`, `max 80.31`)**, **`max_clip = 1.12%`**, `sizzle_d2 = 6.343`, watermark **`18.36/18.89` (`wm_pass=True`)**, audio **`0` collisions · `-16.2 LUFS / -2.2 dBTP` / `LRA 5.0 LU`** (**`6.75x` cheaper API** than `$139.87`!). |

## 3. Provider-Specific API Harness Guardrails

### 3a. Anthropic Claude Messages API (Claude 5.5 / 5.2)
1. **Adaptive Thinking & Effort Control:** On Claude 5.x (`claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`, `claude-fable-5-2`), adaptive thinking is always on — NEVER pass `thinking={"type": "enabled", "budget_tokens": ...}`, `temperature`, or forced `tool_choice: {"type": "any"}` (causes `400 Bad Request`). Control reasoning via `output_config={"effort": "low"|"medium"|"high"|"max"}`.
2. **Always Stream & Preserve Raw Assistant Blocks:** Call `with client.messages.stream(...) as s: msg = s.get_final_message()` to avoid non-streaming timeouts on large `max_tokens`. Echo raw assistant `content` blocks (`thinking`, `redacted_thinking`, `signature`, `tool_use`, `text`) verbatim across turns.
3. **Explicit Moving-Frontier 1-Hour Prompt Caching (`91%–95%` Hit Rate):** Place `<= 3` `cache_control` breakpoints: last tool declaration, system prompt block, and the last block of the latest user/tool_result turn (stripping `cache_control` from older turns). Use `{"type": "ephemeral", "ttl": "1h"}` on persistent multi-iteration builders (survives 5–10 min Blender renders; `0.05x` cache reads on Opus/Sonnet 5.5!) and `"5m"` on one-shot isolated Judges (`1.25x` write vs `2.0x`).
4. **Exact Dual-Tier Pricing Accounting:** Track `usage.cache_creation.ephemeral_5m_input_tokens`, `ephemeral_1h_input_tokens`, `cache_read_input_tokens`, `input_tokens`, and `output_tokens` (includes thinking). Apply Haiku 5.5's 100K prompt-length tier step (`<=100K`: `$0.10/$0.50`; `>100K`: `$0.50/$2.50`).
5. **Capability-Driven Audio Adapter:** Messages API does not natively accept `input_audio`; omit `inspect_audio` and supply `music_acoustic_profiles.json` + `audio_diag_3panel.png` + `independent_audio_audit.json`.
6. **Exception-Safe Tool Dispatch & Resume Persistence:** Wrap `sandbox.dispatch_tool(...)` in `try/except Exception` returning `is_error=True` tool results (prevents `SandboxSecurityError` from aborting multi-hour runs) and persist `state["pending_rollback"]` across resumes.

### 3b. Google Gemini Interactions API (Gemini 4 / 3.8+)
1. **Cache-Preserving Structured Outputs:** Never drop `tools=[...]` for `response_format` at stage end (resets implicit prefix cache to `0`). Include `submit_structured_report` (inlined JSON schema) inside `tools` from turn 0.
2. **Background Polling for Heavy `T_FRONTIER` Calls:** Pass `background=True` and poll `interactions.get(id=...)` with exponential retry on transient backend failures.
3. **Protect `previous_interaction_id` Chains & Tool-Result Purity:** Never chain onto `status == "incomplete"`; on `google-genai >= 3.7.0`, keep fallback `input` as a pure `list[function_result]` (never mix `type="text"` alongside `function_result`).
4. **Implicit Cache TTL & Canary Warm-Up:** Externalize `90s+` builds/renders (2–3 min implicit TTL), finish Turn 0 of 1 canary worker before releasing parallel workers (`77%` cache hit), and batch micro-tasks (`5` slices/worker in `H02-B5` -> `17.2x` cache lift).
5. **Native Multimodal Audio (`type="audio"`):** Attach raw `master_mix.mp3` / `sfx_only.mp3` (`~32` tokens/sec, `<$0.004` per 28s clip) directly for perceptual ear auditing.
6. **Flex Tier (`service_tier="flex"`, 50% Discount):** Pair with `>=900s` client timeouts, `>=6` backoff retries for peak-hour `503` evictions, and exact `Decimal("0.5")` cost scaling; never mix Flex wall-clock timings with Standard runs.
