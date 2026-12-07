"""Zero-network unit and regression tests for clean-room-dual-gate v4.0 skill & harness."""

from __future__ import annotations

from decimal import Decimal
import json
import pathlib
import tempfile
import unittest

import numpy as np
from PIL import Image

from harness.claude_client import (
    MultimodalClaudeClient,
    compute_claude_call_cost_usd,
)
from harness.gemini_client import (
    BudgetExceededError,
    BudgetTracker,
    _inline_json_schema_refs,
    compute_call_cost_usd as compute_gemini_call_cost_usd,
)
from harness.probes_multimodal import build_lookdev_telemetry
from harness.sandbox import GlassKeyboardSandbox, SandboxSecurityError
from harness.schemas import (
    V5AssemblyBuildReport,
    V5AtomicBuildReport,
    V5CleanRoomJudgeReport,
    V5Phase1BlueprintReport,
)
from scripts.validate_skill import validate_skill_dir


class TestSkillValidation(unittest.TestCase):
    def test_v4_skill_passes_all_checks(self) -> None:
        repo_root = pathlib.Path(__file__).resolve().parent.parent
        skill_dir = repo_root / "skills" / "clean-room-dual-gate"
        errors = validate_skill_dir(skill_dir)
        self.assertEqual(errors, [])


class TestPricingAndBudgets(unittest.TestCase):
    def test_claude_opus_sonnet_exact_decimal_pricing(self) -> None:
        # Opus 5.5: $4 in, $0.20 cache read, $5 5m write, $8 1h write, $20 out
        cost = compute_claude_call_cost_usd(
            model_id="claude-opus-5-5",
            input_tokens=100_000,
            cache_read_tokens=500_000,
            cache_write_5m_tokens=0,
            cache_write_1h_tokens=50_000,
            output_tokens=10_000,
        )
        # 0.40 + 0.10 + 0.40 + 0.20 = 1.100000
        self.assertEqual(cost, Decimal("1.100000"))

    def test_claude_haiku_100k_prompt_boundary(self) -> None:
        # <= 100K prompt tokens -> $0.10/M input, $0.50/M output
        low = compute_claude_call_cost_usd(
            model_id="claude-haiku-5-5",
            input_tokens=100_000,
            cache_read_tokens=0,
            cache_write_5m_tokens=0,
            cache_write_1h_tokens=0,
            output_tokens=10_000,
        )
        self.assertEqual(low, Decimal("0.015000"))

        # > 100K prompt tokens -> $0.50/M input, $2.50/M output
        high = compute_claude_call_cost_usd(
            model_id="claude-haiku-5-5",
            input_tokens=100_001,
            cache_read_tokens=0,
            cache_write_5m_tokens=0,
            cache_write_1h_tokens=0,
            output_tokens=10_000,
        )
        self.assertEqual(high, Decimal("0.075001"))

    def test_gemini_exact_decimal_pricing(self) -> None:
        # Carbon: $4 non-cached in, $0.20 cached in, $20 out+thought
        cost = compute_gemini_call_cost_usd(
            model_id="gemini-4-carbon",
            total_input_tokens=100_000,
            total_cached_tokens=80_000,
            total_output_tokens=5_000,
            total_thought_tokens=5_000,
        )
        # (20k * 4 + 80k * 0.2 + 10k * 20) / 1e6 = 0.08 + 0.016 + 0.20 = 0.296000
        self.assertEqual(cost, Decimal("0.296000"))

    def test_budget_tracker_hard_cap(self) -> None:
        bt = BudgetTracker(Decimal("1.00"))
        bt.add(Decimal("0.60"))
        with self.assertRaises(BudgetExceededError):
            bt.add(Decimal("0.41"))


