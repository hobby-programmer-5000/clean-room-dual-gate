"""Model-Agnostic Anthropic Messages API client for the 4-Phase V-Model & Clean-Room Dual-Gate pipeline.

Key features:
- Drop-in `run_stage(...)` interface compatible with `MultimodalGeminiT2Client`.
- Exact Decimal cost accounting for Claude 5.5 / 5.2 pricing including:
  * Opus 5.5 ($4/$20, cache read 0.05x = $0.20, 5m write $5.00, 1h write $8.00)
  * Sonnet 5.5 ($2/$10, cache read 0.05x = $0.10, 5m write $2.50, 1h write $4.00)
  * Haiku 5.5 dual-tier at 100K prompt tokens (<=100K: $0.10/$0.50; >100K: $0.50/$2.50)
  * Fable 5.2 ($8/$40, cache read 0.05x = $0.40, 5m write $10.00, 1h write $16.00)
- Claude 5.x Adaptive Thinking via `output_config={"effort": ...}` (never passes deprecated
  `thinking.budget_tokens`, `temperature`, or forced `tool_choice` that conflict with adaptive thinking).
- Always streams via `client.messages.stream(...).get_final_message()` to avoid non-streaming timeouts.
- Preserves raw assistant content blocks (`thinking`, `redacted_thinking`, `signature`, `tool_use`, `text`)
  across multi-turn tool loops and persists multi-turn worker histories cleanly on disk with automatic
  Clean-Room isolation enforcement (`isolated_session=True` forbids history and write tools).
- Explicit Prompt Caching (`cache_control: {"type": "ephemeral", "ttl": "1h"|"5m"}`) with strictly
  <=3 active breakpoints (tools tail, system prompt, and moving latest user message frontier).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal, ROUND_HALF_UP
import copy
import json
from pathlib import Path
import time
from typing import Any, Literal, TypeVar
import uuid

from pydantic import BaseModel

from .gemini_client import BudgetExceededError, BudgetTracker, _inline_json_schema_refs, _parse_json_model
from .sandbox import GlassKeyboardSandbox, encode_image_for_api

TModel = TypeVar("TModel", bound=BaseModel)

ONE_MILLION = Decimal("1000000")
USD_QUANT = Decimal("0.000001")

# Official Anthropic Claude 5.x API pricing per 1M tokens (Dec 2026)
CLAUDE_PRICING: dict[str, dict[str, Decimal]] = {
    "claude-opus-5-5": {
        "input": Decimal("4.00"),
        "output": Decimal("20.00"),
        "cache_read": Decimal("0.20"),
        "cache_write_5m": Decimal("5.00"),
        "cache_write_1h": Decimal("8.00"),
    },
    "claude-sonnet-5-5": {
        "input": Decimal("2.00"),
        "output": Decimal("10.00"),
        "cache_read": Decimal("0.10"),
        "cache_write_5m": Decimal("2.50"),
        "cache_write_1h": Decimal("4.00"),
    },
    "claude-haiku-5-5": {
        # Prompts <= 100K total input tokens
        "input": Decimal("0.10"),
        "output": Decimal("0.50"),
        "cache_read": Decimal("0.01"),
        "cache_write_5m": Decimal("0.125"),
        "cache_write_1h": Decimal("0.20"),
        # Prompts > 100K total input tokens
        "input_long": Decimal("0.50"),
        "output_long": Decimal("2.50"),
        "cache_read_long": Decimal("0.05"),
        "cache_write_5m_long": Decimal("0.625"),
        "cache_write_1h_long": Decimal("1.00"),
        "long_threshold": Decimal("100000"),
    },
    "claude-fable-5-2": {
        "input": Decimal("8.00"),
        "output": Decimal("40.00"),
        "cache_read": Decimal("0.40"),
        "cache_write_5m": Decimal("10.00"),
        "cache_write_1h": Decimal("16.00"),
    },
}


def compute_claude_call_cost_usd(
    model_id: str,
    input_tokens: int,
    cache_read_tokens: int,
    cache_write_5m_tokens: int,
    cache_write_1h_tokens: int,
    output_tokens: int,
) -> Decimal:
    p = CLAUDE_PRICING[model_id]
    inp = max(0, int(input_tokens))
    cread = max(0, int(cache_read_tokens))
    cw5 = max(0, int(cache_write_5m_tokens))
    cw1h = max(0, int(cache_write_1h_tokens))
    out = max(0, int(output_tokens))

    total_prompt = inp + cread + cw5 + cw1h
    use_long = "long_threshold" in p and total_prompt > int(p["long_threshold"])
    sfx = "_long" if use_long else ""

    total = (
        (Decimal(inp) * p[f"input{sfx}"]) / ONE_MILLION
        + (Decimal(cread) * p[f"cache_read{sfx}"]) / ONE_MILLION
        + (Decimal(cw5) * p[f"cache_write_5m{sfx}"]) / ONE_MILLION
        + (Decimal(cw1h) * p[f"cache_write_1h{sfx}"]) / ONE_MILLION
        + (Decimal(out) * p[f"output{sfx}"]) / ONE_MILLION
    )
    return total.quantize(USD_QUANT, rounding=ROUND_HALF_UP)


@dataclass
class ClaudeCallTelemetry:
    timestamp_iso: str
    provider: str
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
    cache_write_5m_tokens: int
    cache_write_1h_tokens: int
    uncached_input_tokens: int
    total_output_tokens: int
    total_thought_tokens: int
    total_tokens: int
    cost_usd: str
    tool_calls: int
    tool_names: list[str]
    stop_reason: str


def _map_effort(thinking_level: str) -> str:
    lvl = (thinking_level or "medium").strip().lower()
    if lvl in ("low", "medium", "high", "max"):
        return lvl
    if lvl == "xhigh":
        return "max"
    return "medium"


def _to_anthropic_tool(decl: dict[str, Any]) -> dict[str, Any]:
    """Convert provider-neutral tool declaration into Anthropic Messages API tool schema."""
    schema = decl.get("input_schema") or decl.get("parameters") or {"type": "object", "properties": {}}
    return {
        "name": decl["name"],
        "description": decl.get("description", ""),
        "input_schema": _inline_json_schema_refs(schema),
    }


def _submit_tool_anthropic(response_schema: type[BaseModel]) -> dict[str, Any]:
    return {
        "name": "submit_structured_report",
        "description": (
            f"Submit the final validated {response_schema.__name__} object and conclude this stage. "
            "Call this tool as your final action once all required work and inspections are complete."
        ),
        "input_schema": _inline_json_schema_refs(response_schema.model_json_schema()),
    }


def _convert_sandbox_result_to_blocks(res: Any) -> str | list[dict[str, Any]]:
    """Convert sandbox tool return value (string or multimodal list) to Anthropic tool_result content."""
    if isinstance(res, str):
        return res
    if isinstance(res, list):
        blocks: list[dict[str, Any]] = []
        for item in res:
            if not isinstance(item, dict):
                blocks.append({"type": "text", "text": str(item)})
                continue
            itype = item.get("type")
            if itype == "text":
                blocks.append({"type": "text", "text": str(item.get("text", ""))})
            elif itype == "image":
                if "source" in item:
                    blocks.append(item)
                else:
                    blocks.append({
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": item.get("mime_type", "image/jpeg"),
                            "data": item["data"],
                        },
                    })
            elif itype == "audio":
                blocks.append({
                    "type": "text",
                    "text": "[AUDIO NOT NATIVELY SUPPORTED BY THIS PROVIDER — inspect qa/audio_diag_3panel.png & qa/audio_acoustic_metrics.json instead.]",
                })
            else:
                blocks.append({"type": "text", "text": json.dumps(item, ensure_ascii=False)})
        return blocks if blocks else "OK"
    return json.dumps(res, ensure_ascii=False)


def _strip_cache_control(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return a shallow-copied messages list with `cache_control` removed from all content blocks."""
    cleaned: list[dict[str, Any]] = []
    for msg in messages:
        content = msg.get("content")
        if isinstance(content, list):
            new_blocks = []
            for blk in content:
                if isinstance(blk, dict) and "cache_control" in blk:
                    nb = {k: v for k, v in blk.items() if k != "cache_control"}
                    new_blocks.append(nb)
                else:
                    new_blocks.append(blk)
            cleaned.append({"role": msg["role"], "content": new_blocks})
        else:
            cleaned.append(msg)
    return cleaned


