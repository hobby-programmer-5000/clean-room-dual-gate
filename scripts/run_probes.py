"""Zero-API-SDK CLI runner for Clean-Room Dual-Gate multimodal probes (Usage Mode & API Mode).

Runs deterministic Cycles AgX look-dev telemetry and Capability-Driven audio diagnostics locally
without requiring `anthropic` or `google-genai` SDKs or API keys.

Usage:
  python scripts/run_probes.py lookdev --workspace ./my_scene
  python scripts/run_probes.py music-profiles --workspace ./my_scene
  python scripts/run_probes.py audio-3panel --workspace ./my_scene
  python scripts/run_probes.py all --workspace ./my_scene
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from harness.probes_multimodal import (  # noqa: E402
    build_3panel_audio_diagnostic,
    build_lookdev_telemetry,
    build_music_acoustic_profiles,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run deterministic visual/audio Clean-Room QA probes without API SDKs."
    )
    parser.add_argument(
        "probe",
        choices=("lookdev", "music-profiles", "audio-3panel", "all"),
        help="Which deterministic probe to run.",
    )
    parser.add_argument(
        "--workspace",
        type=pathlib.Path,
        required=True,
        help="Target project workspace directory.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit compact summary JSON to stdout.",
    )
    args = parser.parse_args(argv)
    ws = args.workspace.resolve()
    if not ws.exists():
        print(f"ERROR: workspace not found: {ws}", file=sys.stderr)
        return 2

    results: dict[str, object] = {}
    all_passed = True

    if args.probe in ("lookdev", "all"):
        rep = build_lookdev_telemetry(ws)
        results["lookdev"] = {
            "pass": rep.get("pass"),
            "heroes_analyzed": rep.get("heroes_analyzed"),
            "mean_lap_p95": rep.get("mean_lap_p95"),
            "max_pct_clipped_white": rep.get("max_pct_clipped_white"),
            "flags": rep.get("lookdev_flags", []),
            "output": str(ws / "qa" / "lookdev_metrics.json"),
        }
        if not rep.get("pass"):
            all_passed = False

    if args.probe in ("music-profiles", "all"):
        music_dir = ws / "assets" / "music"
        if music_dir.exists():
            prof, sheet = build_music_acoustic_profiles(ws)
            results["music_profiles"] = {
                "tracks": prof.get("tracks_analyzed", 0),
                "sheet": str(sheet),
            }
        else:
            results["music_profiles"] = {"skipped": "assets/music not found"}

    if args.probe in ("audio-3panel", "all"):
        metrics, png = build_3panel_audio_diagnostic(ws)
        results["audio_3panel"] = {
            "png": str(png),
            "metrics": metrics,
        }

    if args.as_json:
        print(json.dumps(results, indent=2))
    else:
        for k, v in results.items():
            print(f"[{k}] {json.dumps(v, ensure_ascii=False)}")

    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
