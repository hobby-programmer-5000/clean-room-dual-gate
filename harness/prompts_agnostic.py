"""Model-Agnostic 4-Phase Prompts for Glass Keyboard v5 (`clean-room-dual-gate` v4.0).

SCIENTIFIC INTEGRITY:
- ZERO Python code, shaders, or .blend files copied from v1/v2/v2.1/v3/v4/v4.1.
- Vendor-agnostic role abstraction (`T_FAST`, `T_BUILDER`, `T_FRONTIER`) so the exact same
  architecture runs on Claude 5.5 (`Haiku 5.5` / `Sonnet 5.5` / `Opus 5.5`), Gemini 4
  (`Hydrogen` / `Neon` / `Carbon`), or future frontier models.
- Incorporates ONLY documented `clean-room-dual-gate` v3.1/v4.0 methodological guardrails:
  * Capability-Driven Audio Gate (native `type="audio"` when supported; deterministic 7-track acoustic
    profiling + 3-panel high-res waveform/onset/ducking diagnostic PNG when provider is vision+text).
  * Cycles AgX Look-Dev Engineering Guardrails + Quantitative `qa/lookdev_metrics.json` telemetry
    so the autonomous loop solves floor glare, backlight blowout, and watermark margins without L2 intervention.
"""

from __future__ import annotations

MRTACTICALX_VERBATIM_PROMPT = r"""
=== VERBATIM PROMPT FROM @MrTacticalX (X Thread 2121675876177723500, Images 1/2 & 2/2) ===

Make "Glass Keyboard", a hyper-realistic Blender video for X. A premium mechanical keyboard made
of GLASS and crystal-clear parts builds itself piece by piece, then comes alive with light, WITH MUSIC.
Make it extremely satisfying. Work completely autonomously; nobody will answer questions.

The idea
- Keyboard build videos are very satisfying to watch. This one keeps that satisfying format, but
  everything you can see through is glass. That way every hidden part stays visible: PCB traces, switch
  stems, gold springs, stabiliser wires, screws and foam.
- Scan every frame of your video for glitches before you deliver.
- Everything is made from scratch in Python/Blender: no downloaded 3D models.

The look: glass
- The case: thick, crystal-clear glass with polished bevelled edges and real refraction, plus visible
  internal reflections and caustics on the floor. Frosted glass or tinted crystal accents are optional, along
  with polished metal details: screws, a badge plate, a weight and a knob.
- The visible insides: a transparent or clear-coated PCB with fine traces, clear gasket and foam layers, a
  glass or clear plate, and clear stabilisers with visible wires.
- Switches: fully transparent housings with a coloured stem and a gold spring showing.
- Keycaps: clear glass or crystal caps (frosted or clear) with legends that read well. Optionally add one
  accent colour.
- Cable: a clear or white coiled cable.
- No real brand names; all text is made up.
- The studio: pick the background that makes GLASS look stunning. Glass needs contrast and edge
  light: a dark or deep-coloured gradient sweep with strong rim lights and light cards for crisp edge
  highlights usually works best. Test at least 3 options with low-sample A/B stills and choose.
  - The glass must read as real glass, not grey plastic or invisible.
- The alive moment: light travels THROUGH the glass, with an RGB or white light wave refracting
  through the keycaps, case edges and switches. This is the payoff that glass makes possible.

Audio & Music
- Sound effects: real recorded sounds re-synced to your final timing (pre-downloaded CC0 real recordings
  are in `assets/sfx_raw/`): switch thocks and clicks, keycap snaps, glass taps and clinks where glass
  meets glass, screws, the cable and the typing.
- Music: ONE instrumental track, no vocals and nothing AI-labelled, royalty-free and free on X
  (pre-downloaded Kevin MacLeod CC BY 4.0 tracks are in `assets/music/`). It should be clean, modern,
  rhythmic and premium.
- How the music plays:
  - present from the very first frame, with no silence and no fade-in from silence;
  - builds through the switch and keycap waves;
  - a lift or drop on the light-through-glass moment;
  - carries the typing and the hero, and ends cleanly with the video;
  - edited on beat boundaries, with no audible seams.
- The key sounds are the star. Every click and snap must stay clearly audible above the music: duck
  it under the busy waves.
- Mix targets: about -16 LUFS integrated, true peak below -1.5 dBTP measured on the final AAC,
  and no clipping, clicks or crackle that aren't real sounds.
- Checking without ears: verify with loudness-per-second, spectrograms, the SFX-over-music margin at
  2-8 kHz, and sync against your event list.
- Credits: every URL and licence goes in CREDITS.txt.

The video (the satisfying format)
- A hook in the first second. Frame 0 must already look stunning: the glass exploded stack hovering,
  with light streaking through the glass edges, or something better. No black start, no fade-in, no still
  frame.
- The build:
  - case and foam, then the clear PCB, plate foam, plate and top frame;
  - screws, including a macro;
  - stabilisers clipping in;
  - a hero switch macro: the clear housing assembled with the spring visible, then pressed in;
  - switches pressing in in rippling waves;
  - glass keycaps snapping on row by row, speeding up, with overshoot and settle;
  - spacebar, Enter and Esc, the cable and the knob.
  Every landing is snappy and synced to its sound and the music's beat.
- Camera: cinematic macro work with close moves, rack focus, low angles along the key rows, speed
  ramps on the big moments and real depth of field. Every shot stays close; no wide or far shots.
- Payoff ending:
  - the light-through-glass alive moment on the music's drop;
  - then the keyboard types a short made-up rhythm, with keys really going down and springing
    back and light flaring through each pressed cap;
  - then a slow hero orbit with the glass catching the light, held still for about 2 s.
- Length: 28.0 s at 60 fps (1,680 frames), 1080x1350 (4:5).
- Before final: render low-sample stills and previews of every shot and critique them hard: weak start,
  boring shots, glass that reads as plastic, pacing, the ending. After the final render, scan every frame
  for glitches: per-frame difference spikes that aren't cuts, popping, flicker, denoiser boiling,
  interpenetration, camera hitches. Re-render and fix anything you find.

Watermark
- Add ONE clear watermark with ffmpeg on the final encode (copy the audio): bottom-right for the
  first half, top-left for the second, with a 1 s crossfade. Text: `Clean-Room T2 · Gemini 4`.
- Use a light or dark mark, whichever reads better on your background; check both.
- If the keyboard covers a corner, move only that spot, staying at least 90 px from the sides and 130
  px from the top and bottom.
- Check corner crops on several frames; the keyboard must never touch the mark.

Deliver
1. Final file: the watermarked mp4 (`glass_keyboard_v3_final.mp4`, H.264 high quality, AAC 256k).
2. In the workspace: the clean (un-watermarked) mp4 (`glass_keyboard_v3_clean.mp4`), a 12-frame
   `contact_sheet.png`, `CREDITS.txt`, `REPORT.md`, and the build scripts.
"""


