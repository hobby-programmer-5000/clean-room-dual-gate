"""Model-Agnostic Clean-Slate 4-Phase V-Model & Clean-Room Dual-Gate Benchmark Runner (v5 / Skill v4.0).

Supports cross-vendor validation on the exact same clean-slate 3D/multimodal benchmark:
  --provider claude (default):
    * T_FAST     = claude-haiku-5-5   (Phase 2a Atomic Components)
    * T_BUILDER  = claude-sonnet-5-5  (Phase 2b 3D CAD & Module Assembly)
    * T_FRONTIER = claude-opus-5-5    (Phase 1 Top-Down Blueprint & Phase 3 Isolated Clean-Room L1 Judge)
  --provider gemini:
    * T_FAST     = gemini-4-hydrogen
    * T_BUILDER  = gemini-4-neon
    * T_FRONTIER = gemini-4-carbon

Scientific integrity guarantees:
- ZERO Python scripts, shaders, or .blend files copied from prior runs (v1/v2/v2.1/v3/v4/v4.1).
- Identical verbatim @MrTacticalX prompt, 10 reference frames, and CC0/CC-BY media pool (`raw_assets_v4/`).
- Incorporates documented `clean-room-dual-gate` v3.1/v4.0 methodological upgrades:
  1. Capability-Driven Audio Gate (native `type="audio"` on audio-capable providers; deterministic
     7-track acoustic profiling + 3-panel high-res spectrogram/waveform/ducking PNG on vision+text providers).
  2. Quantitative Cycles AgX Look-Dev Telemetry (`qa/lookdev_metrics.json`) shared with BOTH workers and Judge.
  3. 100% Judge-Worker QA artifact parity (`hero_grid`, `1:1` crops, `checkpoint1_corners`, `sizzle_strip`, `audio_diag`).
  4. Automatic Fresh-Context Reset when a persistent Phase 2 session crosses 140K input tokens on it >= 4.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from decimal import Decimal
import json
import os
from pathlib import Path
import shutil
import sys
import time
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from run_clean_eval_v3 import (  # noqa: E402
    TOTAL_FRAMES,
    build_judge_1to1_crops_and_sharpness,
    local_now,
    probe_runtime_hardware,
    run_external_step,
    utc_now,
    wait_for_gpu_free,
)
from run_clean_eval_v4 import (  # noqa: E402
    PHASE1_LOCKED_FILES,
    PHASE2A_ATOMIC_FILES,
    V4ScopedSandbox,
    build_independent_audio_audit,
    compute_sizzle15_report,
    execute_v4_final_render,
    lock_phase1_contracts,
    resolve_v4_assets_src,
    verify_phase1_contracts,
)
from harness.claude_client import MultimodalClaudeClient  # noqa: E402
from harness.gemini_client import BudgetExceededError, BudgetTracker, MultimodalGeminiT2Client  # noqa: E402
from harness.probes_multimodal import (  # noqa: E402
    build_3panel_audio_diagnostic,
    build_lookdev_telemetry,
    build_music_acoustic_profiles,
)
from harness.prompts_agnostic import (  # noqa: E402
    build_v5_judge_system_prompt,
    build_v5_phase1_blueprint_prompt,
    build_v5_phase2a_atomic_prompt,
    build_v5_phase2b_assembly_prompt,
)
from harness.sandbox import resolve_blender_exe  # noqa: E402
from harness.schemas import (  # noqa: E402
    V5AssemblyBuildReport,
    V5AtomicBuildReport,
    V5CleanRoomJudgeReport,
    V5Phase1BlueprintReport,
)

REF_SRC = BASE_DIR / "reference_frames"

PROVIDER_PRESETS: dict[str, dict[str, Any]] = {
    "claude": {
        "workspace_name": "clean_eval_v5_claude",
        "watermark_text": "V-Model Dual-Gate · Claude 5.5",
        "final_filename": "glass_keyboard_v5_claude_final.mp4",
        "clean_filename": "glass_keyboard_v5_claude_clean.mp4",
        "blueprint_model": "claude-opus-5-5",
        "atomic_model": "claude-haiku-5-5",
        "assembly_model": "claude-sonnet-5-5",
        "judge_model": "claude-opus-5-5",
        "supports_audio": False,
    },
    "gemini": {
        "workspace_name": "clean_eval_v5_gemini",
        "watermark_text": "V-Model Dual-Gate · Gemini 4",
        "final_filename": "glass_keyboard_v5_gemini_final.mp4",
        "clean_filename": "glass_keyboard_v5_gemini_clean.mp4",
        "blueprint_model": "gemini-4-carbon",
        "atomic_model": "gemini-4-hydrogen",
        "assembly_model": "gemini-4-neon",
        "judge_model": "gemini-4-carbon",
        "supports_audio": True,
    },
}


def init_clean_v5_workspace(ws: Path, reset: bool = False) -> None:
    """Initialize workspace with ONLY reference frames + raw CC0/CC-BY media (0 copied scripts/blends)."""
    if reset and ws.exists():
        shutil.rmtree(ws)
    ws.mkdir(parents=True, exist_ok=True)
    for sub in ("src", "scene", "previews", "qa", "audio", "frames", "reference_frames", "assets"):
        (ws / sub).mkdir(parents=True, exist_ok=True)

    ref_dst = ws / "reference_frames"
    for rp in sorted(REF_SRC.glob("ref_*.png")):
        dst = ref_dst / rp.name
        if not dst.exists():
            shutil.copy2(rp, dst)

    assets_src = resolve_v4_assets_src()
    if assets_src is not None:
        for sub in ("hdri", "music", "music_audition", "sfx_raw"):
            src_sub = assets_src / sub
            dst_sub = ws / "assets" / sub
            dst_sub.mkdir(parents=True, exist_ok=True)
            if src_sub.exists():
                for fp in src_sub.iterdir():
                    if fp.is_file():
                        dst = dst_sub / fp.name
                        if not dst.exists():
                            shutil.copy2(fp, dst)
        man_src = assets_src / "asset_manifest.json"
        man_dst = ws / "assets" / "asset_manifest.json"
        if man_src.exists() and not man_dst.exists():
            shutil.copy2(man_src, man_dst)


def execute_v5_checkpoint1_pipeline(
    ws: Path,
    timings: dict[str, float],
    skip_gpu_wait: bool = False,
) -> tuple[bool, str, str]:
    """Run all 9 external non-LLM pipeline + probe steps. Returns (ok, message, failing_layer_hint)."""
    blender_exe = resolve_blender_exe()
    if not blender_exe.exists():
        return False, f"STEP 0 FAILED: Blender executable not found at {blender_exe}.", "L2"

    # 1. Procedural textures (L1 T_FAST)
    ok, dt, out = run_external_step([sys.executable, "-u", "src/generate_textures.py"], ws, "generate_textures.py", timeout_sec=180)
    timings["local_tools_sec"] = round(timings.get("local_tools_sec", 0.0) + dt, 2)
    if not ok:
        return False, f"STEP 1 FAILED (src/generate_textures.py):\n{out}", "L1"

    # 2. Blender Checkpoint 1 hero stills + motion verify + scene_master.blend (L2 T_BUILDER)
    waited = wait_for_gpu_free(skip=skip_gpu_wait)
    timings["gpu_wait_sec"] = round(timings.get("gpu_wait_sec", 0.0) + waited, 2)
    ok, dt, out = run_external_step(
        [str(blender_exe), "-b", "--python-exit-code", "1", "--python", "src/scene_and_anim.py", "--", "--mode", "checkpoint1"],
        ws,
        "blender checkpoint1",
        use_idle=True,
        timeout_sec=3600,
    )
    timings["local_preview_render_sec"] = round(timings.get("local_preview_render_sec", 0.0) + dt, 2)
    if not ok:
        return False, f"STEP 2 FAILED (src/scene_and_anim.py --mode checkpoint1):\n{out}", "L2"

    # 3. Blender 15-frame 64spp temporal sizzle pre-flight (purge stale frames before fresh sizzle15)
    for old_f in (ws / "frames").glob("frame_*.png"):
        old_f.unlink(missing_ok=True)
    ok, dt, out = run_external_step(
        [str(blender_exe), "-b", "--python-exit-code", "1", "--python", "src/scene_and_anim.py", "--", "--mode", "sizzle15"],
        ws,
        "blender sizzle15 (64spp pre-flight)",
        use_idle=True,
        timeout_sec=1200,
    )
    timings["local_sizzle_preflight_sec"] = round(timings.get("local_sizzle_preflight_sec", 0.0) + dt, 2)
    if not ok:
        return False, f"STEP 3 FAILED (src/scene_and_anim.py --mode sizzle15):\n{out}", "L2"

    t0 = time.perf_counter()
    sizzle = compute_sizzle15_report(ws)
    timings["local_tools_sec"] = round(timings.get("local_tools_sec", 0.0) + (time.perf_counter() - t0), 2)

    # 4. Audio pipeline (L1 T_FAST)
    ok, dt, out = run_external_step([sys.executable, "-u", "src/audio_pipeline.py"], ws, "audio_pipeline.py", timeout_sec=300)
    timings["local_tools_sec"] = round(timings.get("local_tools_sec", 0.0) + dt, 2)
    if not ok:
        return False, f"STEP 4 FAILED (src/audio_pipeline.py):\n{out}", "L1"

    # 5. Independent audio audit + 3-panel high-res acoustic diagnostic PNG
    t0 = time.perf_counter()
    ind_aud = build_independent_audio_audit(ws)
    ac_met, _ = build_3panel_audio_diagnostic(ws)
    timings["local_tools_sec"] = round(timings.get("local_tools_sec", 0.0) + (time.perf_counter() - t0), 2)

    # 6. Post QA checkpoint1 watermark corner crops (L1 T_FAST)
    ok, dt, out = run_external_step([sys.executable, "-u", "src/post_and_qa.py", "--mode", "checkpoint1"], ws, "post_and_qa checkpoint1", timeout_sec=300)
    timings["local_tools_sec"] = round(timings.get("local_tools_sec", 0.0) + dt, 2)
    if not ok:
        ok2, dt2, out2 = run_external_step([sys.executable, "-u", "src/post_and_qa.py", "--mode", "checkpoint1_pack"], ws, "post_and_qa checkpoint1_pack", timeout_sec=300)
        timings["local_tools_sec"] = round(timings.get("local_tools_sec", 0.0) + dt2, 2)
        if not ok2:
            return False, f"STEP 6 FAILED (src/post_and_qa.py):\n{out}\n{out2}", "L1"

    # 7. Automatic 1:1 native pixel crops & sharpness JSON
    t0 = time.perf_counter()
    sharp = build_judge_1to1_crops_and_sharpness(ws)
    # 8. Quantitative Cycles AgX Look-Dev Telemetry (qa/lookdev_metrics.json)
    lookdev = build_lookdev_telemetry(ws)
    timings["local_tools_sec"] = round(timings.get("local_tools_sec", 0.0) + (time.perf_counter() - t0), 2)
    if sharp["heroes_found"] < 8:
        return False, f"STEP 7 FAILED: Expected >=8 hero stills in previews/hero_01..09.png, found {sharp['heroes_found']}.", "L2"

    print(
        f"[v5] External Checkpoint 1 OK | heroes={sharp['heroes_found']} | sizzle_d2={sizzle.get('sizzle_d2_mean')} "
        f"| lookdev_flags={len(lookdev['lookdev_flags'])} (max_clip={lookdev['max_pct_clipped_white']}%, wm_pass={lookdev['watermark_safe_margin_pass']}) "
        f"| audio_coll={ind_aud['zero_gap_collisions']} | lufs={ind_aud['independent_aac256_lufs']} | tp={ind_aud['independent_aac256_true_peak_dbtp']} "
        f"| cascade_p2f={ac_met['cascade_13p5_16p5s_peak_to_floor_db']}dB",
        flush=True,
    )
    return True, "ALL_V5_CHECKPOINT1_STEPS_OK", ""


def load_or_init_v5_state(
    summary_json: Path,
    reset: bool,
    budget_cap: Decimal,
    args: argparse.Namespace,
    preset: dict[str, Any],
) -> dict[str, Any]:
    if not reset and summary_json.exists():
        data = json.loads(summary_json.read_text(encoding="utf-8"))
        if "state" in data:
            return data["state"]
    return {
        "benchmark": f"glass_keyboard_{preset['workspace_name']}",
        "provider": args.provider,
        "skill_version": "clean-room-dual-gate-v4.0-model-agnostic",
        "supports_audio": bool(preset["supports_audio"]),
        "models": {
            "T_FRONTIER_phase1_blueprint": args.blueprint_model,
            "T_FAST_phase2a_atomic": args.atomic_model,
            "T_BUILDER_phase2b_assembly": args.assembly_model,
            "T_FRONTIER_phase3_judge": args.judge_model,
        },
        "effort": args.effort,
        "budget_cap_usd": str(budget_cap),
        "started_at_utc": utc_now(),
        "iteration": 0,
        "phase1_completed": False,
        "contract_hashes": {},
        "checkpoint1_l1_passed": False,
        "final_render_completed": False,
        "phase1_session_id": None,
        "phase1_prev_id": None,
        "phase2a_session_id": None,
        "phase2a_prev_id": None,
        "phase2a_last_in": 0,
        "phase2b_session_id": None,
        "phase2b_prev_id": None,
        "phase2b_last_in": 0,
        "blueprint_reports": [],
        "atomic_reports": [],
        "assembly_reports": [],
        "judge_reports": [],
        "rollback_history": [],
        "timings": {
            "local_tools_sec": 0.0,
            "local_preview_render_sec": 0.0,
            "local_sizzle_preflight_sec": 0.0,
            "final_gpu_render_sec": 0.0,
            "final_post_sec": 0.0,
            "gpu_wait_sec": 0.0,
        },
    }


def save_v5_summary(summary_json: Path, telemetry_log: Path, state: dict[str, Any], hardware: dict[str, Any]) -> dict[str, Any]:
    by_role: dict[str, dict[str, Any]] = defaultdict(lambda: {"calls": 0, "usd": Decimal("0"), "in": 0, "cached": 0, "out": 0, "api_sec": 0.0, "models": set()})
    by_model: dict[str, dict[str, Any]] = defaultdict(lambda: {"calls": 0, "usd": Decimal("0"), "in": 0, "cached": 0, "out": 0, "api_sec": 0.0})
    tot_usd = Decimal("0")
    tot_calls = 0
    tot_in = 0
    tot_cached = 0
    tot_api_s = 0.0

    if telemetry_log.exists():
        for ln in telemetry_log.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            role = r.get("role", "unknown")
            model = r.get("model_id", "unknown")
            usd = Decimal(str(r.get("cost_usd", "0")))
            inp = int(r.get("total_input_tokens", 0) or 0)
            cac = int(r.get("total_cached_tokens", 0) or 0)
            out = int(r.get("total_output_tokens", 0) or 0)
            api_s = float(r.get("api_latency_sec", 0.0) or 0.0)

            tot_usd += usd; tot_calls += 1; tot_in += inp; tot_cached += cac; tot_api_s += api_s
            for d in (by_role[role], by_model[model]):
                d["calls"] += 1; d["usd"] += usd; d["in"] += inp; d["cached"] += cac; d["out"] += out; d["api_sec"] += api_s
            by_role[role]["models"].add(model)

    summary = {
        "updated_at_utc": utc_now(),
        "hardware": hardware,
        "telemetry_totals": {
            "total_calls": tot_calls,
            "total_api_cost_usd": str(tot_usd),
            "overall_cache_hit_pct": round((tot_cached / tot_in * 100.0), 2) if tot_in else 0.0,
            "total_api_latency_sec": round(tot_api_s, 2),
            "by_role": {
                k: {
                    "models": sorted(v["models"]),
                    "calls": v["calls"],
                    "cost_usd": str(v["usd"]),
                    "cache_hit_pct": round((v["cached"] / v["in"] * 100.0), 2) if v["in"] else 0.0,
                    "api_sec": round(v["api_sec"], 2),
                }
                for k, v in by_role.items()
            },
            "by_model": {
                k: {
                    "calls": v["calls"],
                    "cost_usd": str(v["usd"]),
                    "cache_hit_pct": round((v["cached"] / v["in"] * 100.0), 2) if v["in"] else 0.0,
                    "api_sec": round(v["api_sec"], 2),
                }
                for k, v in by_model.items()
            },
        },
        "state": state,
    }
    summary_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Model-Agnostic 4-Phase V-Model Dual-Gate v5 Benchmark Runner")
    parser.add_argument("--provider", choices=["claude", "gemini"], default="claude")
    parser.add_argument("--phase", choices=["checkpoint1", "full", "final_only"], default="full")
    parser.add_argument("--reset", action="store_true")
    parser.add_argument("--max-iterations", type=int, default=5)
    parser.add_argument("--budget-cap", default="40.00")
    parser.add_argument("--effort", default="medium", choices=["low", "medium", "high", "max"])
    parser.add_argument("--blueprint-model", default=None)
    parser.add_argument("--atomic-model", default=None)
    parser.add_argument("--assembly-model", default=None)
    parser.add_argument("--judge-model", default=None)
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--chunk-size", type=int, default=140)
    parser.add_argument("--skip-gpu-wait", action="store_true")
    parser.add_argument("--reset-phase2-context", action="store_true")
    args = parser.parse_args()

    preset = PROVIDER_PRESETS[args.provider]
    args.blueprint_model = args.blueprint_model or preset["blueprint_model"]
    args.atomic_model = args.atomic_model or preset["atomic_model"]
    args.assembly_model = args.assembly_model or preset["assembly_model"]
    args.judge_model = args.judge_model or preset["judge_model"]

    ws = BASE_DIR / preset["workspace_name"]
    telemetry_log = BASE_DIR / f"{preset['workspace_name']}_telemetry.jsonl"
    summary_json = BASE_DIR / f"{preset['workspace_name']}_summary.json"
    supports_audio = bool(preset["supports_audio"])

    budget_cap = Decimal(args.budget_cap)
    hw = probe_runtime_hardware()
    init_clean_v5_workspace(ws, reset=args.reset)
    if args.reset and telemetry_log.exists():
        telemetry_log.unlink()

    # Pre-compute Phase 1 music acoustic profiles + comparative spectrogram sheet ($0 API!)
    music_profs, music_spec_sheet = build_music_acoustic_profiles(ws)

    state = load_or_init_v5_state(summary_json, args.reset, budget_cap, args, preset)
    budget = BudgetTracker(budget_cap)
    if telemetry_log.exists():
        for ln in telemetry_log.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                budget.spent_usd += Decimal(str(json.loads(ln).get("cost_usd", "0")))

    if args.provider == "claude":
        client: Any = MultimodalClaudeClient(
            budget_tracker=budget,
            telemetry_jsonl_path=telemetry_log,
            session_store_dir=ws / "qa" / "_claude_sessions",
            max_output_tokens=32768,
        )
    else:
        client = MultimodalGeminiT2Client(
            budget_tracker=budget,
            telemetry_jsonl_path=telemetry_log,
            background_models=("gemini-4-carbon",),
        )

    print("==========================================================================", flush=True)
    print(f" MODEL-AGNOSTIC 4-PHASE V-MODEL BENCHMARK v5 ({args.provider.upper()} / Skill v4.0)", flush=True)
    print(f" Hardware : {hw['platform']} | {hw['gpu_name']} ({hw['gpu_vram_mib']} MiB) | Blender {hw['blender_version']}", flush=True)
    print(
        f" Tiers    : T_FRONTIER(Ph1)={args.blueprint_model} | T_FAST(Ph2a)={args.atomic_model} | "
        f"T_BUILDER(Ph2b)={args.assembly_model} | T_FRONTIER(Ph3)={args.judge_model}",
        flush=True,
    )
    print(
        f" Settings : phase={args.phase} | effort={args.effort} | audio_mode={'native' if supports_audio else 'acoustic_probe'} "
        f"| max_iters={args.max_iterations} | cap=${budget_cap} (spent=${budget.spent_usd:.4f}) | tracks={music_profs['tracks_analyzed']}",
        flush=True,
    )
    print("==========================================================================", flush=True)

    ref_attachments = [(rp.stem, rp) for rp in sorted((ws / "reference_frames").glob("ref_*.png"))]
    audition_attachments = (
        [(f"music_candidate_{ap.stem}", ap) for ap in sorted((ws / "assets" / "music_audition").glob("*.mp3"))]
        if supports_audio
        else None
    )

    ph1_sys = build_v5_phase1_blueprint_prompt(
        tier_model_id=args.blueprint_model,
        atomic_model_id=args.atomic_model,
        assembly_model_id=args.assembly_model,
        watermark_text=preset["watermark_text"],
        final_filename=preset["final_filename"],
        clean_filename=preset["clean_filename"],
        supports_audio=supports_audio,
        platform_name=hw["platform"],
        gpu_name=hw["gpu_name"],
        vram_mib=hw["gpu_vram_mib"],
        blender_version=hw["blender_version"],
    )
    ph2a_sys = build_v5_phase2a_atomic_prompt(
        tier_model_id=args.atomic_model,
        assembly_model_id=args.assembly_model,
        watermark_text=preset["watermark_text"],
        final_filename=preset["final_filename"],
        clean_filename=preset["clean_filename"],
        supports_audio=supports_audio,
        platform_name=hw["platform"],
        gpu_name=hw["gpu_name"],
        vram_mib=hw["gpu_vram_mib"],
        blender_version=hw["blender_version"],
    )
    ph2b_sys = build_v5_phase2b_assembly_prompt(
        tier_model_id=args.assembly_model,
        atomic_model_id=args.atomic_model,
        watermark_text=preset["watermark_text"],
        final_filename=preset["final_filename"],
        clean_filename=preset["clean_filename"],
        supports_audio=supports_audio,
        platform_name=hw["platform"],
        gpu_name=hw["gpu_name"],
        vram_mib=hw["gpu_vram_mib"],
        blender_version=hw["blender_version"],
    )
    ph3_sys = build_v5_judge_system_prompt(args.judge_model, supports_audio=supports_audio)

    if args.phase != "final_only" and not state.get("checkpoint1_l1_passed"):
        # ==================== PHASE 1: TOP-DOWN BLUEPRINT (T_FRONTIER) ====================
        if not state.get("phase1_completed"):
            print(f"\n================ PHASE 1: TOP-DOWN BLUEPRINT ({args.blueprint_model}) ================", flush=True)
            sb_ph1 = V4ScopedSandbox(ws, allowed_write_files=PHASE1_LOCKED_FILES)
            ph1_imgs = list(ref_attachments)
            if not supports_audio and music_spec_sheet.exists():
                ph1_imgs.append(("qa_music_audition_spectrograms", music_spec_sheet))
            bp_prompt = (
                "Execute Phase 1 (Top-Down Decomposition).\n"
                "1) Inspect all 10 attached `@MrTacticalX` reference frames.\n"
                "2) Read `assets/asset_manifest.json` and `assets/music_acoustic_profiles.json` "
                "(plus inspect the attached music audition clips/spectrograms) and pick the ONE sleekest modern rhythmic instrumental track.\n"
                "3) Write `MASTER_BLUEPRINT.md` and `MODULE_CONTRACTS.json` locking exact module ownership, "
                "all exported constants/signatures, optical sharpness, 15-frame anti-sizzle settings, Cycles AgX look-dev guardrails "
                "(Studio_Backdrop `visible_glossy=False` & `visible_diffuse=False`, deep obsidian floor `floor_luma <= 80`, "
                "saturated non-blown-out Alive Drop with overhead light dimming, hard-cut motion blur OFF), watermark safe margins, "
                "and the precision anti-smear / zero-collision audio design.\n"
                "4) Submit `V5Phase1BlueprintReport`."
            )
            bp_rep, sid, pid, _ = client.run_stage(
                model_id=args.blueprint_model,
                role="blueprint_architect",
                stage="v5_phase1_blueprint_init",
                iteration=1,
                system_instruction=ph1_sys,
                prompt_text=bp_prompt,
                sandbox=sb_ph1,
                response_schema=V5Phase1BlueprintReport,
                attached_images=ph1_imgs,
                attached_audio=audition_attachments,
                thinking_level=args.effort,
                allow_write=True,
                isolated_session=False,
                max_tool_turns=16,
            )
            state["phase1_session_id"] = sid
            state["phase1_prev_id"] = pid
            state["blueprint_reports"].append(bp_rep.model_dump())
            state["contract_hashes"] = lock_phase1_contracts(ws)
            state["phase1_completed"] = True
            save_v5_summary(summary_json, telemetry_log, state, hw)
            print(f"[v5] Phase 1 LOCKED | selected_music={bp_rep.selected_music_file} | hashes={state['contract_hashes']}", flush=True)

        # ==================== INNER REFINEMENT LOOP ====================
        reset_p2_ctx = bool(args.reset_phase2_context or os.environ.get("RESET_PHASE2_CONTEXT") == "1")
        if reset_p2_ctx:
            print("[v5] Manual Fresh-Context Reset: clearing Phase 2a/2b session histories.", flush=True)
            if hasattr(client, "clear_session"):
                client.clear_session(state.get("phase2a_session_id"))
                client.clear_session(state.get("phase2b_session_id"))
            state["phase2a_prev_id"] = None; state["phase2a_session_id"] = None; state["phase2a_last_in"] = 0
            state["phase2b_prev_id"] = None; state["phase2b_session_id"] = None; state["phase2b_last_in"] = 0
            save_v5_summary(summary_json, telemetry_log, state, hw)

        resume_judge_iter = (
            int(state.get("iteration", 0)) > len(state.get("judge_reports", []))
            and len(state.get("assembly_reports", [])) >= int(state.get("iteration", 0))
            and (ws / "qa" / "sizzle_report.json").exists()
            and (ws / "qa" / "lookdev_metrics.json").exists()
            and (ws / "qa" / "independent_audio_audit.json").exists()
        )
        start_iter = int(state.get("iteration", 0)) if resume_judge_iter else max(1, int(state.get("iteration", 0)) + 1)
        pending_rollback: dict[str, Any] | None = state.get("pending_rollback")
        if pending_rollback is None and state.get("judge_reports") and state["judge_reports"][-1].get("verdict") == "REJECT":
            pending_rollback = {"source": "judge", "report": state["judge_reports"][-1]}

        for it in range(start_iter, args.max_iterations + 1):
            state["iteration"] = it
            print(f"\n================ CLEAN EVAL v5 ({args.provider.upper()}) - ITERATION {it}/{args.max_iterations} ({local_now()}) ================", flush=True)

            skip_build_and_ext = resume_judge_iter and (it == start_iter)
            run_ph1_rev = False
            run_ph2a = False
            run_ph2b = False
            l1_defects_txt = ""
            l2_defects_txt = ""
            l3_defects_txt = ""
            lookdev_notes_txt = ""
            audio_notes_txt = ""

            if skip_build_and_ext:
                print(f"[v5] Resuming directly at Phase 3 Clean-Room L1 Judge for Iteration {it}.", flush=True)
            elif it == 1 and pending_rollback is None:
                run_ph2a = True
                run_ph2b = True
            elif it > 1 and pending_rollback is None:
                ok_probe, msg_probe, layer_probe = execute_v5_checkpoint1_pipeline(ws, state["timings"], skip_gpu_wait=args.skip_gpu_wait)
                if ok_probe:
                    skip_build_and_ext = True
                else:
                    if layer_probe == "L1":
                        run_ph2a = True
                        l1_defects_txt = f"EXTERNAL PIPELINE EXECUTION ERROR:\n{msg_probe}"
                    else:
                        run_ph2b = True
                        l2_defects_txt = f"EXTERNAL PIPELINE EXECUTION ERROR:\n{msg_probe}"
            elif pending_rollback and pending_rollback["source"] == "external_error":
                hint = pending_rollback["layer"]
                err_txt = pending_rollback["error"]
                if hint == "L1":
                    run_ph2a = True
                    l1_defects_txt = f"EXTERNAL PIPELINE EXECUTION ERROR:\n{err_txt}"
                else:
                    run_ph2b = True
                    l2_defects_txt = f"EXTERNAL PIPELINE EXECUTION ERROR:\n{err_txt}"
            elif pending_rollback and pending_rollback["source"] == "judge":
                jrep = pending_rollback["report"]
                rb = jrep.get("rollback_layer") or "L2"
                lookdev_notes_txt = jrep.get("lookdev_audit_notes", "")
                audio_notes_txt = jrep.get("audio_audit_notes", "")
                defs = jrep.get("defects", [])
                l1_defs = [d for d in defs if d.get("owner_layer") == "L1"]
                l2_defs = [d for d in defs if d.get("owner_layer") == "L2"]
                l3_defs = [d for d in defs if d.get("owner_layer") == "L3"]
                state["rollback_history"].append({
                    "iteration": it,
                    "rollback_layer": rb,
                    "counts": {"L1": len(l1_defs), "L2": len(l2_defs), "L3": len(l3_defs)},
                })
                if rb == "L3" or l3_defs:
                    run_ph1_rev = True; run_ph2a = True; run_ph2b = True
                    l3_defects_txt = json.dumps(l3_defs or defs, indent=2, ensure_ascii=False)
                if l1_defs or rb == "L1":
                    run_ph2a = True
                    l1_defects_txt = json.dumps(l1_defs or defs, indent=2, ensure_ascii=False)
                if l2_defs or rb == "L2" or run_ph1_rev:
                    run_ph2b = True
                    l2_defects_txt = json.dumps(l2_defs or defs, indent=2, ensure_ascii=False)

            # Optional Rollback L3 -> Phase 1 Blueprint Revision
            if run_ph1_rev:
                print(f"[v5] Rollback Depth L3 -> Revising Phase 1 Blueprint ({args.blueprint_model})...", flush=True)
                sb_ph1 = V4ScopedSandbox(ws, allowed_write_files=PHASE1_LOCKED_FILES)
                rev_prompt = (
                    f"Phase 3 Clean-Room L1 Judge rejected Iteration {it - 1} with Rollback Depth L3.\n"
                    f"LOOK-DEV CRITIQUE:\n{lookdev_notes_txt}\n\n"
                    f"AUDIO CRITIQUE:\n{audio_notes_txt}\n\n"
                    f"L3 DEFECTS:\n{l3_defects_txt}\n\n"
                    "Update `MASTER_BLUEPRINT.md` and `MODULE_CONTRACTS.json` cleanly via `edit_file`, then submit `V5Phase1BlueprintReport`."
                )
                bp_rep, sid, pid, _ = client.run_stage(
                    model_id=args.blueprint_model,
                    role="blueprint_architect",
                    stage=f"v5_phase1_blueprint_iter{it}",
                    iteration=it,
                    system_instruction=ph1_sys,
                    prompt_text=rev_prompt,
                    sandbox=sb_ph1,
                    response_schema=V5Phase1BlueprintReport,
                    attached_audio=audition_attachments,
                    thinking_level=args.effort,
                    allow_write=True,
                    isolated_session=False,
                    previous_interaction_id=state.get("phase1_prev_id"),
                    session_id=state.get("phase1_session_id"),
                    max_tool_turns=12,
                )
                state["phase1_session_id"] = sid
                state["phase1_prev_id"] = pid
                state["blueprint_reports"].append(bp_rep.model_dump())
                state["contract_hashes"] = lock_phase1_contracts(ws)
                save_v5_summary(summary_json, telemetry_log, state, hw)

            # Shared Judge-Worker QA Parity attachments on revision iterations (it > 1)
            qa_parity_imgs = [
                ("previews_hero_grid", ws / "previews" / "hero_grid_48spp.png"),
                ("qa_judge_1to1_crops", ws / "qa" / "judge_1to1_crops.png"),
                ("qa_watermark_corners", ws / "qa" / "checkpoint1_corners.png"),
                ("qa_sizzle_15f_strip", ws / "qa" / "sizzle_15f_strip.png"),
            ]

            # Phase 2a: Atomic Components (T_FAST)
            if run_ph2a:
                auto_reset_2a = it >= 4 and int(state.get("phase2a_last_in", 0)) >= 140_000
                if auto_reset_2a:
                    print(f"[v5] Auto Context-Reset on Phase 2a (last_in={state['phase2a_last_in']} >= 140K).", flush=True)
                    if hasattr(client, "clear_session"):
                        client.clear_session(state.get("phase2a_session_id"))
                    state["phase2a_prev_id"] = None; state["phase2a_session_id"] = None

                print(f"[v5] Phase 2a Atomic Components (T_FAST={args.atomic_model})...", flush=True)
                sb_2a = V4ScopedSandbox(ws, read_only_files=PHASE1_LOCKED_FILES, allowed_write_files=PHASE2A_ATOMIC_FILES)
                if it == 1:
                    p2a_prompt = (
                        "Execute Phase 2a (Bottom-Up Atomic Components). Read `MASTER_BLUEPRINT.md`, "
                        "`MODULE_CONTRACTS.json`, and `assets/asset_manifest.json`. Implement all 5 atomic modules "
                        "(`src/config.py`, `src/generate_textures.py`, `src/materials.py`, `src/audio_pipeline.py`, "
                        "`src/post_and_qa.py`) strictly matching every contract symbol, AgX deep-obsidian material rule, "
                        "multi-hit audio extraction rule, and watermark safe-margin rule. Run `check_syntax` until 0 errors, "
                        "then submit `V5AtomicBuildReport`."
                    )
                    p2a_imgs = None
                    p2a_aud = None
                else:
                    has_aud_defect = "audio" in l1_defects_txt.lower()
                    p2a_imgs = list(qa_parity_imgs)
                    if has_aud_defect and (ws / "qa" / "audio_diag_3panel.png").exists():
                        p2a_imgs.append(("qa_audio_diag_3panel", ws / "qa" / "audio_diag_3panel.png"))
                    p2a_aud = [("current_master_mix", ws / "audio" / "master_mix.mp3")] if (supports_audio and has_aud_defect) else None
                    fresh_note = (
                        "AUTO FRESH-CONTEXT RESET: Prior long session cleared. Read current files on disk before editing.\n"
                        if auto_reset_2a else ""
                    )
                    audio_guard = "" if has_aud_defect else "DO NOT modify `src/audio_pipeline.py` (no audio defects listed).\n"
                    p2a_prompt = (
                        f"Iteration {it} Targeted Phase 2a Atomic Fix (Rollback L1).\n{fresh_note}{audio_guard}"
                        f"JUDGE LOOK-DEV NOTES:\n{lookdev_notes_txt}\n\n"
                        f"JUDGE AUDIO NOTES:\n{audio_notes_txt}\n\n"
                        f"L1 DEFECTS / ERRORS TO FIX:\n{l1_defects_txt}\n\n"
                        "Read `qa/lookdev_metrics.json` and `qa/watermark_placement.json` (plus `qa/independent_audio_audit.json` if audio flagged), "
                        "inspect the attached hero grid, 1:1 crops, watermark corners, and sizzle strip, patch ONLY your atomic modules via `edit_file`, "
                        "verify `check_syntax` (0 errors), and submit `V5AtomicBuildReport`."
                    )

                at_rep, sid, pid, calls_2a = client.run_stage(
                    model_id=args.atomic_model,
                    role="atomic_worker",
                    stage=f"v5_phase2a_atomic_iter{it}",
                    iteration=it,
                    system_instruction=ph2a_sys,
                    prompt_text=p2a_prompt,
                    sandbox=sb_2a,
                    response_schema=V5AtomicBuildReport,
                    attached_images=p2a_imgs,
                    attached_audio=p2a_aud,
                    thinking_level=args.effort,
                    allow_write=True,
                    isolated_session=False,
                    previous_interaction_id=state.get("phase2a_prev_id"),
                    session_id=state.get("phase2a_session_id"),
                    max_tool_turns=24,
                )
                state["phase2a_session_id"] = sid
                state["phase2a_prev_id"] = pid
                if calls_2a:
                    state["phase2a_last_in"] = calls_2a[-1].total_input_tokens
                state["atomic_reports"].append(at_rep.model_dump())
                verify_phase1_contracts(ws, state["contract_hashes"])
                save_v5_summary(summary_json, telemetry_log, state, hw)

            # Phase 2b: Module / Subsystem Assembly (T_BUILDER)
            if run_ph2b:
                auto_reset_2b = it >= 4 and int(state.get("phase2b_last_in", 0)) >= 140_000
                if auto_reset_2b:
                    print(f"[v5] Auto Context-Reset on Phase 2b (last_in={state['phase2b_last_in']} >= 140K).", flush=True)
                    if hasattr(client, "clear_session"):
                        client.clear_session(state.get("phase2b_session_id"))
                    state["phase2b_prev_id"] = None; state["phase2b_session_id"] = None

                print(f"[v5] Phase 2b Module / Subsystem Assembly (T_BUILDER={args.assembly_model})...", flush=True)
                sb_2b = V4ScopedSandbox(ws, read_only_files=PHASE1_LOCKED_FILES)
                if it == 1:
                    p2b_prompt = (
                        "Execute Phase 2b (Bottom-Up Module / Subsystem Assembly). Read locked `MASTER_BLUEPRINT.md`, "
                        "`MODULE_CONTRACTS.json`, and Phase 2a's atomic modules in `src/`. Inspect the attached 10 reference frames. "
                        "Build `src/hardware.py`, `src/scene_and_anim.py` (enforcing `Studio_Backdrop.visible_glossy=False` & "
                        "`visible_diffuse=False`, lighting-before-keyframes order, unlit-early-shot LED alpha=0.0, overhead light dimming "
                        "on Alive Drop, hard-cut `motion_blur=False`, modest drop heights clear of top-left watermark, ZERO `dt<0.012s` "
                        "audio event collisions, and `--mode checkpoint1`/`sizzle15`/`render_final`), and write `BUILD_MANIFEST.md`. "
                        "Run `check_syntax` (0 errors across all `src/*.py`), then submit `V5AssemblyBuildReport`."
                    )
                    p2b_imgs = ref_attachments
                else:
                    fresh_note = (
                        "AUTO FRESH-CONTEXT RESET: Prior long session cleared. Read current `src/scene_and_anim.py`, `src/config.py`, "
                        "`src/materials.py`, and `qa/lookdev_metrics.json` from disk before editing.\n"
                        if auto_reset_2b else ""
                    )
                    p2b_prompt = (
                        f"Iteration {it} Targeted Phase 2b Assembly Fix (Rollback L2).\n{fresh_note}"
                        f"JUDGE LOOK-DEV NOTES:\n{lookdev_notes_txt}\n\n"
                        f"JUDGE AUDIO NOTES:\n{audio_notes_txt}\n\n"
                        f"L2 DEFECTS / ERRORS TO FIX:\n{l2_defects_txt}\n\n"
                        "Read `qa/lookdev_metrics.json`, `qa/watermark_placement.json`, and `qa/judge_sharpness.json`, "
                        "inspect all attached QA visual sheets, apply surgical `edit_file` fixes to `src/hardware.py`, "
                        "`src/scene_and_anim.py`, and `BUILD_MANIFEST.md` without regressing passing shots, verify `check_syntax` (0 errors), "
                        "and submit `V5AssemblyBuildReport`."
                    )
                    p2b_imgs = list(qa_parity_imgs)

                as_rep, sid, pid, calls_2b = client.run_stage(
                    model_id=args.assembly_model,
                    role="assembly_worker",
                    stage=f"v5_phase2b_assembly_iter{it}",
                    iteration=it,
                    system_instruction=ph2b_sys,
                    prompt_text=p2b_prompt,
                    sandbox=sb_2b,
                    response_schema=V5AssemblyBuildReport,
                    attached_images=p2b_imgs,
                    thinking_level=args.effort,
                    allow_write=True,
                    isolated_session=False,
                    previous_interaction_id=state.get("phase2b_prev_id"),
                    session_id=state.get("phase2b_session_id"),
                    max_tool_turns=26,
                )
                state["phase2b_session_id"] = sid
                state["phase2b_prev_id"] = pid
                if calls_2b:
                    state["phase2b_last_in"] = calls_2b[-1].total_input_tokens
                state["assembly_reports"].append(as_rep.model_dump())
                verify_phase1_contracts(ws, state["contract_hashes"])
                save_v5_summary(summary_json, telemetry_log, state, hw)

            # External non-LLM pipeline + quantitative probes
            if not skip_build_and_ext:
                ok, msg, fail_layer = execute_v5_checkpoint1_pipeline(ws, state["timings"], skip_gpu_wait=args.skip_gpu_wait)
                save_v5_summary(summary_json, telemetry_log, state, hw)
                if not ok:
                    print(f"[v5] External pipeline failed ({fail_layer}); routing traceback directly to Phase 2.", flush=True)
                    pending_rollback = {"source": "external_error", "layer": fail_layer, "error": msg}
                    state["pending_rollback"] = pending_rollback
                    save_v5_summary(summary_json, telemetry_log, state, hw)
                    continue

            # ==================== PHASE 3: CLEAN-ROOM L1 JUDGE (Brand-New Isolated T_FRONTIER) ====================
            print(f"[v5] Phase 3 Clean-Room L1 Judge (T_FRONTIER={args.judge_model}, isolated=True)...", flush=True)
            sb_judge = V4ScopedSandbox(ws)
            j_imgs = [
                ("ref_01_exploded_stack", ws / "reference_frames" / "ref_01_exploded_stack.png"),
                ("ref_03_hero_switch", ws / "reference_frames" / "ref_03_hero_switch.png"),
                ("ref_06_keycaps_wave", ws / "reference_frames" / "ref_06_keycaps_wave.png"),
                ("ref_09_hero_orbit", ws / "reference_frames" / "ref_09_hero_orbit.png"),
                ("v5_hero_grid_48spp", ws / "previews" / "hero_grid_48spp.png"),
                ("v5_1to1_native_crops", ws / "qa" / "judge_1to1_crops.png"),
                ("v5_sizzle_15f_strip", ws / "qa" / "sizzle_15f_strip.png"),
                ("v5_watermark_corners", ws / "qa" / "checkpoint1_corners.png"),
                ("v5_audio_diag_3panel", ws / "qa" / "audio_diag_3panel.png"),
            ]
            j_audio = (
                [
                    ("v5_master_mix_full_28s", ws / "audio" / "master_mix.mp3"),
                    ("v5_sfx_only_isolated_stem", ws / "audio" / "sfx_only.mp3"),
                ]
                if supports_audio
                else None
            )
            j_prompt = (
                f"Perform a strict Clean-Room L1 Audit of Iteration {it} (`{preset['workspace_name']}`).\n"
                "1. Read `MASTER_BLUEPRINT.md`, `MODULE_CONTRACTS.json`, `BUILD_MANIFEST.md`, `qa/lookdev_metrics.json`, "
                "`qa/judge_sharpness.json`, `qa/sizzle_report.json`, `qa/motion_verify.json`, `qa/watermark_placement.json`, "
                "`qa/independent_audio_audit.json`, `qa/audio_acoustic_metrics.json`, and `audio/audio_report.json`.\n"
                "2. Visually compare `v5_hero_grid_48spp`, `v5_1to1_native_crops`, `v5_sizzle_15f_strip`, and "
                "`v5_watermark_corners` against the attached `@MrTacticalX` reference frames, verifying Cycles AgX obsidian floor depth, "
                "zero pale reflection glare, saturated non-blown-out backlight, and clean watermark margins.\n"
                "3. Audit audio rigorously from `v5_audio_diag_3panel` (and attached audio files if present) + acoustic JSON telemetry.\n"
                "4. Run `check_syntax`, verify zero blocking defects, assign accurate `owner_layer` (`L1`/`L2`/`L3`) on every "
                "defect and `rollback_layer` if `REJECT`, then submit `V5CleanRoomJudgeReport`."
            )
            j_rep, _, _, _ = client.run_stage(
                model_id=args.judge_model,
                role="clean_room_judge",
                stage=f"v5_phase3_judge_iter{it}",
                iteration=it,
                system_instruction=ph3_sys,
                prompt_text=j_prompt,
                sandbox=sb_judge,
                response_schema=V5CleanRoomJudgeReport,
                attached_images=j_imgs,
                attached_audio=j_audio,
                thinking_level=args.effort,
                allow_write=False,
                isolated_session=True,
                previous_interaction_id=None,
                session_id=None,
                max_tool_turns=16,
            )

            # Enforce deterministic hard-metric floor so Judge cannot accidentally PASS broken audio/AgX/watermark
            ind_aud = json.loads((ws / "qa" / "independent_audio_audit.json").read_text(encoding="utf-8"))
            sizz_rep = json.loads((ws / "qa" / "sizzle_report.json").read_text(encoding="utf-8"))
            lookdev = json.loads((ws / "qa" / "lookdev_metrics.json").read_text(encoding="utf-8"))
            min_score = min(
                j_rep.mechanical_engineering_score_10,
                j_rep.optical_sharpness_score_10,
                j_rep.temporal_sizzle_score_10,
                j_rep.agx_lookdev_and_color_score_10,
                j_rep.cinematography_score_10,
                j_rep.perceptual_audio_score_10,
            )
            j_dict = j_rep.model_dump()
            if j_rep.verdict == "PASS":
                hard_fails = []
                if min_score < 8:
                    hard_fails.append(f"min_score={min_score}<8")
                if ind_aud.get("zero_gap_collisions", 0) > 0:
                    hard_fails.append(f"zero_gap_collisions={ind_aud['zero_gap_collisions']}")
                if (ind_aud.get("independent_aac256_true_peak_dbtp") or 0.0) > -1.5:
                    hard_fails.append(f"true_peak={ind_aud.get('independent_aac256_true_peak_dbtp')}>-1.5")
                if not sizz_rep.get("pass"):
                    hard_fails.append(f"sizzle_d2={sizz_rep.get('sizzle_d2_mean')}>16.5")
                if lookdev.get("max_pct_clipped_white", 0.0) > 15.0:
                    hard_fails.append(f"agx_clip_white={lookdev.get('max_pct_clipped_white')}%>15%")
                if lookdev.get("watermark_safe_margin_pass") is False:
                    hard_fails.append("watermark_safe_margin_pass=False")
                if hard_fails:
                    print(f"[v5] HARD GATE OVERRIDE: Judge returned PASS but deterministic guards failed: {hard_fails}", flush=True)
                    j_dict["verdict"] = "REJECT"
                    j_dict["rollback_layer"] = "L2" if (ind_aud.get("zero_gap_collisions", 0) > 0 or lookdev.get("max_pct_clipped_white", 0.0) > 15.0) else "L1"
                    j_dict["summary"] += f" [HARNESS HARD-GATE OVERRIDE: {', '.join(hard_fails)}]"

            state["judge_reports"].append(j_dict)
            print(
                f"[v5] Clean-Room L1 Judge iter {it}: VERDICT={j_dict['verdict']} (rollback={j_dict.get('rollback_layer')}) | "
                f"mech={j_rep.mechanical_engineering_score_10} sharp={j_rep.optical_sharpness_score_10} "
                f"sizz={j_rep.temporal_sizzle_score_10} agx={j_rep.agx_lookdev_and_color_score_10} "
                f"cam={j_rep.cinematography_score_10} audio={j_rep.perceptual_audio_score_10} | "
                f"defects={len(j_rep.defects)}",
                flush=True,
            )
            save_v5_summary(summary_json, telemetry_log, state, hw)

            if j_dict["verdict"] == "PASS":
                state["checkpoint1_l1_passed"] = True
                save_v5_summary(summary_json, telemetry_log, state, hw)
                print(f"[v5] === CHECKPOINT 1 L1 PASS ON ITERATION {it} (ZERO HUMAN INTERVENTION!) ===", flush=True)
                break
            pending_rollback = {"source": "judge", "report": j_dict}
            state["pending_rollback"] = pending_rollback
            save_v5_summary(summary_json, telemetry_log, state, hw)

    # ==================== FULL 1,680-FRAME RENDER (ONLY AFTER L1 PASS!) ====================
    if args.phase in ("full", "final_only"):
        if args.phase == "full" and not state.get("checkpoint1_l1_passed"):
            print(f"[v5] Halting before full render: reached max_iterations={args.max_iterations} without L1 PASS. Escalating to L2.", flush=True)
            save_v5_summary(summary_json, telemetry_log, state, hw)
            return 2
        print(f"\n================ FINAL FULL RENDER ({TOTAL_FRAMES}f @ {args.samples} spp) ================", flush=True)
        ok, msg = execute_v4_final_render(
            ws,
            state["timings"],
            samples=args.samples,
            chunk_size=args.chunk_size,
            skip_gpu_wait=args.skip_gpu_wait,
        )
        if not ok:
            print(f"[v5] ERROR: {msg}", flush=True)
            save_v5_summary(summary_json, telemetry_log, state, hw)
            return 1
        state["final_render_completed"] = True
        save_v5_summary(summary_json, telemetry_log, state, hw)
        print(f"[v5] === FULL V5 ({args.provider.upper()}) BENCHMARK COMPLETE: {ws / preset['final_filename']} ===", flush=True)

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except BudgetExceededError as exc:
        print(f"[v5] BUDGET CAP HALTED: {exc}", flush=True)
        raise SystemExit(3)
