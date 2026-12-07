# Domain Pack: 3D, Video, and Audio Multimodal Pipelines (v4.0 — Model-Agnostic)

Use alongside the core 4-Phase pipeline in `SKILL.md` for procedural 3D rendering (Blender Cycles),
motion graphics, and synced audio/video pipelines across any frontier model family.

## Phase 1: Visual, AgX Look-Dev, Motion, and Audio Blueprint (Mandatory Before Coding)
Lock the following explicitly inside `MASTER_BLUEPRINT.md` and `MODULE_CONTRACTS.json`:
1. **Shot, Optical & AgX Look-Dev Contract:**
   - Exact frame ranges, editorial hard-cut boundaries (`SHOT_CUT_FRAMES`), deep macro aperture (`f/8.0–f/22.0` or crisp DoF-off hero stills for CAD/legend legibility), optical glass (`IOR = 1.475`, `Roughness = 0.008–0.015`, `Transmission Dispersion Scale = 0.0`, Shadow-Ray transparent mix), and strict `_hide_until` visibility lifecycle.
   - **Cycles AgX Dark-Studio & Backlight Balance Targets:**
     * Set emissive cyclorama backdrop meshes (`Studio_Backdrop`) to `visible_glossy = False` and `visible_diffuse = False` (camera-ray only) so dark obsidian floors never reflect pale backdrop haze (`floor_luma_bottom20pct <= 80` on wide desk shots).
     * Lock keyframe ordering: build ALL studio lights before keyframing transitions; explicitly keyframe internal LED/diffuser emission to `0.0` during unlit early shots; dim overhead white studio lights to `20–30%` when saturated RGB strips ignite on the hero reveal (`pct_clipped_white_gt240 <= 8%`, `hsv_saturation_mean >= 0.25–0.30`).
     * Keep falling parts clear of the top-left watermark safe band (`y > 210px`), lock `"light"` snow-white watermark stamps on dark studios (`contrast_ratio >= 3.0`, `safe_margin_pass = True`).
2. **Audio & Foley Design Contract (Eliminates Repetitive / Smeared Audio):**
   - **Zero Unintended Simultaneous Event Collisions (`zero_gap_collisions == 0`):** Stagger sequential mechanical impacts (`dt >= 0.012s`; screws `>= 0.14s`, stabilizers `>= 0.25s`).
   - **Per-Event Crisp Foley Separation:** Extract `>= 60` distinct single-transient slices across long CC0 recordings (`<= 55–65ms` tight decay for rapid keycap/switch cascades, strictly no `300ms+` glass-clink tail overlay during cascades).
   - **Anti-Machine-Gun Diversity:** Varied velocity/gain, 3D X-panning, subtle tonal tilt, and dedicated SFX categories per mechanical joint.
   - **Capability-Driven Music Selection & Clean Ducking:**
     * *Native-audio providers (`supports_audio=True`, e.g., Gemini):* Attach `12–15s` audition clips (`type="audio"`) so `T_FRONTIER` picks the cleanest modern rhythmic track **by ear**.
     * *Vision+text providers (`supports_audio=False`, e.g., Claude):* Run an external acoustic profiler (`music_acoustic_profiles.json` + comparative log-freq spectrogram sheet: estimated BPM, sub-bass `20–120 Hz` ratio, spectral centroid, spectral flatness, crest factor) so `T_FRONTIER` selects the optimal modern track objectively (verified: Claude `Opus 5.5` independently chose the exact same `Minimal_Techno_Beats_671819.mp3` track that Gemini `Carbon` selected by ear!).
     * Use smooth exponential attack/release sidechain ducking and real AAC-256k EBU R128 calibration (`-16.5..-15.5 LUFS`, `<= -1.8 dBTP`).

## Phase 2: Capability Floor, External Compute Isolation & Cloud GPU Offloading
1. **Phase 2a Capability-Floor Rule (Empirically Verified):**
   - Complex Blender shader graphs, PIL texture atlases, and SciPy/NumPy audio DSP (`materials.py`, `audio_pipeline.py`, `post_and_qa.py`) exceed ultra-light `$0.10/M` mini tiers (`T_MINI`, e.g., `Haiku 5.5`). Assign **`T_BUILDER`** (e.g., `Sonnet 5.5`, `Neon`) to BOTH Phase 2a and Phase 2b on multimodal 3D/DSP workloads.
