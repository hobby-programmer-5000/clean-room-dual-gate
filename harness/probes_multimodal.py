"""Vendor-Agnostic Multimodal Probes for 3D, AgX Look-Dev, and Capability-Driven Audio Auditing.

Solves two core challenges observed across clean_eval_v3 and clean_eval_v4:
1. Cycles AgX Look-Dev Telemetry (`qa/lookdev_metrics.json`):
   Computes objective per-hero luminance, highlight blowout (pct > 240), floor glare (bottom band),
   watermark corner luminance, HSV chroma saturation, and Laplacian sharpness so BOTH Phase 2 builders
   and the Phase 3 Clean-Room Judge receive exact numerical AgX exposure/floor/saturation feedback.
2. Capability-Driven Audio Gate (for providers without native `type="audio"` such as Anthropic Claude):
   - Phase 1 Music Acoustic Profiler (`assets/music_acoustic_profiles.json` + `qa/music_audition_spectrograms.png`)
     so the Architect can compare BPM, spectral centroid (warm vs tinny), spectral flatness (melodic vs noise),
     and bass/mid/treble energy balance across all candidate CC0 music tracks.
   - Phase 3 3-Panel High-Res Acoustic Diagnostic (`qa/audio_diag_3panel.png` + `qa/audio_acoustic_metrics.json`)
     plotting full log-Mel spectrogram, zoomed Foley transient waveforms overlaid with `events.json` markers
     (exposing any screw pileup or keycap tail smear), and sidechain ducking RMS envelope + EBU R128 LUFS/dBTP.
"""

from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
import re
import subprocess
from typing import Any

import numpy as np
from PIL import Image, ImageDraw
from scipy import signal