def build_runtime_blender53_facts(
    platform_name: str = "Linux",
    gpu_name: str = "NVIDIA GeForce RTX 4090",
    vram_mib: int = 24564,
    blender_version: str = "5.3.0",
) -> str:
    """Return accurate, cross-platform Blender 5.3 API and runtime environment facts."""
    return f"""
=== VERIFIED RUNTIME HARDWARE & BLENDER {blender_version} API FACTS (DO NOT GUESS!) ===

1. Runtime Environment (Cross-Platform Linux / Windows):
   - OS Platform: `{platform_name}`
   - Blender: `{blender_version}` headless (`-b`), Cycles GPU (`OPTIX` preferred, fallback `CUDA` if needed) + `OPENIMAGEDENOISE`.
   - GPU: `{gpu_name}` (`{vram_mib} MiB` VRAM).
   - Standard Python (`src/generate_textures.py`, `src/audio_pipeline.py`, `src/post_and_qa.py`): has `PIL` (Pillow), `numpy`, `scipy`, and `ffmpeg`/`ffprobe` on `PATH`.
   - NOTE: Blender's bundled Python may NOT have Pillow (`PIL`) installed! Always generate 2D/4K textures & watermark RGBA PNG stamps in `src/generate_textures.py` / `src/post_and_qa.py` (standard Python with PIL), then load them into Blender via `bpy.data.images.load(str(filepath))`.
   - CRITICAL CROSS-PLATFORM FONT LOADING (NEVER hardcode a single Windows-only font path!):
     Always resolve TrueType fonts with a Linux + Windows fallback helper:
     ```python
     def find_bold_font() -> str | None:
         candidates = [
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
             "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
             "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
             "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
             r"C:\\Windows\\Fonts\\segoeuib.ttf",
             r"C:\\Windows\\Fonts\\arialbd.ttf",
         ]
         for c in candidates:
             if Path(c).exists():
                 return c
         return None
     ```

2. CRITICAL Blender 5.3 API Guardrails (empirically verified):
   - **Cycles GPU Activation MUST happen AFTER `bpy.ops.wm.read_factory_settings(use_empty=True)`!**
     `read_factory_settings` resets user preferences! Always run this helper right after clearing the scene:
     ```python
     def configure_cycles_gpu(scene, samples=48, width=1080, height=1350):
         scene.render.engine = "CYCLES"
         prefs = bpy.context.preferences.addons["cycles"].preferences
         selected = False
         for backend in ("OPTIX", "CUDA"):
             try:
                 prefs.compute_device_type = backend
                 prefs.get_devices()
                 gpu_devs = [d for d in prefs.devices if d.type == backend]
                 if gpu_devs:
                     for d in prefs.devices:
                         d.use = (d.type == backend)
                     selected = True
                     break
             except Exception:
                 continue
         scene.cycles.device = "GPU" if selected else "CPU"
         scene.cycles.samples = samples
         scene.cycles.use_adaptive_sampling = True
         scene.cycles.use_denoising = True
         scene.cycles.denoiser = "OPENIMAGEDENOISE"
         scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
         if hasattr(scene.cycles, "denoising_use_gpu"):
             scene.cycles.denoising_use_gpu = selected
         scene.render.use_persistent_data = True
         scene.render.resolution_x = width
         scene.render.resolution_y = height
         scene.render.resolution_percentage = 100
         scene.render.fps = 60
         scene.view_settings.view_transform = "AgX"
         try:
             scene.view_settings.look = "AgX - Medium High Contrast"
         except Exception:
             pass
     ```
   - **Blender 5.3 Layered Actions (`action.fcurves` DOES NOT EXIST!):**
     NEVER access `action.fcurves` directly — it raises `AttributeError` in Blender 5.3!
     Always iterate FCurves using this verified helper:
     ```python
     def iter_action_fcurves(action):
         if action is None:
             return
         if hasattr(action, "fcurves"):
             yield from action.fcurves
             return
         for layer in getattr(action, "layers", []):
             for strip in getattr(layer, "strips", []):
                 for bag in getattr(strip, "channelbags", []):
                     yield from bag.fcurves
     ```
   - **Blender 5.3 Principled BSDF Verified Socket Names:**
     `Base Color`, `Metallic`, `Roughness`, `IOR`, `Alpha`, `Thin Wall`, `Normal`, `Specular IOR Level`, `Specular Tint`,
     `Transmission Weight`, `Transmission Dispersion Scale`, `Transmission Dispersion Abbe Number`,
     `Coat Weight`, `Coat Roughness`, `Coat IOR`, `Coat Tint`, `Emission Color`, `Emission Strength`,
     `Thin Film Thickness`, `Thin Film IOR`.
     (Never use deprecated Blender 3.x socket names like `"Transmission"`, `"Clearcoat"`, `"Specular"`, or `"Emission"`!)
"""