class TestCleanRoomIsolationAndSandbox(unittest.TestCase):
    def test_isolated_judge_rejects_write_tools_and_history(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            sb = GlassKeyboardSandbox(root)
            client = object.__new__(MultimodalClaudeClient)
            with self.assertRaises(ValueError):
                client.run_stage(
                    stage="phase3_test",
                    iteration=1,
                    role="clean_room_judge",
                    model_id="claude-opus-5-5",
                    thinking_level="medium",
                    system_instruction="sys",
                    prompt_text="usr",
                    sandbox=sb,
                    allow_write=True,
                    isolated_session=True,
                    response_schema=V5CleanRoomJudgeReport,
                )
            with self.assertRaises(ValueError):
                client.run_stage(
                    stage="phase3_test",
                    iteration=1,
                    role="clean_room_judge",
                    model_id="claude-opus-5-5",
                    thinking_level="medium",
                    system_instruction="sys",
                    prompt_text="usr",
                    sandbox=sb,
                    allow_write=False,
                    isolated_session=True,
                    previous_interaction_id="leaked_session",
                    response_schema=V5CleanRoomJudgeReport,
                )

    def test_sandbox_blocks_workspace_escape(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sb = GlassKeyboardSandbox(pathlib.Path(td))
            with self.assertRaises(SandboxSecurityError):
                sb._safe_resolve("../outside.txt")
            with self.assertRaises(SandboxSecurityError):
                sb._safe_resolve("/etc/passwd")


class TestSchemasAndLookdevProbes(unittest.TestCase):
    def test_schema_ref_inlining(self) -> None:
        for cls in (V5Phase1BlueprintReport, V5AtomicBuildReport, V5AssemblyBuildReport, V5CleanRoomJudgeReport):
            inlined = _inline_json_schema_refs(cls.model_json_schema())
            self.assertNotIn("$defs", inlined)
            self.assertNotIn("$ref", json.dumps(inlined))

    def test_lookdev_probe_detects_glare_vs_clean_obsidian(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ws = pathlib.Path(td)
            (ws / "previews").mkdir()
            (ws / "qa").mkdir()

            # Build 9 crisp dark-obsidian synthetic hero stills (saturated drop on hero_08/09)
            rng = np.random.default_rng(7)
            for idx in range(1, 10):
                img = np.zeros((320, 240, 3), dtype=np.uint8)
                # Dark obsidian base + crisp high-frequency geometric edge pattern in middle
                img[:, :] = (12, 16, 28)
                if idx in (8, 9):
                    img[80:220, 30:210] = (18, 120, 225)
                    img[100:200, 120:210] = (135, 30, 220)
                else:
                    img[80:220, 30:210] = (95, 110, 130)
                # Checkerboard crispness lines for Laplacian p95
                img[90:210:4, 40:200] = (190, 200, 210)
                img[90:210, 40:200:4] = (20, 25, 35)
                Image.fromarray(img).save(ws / "previews" / f"hero_{idx:02d}.png")

            (ws / "qa" / "watermark_placement.json").write_text(
                json.dumps({"safe_margin_pass": True}), encoding="utf-8"
            )
            clean_rep = build_lookdev_telemetry(ws)
            self.assertTrue(clean_rep["pass"], f"Expected clean obsidian pass, got flags={clean_rep['lookdev_flags']}")
            self.assertEqual(clean_rep["heroes_analyzed"], 9)

            # Inject pale floor glare + highlight blowout on hero_01 and verify flag fires
            blown = np.full((320, 240, 3), 248, dtype=np.uint8)
            Image.fromarray(blown).save(ws / "previews" / "hero_01.png")
            bad_rep = build_lookdev_telemetry(ws)
            self.assertFalse(bad_rep["pass"])
            self.assertTrue(any("highlight blowout" in f for f in bad_rep["lookdev_flags"]))
            self.assertTrue(any("Pale floor/backdrop glare" in f for f in bad_rep["lookdev_flags"]))
            _ = rng


class TestUsageModeCLITools(unittest.TestCase):
    def test_contract_lock_verify_tamper_and_unlock(self) -> None:
        from scripts.contract_lock import main as lock_main, verify_manifest

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            bp = root / "MASTER_BLUEPRINT.md"
            ct = root / "MODULE_CONTRACTS.json"
            mf = root / ".contract_lock.json"
            bp.write_text("# Blueprint\n", encoding="utf-8")
            ct.write_text('{"version": "1.0"}\n', encoding="utf-8")

            # Lock with readonly flag
            rc = lock_main(["lock", str(bp), str(ct), "--manifest", str(mf), "--readonly"])
            self.assertEqual(rc, 0)
            ok, errs = verify_manifest(mf)
            self.assertTrue(ok, f"Expected intact manifest, got {errs}")

            # Unlock, tamper with contract, and verify tamper detection fails cleanly
            self.assertEqual(lock_main(["unlock", "--manifest", str(mf)]), 0)
            ct.write_text('{"version": "tampered"}\n', encoding="utf-8")
            rc_bad = lock_main(["verify", "--manifest", str(mf)])
            self.assertEqual(rc_bad, 1)

    def test_run_probes_cli_lookdev_pass_and_fail(self) -> None:
        from scripts.run_probes import main as probes_main

        with tempfile.TemporaryDirectory() as td:
            ws = pathlib.Path(td)
            (ws / "previews").mkdir()
            (ws / "qa").mkdir()
            for idx in range(1, 10):
                img = np.zeros((320, 240, 3), dtype=np.uint8)
                img[:, :] = (12, 16, 28)
                if idx in (8, 9):
                    img[80:220, 30:210] = (18, 120, 225)
                    img[100:200, 120:210] = (135, 30, 220)
                else:
                    img[80:220, 30:210] = (95, 110, 130)
                img[90:210:4, 40:200] = (190, 200, 210)
                img[90:210, 40:200:4] = (20, 25, 35)
                Image.fromarray(img).save(ws / "previews" / f"hero_{idx:02d}.png")
            (ws / "qa" / "watermark_placement.json").write_text(
                json.dumps({"safe_margin_pass": True}), encoding="utf-8"
            )
            self.assertEqual(probes_main(["lookdev", "--workspace", str(ws), "--json"]), 0)
            self.assertTrue((ws / "qa" / "lookdev_metrics.json").exists())

            # Blow out hero_01 -> CLI exits 1
            Image.fromarray(np.full((320, 240, 3), 250, dtype=np.uint8)).save(ws / "previews" / "hero_01.png")
            self.assertEqual(probes_main(["lookdev", "--workspace", str(ws), "--json"]), 1)


if __name__ == "__main__":
    unittest.main()