def _decode_audio_f32(path: Path, sample_rate: int = 24000, mono: bool = True, max_sec: float | None = None) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error", "-i", str(path)]
    if max_sec is not None:
        cmd.extend(["-t", f"{max_sec:.2f}"])
    cmd.extend(["-ac", "1" if mono else "2", "-ar", str(sample_rate), "-f", "f32le", "-"])
    res = subprocess.run(cmd, capture_output=True, check=False)
    if res.returncode != 0 or not res.stdout:
        return np.zeros(0, dtype=np.float32)
    arr = np.frombuffer(res.stdout, dtype=np.float32)
    if not mono and arr.size >= 2:
        arr = arr[: (arr.size // 2) * 2].reshape(-1, 2)
    return arr


def _estimate_bpm(y: np.ndarray, sr: int) -> float:
    if y.size < sr * 4:
        return 0.0
    hop = 256
    frame_len = 1024
    n_frames = max(1, (y.size - frame_len) // hop)
    env = np.empty(n_frames, dtype=np.float32)
    for i in range(n_frames):
        seg = y[i * hop : i * hop + frame_len]
        env[i] = float(np.sqrt(np.mean(seg * seg) + 1e-12))
    onset = np.maximum(0.0, np.diff(env, prepend=env[0]))
    onset = onset - np.mean(onset)
    if float(np.std(onset)) < 1e-6:
        return 0.0
    ac = np.correlate(onset, onset, mode="full")[onset.size - 1 :]
    fps = sr / float(hop)
    min_lag = max(1, int(round(fps * 60.0 / 165.0)))  # 165 BPM
    max_lag = min(ac.size - 1, int(round(fps * 60.0 / 75.0)))  # 75 BPM
    if max_lag <= min_lag:
        return 0.0
    best_lag = min_lag + int(np.argmax(ac[min_lag : max_lag + 1]))
    return round(float(60.0 * fps / best_lag), 1)


def _compute_track_acoustic_profile(path: Path, sr: int = 24000) -> dict[str, Any]:
    y = _decode_audio_f32(path, sample_rate=sr, mono=True, max_sec=28.0)
    if y.size < sr:
        return {"file": path.name, "error": "failed_to_decode"}
    dur = round(float(y.size) / sr, 2)
    rms = float(np.sqrt(np.mean(y * y) + 1e-12))
    peak = float(np.max(np.abs(y)) + 1e-12)
    rms_db = round(20.0 * float(np.log10(rms)), 2)
    peak_db = round(20.0 * float(np.log10(peak)), 2)
    crest_db = round(peak_db - rms_db, 2)

    freqs, _, Sxx = signal.spectrogram(y, fs=sr, nperseg=1024, noverlap=512, mode="magnitude")
    power = Sxx * Sxx + 1e-12
    spec_mean = np.mean(power, axis=1)
    tot_p = float(np.sum(spec_mean)) + 1e-12

    centroid_hz = round(float(np.sum(freqs * spec_mean) / tot_p), 1)
    geo_mean = float(np.exp(np.mean(np.log(spec_mean + 1e-12))))
    arith_mean = float(np.mean(spec_mean + 1e-12))
    flatness = round(geo_mean / arith_mean, 4)

    def band_ratio(f0: float, f1: float) -> float:
        m = (freqs >= f0) & (freqs < f1)
        return round(float(np.sum(spec_mean[m]) / tot_p * 100.0), 1)

    bpm = _estimate_bpm(y, sr)
    return {
        "file": path.name,
        "duration_analyzed_sec": dur,
        "estimated_bpm": bpm,
        "rms_db": rms_db,
        "peak_db": peak_db,
        "crest_factor_db": crest_db,
        "spectral_centroid_hz": centroid_hz,
        "spectral_flatness": flatness,
        "band_pct": {
            "sub_bass_20_120hz": band_ratio(20, 120),
            "low_mid_120_400hz": band_ratio(120, 400),
            "mid_400_2500hz": band_ratio(400, 2500),
            "high_mid_2500_7000hz": band_ratio(2500, 7000),
            "air_7000_12000hz": band_ratio(7000, 12000),
        },
        "character_hint": (
            "modern_punchy_low_end"
            if (band_ratio(20, 120) >= 25.0 and centroid_hz < 1800.0 and flatness < 0.15)
            else ("bright_synth_or_arp" if centroid_hz >= 2000.0 else "balanced_ambient_or_electronic")
        ),
    }


def _colorize_db_spec(S_db: np.ndarray, out_w: int, out_h: int) -> Image.Image:
    # Normalize [-75, -5] dB into deep-indigo -> violet -> cyan -> gold heatmap
    norm = np.clip((S_db + 75.0) / 70.0, 0.0, 1.0)
    norm = np.flipud(norm)  # high freq on top
    r = np.clip((norm - 0.35) * 1.9, 0.0, 1.0) * 255.0
    g = np.clip((norm - 0.15) * 1.35, 0.0, 1.0) * 240.0
    b = np.clip(0.18 + norm * 1.25 - np.maximum(0.0, norm - 0.7) * 1.5, 0.0, 1.0) * 255.0
    rgb = np.stack([r, g, b], axis=-1).astype(np.uint8)
    return Image.fromarray(rgb, mode="RGB").resize((out_w, out_h), Image.Resampling.BILINEAR)


def build_music_acoustic_profiles(ws: Path) -> tuple[dict[str, Any], Path]:
    """Compute acoustic profiles + comparative spectrogram sheet for all candidate music tracks (Phase 1)."""
    music_dir = ws / "assets" / "music"
    aud_dir = ws / "assets" / "music_audition"
    qa_dir = ws / "qa"
    qa_dir.mkdir(parents=True, exist_ok=True)

    manifest_meta: dict[str, dict[str, Any]] = {}
    man_p = ws / "assets" / "asset_manifest.json"
    if man_p.exists():
        raw_man = json.loads(man_p.read_text(encoding="utf-8"))
        for item in raw_man.get("music", []) if isinstance(raw_man, dict) else []:
            fn = item.get("file") or item.get("filename") or ""
            if fn:
                manifest_meta[Path(fn).name] = item

    tracks = sorted([p for p in music_dir.glob("*") if p.is_file() and p.suffix.lower() in (".mp3", ".wav", ".ogg", ".flac")])
    profiles: list[dict[str, Any]] = []
    spec_strips: list[tuple[str, Image.Image, dict[str, Any]]] = []

    sr = 24000
    for tp in tracks:
        # Prefer audition clip if present for fast 14s spectrogram, else full track up to 20s
        aud_cand = aud_dir / f"{tp.stem}.mp3"
        src = aud_cand if aud_cand.exists() else tp
        prof = _compute_track_acoustic_profile(src, sr=sr)
        prof["full_file"] = tp.name
        if tp.name in manifest_meta:
            m = manifest_meta[tp.name]
            prof["title"] = m.get("title", tp.stem)
            prof["artist"] = m.get("artist", "unknown")
            prof["license"] = m.get("license", "")
            prof["tags"] = m.get("tags", [])
        profiles.append(prof)

        y = _decode_audio_f32(src, sample_rate=sr, mono=True, max_sec=14.0)
        if y.size >= sr:
            _, _, Sxx = signal.spectrogram(y, fs=sr, nperseg=1024, noverlap=768, mode="magnitude")
            S_db = 20.0 * np.log10(Sxx + 1e-6)
            img = _colorize_db_spec(S_db[:260, :], 1200, 125)
            spec_strips.append((tp.name, img, prof))

    sheet_path = qa_dir / "music_audition_spectrograms.png"
    row_h = 152
    sheet = Image.new("RGB", (1240, max(200, 42 + len(spec_strips) * row_h)), (10, 8, 18))
    draw = ImageDraw.Draw(sheet)
    draw.text((16, 12), "PHASE 1 MUSIC AUDITION ACOUSTIC COMPARISON (0-14s Log-Freq Spectrogram + Objective Profile)", fill=(245, 240, 255))
    for i, (name, img, prof) in enumerate(spec_strips):
        y0 = 40 + i * row_h
        lbl = (
            f"{i+1}. {name} | BPM~{prof.get('estimated_bpm')} | centroid={prof.get('spectral_centroid_hz')}Hz "
            f"| subBass={prof.get('band_pct', {}).get('sub_bass_20_120hz')}% "
            f"| flat={prof.get('spectral_flatness')} | crest={prof.get('crest_factor_db')}dB | {prof.get('character_hint')}"
        )
        draw.text((20, y0), lbl, fill=(130, 235, 255))
        sheet.paste(img, (20, y0 + 20))
    sheet.save(sheet_path)

    out = {"tracks_analyzed": len(profiles), "spectrogram_sheet": "qa/music_audition_spectrograms.png", "profiles": profiles}
    (ws / "assets" / "music_acoustic_profiles.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    return out, sheet_path


def _lap_p95(gray: np.ndarray) -> float:
    lap = np.abs(
        4.0 * gray[1:-1, 1:-1]
        - gray[:-2, 1:-1]
        - gray[2:, 1:-1]
        - gray[1:-1, :-2]
        - gray[1:-1, 2:]
    )
    return float(np.percentile(lap, 95))


def build_lookdev_telemetry(ws: Path) -> dict[str, Any]:
    """Compute exact quantitative Cycles AgX look-dev metrics across all 9 hero stills + watermark corners."""
    previews_dir = ws / "previews"
    qa_dir = ws / "qa"
    qa_dir.mkdir(parents=True, exist_ok=True)

    heroes = sorted(previews_dir.glob("hero_*.png"))
    heroes = [p for p in heroes if "grid" not in p.name.lower()]
    per_hero: dict[str, dict[str, Any]] = {}
    flags: list[str] = []

    for hp in heroes:
        arr = np.asarray(Image.open(hp).convert("RGB"), dtype=np.float32)
        h, w, _ = arr.shape
        luma = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
        cmax = np.max(arr, axis=2)
        cmin = np.min(arr, axis=2)
        sat = np.where(cmax > 1e-3, (cmax - cmin) / (cmax + 1e-6), 0.0)

        mean_luma = round(float(luma.mean()), 2)
        p95_luma = round(float(np.percentile(luma, 95)), 2)
        pct_clip_240 = round(float(np.mean(luma > 240.0) * 100.0), 2)
        floor_luma = round(float(luma[int(h * 0.80) :, :].mean()), 2)
        tl_luma = round(float(luma[:180, :440].mean()), 2)
        br_luma = round(float(luma[h - 180 :, w - 440 :].mean()), 2)
        sat_mean = round(float(sat.mean()), 3)
        lp95 = round(_lap_p95(luma), 2)

        per_hero[hp.stem] = {
            "mean_luma": mean_luma,
            "p95_luma": p95_luma,
            "pct_clipped_white_gt240": pct_clip_240,
            "floor_luma_bottom20pct": floor_luma,
            "top_left_corner_luma": tl_luma,
            "bottom_right_corner_luma": br_luma,
            "hsv_saturation_mean": sat_mean,
            "lap_p95": lp95,
        }

        # Flag AgX washout / glare / floor brightness issues deterministically
        if pct_clip_240 > 12.0:
            flags.append(f"{hp.stem}: AgX highlight blowout ({pct_clip_240}% pixels >240 luma; target <=8%).")
        if mean_luma > 150.0:
            flags.append(f"{hp.stem}: Overexposed frame (mean_luma={mean_luma}; target 45-135 for dark studio contrast).")
        if hp.stem in ("hero_01", "hero_09") and floor_luma > 92.0:
            flags.append(f"{hp.stem}: Pale floor/backdrop glare (floor_luma={floor_luma}; target <=80 deep obsidian desk; set Studio_Backdrop visible_glossy=False).")
        if hp.stem == "hero_08" and min(br_luma, tl_luma) > 95.0:
            flags.append(f"{hp.stem}: Pale background/desk wash (min_corner_luma={min(br_luma, tl_luma)}; target <=85 deep dark studio).")
        if hp.stem in ("hero_08", "hero_09") and sat_mean < 0.16:
            flags.append(f"{hp.stem}: Washed-out desaturated AgX backlight (hsv_sat={sat_mean}; dim overhead studio lights & deepen pure RGB strips).")
        if lp95 < 8.5 and hp.stem not in ("hero_03",):
            flags.append(f"{hp.stem}: Low optical edge sharpness (lap_p95={lp95}; check aperture f/8-f/22, dispersion=0, motion blur OFF).")

    wm_info: dict[str, Any] = {}
    wm_p = qa_dir / "watermark_placement.json"
    if wm_p.exists():
        try:
            wm_info = json.loads(wm_p.read_text(encoding="utf-8"))
            if wm_info.get("safe_margin_pass") is False:
                flags.append(f"watermark: safe_margin_pass=False ({wm_info.get('bottom_right')} / {wm_info.get('top_left')}).")
        except Exception:
            pass

    mean_laps = [v["lap_p95"] for v in per_hero.values()]
    max_clip = max((v["pct_clipped_white_gt240"] for v in per_hero.values()), default=0.0)
    rep = {
        "heroes_analyzed": len(per_hero),
        "mean_lap_p95": round(float(np.mean(mean_laps)), 2) if mean_laps else 0.0,
        "min_lap_p95": round(float(np.min(mean_laps)), 2) if mean_laps else 0.0,
        "max_pct_clipped_white": max_clip,
        "watermark_safe_margin_pass": wm_info.get("safe_margin_pass"),
        "lookdev_flags": flags,
        "per_hero": per_hero,
        "pass": len(flags) == 0 and len(per_hero) >= 8,
    }
    (qa_dir / "lookdev_metrics.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    return rep


def build_3panel_audio_diagnostic(ws: Path) -> tuple[dict[str, Any], Path]:
    """Build 3-panel high-res acoustic diagnostic PNG + metrics JSON for non-audio providers (Claude)."""
    audio_dir = ws / "audio"
    qa_dir = ws / "qa"
    qa_dir.mkdir(parents=True, exist_ok=True)
    out_png = qa_dir / "audio_diag_3panel.png"

    sr = 24000
    mix_p = audio_dir / "master_mix.mp3"
    if not mix_p.exists():
        mix_p = audio_dir / "master_mix.wav"
    sfx_p = audio_dir / "sfx_only.mp3"
    if not sfx_p.exists():
        sfx_p = audio_dir / "sfx_only.wav"

    y_mix = _decode_audio_f32(mix_p, sample_rate=sr, mono=True, max_sec=28.0) if mix_p.exists() else np.zeros(sr * 28, dtype=np.float32)
    y_sfx = _decode_audio_f32(sfx_p, sample_rate=sr, mono=True, max_sec=28.0) if sfx_p.exists() else np.zeros(sr * 28, dtype=np.float32)

    events: list[dict[str, Any]] = []
    ev_p = ws / "events.json"
    if ev_p.exists():
        raw = json.loads(ev_p.read_text(encoding="utf-8"))
        events = raw.get("events", raw) if isinstance(raw, dict) else raw

    # Acoustic envelope metrics
    def rms_db_window(y: np.ndarray, t0: float, t1: float) -> float:
        i0, i1 = max(0, int(t0 * sr)), min(y.size, int(t1 * sr))
        if i1 <= i0:
            return -90.0
        seg = y[i0:i1]
        return round(20.0 * float(np.log10(np.sqrt(np.mean(seg * seg) + 1e-12))), 2)

    # Measure keycap-cascade transient crispness in 13.5-16.5s on sfx_only
    k0, k1 = int(13.5 * sr), min(y_sfx.size, int(16.5 * sr))
    key_seg = np.abs(y_sfx[k0:k1]) if k1 > k0 else np.zeros(1, dtype=np.float32)
    key_p95 = float(np.percentile(key_seg, 95)) + 1e-9
    key_p25 = float(np.percentile(key_seg, 25)) + 1e-9
    cascade_peak_to_floor_db = round(20.0 * float(np.log10(key_p95 / key_p25)), 2)

    # Measure ducking smoothness on master_mix (50ms hop RMS deltas)
    hop = int(0.05 * sr)
    n_env = max(1, y_mix.size // hop)
    mix_env_db = np.array(
        [20.0 * np.log10(np.sqrt(np.mean(y_mix[i * hop : (i + 1) * hop] ** 2) + 1e-12)) for i in range(n_env)],
        dtype=np.float32,
    )
    sfx_env_db = np.array(
        [20.0 * np.log10(np.sqrt(np.mean(y_sfx[i * hop : (i + 1) * hop] ** 2) + 1e-12)) for i in range(max(1, y_sfx.size // hop))],
        dtype=np.float32,
    )
    mix_step_p99_db = round(float(np.percentile(np.abs(np.diff(mix_env_db)), 99)), 2) if mix_env_db.size > 4 else 0.0

    # Alive Drop lift at t=19.5s
    pre_drop_db = rms_db_window(y_mix, 17.0, 19.3)
    post_drop_db = rms_db_window(y_mix, 19.6, 23.0)
    intro_250ms_db = rms_db_window(y_mix, 0.0, 0.25)

    # Render 1600x1100 3-panel PNG
    W, H = 1600, 1100
    canvas = Image.new("RGB", (W, H), (10, 8, 18))
    draw = ImageDraw.Draw(canvas)

    # Panel 1: Log-frequency spectrogram of master_mix (0-28s)
    draw.text((24, 14), "PANEL 1: MASTER MIX SPECTROGRAM (0-28s) | White lines = Shot boundaries (3s, 6.2s, 9.8s, 13.5s, 17.5s, 19.5s)", fill=(245, 240, 255))
    if y_mix.size >= sr:
        _, _, Sxx = signal.spectrogram(y_mix, fs=sr, nperseg=1024, noverlap=512, mode="magnitude")
        S_db = 20.0 * np.log10(Sxx + 1e-6)
        sp_img = _colorize_db_spec(S_db[:300, :], 1552, 290)
        canvas.paste(sp_img, (24, 38))
        for st in (3.0, 6.2, 9.8, 13.5, 17.5, 19.5, 24.0):
            x = 24 + int((st / 28.0) * 1552)
            draw.line([(x, 38), (x, 328)], fill=(255, 255, 255), width=1)
            draw.text((x + 3, 42), f"{st}s", fill=(255, 245, 150))

    # Panel 2: Two side-by-side zoomed SFX waveforms (0-8s screws/stabs | 13.5-16.5s keycap cascade)
    draw.text((24, 348), "PANEL 2A: ZOOMED SFX WAVEFORM 0.0-8.0s (Screws & Stabilizers - check clean separation)", fill=(130, 235, 255))
    draw.text((812, 348), f"PANEL 2B: ZOOMED SFX CASCADE 13.5-16.5s (Keycaps - peak/floor={cascade_peak_to_floor_db}dB; >14dB=crisp discrete hits)", fill=(130, 235, 255))

    def draw_wave_panel(x0: int, y0: int, pw: int, ph: int, t_start: float, t_end: float) -> None:
        draw.rectangle([x0, y0, x0 + pw, y0 + ph], fill=(16, 14, 28), outline=(70, 65, 100))
        mid_y = y0 + ph // 2
        draw.line([(x0, mid_y), (x0 + pw, mid_y)], fill=(45, 42, 70))
        s0, s1 = max(0, int(t_start * sr)), min(y_sfx.size, int(t_end * sr))
        seg = y_sfx[s0:s1]
        if seg.size > pw:
            step = seg.size / float(pw)
            for px in range(pw):
                a = int(px * step)
                b = max(a + 1, int((px + 1) * step))
                chunk = seg[a:b]
                lo = float(np.min(chunk))
                hi = float(np.max(chunk))
                y_hi = mid_y - int(hi * (ph * 0.45))
                y_lo = mid_y - int(lo * (ph * 0.45))
                draw.line([(x0 + px, y_hi), (x0 + px, y_lo)], fill=(90, 225, 255))
        # Overlay event timestamps from events.json
        for ev in events:
            t = float(ev.get("time_sec", -1.0))
            if t_start <= t <= t_end:
                ex = x0 + int(((t - t_start) / (t_end - t_start)) * pw)
                draw.line([(ex, y0), (ex, y0 + 22)], fill=(255, 190, 80), width=1)

    draw_wave_panel(24, 372, 764, 310, 0.0, 8.0)
    draw_wave_panel(812, 372, 764, 310, 13.5, 16.5)

    # Panel 3: RMS loudness & ducking envelope (0-28s)
    draw.text(
        (24, 704),
        f"PANEL 3: RMS ENVELOPE 0-28s (Cyan=MasterMix, Amber=SFX-Only) | intro250ms={intro_250ms_db}dB | preDrop={pre_drop_db}dB -> postDrop={post_drop_db}dB | maxStepP99={mix_step_p99_db}dB",
        fill=(245, 240, 255),
    )
    px0, py0, pw, ph = 24, 730, 1552, 330
    draw.rectangle([px0, py0, px0 + pw, py0 + ph], fill=(16, 14, 28), outline=(70, 65, 100))
    for db in (-60, -45, -30, -15, -6):
        yy = py0 + int(((0.0 - db) / 66.0) * ph)
        draw.line([(px0, yy), (px0 + pw, yy)], fill=(38, 35, 62))
        draw.text((px0 + 6, yy - 12), f"{db} dB", fill=(160, 155, 190))

    def plot_env(env: np.ndarray, color: tuple[int, int, int]) -> None:
        if env.size < 2:
            return
        pts = []
        for idx, val in enumerate(env):
            x = px0 + int((idx / max(1, env.size - 1)) * pw)
            y = py0 + int(np.clip((0.0 - float(val)) / 66.0, 0.0, 1.0) * ph)
            pts.append((x, y))
        draw.line(pts, fill=color, width=2)

    plot_env(sfx_env_db, (255, 175, 70))
    plot_env(mix_env_db, (85, 235, 255))
    canvas.save(out_png)

    metrics = {
        "diagnostic_image": "qa/audio_diag_3panel.png",
        "intro_first_250ms_rms_db": intro_250ms_db,
        "pre_drop_17_19p3s_rms_db": pre_drop_db,
        "post_drop_19p6_23s_rms_db": post_drop_db,
        "drop_lift_db": round(post_drop_db - pre_drop_db, 2),
        "cascade_13p5_16p5s_peak_to_floor_db": cascade_peak_to_floor_db,
        "ducking_step_p99_db": mix_step_p99_db,
        "sfx_only_non_silent": bool(float(np.max(np.abs(y_sfx))) > 0.01) if y_sfx.size else False,
        "master_mix_non_silent": bool(float(np.max(np.abs(y_mix))) > 0.01) if y_mix.size else False,
    }
    (qa_dir / "audio_acoustic_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics, out_png