def _apply_moving_cache_breakpoint(messages: list[dict[str, Any]], cache_control: dict[str, Any]) -> list[dict[str, Any]]:
    """Strip old user cache breakpoints and place exactly ONE moving breakpoint on the latest user turn."""
    out = _strip_cache_control(messages)
    for idx in range(len(out) - 1, -1, -1):
        if out[idx].get("role") == "user":
            content = out[idx].get("content")
            if isinstance(content, str):
                out[idx] = {
                    "role": "user",
                    "content": [{"type": "text", "text": content, "cache_control": dict(cache_control)}],
                }
            elif isinstance(content, list) and content:
                new_blocks = list(content)
                last_blk = dict(new_blocks[-1])
                last_blk["cache_control"] = dict(cache_control)
                new_blocks[-1] = last_blk
                out[idx] = {"role": "user", "content": new_blocks}
            break
    return out


def _serialize_assistant_content(content_blocks: list[Any]) -> list[dict[str, Any]]:
    """Preserve ALL raw assistant blocks (thinking, redacted_thinking, signature, text, tool_use) verbatim."""
    serialized: list[dict[str, Any]] = []
    for blk in content_blocks:
        if isinstance(blk, dict):
            serialized.append(copy.deepcopy(blk))
        elif hasattr(blk, "model_dump"):
            d = blk.model_dump(exclude_none=True)
            # Strip SDK-only helper keys if any while keeping thinking/signature/data/id/name/input/text
            serialized.append(d)
        else:
            serialized.append({"type": "text", "text": str(blk)})
    return serialized