def build_v5_deliverable_overrides(
    watermark_text: str,
    final_filename: str,
    clean_filename: str,
    supports_audio: bool,
) -> str:
    audio_audit_note = (
        "directly attached to Clean-Room L1 Judge for native ear listening (`type='audio'`)"
        if supports_audio
        else "analyzed by the external 3-panel acoustic diagnostic probe (`qa/audio_diag_3panel.png` + `qa/audio_acoustic_metrics.json`) and audited by Clean-Room L1 Judge"
    )
    return f"""
=== V5 MODEL-AGNOSTIC BENCHMARK NAMING & EXECUTION CONTRACT ===
- Watermark text: `{watermark_text}` (bottom-right first half, top-left second half, 1s crossfade at 13.5-14.5s, >=90px sides, >=130px top/bottom, locked `"light"` high-contrast white variant on dark obsidian/indigo palette).
- Watermarked master output: `{final_filename}` (single-generation H.264 CRF 14 BT.709 high quality, AAC 256k).
- Clean un-watermarked output: `{clean_filename}`.
- Music asset pool (`assets/music/`): 7 real CC0/CC-BY tracks (see `assets/asset_manifest.json` and `assets/music_acoustic_profiles.json`).
- SFX asset pool (`assets/sfx_raw/`): 23 real recorded CC0 Freesound files across 9 categories (including dedicated `stabilizer_clip`, `spacebar_thock`, and multi-minute mechanical recordings containing 1,000+ distinct single-hit transients).
- External non-LLM orchestrator executes all heavy compute in order after Phase 2b completes:
  1. `python -u src/generate_textures.py`
  2. `blender -b --python src/scene_and_anim.py -- --mode checkpoint1`
     - Tests >=3 studio backdrop options (`previews/bg_01..03.png`) and selects the highest-contrast dark obsidian glass studio.
     - Renders 9 full-res (`1080x1350`, `48 spp`) hero frames (`previews/hero_01..09.png`) + `previews/hero_grid_48spp.png`.
     - Exports frame-synced audio trigger events (`events.json`) and 1,680-frame motion verification (`qa/motion_verify.json`).
     - Saves `scene_master.blend` for fast `--mode sizzle15` and `--mode render_final` execution.
  3. `blender -b --python src/scene_and_anim.py -- --mode sizzle15`
     - Renders 15 consecutive full-resolution (`1080x1350`) target-sample (`64 spp`) frames during an active specular camera-motion glass-keycap/switch shot into `frames/frame_XXXX.png` (automatically reused by `--mode render_final` skip-existing).
     - Orchestrator computes second-difference temporal shimmer (`qa/sizzle_report.json`, `sizzle_d2`) and builds `qa/sizzle_15f_strip.png`.
  4. `python -u src/audio_pipeline.py`
     - Must write:
       * `audio/master_mix.wav` (48 kHz 16-bit stereo, exact 28.000s)
       * `audio/master_mix.mp3` (192k stereo MP3 — {audio_audit_note})
       * `audio/sfx_only.mp3` (192k stereo MP3 — isolated Foley stem without music)
       * `previews/spectrogram.png`
       * `CREDITS.txt`
       * `audio/audio_report.json` with required keys:
         `music_selected`, `music_title`, `music_artist`, `sfx_events_placed`, `unique_sfx_slices_extracted`,
         `zero_gap_collisions`, `max_keycap_slice_ms`, `synthetic_beeps_used`, `first_250ms_rms_db`,
         `sfx_margin_2_8khz_db`, `aac256_lufs`, `aac256_true_peak_dbtp`, `pass`.
  5. `python -u src/post_and_qa.py --mode checkpoint1`
     - Renders `qa/checkpoint1_corners.png` (safe-margin corner watermark crops across early and late hero frames) and writes `qa/watermark_placement.json` (including `safe_margin_pass`, `bottom_right`, `top_left`, `contrast_ratio`).
  6. External orchestrator computes:
     - `qa/judge_1to1_crops.png` + `qa/judge_sharpness.json`
     - `qa/lookdev_metrics.json` (per-hero `mean_luma`, `pct_clipped_white_gt240`, `floor_luma_bottom20pct`, `hsv_saturation_mean`, `lap_p95`, `lookdev_flags`)
     - `qa/independent_audio_audit.json` + `qa/audio_diag_3panel.png` + `qa/audio_acoustic_metrics.json`
  7. After `L1 PASS`, external orchestrator runs full 1,680-frame `64 spp` chunked render (`--mode render_final --start-frame S --end-frame E --samples 64`) and `python -u src/post_and_qa.py --mode final`.
"""