2. **Cache TTL Protection & External Non-LLM Execution:**
   - Never run `90s+` Blender renders or FFmpeg encodes inside an active LLM turn. Execute textures, Checkpoint 1 renders, 15f sizzle, audio, and QA probes in an external orchestrator. Use **1-hour explicit TTL caching** on providers that support it (Claude `v5` achieved `91.5%–95.4%` cache hits across 19 iterations!).
3. **Cycles OptiX/CUDA Rendering & Single-Gen Encoding Defaults:**
   - `filter_width = 1.5–1.65`, `use_animated_seed = False`, `sample_clamp_indirect = 3.2–4.0`, `ACCURATE` OIDN prefilter, `motion_blur_shutter <= 0.15`, `motion_blur = False` on frame 1, all `SHOT_CUT_FRAMES` (`c`, `c+1`), and tight macro close-ups.
   - Purge stale `frames/*.png` before running a `skip_existing` final render after any look-dev edit.
   - Encode final master in a single generation (`CRF 13–14`, explicit `BT.709` metadata, `AAC 256k`, real AAC-decoded `ebur128` verification).
4. **Judge–Worker Visual/Telemetry Parity & Auto Context-Reset:**
   - On revision turns (`it > 1`), attach ALL Judge artifacts (`hero_grid`, `judge_1to1_crops.png`, `checkpoint1_corners.png`, `sizzle_15f_strip.png`, `audio_diag_3panel.png`) AND `qa/lookdev_metrics.json` to Phase 2 workers.
   - Auto-reset persistent Phase 2 session history when total input tokens cross `~140K–150K` on `it >= 4`.
5. **Cloud GPU Offloading & Security Hygiene:**
   - Offload heavy `1,000+` frame Cycles OptiX renders to on-demand cloud GPUs (e.g., RunPod RTX 4090 with `NVIDIA_DRIVER_CAPABILITIES=all`: `64–102m` for `64 spp`, `~134m` for `96 spp`).
   - Store API keys strictly in a chmod `600` silent-input `.env` file on the pod, verify downloaded archive SHA-256 locally, **`shred -u` the `.env` file**, and permanently terminate the pod (`$0.00/hr`) immediately.

## Phase 3: Multimodal Clean-Room L1 Gate (Checkpoint 1 Before Full Render)
Never commit to a full `1,000+` frame GPU render until **all four** Checkpoint 1 checks pass in a brand-new isolated `T_FRONTIER` L1 Judge session:
1. **Visual `1:1` Native Pixel Crop Audit:** Attach `1:1` native center crops + `judge_sharpness.json` (Laplacian p95) + `checkpoint1_corners.png` watermark crops.
2. **Quantitative Cycles AgX Look-Dev Telemetry (`qa/lookdev_metrics.json`):** Per-hero `mean_luma`, `pct_clipped_white_gt240`, `floor_luma_bottom20pct`, `hsv_saturation_mean`, `lap_p95`, and `watermark_safe_margin_pass` — eliminates subjective look-dev plateaus (enabled Claude `v5` to reach zero-human `AgX 8/10`, `max_clip 0.90%`, `mean lap_p95 41.99`).
3. **15-Frame Full-Resolution Target-Sample Temporal Sizzle Pre-Flight:** Render 15 consecutive full-res `64 spp` frames during specular camera motion (~55s on RTX 4090, reused by final render), measure `sizzle_d2` (`<= 16.0`), and attach `qa/sizzle_15f_strip.png`.
4. **Capability-Driven Audio Gate (Never Spectrogram+LUFS Alone!):**
   - *When `supports_audio=True`:* Attach actual `master_mix.mp3` & `sfx_only.mp3` (`type="audio"`) + `independent_audio_audit.json`.
   - *When `supports_audio=False`:* Attach `qa/audio_diag_3panel.png` (Panel 1: full spectrogram w/ shot markers; Panel 2A/2B: zoomed `sfx_only` waveforms overlaid with `events.json` ticks exposing any collision or tail smear; Panel 3: `master_mix` vs `sfx_only` RMS ducking envelope) + `qa/audio_acoustic_metrics.json` + `qa/independent_audio_audit.json` (`zero_gap_collisions == 0`, real AAC-256k EBU R128).