def _extract_text_from_blocks(content_blocks: list[Any]) -> str:
    parts: list[str] = []
    for blk in content_blocks:
        btype = blk.get("type") if isinstance(blk, dict) else getattr(blk, "type", None)
        if btype == "text":
            txt = blk.get("text", "") if isinstance(blk, dict) else getattr(blk, "text", "")
            if txt:
                parts.append(txt)
    return "\n".join(parts)


class MultimodalClaudeClient:
    """Live Anthropic Messages API client for Claude 5.5/5.2 with Decimal accounting, 1h caching & Clean-Room isolation."""

    provider_name: str = "anthropic"
    supports_audio: bool = False

    def __init__(
        self,
        budget_tracker: BudgetTracker,
        telemetry_jsonl_path: Path,
        session_store_dir: Path,
        max_output_tokens: int = 32768,
        api_key: str | None = None,
    ) -> None:
        import anthropic

        self._client = anthropic.Anthropic(api_key=api_key, timeout=600.0, max_retries=0)
        self.budget = budget_tracker
        self.telemetry_path = telemetry_jsonl_path
        self.telemetry_path.parent.mkdir(parents=True, exist_ok=True)
        self.session_store_dir = session_store_dir
        self.session_store_dir.mkdir(parents=True, exist_ok=True)
        self.max_output_tokens = max_output_tokens
        self.all_calls: list[ClaudeCallTelemetry] = []

    def _log_call(self, rec: ClaudeCallTelemetry) -> None:
        self.all_calls.append(rec)
        with self.telemetry_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(asdict(rec), ensure_ascii=False) + "\n")

    def _session_path(self, session_id: str) -> Path:
        return self.session_store_dir / f"{session_id}.json"

    def _load_session_messages(self, session_id: str | None) -> list[dict[str, Any]]:
        if not session_id:
            return []
        p = self._session_path(session_id)
        if not p.exists():
            return []
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
        except Exception:
            pass
        return []

    def _save_session_messages(self, session_id: str, messages: list[dict[str, Any]]) -> None:
        p = self._session_path(session_id)
        p.write_text(json.dumps(_strip_cache_control(messages), ensure_ascii=False), encoding="utf-8")

    def clear_session(self, session_id: str | None) -> None:
        if session_id:
            self._session_path(session_id).unlink(missing_ok=True)

    def _stream_with_retry(self, **kwargs: Any) -> Any:
        last_exc: Exception | None = None
        for attempt in range(5):
            try:
                with self._client.messages.stream(**kwargs) as stream:
                    return stream.get_final_message()
            except Exception as exc:
                last_exc = exc
                msg = str(exc).lower()
                retryable = any(
                    tok in msg
                    for tok in (
                        "429", "500", "502", "503", "504", "529",
                        "overloaded", "rate", "timeout", "temporarily",
                        "connection", "reset by peer", "server error",
                    )
                )
                if not retryable or attempt >= 4:
                    raise
                delay = min(60.0, 3.0 * (2 ** attempt))
                print(
                    f"  [CLAUDE RETRY] attempt {attempt + 1} ({type(exc).__name__}: {str(exc)[:160]}), wait {delay:.0f}s",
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
        cache_ttl: Literal["5m", "1h"] = "1h",
    ) -> tuple[TModel, str, str, list[ClaudeCallTelemetry]]:
        """Run one multimodal 4-Phase stage on Claude and return (validated_report, session_id, state_token, calls)."""
        if isolated_session and (previous_interaction_id is not None or session_id is not None):
            raise ValueError("Clean-Room violation: isolated_session=True forbids prior session history.")
        if isolated_session and allow_write:
            raise ValueError("Clean-Room violation: isolated_session=True requires allow_write=False.")

        sid = f"clean_{uuid.uuid4().hex[:8]}" if isolated_session else (session_id or f"work_{uuid.uuid4().hex[:8]}")
        messages: list[dict[str, Any]] = [] if isolated_session else self._load_session_messages(previous_interaction_id or session_id)

        # Build Anthropic tool declarations (filter out inspect_audio since Claude API has no native audio)
        raw_tools = [
            t for t in sandbox.tool_declarations(allow_write=allow_write)
            if t.get("name") != "inspect_audio"
        ]
        tools = [_to_anthropic_tool(t) for t in raw_tools]
        tools.append(_submit_tool_anthropic(response_schema))

        # Use 5m TTL for one-shot isolated Judges (lower 1.25x write surcharge); 1h TTL for persistent workers
        effective_ttl = "5m" if isolated_session else cache_ttl
        cc = {"type": "ephemeral", "ttl": effective_ttl} if effective_ttl == "1h" else {"type": "ephemeral"}
        tools[-1]["cache_control"] = dict(cc)

        effective_system = (
            f"{system_instruction}\n\n"
            f"COMPLETION PROTOCOL: When all work/audits are complete, conclude by calling "
            f"`submit_structured_report` with valid `{response_schema.__name__}` arguments."
        )
        system_blocks = [{"type": "text", "text": effective_system, "cache_control": dict(cc)}]

        # Build multimodal user prompt
        user_blocks: list[dict[str, Any]] = [{"type": "text", "text": prompt_text}]
        for label, img_path in (attached_images or []):
            if img_path.exists():
                img_max_dim = 1568 if any(k in label.lower() for k in ("1to1", "sizzle", "audio", "corner")) else 1080
                b64, mime, (w, h) = encode_image_for_api(img_path, max_dim=img_max_dim)
                user_blocks.append({"type": "text", "text": f"[ATTACHED IMAGE: {label} ({w}x{h})]"})
                user_blocks.append({
                    "type": "image",
                    "source": {"type": "base64", "media_type": mime, "data": b64},
                })
        if attached_audio:
            user_blocks.append({
                "type": "text",
                "text": "[NOTE: Native raw audio blocks are omitted for this provider; inspect attached 3-panel acoustic diagnostics and JSON telemetry instead.]",
            })

        messages.append({"role": "user", "content": user_blocks})

        effort = _map_effort(thinking_level)
        stage_calls: list[ClaudeCallTelemetry] = []
        submitted_model: TModel | None = None
        last_message: Any = None
        last_total_input = 0

        for turn in range(max_tool_turns + 1):
            req_messages = _apply_moving_cache_breakpoint(messages, cc)
            t_api0 = time.perf_counter()
            msg = self._stream_with_retry(
                model=model_id,
                max_tokens=self.max_output_tokens,
                system=system_blocks,
                tools=tools,
                messages=req_messages,
                output_config={"effort": effort},
            )
            api_dt = time.perf_counter() - t_api0
            last_message = msg

            usage = getattr(msg, "usage", None)
            uncached_in = int(getattr(usage, "input_tokens", 0) or 0)
            cache_read = int(getattr(usage, "cache_read_input_tokens", 0) or 0)
            cache_create_tot = int(getattr(usage, "cache_creation_input_tokens", 0) or 0)
            cc_detail = getattr(usage, "cache_creation", None)
            if cc_detail is not None:
                cw5 = int(getattr(cc_detail, "ephemeral_5m_input_tokens", 0) or 0)
                cw1h = int(getattr(cc_detail, "ephemeral_1h_input_tokens", 0) or 0)
                if (cw5 + cw1h) == 0 and cache_create_tot > 0:
                    if effective_ttl == "1h":
                        cw1h = cache_create_tot
                    else:
                        cw5 = cache_create_tot
            else:
                cw5 = cache_create_tot if effective_ttl != "1h" else 0
                cw1h = cache_create_tot if effective_ttl == "1h" else 0

            out_tok = int(getattr(usage, "output_tokens", 0) or 0)
            total_in = uncached_in + cache_read + cw5 + cw1h
            last_total_input = total_in
            total_tok = total_in + out_tok

            cost = compute_claude_call_cost_usd(
                model_id=model_id,
                input_tokens=uncached_in,
                cache_read_tokens=cache_read,
                cache_write_5m_tokens=cw5,
                cache_write_1h_tokens=cw1h,
                output_tokens=out_tok,
            )

            raw_blocks = list(getattr(msg, "content", None) or [])
            tool_uses = [b for b in raw_blocks if getattr(b, "type", None) == "tool_use"]
            tool_names = [str(getattr(b, "name", "")) for b in tool_uses]
            stop_reason = str(getattr(msg, "stop_reason", "") or "")

            # Append raw assistant blocks (preserving thinking + signature + tool_use verbatim!)
            messages.append({"role": "assistant", "content": _serialize_assistant_content(raw_blocks)})

            # Execute tools
            t_tool0 = time.perf_counter()
            tool_result_blocks: list[dict[str, Any]] = []
            for tu in tool_uses:
                tname = str(tu.name)
                targs = dict(tu.input) if isinstance(tu.input, dict) else {}
                if tname == "submit_structured_report":
                    try:
                        submitted_model = response_schema.model_validate(targs)
                        tool_result_blocks.append({
                            "type": "tool_result",
                            "tool_use_id": tu.id,
                            "content": f"ACCEPTED: {response_schema.__name__} validated and recorded.",
                        })
                    except Exception as val_exc:
                        tool_result_blocks.append({
                            "type": "tool_result",
                            "tool_use_id": tu.id,
                            "is_error": True,
                            "content": f"SCHEMA VALIDATION ERROR for {response_schema.__name__}: {val_exc}. Fix fields and call submit_structured_report again.",
                        })
                else:
                    try:
                        res, is_err = sandbox.dispatch_tool(tname, targs, allow_write=allow_write)
                    except Exception as tool_exc:
                        res, is_err = f"TOOL ERROR ({type(tool_exc).__name__}): {tool_exc}", True
                    tr: dict[str, Any] = {
                        "type": "tool_result",
                        "tool_use_id": tu.id,
                        "content": _convert_sandbox_result_to_blocks(res),
                    }
                    if is_err:
                        tr["is_error"] = True
                    tool_result_blocks.append(tr)
            tool_dt = time.perf_counter() - t_tool0

            rec = ClaudeCallTelemetry(
                timestamp_iso=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                provider="anthropic",
                stage=stage,
                iteration=iteration,
                role=role,
                model_id=model_id,
                thinking_level=effort,
                session_id=sid,
                isolated_session=isolated_session,
                previous_interaction_id=previous_interaction_id,
                api_latency_sec=round(api_dt, 3),
                tool_exec_sec=round(tool_dt, 3),
                total_input_tokens=total_in,
                total_cached_tokens=cache_read,
                cache_write_5m_tokens=cw5,
                cache_write_1h_tokens=cw1h,
                uncached_input_tokens=uncached_in,
                total_output_tokens=out_tok,
                total_thought_tokens=0,  # Anthropic bills adaptive thinking inside output_tokens
                total_tokens=total_tok,
                cost_usd=str(cost),
                tool_calls=len(tool_uses),
                tool_names=tool_names,
                stop_reason=stop_reason,
            )
            self._log_call(rec)
            stage_calls.append(rec)

            cache_pct = (cache_read / total_in * 100.0) if total_in else 0.0
            print(
                f"  [{role}:{model_id} t={turn}] in={total_in} (hit={cache_pct:.1f}%, w5={cw5}, w1h={cw1h}) "
                f"out={out_tok} | ${cost} (tot=${self.budget.spent_usd + cost:.4f}) | {api_dt:.1f}s | tools={tool_names}",
                flush=True,
            )
            self.budget.add(cost)

            if tool_result_blocks:
                messages.append({"role": "user", "content": tool_result_blocks})

            if submitted_model is not None:
                if not isolated_session:
                    # Append clean assistant completion acknowledgement so conversation ends on assistant turn
                    messages.append({"role": "assistant", "content": [{"type": "text", "text": f"Completed {stage}."}]})
                    self._save_session_messages(sid, messages)
                return submitted_model, sid, sid, stage_calls

            if not tool_uses:
                # Model answered in text without calling submit_structured_report: try parsing JSON first
                txt = _extract_text_from_blocks(raw_blocks)
                try:
                    parsed = _parse_json_model(txt, response_schema)
                    if not isolated_session:
                        self._save_session_messages(sid, messages)
                    return parsed, sid, sid, stage_calls
                except Exception:
                    if turn >= max_tool_turns:
                        break
                    messages.append({
                        "role": "user",
                        "content": (
                            f"You did not call `submit_structured_report`. Call `submit_structured_report` now "
                            f"with all required `{response_schema.__name__}` fields."
                        ),
                    })
            elif turn >= max_tool_turns - 1:
                # Nudge on the final turn inside the latest tool_result message
                if isinstance(messages[-1].get("content"), list):
                    messages[-1]["content"].append({
                        "type": "text",
                        "text": f"FINAL TURN: Call `submit_structured_report` with valid `{response_schema.__name__}` arguments now.",
                    })

        # Fallback: parse text from last message or raise
        if last_message is not None:
            txt = _extract_text_from_blocks(list(getattr(last_message, "content", None) or []))
            parsed = _parse_json_model(txt, response_schema)
            if not isolated_session:
                self._save_session_messages(sid, messages)
            return parsed, sid, sid, stage_calls
        raise RuntimeError(f"Stage {stage} ({model_id}) ended without calling submit_structured_report (last_in={last_total_input}).")