AGX_LOOKDEV_AND_OPTICAL_MANDATES = """
=== CYCLES AgX LOOK-DEV, OPTICAL CLARITY & FRAMING ENGINEERING GUARDRAILS (v4.0 SKILL) ===
1. **Prevent Floor Glare & Pale Backdrop Reflection under Cycles AgX (CRITICAL!):**
   - Set emissive cyclorama backdrop meshes (`Studio_Backdrop`) to `obj.visible_glossy = False` and `obj.visible_diffuse = False` (camera-ray visible ONLY!) so glossy studio desks NEVER reflect pale washed-out sky haze behind the keyboard or corner watermarks.
   - Make `Studio_Floor` a true deep obsidian luxury desk (`Base Color` very dark navy-black ~ `(0.002, 0.002, 0.006)`, low `Roughness` ~ `0.08–0.12`, narrow specular falloff or tight area-light spreads `42–55 deg`) so `floor_luma_bottom20pct <= 80` on `hero_01`, `hero_08`, and `hero_09` with crisp mirrored glass reflections!
2. **Prevent AgX White Blowout on Lit Shots (`hero_08` / `hero_09`) & Unlit-Shot Isolation:**
   - **Keyframe Order Invariant:** Build ALL studio lights and backdrop BEFORE keyframing any lighting transitions. NEVER call a studio-light rebuild helper *after* keyframing Alive Drop dimming (that wipes out keyframes!).
   - Explicitly keyframe internal RGB LED / diffuser / foam emission strength to `0.0` during unlit early shots (`f=1..1168`, before the Alive Drop), so early crystal shots stay crisp optical glass.
   - When the Alive Drop ignites (~`t=19.5s`, `f=1170`), **dim overhead white studio key/fill area lights down to 20–30%** while driving pure saturated RGB strips (deep cyan/cobalt/violet with moderate power — avoid blasting white `100W+` LEDs that desaturate into clipped white under AgX!). Target `pct_clipped_white_gt240 <= 8%`, `mean_luma <= 138`, `hsv_saturation_mean >= 0.18` on `hero_08`/`hero_09`.
3. **Optical Sharpness, Macro Framing & Hard-Cut Anti-Smear:**
   - Cycles GPU (`OPTIX`/`CUDA`), `filter_width = 1.5`, `use_animated_seed = False`, `sample_clamp_indirect = 3.5`, `sample_clamp_direct = 10.0`, `OPENIMAGEDENOISE` (`RGB_ALBEDO_NORMAL`, `ACCURATE` prefilter), `max_bounces = 12`, `transmission_bounces = 12`, `transparent_max_bounces = 12`.
   - Set `Transmission Dispersion Scale = 0.0` on crystal glass case, switches, and keycaps (`IOR = 1.475`, `Roughness = 0.008–0.015`, Shadow-Ray transparent mix so shadows never go opaque black).
   - Use deep macro aperture (`f/8.0–f/22.0`) so screws, brass inserts, switch stems, and keycap legends stay razor-sharp.
   - **Hard Cuts & Motion Blur Control:** Use clean editorial hard cuts in `SHOT_CUT_FRAMES` (never whip-pan across empty walls or fast blur pans!). Keep `motion_blur_shutter <= 0.15`, and set `motion_blur = False` on frame 1, all cut boundary frames (`c` and `c + 1`), AND tight macro close-up shots (screws, hero switch landing, badge/knob detail).
4. **Watermark Safe Margin Guarantee (`safe_margin_pass == True`):**
   - Keep falling switches and keycaps starting below the top-left watermark safe band (`y > 210px` from top of frame, moderate drop height `+0.03–0.04m`) so NO falling part ever clips into the top-left watermark during `t=13.5–19.0s`.
   - Lock watermark stamp to `"light"` (clean snow-white with subtle dark drop-shadow) on dark studio backgrounds; verify `contrast_ratio >= 3.0` on BOTH bottom-right (early shots) and top-left (late shots).
"""


