"""Model-Agnostic Pydantic Schemas for the 4-Phase Hierarchical V-Model & Clean-Room Dual-Gate (v4.0).

Uses universal capability tiers (`T_FAST`, `T_BUILDER`, `T_FRONTIER`) instead of vendor-specific
model codenames so the exact same harness runs across Claude 5.5, Gemini 4, or future frontier models.
"""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


class V5Phase1BlueprintReport(BaseModel):
    """Phase 1 (Top-Down Decomposition) submission by T_FRONTIER architect."""

    summary: str = Field(..., description="Concise summary of the locked Master Blueprint and Module Contracts.")
    selected_music_file: str = Field(
        ...,
        description="Exact filename selected from assets/music/ after auditing all candidate music profiles/clips.",
    )
    music_selection_rationale: str = Field(
        ...,
        description="Specific acoustic/musical rationale comparing the candidate tracks (BPM, low-end groove, centroid warmth vs harshness, flatness, build/drop fit).",
    )
    audio_anti_smear_contract: str = Field(
        ...,
        description="Exact contract preventing simultaneous collisions, extracting >=60 distinct single-transient slices from long CC0 recordings, keeping keycap click decay <=65ms (zero 300ms+ tail smear), assigning distinct stabilizer/cable/knob SFX, and smooth ducking.",
    )
    optical_and_agx_lookdev_contract: str = Field(
        ...,
        description="Exact optical sharpness, temporal anti-sizzle, and Cycles AgX look-dev contract (f/8-f/22 macro aperture, dispersion=0.0, filter_width=1.5, use_animated_seed=False, Studio_Backdrop visible_glossy=False & visible_diffuse=False, deep obsidian desk, balanced RGB backlight with overhead dimming, hard-cut motion_blur=False, safe watermark margins).",
    )
    files_written: list[str] = Field(
        ...,
        description="Must include MASTER_BLUEPRINT.md and MODULE_CONTRACTS.json.",
    )


class V5AtomicBuildReport(BaseModel):
    """Phase 2a (Bottom-Up Atomic Components) submission by T_FAST atomic worker."""

    summary: str = Field(..., description="Concise summary of atomic components implemented strictly against locked MODULE_CONTRACTS.json.")
    files_written_or_edited: list[str] = Field(
        ...,
        description="Atomic modules created/patched (src/config.py, src/generate_textures.py, src/materials.py, src/audio_pipeline.py, src/post_and_qa.py).",
    )
    contract_compliance_checks: list[str] = Field(
        ...,
        description="Concrete checks confirming exact symbols, AgX material rules, watermark light-variant safe margins, and multi-hit audio anti-smear rules match MODULE_CONTRACTS.json.",
    )
    ready_for_assembly: bool = Field(
        ...,
        description="True when check_syntax passed with 0 errors and all atomic component contracts are ready for Phase 2b assembly.",
    )


class V5AssemblyBuildReport(BaseModel):
    """Phase 2b (Bottom-Up Module / Subsystem Assembly) submission by T_BUILDER assembly worker."""

    summary: str = Field(..., description="Concise summary of 3D CAD + animation integration and BUILD_MANIFEST.md.")
    files_written_or_edited: list[str] = Field(
        ...,
        description="Assembly modules created/patched (src/hardware.py, src/scene_and_anim.py, BUILD_MANIFEST.md, plus any integration patches).",
    )
    selected_music_track: str = Field(..., description="Music track wired per locked MASTER_BLUEPRINT.md.")
    ready_for_external_pipeline: bool = Field(
        ...,
        description="True when check_syntax passed with 0 errors and all scripts are ready for external execution.",
    )
    notes: list[str] = Field(default_factory=list)


class V5AuditDefect(BaseModel):
    id: str = Field(..., description="Short defect ID, e.g. DEF-01.")
    severity: Literal["BLOCKING", "MAJOR", "MINOR"]
    owner_layer: Literal["L1", "L2", "L3"] = Field(
        ...,
        description="L1 = Atomic Component (T_FAST: config/textures/materials/audio_pipeline/post_and_qa), L2 = Module Assembly (T_BUILDER: hardware/scene_and_anim/event timing/lighting keyframes), L3 = Master Blueprint/Contract/Music Choice (T_FRONTIER Phase 1).",
    )
    category: Literal[
        "mechanical_fit",
        "glass_sharpness",
        "temporal_sizzle",
        "agx_lookdev_color",
        "camera_cinematography",
        "perceptual_audio",
        "watermark",
        "glitch_or_code",
    ]
    target: str = Field(..., description="Exact file path or shot/timestamp target.")
    evidence: str = Field(..., description="Concrete visual, quantitative (lookdev_metrics/sharpness/sizzle), or acoustic evidence.")
    fix_instruction: str = Field(..., description="Actionable engineering fix instruction with exact numeric parameter targets.")


class V5CleanRoomJudgeReport(BaseModel):
    """Phase 3 (Clean-Room L1 Gate) blind audit verdict by brand-new isolated T_FRONTIER Judge."""

    verdict: Literal["PASS", "REJECT"]
    rollback_layer: Literal["L1", "L2", "L3"] | None = Field(
        None,
        description="Highest-priority rollback target when verdict==REJECT: L3 (Phase 1 Blueprint -> Phase 2), L2 (Phase 2b T_BUILDER Assembly), or L1 (Phase 2a T_FAST Atomic Components). None when PASS.",
    )
    mechanical_engineering_score_10: int = Field(..., ge=1, le=10)
    optical_sharpness_score_10: int = Field(..., ge=1, le=10)
    temporal_sizzle_score_10: int = Field(
        ...,
        ge=1,
        le=10,
        description="Frame-to-frame specular & glass bevel stability judged from the 15-frame 64spp strip and sizzle_report.json.",
    )
    agx_lookdev_and_color_score_10: int = Field(
        ...,
        ge=1,
        le=10,
        description="Cycles AgX floor contrast (deep obsidian desk, zero pale backdrop glare), saturated non-blown-out RGB backlight balance, and rich amber/gold/chrome palette judged from hero grid + qa/lookdev_metrics.json.",
    )
    cinematography_score_10: int = Field(..., ge=1, le=10)
    perceptual_audio_score_10: int = Field(
        ...,
        ge=1,
        le=10,
        description="Audio, Foley crispness, music groove, and loudness compliance judged from direct audio (when supported) or 3-panel acoustic diagnostics + independent_audio_audit.json + audio_acoustic_metrics.json.",
    )
    lookdev_audit_notes: str = Field(
        ...,
        description="Mandatory quantitative + visual AgX look-dev critique citing exact floor_luma, pct_clipped_white, hsv_saturation, and watermark contrast ratios from qa/lookdev_metrics.json and qa/checkpoint1_corners.png.",
    )
    audio_audit_notes: str = Field(
        ...,
        description="Mandatory timestamp-specific audio critique covering: (1) 0-8s screw & stabilizer separation (zero collisions), (2) 10-17.5s keycap click transient crispness vs tail smear, (3) BGM modernity/groove & 19.5s Alive Drop lift, and (4) sidechain ducking smoothness & EBU R128 LUFS/dBTP.",
    )
    defects: list[V5AuditDefect] = Field(default_factory=list)
    summary: str
