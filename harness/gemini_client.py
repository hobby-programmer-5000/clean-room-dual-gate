"""Multimodal Gemini 4 Interactions API client with exact Decimal cost accounting,
Clean-Room isolation enforcement, cache-preserving submit_structured_report, and
background=True polling for gemini-4-carbon.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal, ROUND_HALF_UP
import base64
import json
from pathlib import Path
import time
from typing import Any, Literal, TypeVar
import uuid

from pydantic import BaseModel

from .sandbox import GlassKeyboardSandbox, encode_image_for_api

TModel = TypeVar("TModel", bound=BaseModel)

ONE_MILLION = Decimal("1000000")
USD_QUANT = Decimal("0.000001")

# Official Paid Tier Gemini 4 pricing per 1M tokens (effective Dec 1, 2026)
MODEL_PRICING: dict[str, dict[str, Decimal]] = {
    "gemini-4-carbon": {
        "input": Decimal("4.00"),
        "cached_input": Decimal("0.20"),
        "output": Decimal("20.00"),
    },
    "gemini-4-neon": {
        "input": Decimal("3.00"),
        "cached_input": Decimal("0.15"),
        "output": Decimal("15.00"),
    },
    "gemini-4-hydrogen": {
        "input": Decimal("1.50"),
        "cached_input": Decimal("0.075"),
        "output": Decimal("7.50"),
    },
}


class BudgetExceededError(RuntimeError):
    """Raised when cumulative Gemini 4 API spend exceeds the hard USD cap."""


class BudgetTracker:
    def __init__(self, max_budget_usd: Decimal) -> None:
        self.max_budget_usd = max_budget_usd
        self.spent_usd = Decimal("0.000000")

    def add(self, cost_usd: Decimal) -> None:
        self.spent_usd += cost_usd
        if self.spent_usd > self.max_budget_usd:
            raise BudgetExceededError(
                f"Cumulative API spend ${self.spent_usd} exceeded hard cap ${self.max_budget_usd}."
            )


def compute_call_cost_usd(
    model_id: str,
    total_input_tokens: int,
    total_cached_tokens: int,
    total_output_tokens: int,
    total_thought_tokens: int,
) -> Decimal:
    p = MODEL_PRICING[model_id]
    cached_in = max(0, int(total_cached_tokens))
    non_cached_in = max(0, int(total_input_tokens) - cached_in)
    billed_out = max(0, int(total_output_tokens)) + max(0, int(total_thought_tokens))
    total = (
        (Decimal(non_cached_in) * p["input"]) / ONE_MILLION
        + (Decimal(cached_in) * p["cached_input"]) / ONE_MILLION
        + (Decimal(billed_out) * p["output"]) / ONE_MILLION
    )
    return total.quantize(USD_QUANT, rounding=ROUND_HALF_UP)


@dataclass
class CallTelemetry:
    timestamp_iso: str
    stage: str
    iteration: int
    role: Literal["blueprint_architect", "atomic_worker", "assembly_worker", "worker", "clean_room_judge"]
    model_id: str
    thinking_level: str
    session_id: str
    isolated_session: bool
    previous_interaction_id: str | None
    api_latency_sec: float
    tool_exec_sec: float
    total_input_tokens: int
    total_cached_tokens: int
    total_output_tokens: int
    total_thought_tokens: int
    total_tokens: int
    cost_usd: str
    tool_calls: int
    tool_names: list[str]


def _inline_json_schema_refs(schema: dict[str, Any]) -> dict[str, Any]:
    defs = schema.get("$defs") or {}

    def _resolve(node: Any) -> Any:
        if isinstance(node, dict):
            if "$ref" in node and isinstance(node["$ref"], str):
                ref_name = node["$ref"].split("/")[-1]
                if ref_name in defs:
                    merged = dict(defs[ref_name])
                    for k, v in node.items():
                        if k != "$ref":
                            merged[k] = v
                    return _resolve(merged)
            if "anyOf" in node and isinstance(node["anyOf"], list):
                non_null = [x for x in node["anyOf"] if not (isinstance(x, dict) and x.get("type") == "null")]
                if len(non_null) == 1 and isinstance(non_null[0], dict):
                    merged = dict(non_null[0])
                    for k, v in node.items():
                        if k not in ("anyOf", "default", "title"):
                            merged[k] = v
                    return _resolve(merged)
            return {k: _resolve(v) for k, v in node.items() if k not in ("$defs", "title", "default")}
        if isinstance(node, list):
            return [_resolve(item) for item in node]
        return node

    resolved = _resolve(schema)
    assert isinstance(resolved, dict)
    return resolved


def _submit_tool_declaration(response_schema: type[BaseModel]) -> dict[str, Any]:
    return {
        "type": "function",
        "name": "submit_structured_report",
        "description": (
            f"Submit the final validated {response_schema.__name__} object and conclude this stage. "
            "Call this tool as your final action once all required work and inspections are complete."
        ),
        "parameters": _inline_json_schema_refs(response_schema.model_json_schema()),
    }


def _extract_interaction_text(interaction: Any) -> str:
    text = getattr(interaction, "output_text", None)
    steps = getattr(interaction, "steps", None) or []
    parts: list[str] = []
    for step in steps:
        if getattr(step, "type", None) == "model_output":
            for part in getattr(step, "content", None) or []:
                pt = getattr(part, "text", None)
                if pt:
                    parts.append(pt)
    if parts:
        return "\n".join(parts)
    return text or ""


def _parse_json_model(raw_text: str, schema: type[TModel]) -> TModel:
    txt = raw_text.strip()
    if txt.startswith("```"):
        lines = txt.splitlines()
        txt = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:]).strip()
    start = txt.find("{")
    end = txt.rfind("}")
    if start != -1 and end != -1 and end > start:
        txt = txt[start : end + 1]
    return schema.model_validate_json(txt)


class MultimodalGeminiT2Client:
    """Live Gemini 4 Interactions API client supporting multimodal image inspection & JSONL telemetry."""

    def __init__(
        self,
        budget_tracker: BudgetTracker,
        telemetry_jsonl_path: Path,
        max_output_tokens: int = 65536,
        background_models: tuple[str, ...] = ("gemini-4-carbon",),
    ) -> None:
        from google import genai

        self._client = genai.Client()
        self.budget = budget_tracker
        self.telemetry_path = telemetry_jsonl_path
        self.telemetry_path.parent.mkdir(parents=True, exist_ok=True)
        self.max_output_tokens = max_output_tokens
        self.background_models = background_models
        self.all_calls: list[CallTelemetry] = []

    def _log_call(self, rec: CallTelemetry) -> None:
        self.all_calls.append(rec)
        with self.telemetry_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(asdict(rec), ensure_ascii=False) + "\n")

    def _poll_background(self, interaction: Any, max_wait_sec: float = 900.0) -> Any:
        deadline = time.perf_counter() + max_wait_sec
        sleep_sec = 2.0
        iid = getattr(interaction, "id", None)
        while getattr(interaction, "status", None) == "in_progress":
            if time.perf_counter() > deadline:
                raise TimeoutError(f"Background interaction {iid} timed out after {max_wait_sec:.0f}s.")
            time.sleep(sleep_sec)
            sleep_sec = min(5.0, sleep_sec + 0.5)
            last_exc: Exception | None = None
            for attempt in range(3):
                try:
                    interaction = self._client.interactions.get(id=iid, timeout=60.0)
                    last_exc = None
                    break
                except Exception as exc:
                    last_exc = exc
                    if attempt < 2:
                        time.sleep(2.0 * (2 ** attempt))
            if last_exc is not None:
                raise last_exc
        if getattr(interaction, "status", None) == "failed":
            detail = getattr(interaction, "errors", None) or getattr(interaction, "error", None)
            raise RuntimeError(f"Background interaction {iid} failed: {detail}")
        return interaction

    def _create_with_retry(self, **kwargs: Any) -> Any:
        use_bg = str(kwargs.get("model", "")) in self.background_models
        last_exc: Exception | None = None
        for attempt in range(4):
            try:
                if use_bg:
                    inter = self._client.interactions.create(timeout=120.0, background=True, **kwargs)
                    return self._poll_background(inter)
                return self._client.interactions.create(timeout=360.0, **kwargs)
            except Exception as exc:
                last_exc = exc
                msg = str(exc).lower()
                retryable = any(
                    tok in msg
                    for tok in (
                        "429", "503", "500", "504", "timeout", "temporarily",
                        "unavailable", "rate", "background interaction",
                        "problem processing your request",
                    )
                )
                if not retryable or attempt >= 3:
                    raise
                delay = 2.0 * (2 ** attempt)
                print(
                    f"  [RETRY] attempt {attempt + 1} ({type(exc).__name__}: {str(exc)[:140]}), wait {delay:.0f}s",
                    flush=True,
                )
                time.sleep(delay)
        assert last_exc is not None
        raise last_exc

    def run_stage(
        self,
        *,
        model_id: str,
        role: Literal["blueprint_architect", "atomic_worker", "assembly_worker", "worker", "clean_room_judge"],
        stage: str,
        iteration: int,
        system_instruction: str,
        prompt_text: str,
        sandbox: GlassKeyboardSandbox,
        response_schema: type[TModel],
        attached_images: list[tuple[str, Path]] | None = None,
        attached_audio: list[tuple[str, Path]] | None = None,
        thinking_level: str = "medium",
        allow_write: bool = True,
        isolated_session: bool = False,
        previous_interaction_id: str | None = None,
        session_id: str | None = None,
        max_tool_turns: int = 28,
    ) -> tuple[TModel, str, str, list[CallTelemetry]]:
        """Run one multimodal T2 stage (Worker or Clean-Room Judge) and return validated report."""
        if isolated_session and previous_interaction_id is not None:
            raise ValueError("Clean-Room violation: isolated_session=True forbids previous_interaction_id.")
        if model_id == "gemini-4-carbon" and thinking_level == "xhigh":
            raise ValueError("gemini-4-carbon does not support thinking_level='xhigh'.")

        sid = f"clean_{uuid.uuid4().hex[:8]}" if isolated_session else (session_id or f"work_{uuid.uuid4().hex[:8]}")
        tools = [*sandbox.tool_declarations(allow_write=allow_write), _submit_tool_declaration(response_schema)]
        effective_system = (
            f"{system_instruction}\n\n"
            f"COMPLETION PROTOCOL: When all work/audits are complete, conclude by calling "
            f"`submit_structured_report` with valid `{response_schema.__name__}` arguments."
        )
        gen_cfg = {
            "thinking_level": thinking_level,
            "max_output_tokens": self.max_output_tokens,
        }

        # Build initial multimodal input if images and/or audio are attached upfront
        if attached_images or attached_audio:
            blocks: list[dict[str, Any]] = [{"type": "text", "text": prompt_text}]
            for label, img_path in (attached_images or []):
                if img_path.exists():
                    img_max_dim = 1600 if "1to1" in label.lower() or "sizzle" in label.lower() else 1024
                    b64, mime, (w, h) = encode_image_for_api(img_path, max_dim=img_max_dim)
                    blocks.append({"type": "text", "text": f"[ATTACHED IMAGE: {label} ({w}x{h})]"})
                    blocks.append({"type": "image", "data": b64, "mime_type": mime})
            audio_mime_map = {
                ".mp3": "audio/mp3",
                ".wav": "audio/wav",
                ".m4a": "audio/m4a",
                ".aac": "audio/aac",
                ".ogg": "audio/ogg",
                ".flac": "audio/flac",
            }
            for label, aud_path in (attached_audio or []):
                if aud_path.exists():
                    raw_bytes = aud_path.read_bytes()
                    aud_b64 = base64.b64encode(raw_bytes).decode("utf-8")
                    aud_mime = audio_mime_map.get(aud_path.suffix.lower(), "audio/mp3")
                    blocks.append({"type": "text", "text": f"[ATTACHED AUDIO: {label} ({aud_path.name}, {len(raw_bytes) // 1024} KB)]"})
                    blocks.append({"type": "audio", "data": aud_b64, "mime_type": aud_mime})
            current_input: Any = blocks
        else:
            current_input = prompt_text

        prev_id = None if isolated_session else previous_interaction_id
        last_completed_id = prev_id
        stage_calls: list[CallTelemetry] = []
        submitted_model: TModel | None = None
        last_interaction: Any = None

        for turn in range(max_tool_turns + 1):
            t_api0 = time.perf_counter()
            kwargs: dict[str, Any] = {
                "model": model_id,
                "input": current_input,
                "system_instruction": effective_system,
                "generation_config": gen_cfg,
                "tools": tools,
            }
            if prev_id is not None:
                kwargs["previous_interaction_id"] = prev_id

            interaction = self._create_with_retry(**kwargs)
            api_dt = time.perf_counter() - t_api0
            last_interaction = interaction

            usage = getattr(interaction, "usage", None)
            in_tok = int(getattr(usage, "total_input_tokens", 0) or 0)
            cached_tok = int(getattr(usage, "total_cached_tokens", 0) or 0)
            out_tok = int(getattr(usage, "total_output_tokens", 0) or 0)
            thought_tok = int(getattr(usage, "total_thought_tokens", 0) or 0)
            total_tok = int(getattr(usage, "total_tokens", 0) or (in_tok + out_tok + thought_tok))
            cost = compute_call_cost_usd(model_id, in_tok, cached_tok, out_tok, thought_tok)
            self.budget.add(cost)

            func_calls = [
                step for step in (getattr(interaction, "steps", None) or [])
                if getattr(step, "type", None) == "function_call"
            ]
            tool_names = [str(getattr(fc, "name", "")) for fc in func_calls]

            status = getattr(interaction, "status", None)
            new_id = getattr(interaction, "id", None)
            if status != "incomplete":
                prev_id = new_id
                last_completed_id = new_id
            else:
                prev_id = last_completed_id
                print(f"  [WARN] {stage}#t{turn} incomplete; keeping last completed id.", flush=True)

            t_tool0 = time.perf_counter()
            tool_results: list[dict[str, Any]] = []
            for fc in func_calls:
                fc_name = str(getattr(fc, "name", ""))
                args = getattr(fc, "arguments", None) or {}
                if isinstance(args, str):
                    args = json.loads(args)
                if fc_name == "submit_structured_report":
                    try:
                        submitted_model = response_schema.model_validate(dict(args))
                        tool_results.append(
                            {
                                "type": "function_result",
                                "call_id": str(getattr(fc, "id", "")),
                                "name": fc_name,
                                "result": "ACCEPTED",
                                "is_error": False,
                            }
                        )
                    except Exception as exc:
                        tool_results.append(
                            {
                                "type": "function_result",
                                "call_id": str(getattr(fc, "id", "")),
                                "name": fc_name,
                                "result": f"SCHEMA VALIDATION ERROR: {exc}. Fix fields and call submit_structured_report again.",
                                "is_error": True,
                            }
                        )
                else:
                    res_val, is_err = sandbox.dispatch_tool(
                        name=fc_name,
                        arguments=dict(args),
                        allow_write=allow_write,
                    )
                    tool_results.append(
                        {
                            "type": "function_result",
                            "call_id": str(getattr(fc, "id", "")),
                            "name": fc_name,
                            "result": res_val,
                            "is_error": is_err,
                        }
                    )
            tool_dt = time.perf_counter() - t_tool0

            rec = CallTelemetry(
                timestamp_iso=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                stage=f"{stage}#t{turn}" if turn > 0 else stage,
                iteration=iteration,
                role=role,
                model_id=model_id,
                thinking_level=thinking_level,
                session_id=sid,
                isolated_session=isolated_session,
                previous_interaction_id=prev_id,
                api_latency_sec=round(api_dt, 3),
                tool_exec_sec=round(tool_dt, 3),
                total_input_tokens=in_tok,
                total_cached_tokens=cached_tok,
                total_output_tokens=out_tok,
                total_thought_tokens=thought_tok,
                total_tokens=total_tok,
                cost_usd=str(cost),
                tool_calls=len(func_calls),
                tool_names=tool_names,
            )
            self._log_call(rec)
            stage_calls.append(rec)
            print(
                f"  [API] {rec.stage} | {model_id}({thinking_level}) | api={api_dt:.1f}s tool={tool_dt:.1f}s | "
                f"in={in_tok}(cache={cached_tok}) out={out_tok}+th={thought_tok} | "
                f"tools={tool_names} | ${cost:.4f} (cum=${self.budget.spent_usd:.4f}/${self.budget.max_budget_usd})",
                flush=True,
            )

            if submitted_model is not None:
                break
            if not func_calls:
                # Model stopped without calling submit_structured_report; try parsing text or request final submit
                raw = _extract_interaction_text(last_interaction)
                try:
                    submitted_model = _parse_json_model(raw, response_schema)
                    break
                except Exception:
                    if turn >= max_tool_turns:
                        break
                    current_input = (
                        "Call `submit_structured_report` now with the required structured report fields."
                    )
                    continue
            if turn >= max_tool_turns:
                break
            current_input = tool_results

        if submitted_model is None:
            # Final clean submit call: NEVER mix `function_result` and `text` in one input list (SDK union rule!)
            t_api0 = time.perf_counter()
            submit_only_tools = [_submit_tool_declaration(response_schema)]
            if func_calls and tool_results:
                fb_results = [dict(item) for item in tool_results]
                last_r = fb_results[-1]
                nudge = "\n\n[SYSTEM: Tool turn limit reached. Call `submit_structured_report` immediately now with valid fields.]"
                if isinstance(last_r.get("result"), str):
                    last_r["result"] = last_r["result"] + nudge
                elif isinstance(last_r.get("result"), list):
                    last_r["result"] = [*last_r["result"], {"type": "text", "text": nudge}]
                fb_input: Any = fb_results
            else:
                fb_input = "Tool turn limit reached. Call `submit_structured_report` immediately now with valid fields summarizing your completed work."
            fin = self._create_with_retry(
                model=model_id,
                input=fb_input,
                system_instruction=effective_system,
                generation_config=gen_cfg,
                tools=submit_only_tools,
                previous_interaction_id=prev_id,
            )
            api_dt = time.perf_counter() - t_api0
            usage = getattr(fin, "usage", None)
            in_tok = int(getattr(usage, "total_input_tokens", 0) or 0)
            cached_tok = int(getattr(usage, "total_cached_tokens", 0) or 0)
            out_tok = int(getattr(usage, "total_output_tokens", 0) or 0)
            thought_tok = int(getattr(usage, "total_thought_tokens", 0) or 0)
            total_tok = int(getattr(usage, "total_tokens", 0) or (in_tok + out_tok + thought_tok))
            cost = compute_call_cost_usd(model_id, in_tok, cached_tok, out_tok, thought_tok)
            self.budget.add(cost)
            fb_calls = [
                step for step in (getattr(fin, "steps", None) or [])
                if getattr(step, "type", None) == "function_call"
                and getattr(step, "name", None) == "submit_structured_report"
            ]
            if fb_calls:
                args = getattr(fb_calls[0], "arguments", None) or {}
                if isinstance(args, str):
                    args = json.loads(args)
                submitted_model = response_schema.model_validate(dict(args))
            else:
                submitted_model = _parse_json_model(_extract_interaction_text(fin), response_schema)
            prev_id = getattr(fin, "id", prev_id)
            rec = CallTelemetry(
                timestamp_iso=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                stage=f"{stage}#submit_fallback",
                iteration=iteration,
                role=role,
                model_id=model_id,
                thinking_level=thinking_level,
                session_id=sid,
                isolated_session=isolated_session,
                previous_interaction_id=prev_id,
                api_latency_sec=round(api_dt, 3),
                tool_exec_sec=0.0,
                total_input_tokens=in_tok,
                total_cached_tokens=cached_tok,
                total_output_tokens=out_tok,
                total_thought_tokens=thought_tok,
                total_tokens=total_tok,
                cost_usd=str(cost),
                tool_calls=len(fb_calls),
                tool_names=["submit_structured_report"] if fb_calls else [],
            )
            self._log_call(rec)
            stage_calls.append(rec)

        return submitted_model, sid, str(prev_id or ""), stage_calls