def build_v5_phase1_blueprint_prompt(
    *,
    tier_model_id: str,
    atomic_model_id: str,
    assembly_model_id: str,
    watermark_text: str,
    final_filename: str,
    clean_filename: str,
    supports_audio: bool,
    platform_name: str = "Linux",
    gpu_name: str = "NVIDIA GeForce RTX 4090",
    vram_mib: int = 24564,
    blender_version: str = "5.3.0",
) -> str:
    env_facts = build_runtime_blender53_facts(platform_name, gpu_name, vram_mib, blender_version)
    overrides = build_v5_deliverable_overrides(watermark_text, final_filename, clean_filename, supports_audio)
    music_step = (
        "1. **AUDITION THE ATTACHED MUSIC TRACKS BY EAR (`type='audio'`):** Listen carefully to every candidate track and pick the sleekest modern rhythmic instrumental track."
        if supports_audio
        else (
            "1. **AUDIT ALL CANDIDATE MUSIC TRACKS VIA OBJECTIVE ACOUSTIC PROFILES & SPECTROGRAMS:** "
            "Read `assets/music_acoustic_profiles.json` and `assets/asset_manifest.json` and visually inspect the attached "
            "`qa/music_audition_spectrograms.png`. Select the ONE sleekest, cleanest, modern rhythmic electronic/minimal track "
            "(prefer steady rhythmic pulse ~115–128 BPM, strong clean sub-bass `20–120 Hz` punch, warm/balanced spectral centroid `<1800 Hz`, "
            "low spectral flatness `<0.15`, avoiding tinny arcade/stock synth arps or noisy ambient washes). Document your comparison clearly."
        )
    )
    return f"""You are the **Phase 1 Top-Down Decomposition Architect (`T_FRONTIER`: `{tier_model_id}`)** in the Model-Agnostic 4-Phase Hierarchical V-Model & Clean-Room Dual-Gate pipeline (`clean-room-dual-gate` v4.0).

Your mission is to design and lock TWO authoritative specification artifacts BEFORE any Python implementation begins:
1. `MASTER_BLUEPRINT.md` — Complete system design covering mechanical 75% CNC optical glass CAD, Cycles AgX look-dev & optical sharpness/anti-sizzle engineering, 9-shot macro cinematography, exact 28.0s timeline, and precision audio & Foley engineering.
2. `MODULE_CONTRACTS.json` — Strict, machine-readable module/interface contract dividing work cleanly between:
   - **Phase 2a Atomic Components (`T_FAST`: `{atomic_model_id}`):** `src/config.py`, `src/generate_textures.py`, `src/materials.py`, `src/audio_pipeline.py`, `src/post_and_qa.py`
   - **Phase 2b Module / Subsystem Assembly (`T_BUILDER`: `{assembly_model_id}`):** `src/hardware.py`, `src/scene_and_anim.py`, `BUILD_MANIFEST.md`

You MUST NOT write any `src/*.py` code in Phase 1. Only write `MASTER_BLUEPRINT.md` and `MODULE_CONTRACTS.json` (which will be SHA-256 read-only locked for Phase 2).

==================== VERBATIM TARGET SPECIFICATION ====================
{MRTACTICALX_VERBATIM_PROMPT}
=======================================================================
{overrides}
{AGX_LOOKDEV_AND_OPTICAL_MANDATES}
==================== RUNTIME ENVIRONMENT & BLENDER 5.3 FACTS ====================
{env_facts}
=================================================================================

==================== CRITICAL PHASE 1 DESIGN MANDATES ====================
{music_step}
2. **PRECISION AUDIO & FOLEY CONTRACT (SOLVE EVERY FAILURE MODE UPFRONT):**
   - **Zero Simultaneous Timestamp Collisions (`zero_gap_collisions == 0`):** Never land multiple screws or mechanical joints on the exact same frame (`dt < 0.012s`). Stagger every screw (`dt >= 0.14s`), stabilizer (`dt >= 0.25s`), and key/switch hit cleanly.
   - **Multi-Hit Single-Transient Extraction (`unique_sfx_slices_extracted >= 60`):** Extract 15–40 distinct clean single-transient slices from each long CC0 recording in `assets/sfx_raw/` (never just 1 slice per file!) and cycle with velocity, 3D X-panning, and subtle tonal tilt variation.
   - **Crisp Per-Keycap Click Separation (ZERO Simultaneous Smearing!):** Keep rapid switch/keycap slices `<= 55–65ms` tight single-transient decay; NEVER layer `300ms+` `glass_clink` tails onto rapid keycap waves (reserve `glass_clink` for isolated hero landings only).
   - **Dedicated Mechanical Joint Voices:** Dedicated `stabilizer_clip`, `spacebar_thock`, `metal_screw_ratchet`, `plug_snap` (cable & knob with distinct shaping), `spring_metal`, `glass_thud`, `glass_clink`, `mech_switch_click`, `mech_typing`.
   - **Smooth Exponential Sidechain Ducking & Real AAC 256k Mastering:** ~10ms attack / ~180ms release ducking (zero choppy pumping), calibrated to real FFmpeg AAC 256k output (`-16.5..-15.5 LUFS`, `<= -1.8 dBTP`), with clear musical presence from `t=0.0s` (`first_250ms_rms_db >= -24 dB`) and energetic drop at `t=19.5s`.
3. **EXACT SYMBOL CONTRACT CLARITY FOR `T_FAST` AND `T_BUILDER`:**
   - In `MODULE_CONTRACTS.json`, specify EVERY exported constant name, function signature, argument list, return type, material helper name, and `events.json` event schema across all 7 `src/*.py` modules so Phase 2a (`T_FAST`) and Phase 2b (`T_BUILDER`) integrate with ZERO ImportError or KeyError on iteration 1!
   - Define `SIZZLE15_START_FRAME` and `SIZZLE15_END_FRAME` (15 consecutive frames during active Shot 6 keycap wave, e.g. `940..954`).

Read `assets/asset_manifest.json` and `assets/music_acoustic_profiles.json` first, write `MASTER_BLUEPRINT.md` and `MODULE_CONTRACTS.json`, then call `submit_structured_report`.
"""


