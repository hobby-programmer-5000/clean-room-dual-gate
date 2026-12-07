"""Sandboxed tools for T2 Glass Keyboard: file I/O, multimodal image inspection,
headless Idle-priority Blender execution, and Python/FFmpeg pipeline runner.
"""

from __future__ import annotations

import ast
import base64
from dataclasses import dataclass, field
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
from typing import Any

from PIL import Image


def resolve_blender_exe() -> Path:
    """Resolve Blender executable cross-platform (env override -> PATH -> RunPod Linux -> Windows)."""
    env_val = os.environ.get("BLENDER_EXE", "").strip()
    if env_val:
        p = Path(env_val)
        if p.exists():
            return p
    which_val = shutil.which("blender")
    if which_val:
        return Path(which_val)
    candidates = [
        Path("/opt/blender/blender"),
        Path("/workspace/blender/blender"),
        Path("/usr/local/bin/blender"),
        Path(r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"),
    ]
    for cand in candidates:
        if cand.exists():
            return cand
    return Path("/opt/blender/blender") if os.name != "nt" else Path(r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")


def resolve_ffmpeg_bin_dir() -> Path | None:
    """Resolve directory containing ffmpeg/ffprobe cross-platform, or None if already on system PATH."""
    env_val = os.environ.get("FFMPEG_BIN_DIR", "").strip()
    if env_val:
        p = Path(env_val)
        if p.exists():
            return p
    which_val = shutil.which("ffmpeg")
    if which_val:
        return Path(which_val).parent
    win_default = Path(r"C:\ffmpeg\bin")
    if os.name == "nt" and win_default.exists():
        return win_default
    return None


BLENDER_EXE = resolve_blender_exe()
FFMPEG_BIN_DIR = resolve_ffmpeg_bin_dir()

# Windows process priority class flags
IDLE_PRIORITY_CLASS = 0x00000040
BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
CREATE_NO_WINDOW = 0x08000000


def _canonical_path(path: Path) -> Path:
    raw = str(path.resolve())
    if raw.startswith("\\\\?\\UNC\\"):
        raw = "\\\\" + raw[8:]
    elif raw.startswith("\\\\?\\"):
        raw = raw[4:]
    return Path(raw)


class SandboxSecurityError(ValueError):
    """Raised when an agent attempts to escape the project workspace."""


@dataclass
class ExecutionTimingStats:
    """Tracks exact non-AI local compute wall-clock seconds separately from AI API latency."""

    blender_preview_sec: float = 0.0
    blender_final_render_sec: float = 0.0
    python_tool_sec: float = 0.0
    blender_runs: list[dict[str, Any]] = field(default_factory=list)
    python_runs: list[dict[str, Any]] = field(default_factory=list)


def encode_image_for_api(
    img_path: Path,
    max_dim: int = 1024,
    jpeg_quality: int = 86,
) -> tuple[str, str, tuple[int, int]]:
    """Load an image, resize if larger than max_dim, return (base64_str, mime_type, (w, h))."""
    with Image.open(img_path) as im:
        orig_size = im.size
        if im.mode not in ("RGB", "L"):
            im = im.convert("RGB")
        elif im.mode == "L":
            im = im.convert("RGB")
        if max(im.size) > max_dim:
            im.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=jpeg_quality, optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        return b64, "image/jpeg", orig_size


def _count_running_blender_processes() -> list[dict[str, Any]]:
    """Return running blender processes (PID + working set) cross-platform without killing anything."""
    if os.name != "nt":
        if not shutil.which("pgrep"):
            return []
        try:
            out = subprocess.check_output(["pgrep", "-x", "blender"], text=True, timeout=5)
            return [{"pid": int(ln.strip()), "rss_mb": 0.0} for ln in out.splitlines() if ln.strip().isdigit()]
        except Exception:
            return []
    try:
        out = subprocess.check_output(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "Get-Process blender -ErrorAction SilentlyContinue | "
                "ForEach-Object { \"$($_.Id),$($_.WorkingSet64)\" }",
            ],
            text=True,
            timeout=10,
            creationflags=CREATE_NO_WINDOW,
        )
        procs = []
        for line in out.strip().splitlines():
            parts = line.strip().split(",")
            if len(parts) == 2 and parts[0].isdigit():
                procs.append({"pid": int(parts[0]), "rss_mb": round(int(parts[1]) / (1024 * 1024), 1)})
        return procs
    except Exception:
        return []


class GlassKeyboardSandbox:
    """Isolated workspace sandbox with Blender 5.3 headless + Python/FFmpeg + multimodal inspect_image."""

    def __init__(self, root_dir: Path) -> None:
        self._lock = threading.RLock()
        root_dir.mkdir(parents=True, exist_ok=True)
        self.root_dir = _canonical_path(root_dir)
        self.timing = ExecutionTimingStats()
        self.started_pids: list[int] = []

    def _safe_resolve(self, rel_path: str) -> Path:
        if not rel_path or rel_path.strip() == "":
            raise SandboxSecurityError("Path must not be empty.")
        raw = Path(rel_path)
        if raw.is_absolute():
            raise SandboxSecurityError(f"Absolute paths are forbidden in sandbox: {rel_path}")
        resolved = _canonical_path(self.root_dir / raw)
        try:
            resolved.relative_to(self.root_dir)
        except ValueError as exc:
            raise SandboxSecurityError(
                f"Path escape blocked: '{rel_path}' resolves outside workspace."
            ) from exc
        return resolved

    def write_file(self, path: str, content: str) -> str:
        with self._lock:
            target = self._safe_resolve(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            rel = target.relative_to(self.root_dir).as_posix()
            return f"OK: wrote {len(content)} chars ({content.count(chr(10)) + 1} lines) to {rel}"

    def read_file(self, path: str, max_chars: int = 32000) -> str:
        with self._lock:
            target = self._safe_resolve(path)
            if not target.exists() or not target.is_file():
                return f"ERROR: file not found: {path}"
            text = target.read_text(encoding="utf-8", errors="replace")
            if len(text) > max_chars:
                return text[:max_chars] + f"\n... [truncated {len(text) - max_chars} chars]"
            return text

    def list_files(self, prefix: str = "") -> list[str]:
        with self._lock:
            base = self._safe_resolve(prefix) if prefix else self.root_dir
            if not base.exists():
                return []
            results: list[str] = []
            for p in sorted(base.rglob("*")):
                if p.is_file() and "__pycache__" not in p.parts:
                    rel = _canonical_path(p).relative_to(self.root_dir).as_posix()
                    # Summarize large frame sequence folders so we don't blow context with 1680 filenames
                    if rel.startswith("frames/") and rel.endswith(".png"):
                        continue
                    results.append(rel)
            frames_dir = self.root_dir / "frames"
            if frames_dir.exists():
                pngs = list(frames_dir.glob("*.png"))
                if pngs:
                    results.append(f"frames/ ({len(pngs)} PNG frames rendered)")
            return results

    def check_syntax(self) -> dict[str, str]:
        errors: dict[str, str] = {}
        for rel in self.list_files():
            if not rel.endswith(".py"):
                continue
            full = self.root_dir / rel
            try:
                ast.parse(full.read_text(encoding="utf-8"), filename=rel)
            except SyntaxError as exc:
                errors[rel] = f"Line {exc.lineno}: {exc.msg}"
        return errors

    def _build_env(self) -> dict[str, str]:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(self.root_dir)
        env["PYTHONIOENCODING"] = "utf-8"
        ffmpeg_dir = resolve_ffmpeg_bin_dir()
        if ffmpeg_dir and ffmpeg_dir.exists():
            ffmpeg_str = str(ffmpeg_dir)
            if ffmpeg_str not in env.get("PATH", ""):
                env["PATH"] = ffmpeg_str + os.pathsep + env.get("PATH", "")
        return env

    def run_blender_script(
        self,
        script_path: str,
        args: list[str] | None = None,
        timeout_sec: int = 600,
        is_final_render: bool = False,
    ) -> tuple[str, bool]:
        """Run a headless Blender 5.3 script at Idle priority with concurrency safety checks."""
        blender_exe = resolve_blender_exe()
        if not blender_exe.exists():
            return f"ERROR: Blender executable not found at {blender_exe}", True
        target = self._safe_resolve(script_path)
        if not target.exists():
            return f"ERROR: Blender script not found: {script_path}", True

        # Wait cleanly if another heavy blender is running before launching a render
        wait_deadline = time.perf_counter() + 600
        while True:
            running = _count_running_blender_processes()
            limit = 0 if is_final_render else 1
            if len(running) <= limit:
                break
            if time.perf_counter() > wait_deadline:
                return f"ERROR: Existing blender processes did not clear in time: {running}", True
            time.sleep(3.0)

        cmd = [str(blender_exe), "-b", "--python-exit-code", "1", "--python", str(target)]
        if args:
            cmd.append("--")
            cmd.extend(str(a) for a in args)

        popen_kwargs: dict[str, Any] = {
            "cwd": str(self.root_dir),
            "env": self._build_env(),
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
        }
        if os.name == "nt":
            popen_kwargs["creationflags"] = IDLE_PRIORITY_CLASS | CREATE_NO_WINDOW
        t0 = time.perf_counter()
        try:
            proc = subprocess.Popen(cmd, **popen_kwargs)
            self.started_pids.append(proc.pid)
            stdout, stderr = proc.communicate(timeout=timeout_sec)
            dt = time.perf_counter() - t0
            rc = proc.returncode
        except subprocess.TimeoutExpired:
            # Only kill exact PID we started
            proc.kill()
            stdout, stderr = proc.communicate()
            dt = time.perf_counter() - t0
            self.timing.blender_runs.append(
                {"script": script_path, "args": args or [], "sec": round(dt, 2), "exit_code": -1, "final": is_final_render}
            )
            return f"ERROR: Blender timed out after {timeout_sec}s (PID {proc.pid} terminated).\nSTDERR:\n{stderr[-3000:]}", True

        if is_final_render:
            self.timing.blender_final_render_sec += dt
        else:
            self.timing.blender_preview_sec += dt
        self.timing.blender_runs.append(
            {"script": script_path, "args": args or [], "sec": round(dt, 2), "exit_code": rc, "final": is_final_render}
        )

        # Keep concise tail so Cycles sample progress lines don't blow LLM context
        filtered_out = [
            ln for ln in stdout.splitlines()
            if not ln.startswith("Fra:") or "Saved:" in ln or "Time:" in ln or "Error" in ln
        ]
        out_tail = "\n".join(filtered_out[-80:])[-6000:]
        err_tail = stderr[-3000:]
        status = f"PASS (exit=0, {dt:.1f}s)" if rc == 0 else f"FAIL (exit={rc}, {dt:.1f}s)"
        return f"BLENDER {status}\nSTDOUT:\n{out_tail}\nSTDERR:\n{err_tail}", rc != 0

    def run_python_script(
        self,
        script_path: str,
        args: list[str] | None = None,
        timeout_sec: int = 300,
    ) -> tuple[str, bool]:
        """Run a Python script inside workspace with Idle priority and ffmpeg/ffprobe on PATH."""
        target = self._safe_resolve(script_path)
        if not target.exists():
            return f"ERROR: Python script not found: {script_path}", True

        cmd = [sys.executable, str(target)] + [str(a) for a in (args or [])]
        popen_kwargs: dict[str, Any] = {
            "cwd": str(self.root_dir),
            "env": self._build_env(),
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
        }
        if os.name == "nt":
            popen_kwargs["creationflags"] = BELOW_NORMAL_PRIORITY_CLASS | CREATE_NO_WINDOW
        t0 = time.perf_counter()
        try:
            proc = subprocess.Popen(cmd, **popen_kwargs)
            self.started_pids.append(proc.pid)
            stdout, stderr = proc.communicate(timeout=timeout_sec)
            dt = time.perf_counter() - t0
            rc = proc.returncode
        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate()
            dt = time.perf_counter() - t0
            return f"ERROR: Python script timed out after {timeout_sec}s (PID {proc.pid} terminated).\nSTDERR:\n{stderr[-3000:]}", True

        self.timing.python_tool_sec += dt
        self.timing.python_runs.append(
            {"script": script_path, "args": args or [], "sec": round(dt, 2), "exit_code": rc}
        )
        status = f"PASS (exit=0, {dt:.1f}s)" if rc == 0 else f"FAIL (exit={rc}, {dt:.1f}s)"
        return f"PYTHON {status}\nSTDOUT:\n{stdout[-6000:]}\nSTDERR:\n{stderr[-3000:]}", rc != 0

    def inspect_image(self, path: str, max_dim: int = 1024) -> tuple[Any, bool]:
        """Return multimodal content blocks (text + base64 JPEG) for visual inspection."""
        try:
            target = self._safe_resolve(path)
            if not target.exists() or not target.is_file():
                return f"ERROR: image file not found: {path}", True
            b64, mime, (w, h) = encode_image_for_api(target, max_dim=max_dim)
            return [
                {"type": "text", "text": f"Loaded image `{path}` (original {w}x{h} px, {target.stat().st_size:,} bytes)."},
                {"type": "image", "data": b64, "mime_type": mime},
            ], False
        except Exception as exc:
            return f"ERROR inspecting image `{path}`: {type(exc).__name__}: {exc}", True

    def tool_declarations(self, allow_write: bool = True) -> list[dict[str, Any]]:
        tools: list[dict[str, Any]] = [
            {
                "type": "function",
                "name": "list_files",
                "description": "List all files currently in the glass-keyboard workspace (summarizing frames/ count).",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "prefix": {"type": "string", "description": "Optional relative subdirectory prefix."},
                    },
                },
            },
            {
                "type": "function",
                "name": "read_file",
                "description": "Read a text/code/JSON file from the workspace using a relative path.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Relative file path."},
                    },
                    "required": ["path"],
                },
            },
            {
                "type": "function",
                "name": "check_syntax",
                "description": "AST-check all Python files in the workspace for syntax errors.",
                "parameters": {"type": "object", "properties": {}},
            },
            {
                "type": "function",
                "name": "inspect_image",
                "description": (
                    "Visually inspect a rendered PNG/JPG image in the workspace (e.g., studio A/B stills, "
                    "shot preview frames, contact sheet, corner watermark crops, or audio spectrogram)."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Relative path to the PNG/JPG image."},
                        "max_dim": {
                            "type": "integer",
                            "description": "Optional max pixel dimension (default 1024; use 1280 for fine detail).",
                        },
                    },
                    "required": ["path"],
                },
            },
        ]
        if allow_write:
            tools.extend(
                [
                    {
                        "type": "function",
                        "name": "write_file",
                        "description": "Create or overwrite a Python/text/JSON file in the workspace.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "path": {"type": "string", "description": "Relative file path."},
                                "content": {"type": "string", "description": "Complete file contents."},
                            },
                            "required": ["path", "content"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "run_blender_script",
                        "description": (
                            "Execute a Python script inside headless Blender 5.3 (-b, Idle priority, Cycles OptiX GPU). "
                            "Use for building .blend files, rendering 3-background A/B stills, and low-sample shot previews. "
                            "Do NOT launch the 1680-frame final render here; the orchestrator runs the final render after L1 Judge PASS."
                        ),
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "script_path": {"type": "string", "description": "Relative path to the Blender Python script."},
                                "args": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                    "description": "CLI arguments passed after '--' to the script.",
                                },
                                "timeout_sec": {
                                    "type": "integer",
                                    "description": "Timeout in seconds (default 600).",
                                },
                            },
                            "required": ["script_path"],
                        },
                    },
                    {
                        "type": "function",
                        "name": "run_python_script",
                        "description": (
                            "Execute a standard Python 3.14 script in the workspace (with numpy, scipy, PIL, and ffmpeg/ffprobe on PATH). "
                            "Use for audio download/synthesis/mixing, spectrogram generation, LUFS checks, contact sheets, and unit tests."
                        ),
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "script_path": {"type": "string", "description": "Relative path to the Python script."},
                                "args": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                    "description": "CLI arguments.",
                                },
                                "timeout_sec": {
                                    "type": "integer",
                                    "description": "Timeout in seconds (default 300).",
                                },
                            },
                            "required": ["script_path"],
                        },
                    },
                ]
            )
        return tools

    def dispatch_tool(
        self,
        name: str,
        arguments: dict[str, Any],
        allow_write: bool = True,
    ) -> tuple[Any, bool]:
        try:
            if name == "list_files":
                files = self.list_files(str(arguments.get("prefix", "")))
                return ("\n".join(files) or "(empty workspace)"), False
            if name == "read_file":
                return self.read_file(str(arguments.get("path", ""))), False
            if name == "check_syntax":
                errs = self.check_syntax()
                if not errs:
                    return "OK: 0 syntax errors across all Python files.", False
                return "SYNTAX ERRORS:\n" + "\n".join(f"- {k}: {v}" for k, v in errs.items()), True
            if name == "inspect_image":
                return self.inspect_image(
                    str(arguments.get("path", "")),
                    max_dim=int(arguments.get("max_dim", 1024) or 1024),
                )
            if not allow_write:
                return f"ERROR: tool '{name}' is disabled in Clean-Room read-only audit mode.", True
            if name == "write_file":
                return self.write_file(
                    str(arguments.get("path", "")),
                    str(arguments.get("content", "")),
                ), False
            if name == "run_blender_script":
                return self.run_blender_script(
                    script_path=str(arguments.get("script_path", "")),
                    args=arguments.get("args") or [],
                    timeout_sec=int(arguments.get("timeout_sec", 600) or 600),
                    is_final_render=False,
                )
            if name == "run_python_script":
                return self.run_python_script(
                    script_path=str(arguments.get("script_path", "")),
                    args=arguments.get("args") or [],
                    timeout_sec=int(arguments.get("timeout_sec", 300) or 300),
                )
            return f"ERROR: unknown tool '{name}'", True
        except SandboxSecurityError as exc:
            return f"SECURITY ERROR: {exc}", True
        except Exception as exc:
            return f"TOOL ERROR: {type(exc).__name__}: {exc}", True
