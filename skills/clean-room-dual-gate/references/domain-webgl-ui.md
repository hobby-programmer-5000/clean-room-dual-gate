# Domain Pack: UI / WebGL / Full-Stack Applications

Use alongside the core 4-Phase pipeline in `SKILL.md` for interactive web apps, Three.js / WebGL scenes, and multi-locale frontends.

## Phase 1 & 2 Requirements
1. **Pre-Refactor Golden Snapshot:** Before splitting or optimizing a large frontend/engine monolith (e.g., `2,000+` LOC), lock a zero-dependency test harness (`npm test`, `< 1e-6` numerical tolerance for rigs/physics/math) and wire it into CI (`.github/workflows/`).
2. **Performance Profiling Before Optimizing:** Use Chrome CDP CPU profiling to locate true main-thread bottlenecks before splitting bundles or refactoring loaders (in `OpenAnato`, the 2.33MB offline IIFE bundle was only 3–5% of load time while synchronous BVH build on `male.glb` was 62.7%).

## Phase 3: Dual-Track Clean-Room L1 Audit + Live Browser QA
Split read-only L1 auditing into two parallel isolated passes before live browser verification:
1. **Track 1 — Engine / Math / WebGL / GPU Resource Audit:**
   - Check every dynamically allocated geometry, material, texture, render target, and post-processing pass for deterministic `.dispose()` cleanup (watch rain/particle/splash loops that leak tens-to-hundreds of materials per minute).
   - Verify `webglcontextlost` / `webglcontextrestored` restores HDR IBL, environment maps, and shaders cleanly.
   - Verify planar reflection clipping planes, depth buffers (`BokehPass`), rotated collision boxes (OBB vs stale AABB), and Undo/Redo state parity.
2. **Track 2 — UI / State / Layout / i18n Audit:**
   - Verify mode-switch state resets (HUD counters, active selectors, panel visibility).
   - Audit every supported locale (e.g., EN/KO/JA/ZH/ES) for missing translation keys and long-string overflow.
3. **Mandatory Live Browser Visual QA (Dual Viewports):**
   - Inspect live rendering at both **standard (`1440×900`)** and **compact (`1180×760`)** viewports across all supported locales and modes.
   - Assert **`0` console errors, `0` uncaught page errors, `0` failed HTTP asset requests**, zero header multi-line wrapping (`ES`/`DE` tabs), zero hidden controls, and zero panel overlaps.
   - Fix all blocking defects in a coherent Phase 2 pass, then run a brand-new isolated L1 re-audit + post-fix live browser QA before delivering Phase 4 L2 approval.