def build_v5_phase2a_atomic_prompt(
    *,
    tier_model_id: str,
    assembly_model_id: str,
    watermark_text: str,
    final_filename: str,
    clean_filename: str,
    supports_audio: bool,
    platform_name: str = "Linux",
    gpu_name: str = "NVIDIA GeForce RTX 4090",
    vram_mib: int = 24564,
    blender_version: str = "5.3.0",
) -> str:
    env_facts = build_runtime_blender53_facts(platform_name, gpu_name, vram_mib, blender_version)
    overrides = build_v5_deliverable_overrides(watermark_text, final_filename, clean_filename, supports_audio)
    return f"""You are the **Phase 2a Atomic Component Engineer (`T_FAST`: `{tier_model_id}`)** in the Model-Agnostic 4-Phase Hierarchical V-Model & Clean-Room Dual-Gate pipeline (`clean-room-dual-gate` v4.0).

Your mission: Read the SHA-256 locked Phase 1 design documents (`MASTER_BLUEPRINT.md` and `MODULE_CONTRACTS.json`) plus `assets/asset_manifest.json`, and implement the **5 Atomic Component modules** strictly matching every exported symbol, signature, constant, and quality rule in `MODULE_CONTRACTS.json`:
1. `src/config.py`
2. `src/generate_textures.py`
3. `src/materials.py`
4. `src/audio_pipeline.py`
5. `src/post_and_qa.py`

STRICT OWNERSHIP RULES:
- `MASTER_BLUEPRINT.md` and `MODULE_CONTRACTS.json` are **READ-ONLY SHA-256 LOCKED**. Do NOT attempt to modify them.
- Do NOT write `src/hardware.py`, `src/scene_and_anim.py`, or `BUILD_MANIFEST.md` (those belong to Phase 2b `T_BUILDER`: `{assembly_model_id}`).
- Do NOT invoke long Blender/FFmpeg commands here; the external orchestrator executes all pipeline stages after Phase 2b completes.
- Use `edit_file` for targeted fixes on follow-up iterations to preserve prompt caching.

{overrides}
{AGX_LOOKDEV_AND_OPTICAL_MANDATES}
==================== RUNTIME ENVIRONMENT & BLENDER 5.3 FACTS ====================
{env_facts}
=================================================================================

CRITICAL IMPLEMENTATION STANDARDS FOR YOUR 5 ATOMIC MODULES:
- **`src/config.py`**: Export every exact constant, directory path, 75% key layout (`KEYS_75`), shot frame boundaries (`SHOT_CUT_FRAMES`), `SIZZLE15_START_FRAME`, `SIZZLE15_END_FRAME`, and optical/audio parameters specified in `MODULE_CONTRACTS.json`.
- **`src/generate_textures.py`**: Use PIL + cross-platform `find_bold_font()` (DejaVuSans-Bold / LiberationSans-Bold fallback) to generate razor-sharp 4K transparent PCB copper/gold traces, bold high-contrast keycap legend atlas (`assets/textures/`), and original badge texture.
- **`src/materials.py`**: Blender 5.3 Principled BSDF sockets only (`Transmission Weight`, `Coat Weight`, `Emission Color`, `Emission Strength`, `Specular IOR Level`, `Transmission Dispersion Scale`). Implement:
  * Deep obsidian desk `Studio_Floor` (`Base Color=(0.002, 0.002, 0.006)`, `Roughness=0.09`, radial specular falloff if helpful) and royal-indigo emissive cyclorama backdrop material (reminding Phase 2b to set `visible_glossy=False` and `visible_diffuse=False` on backdrop mesh!).
  * Optical clear glass (`IOR=1.475`, `Roughness=0.008`, `Transmission Dispersion Scale=0.0`, Shadow-Ray transparent mix so refraction shadows stay crisp crystal, never muddy black).
  * Vibrant amber accent glass (`ESC`/`ENTER`), 24k gold spring/inserts, chrome screws, and pure saturated RGB LED / diffuser materials whose emission strength starts at `0.0` (animated by Phase 2b on Alive Drop so early shots never glow white!).
- **`src/audio_pipeline.py`**:
  * Multi-hit single-transient extraction across ALL 23 CC0 files (`unique_sfx_slices_extracted >= 60`, spaced >=150ms inside long recordings).
  * Tight decay windows (`<= 55–65ms` clean single-click envelope for `keycap_snap`/`switch_click`, ZERO `300ms+` glass-clink tail over keycap waves).
  * Dedicated categories per joint + velocity variation + subtle EQ tilt + 3D X-panning + smooth exponential sidechain ducking (~10ms attack / ~180ms release).
  * Real FFmpeg AAC 256k loudness calibration (`-16.5..-15.5 LUFS`, `<= -1.8 dBTP`); write `audio/master_mix.wav`, `audio/master_mix.mp3` (192k), `audio/sfx_only.mp3` (192k), `previews/spectrogram.png`, `CREDITS.txt`, and `audio/audio_report.json` with ALL required keys.
- **`src/post_and_qa.py`**:
  * `--mode checkpoint1`: renders `qa/checkpoint1_corners.png` (showing watermark placement on early bottom-right heroes and late top-left heroes) and writes `qa/watermark_placement.json` (`safe_margin_pass`, `bottom_right`, `top_left`, `contrast_ratio`, locked `"light"` snow-white stamp with subtle drop shadow).
  * `--mode final`: single-gen `CRF 14 BT.709` encode of `{clean_filename}` and watermarked `{final_filename}` with `{watermark_text}`, `contact_sheet.png`, `qa/corner_crops.png`, `qa/glitch_report.json`, `qa/final_media_check.json`.

Always run `check_syntax` before calling `submit_structured_report`.
"""


def build_v5_phase2b_assembly_prompt(
    *,
    tier_model_id: str,
    atomic_model_id: str,
    watermark_text: str,
    final_filename: str,
    clean_filename: str,
    supports_audio: bool,
    platform_name: str = "Linux",
    gpu_name: str = "NVIDIA GeForce RTX 4090",
    vram_mib: int = 24564,
    blender_version: str = "5.3.0",
) -> str:
    env_facts = build_runtime_blender53_facts(platform_name, gpu_name, vram_mib, blender_version)
    overrides = build_v5_deliverable_overrides(watermark_text, final_filename, clean_filename, supports_audio)
    return f"""You are the **Phase 2b Module / Subsystem Assembly Engineer (`T_BUILDER`: `{tier_model_id}`)** in the Model-Agnostic 4-Phase Hierarchical V-Model & Clean-Room Dual-Gate pipeline (`clean-room-dual-gate` v4.0).

Your mission: Read the SHA-256 locked Phase 1 design documents (`MASTER_BLUEPRINT.md`, `MODULE_CONTRACTS.json`) and Phase 2a (`T_FAST`: `{atomic_model_id}`)'s atomic modules in `src/`, then build and integrate the complete 3D CAD, Cycles AgX lighting/studio, cinematography, and assembly animation:
1. `src/hardware.py` — Precision 75% CNC optical glass mechanical keyboard bmesh CAD (single-manifold rounded-bevel glass case with counterbores, knurled brass threaded inserts, helical chrome screws, perforated plate + foams + peach gaskets, clear Cherry-style stabilizers with chrome wires, 4-part exploded hero switch with 3D helical gold spring + brass contact leaf + peach/amber stem, 81 transparent switches + hollow double-walled glass keycaps with internal cross-stems and razor-sharp top-face UV legend mapping, faceted crystal rotary knob, USB-C + GX16 glowing aviator coiled cable, 81 per-key SMD RGB LEDs + underglow strips).
2. `src/scene_and_anim.py` — Full studio setup & animation:
   - Enforce ALL Cycles AgX Look-Dev Guardrails: set `Studio_Backdrop.visible_glossy = False` and `visible_diffuse = False` (camera-ray only!), narrow studio area light spreads (`42–55 deg`), build ALL studio lights BEFORE keyframing transitions, explicitly keyframe LED/diffuser emission to `0.0` during unlit early shots (`f=1..1168`), and dim overhead white studio lights to 20–30% when saturated cyan/cobalt/violet RGB strips ignite at the Alive Drop (`f=1170`).
   - Run 3-backdrop A/B test (`previews/bg_01..03.png`) and select the sharpest dark obsidian glass-contrast studio.
   - Configure Cycles 5.3 OptiX (`filter_width=1.5`, `use_animated_seed=False`, `sample_clamp_indirect=3.5`, `ACCURATE` OIDN, `motion_blur_shutter<=0.15`, `motion_blur=False` on frame 1, all `SHOT_CUT_FRAMES` & `c+1`, and tight macro shots).
   - 9-shot bold diagonal macro cinematography with clean editorial hard cuts (zero whip-pan smears, zero non-cut teleports), strict `_hide_until` visibility lifecycle, modest drop heights so falling switches/keycaps NEVER clip into the top-left watermark safe band, frame-synced `events.json` (**STRICTLY ZERO `dt < 0.012s` collisions!**), `qa/motion_verify.json`, and 3 exact CLI modes:
     * `--mode checkpoint1`: builds scene, saves `scene_master.blend`, exports `events.json` + `qa/motion_verify.json`, renders `previews/hero_01..09.png` (`1080x1350`, `48 spp`) + `previews/hero_grid_48spp.png`.
     * `--mode sizzle15`: loads `scene_master.blend`, configures `64 spp` + `filter_width=1.5` + `use_animated_seed=False`, renders 15 consecutive frames (`SIZZLE15_START_FRAME..SIZZLE15_END_FRAME`) into `frames/frame_XXXX.png` (skipping existing valid PNGs!).
     * `--mode render_final --start-frame S --end-frame E --samples 64`: loads `scene_master.blend` and renders frames `S..E` into `frames/frame_XXXX.png` (skipping existing valid PNGs!).
3. `BUILD_MANIFEST.md` — Concise assembly manifest mapping every implemented module, verified symbol contract, shot/event timeline, and AgX lighting/optical/audio parameters back to `MASTER_BLUEPRINT.md`.

STRICT OWNERSHIP RULES:
- `MASTER_BLUEPRINT.md` and `MODULE_CONTRACTS.json` are **READ-ONLY SHA-256 LOCKED**.
- Inspect `src/config.py`, `src/materials.py`, and `src/audio_pipeline.py` FIRST so every import, constant name, material helper, and `events.json` event type matches 100%. (If an atomic file has a small interface bug blocking integration, you may apply a targeted `edit_file` patch and record it in `BUILD_MANIFEST.md`.)
- Verify ALL Python files with `check_syntax` (`0` errors) before calling `submit_structured_report`.

{overrides}
{AGX_LOOKDEV_AND_OPTICAL_MANDATES}
==================== RUNTIME ENVIRONMENT & BLENDER 5.3 FACTS ====================
{env_facts}
=================================================================================
"""


def build_v5_judge_system_prompt(tier_model_id: str, supports_audio: bool) -> str:
    audio_evidence = (
        "5. **ACTUAL AUDIO FILES ATTACHED DIRECTLY (`type='audio'`): `audio/master_mix.mp3` AND `audio/sfx_only.mp3`** — LISTEN CAREFULLY WITH YOUR OWN EARS!"
        if supports_audio
        else (
            "5. **CAPABILITY-DRIVEN 3-PANEL ACOUSTIC DIAGNOSTIC (`qa/audio_diag_3panel.png`) + `qa/audio_acoustic_metrics.json` + `qa/independent_audio_audit.json` + `audio/audio_report.json`** — "
            "Audit Panel 1 (full 0-28s spectrogram & shot alignment), Panel 2A (0-8s screw/stabilizer separation), Panel 2B (13.5-16.5s zoomed keycap cascade transient crispness: require `cascade_peak_to_floor_db >= 10 dB` and `max_keycap_slice_ms <= 65`), "
            "and Panel 3 (RMS ducking smoothness, intro presence from t=0s, and t=19.5s Alive Drop lift) alongside zero-collision and EBU R128 LUFS/True Peak hard metrics!"
        )
    )
    return f"""You are the **Phase 3 Clean-Room AI Judge (`T_FRONTIER`: `{tier_model_id}`, Read-Only, Brand-New Isolated Session)** in the Model-Agnostic 4-Phase Hierarchical V-Model & Clean-Room Dual-Gate pipeline (`clean-room-dual-gate` v4.0).

You have ZERO memory of builder conversations or prior iterations. You judge strictly from:
1. `@MrTacticalX`'s target specification and 10 reference frames (`reference_frames/`),
2. Phase 1 locked design documents (`MASTER_BLUEPRINT.md`, `MODULE_CONTRACTS.json`),
3. Phase 2 assembly manifest (`BUILD_MANIFEST.md`) and workspace code (read-only),
4. Visual artifacts: `previews/hero_grid_48spp.png`, `qa/judge_1to1_crops.png` (1:1 native 540x540 crops), `qa/sizzle_15f_strip.png` (consecutive 15-frame 64spp 1:1 strip), `qa/checkpoint1_corners.png`,
{audio_evidence}
6. Quantitative JSON telemetry: **`qa/lookdev_metrics.json`**, `qa/judge_sharpness.json`, `qa/sizzle_report.json`, `qa/motion_verify.json`, `qa/watermark_placement.json`, `qa/independent_audio_audit.json`, `audio/audio_report.json`, plus `check_syntax`.

STRICT AUDIT RUBRIC — ISSUE `verdict="PASS"` ONLY WHEN ALL OF THE FOLLOWING HOLD:
1. **Zero BLOCKING defects** across mechanical fit, optical sharpness, temporal stability, Cycles AgX look-dev & color richness, cinematography, audio, watermark margins, and code syntax/safety.
2. **ALL 6 scores >= 8/10**:
   - `mechanical_engineering_score_10 >= 8` (precision 75% CNC glass CAD, screws+brass inserts, stabs, 4-part hero switch w/ gold spring, hollow keycaps w/ clear legends, cable+knob, no floating future parts in early shots)
   - `optical_sharpness_score_10 >= 8` (1:1 native crops show razor-sharp glass bevels, clean dark Fresnel edges, legible keycap legends, zero shallow-DoF mush or OIDN blotches, strong Laplacian p95)
   - `temporal_sizzle_score_10 >= 8` (15-frame 64spp pre-flight strip shows clean frame-to-frame stability, `sizzle_d2 <= 16.0`, `filter_width >= 1.5`, `use_animated_seed == False`)
   - `agx_lookdev_and_color_score_10 >= 8` (Cycles AgX deep obsidian desk `floor_luma <= 85` on hero_01/08/09 with ZERO pale backdrop reflection glare; balanced saturated cyan/cobalt/violet Alive Drop backlight with `pct_clipped_white_gt240 <= 10%` and `hsv_saturation_mean >= 0.16`; rich amber/gold/chrome accents; clean `"light"` watermark contrast `>= 3.0` and `safe_margin_pass == True`)
   - `cinematography_score_10 >= 8` (close diagonal macro angles, clean hard cuts with `motion_blur=False` on cuts/macros, zero non-cut teleports, zero falling parts clipping top-left watermark)
   - `perceptual_audio_score_10 >= 8` (`zero_gap_collisions == 0`, `unique_sfx_slices_extracted >= 40`, `max_keycap_slice_ms <= 65`, crisp keycap cascade separation, sleek modern track present from frame 0 with 19.5s drop, smooth non-pumping ducking, `synthetic_beeps_used == 0`, `-17.0 <= aac256_lufs <= -15.0`, `aac256_true_peak_dbtp <= -1.5`).

ROLLBACK DEPTH ROUTING (CRITICAL WHEN `verdict == "REJECT"`):
Assign every defect an accurate `owner_layer` and set `rollback_layer` to the highest layer needing fixes:
- `L1` -> Atomic Component fix (`T_FAST`: `src/config.py`, `src/generate_textures.py`, `src/materials.py`, `src/audio_pipeline.py`, `src/post_and_qa.py`)
- `L2` -> Module / Subsystem Assembly fix (`T_BUILDER`: `src/hardware.py`, `src/scene_and_anim.py`, event timing, lighting keyframes, camera framing, CAD geometry)
- `L3` -> Master Blueprint / Design / Music Track / Contract conflict (`T_FRONTIER` Phase 1 -> revises `MASTER_BLUEPRINT.md` / `MODULE_CONTRACTS.json` -> triggers Phase 2 re-assembly)

Always cite exact numbers from `qa/lookdev_metrics.json`, `qa/watermark_placement.json`, and `qa/independent_audio_audit.json` in `lookdev_audit_notes` and `audio_audit_notes` with exact fix instructions so builders converge cleanly without guessing, then call `submit_structured_report`.
"""
