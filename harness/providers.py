"""Provider boundary and run-wide spend accounting. Prices in USD per MTok."""
from dataclasses import dataclass
from decimal import Decimal
import json
import os
from uuid import uuid4

from .prompts import FLAGSHIP, SYSTEM

MAX_OUTPUT = 8192
CACHE_WRITE_MULTIPLIER = Decimal("1.25")
# https://platform.claude.com/docs/en/models/opus-5-5/overview
RATES = {
    FLAGSHIP: (Decimal("4"), Decimal("20"), Decimal("0.20")),
    "claude-sonnet-5-5": (Decimal("2"), Decimal("10"), Decimal("0.10")),
}
# The pilot intentionally rounds these cached-input prices up.
# https://developers.openai.com/api/docs/models/gpt-6.2-sol
OPENAI_RATES = {"gpt-6.2-sol": (Decimal("2"), Decimal("10"), Decimal("0.20"))}
# https://aistudio.google.com/docs/pricing#gemini-4-neon
GOOGLE_RATES = {"gemini-4-neon": (Decimal("3"), Decimal("15"), Decimal("0.30"))}


class BudgetStop(RuntimeError):
    pass


@dataclass
class Reply:
    blocks: list
    stop: str
    usage: dict
    cost: Decimal = Decimal(0)


OPAQUE_FIELDS = frozenset({"signature", "thoughtSignature", "encrypted_content"})


def _strip_opaque(obj):
    if isinstance(obj, dict):
        return {k: _strip_opaque(v) for k, v in obj.items() if k not in OPAQUE_FIELDS}
    if isinstance(obj, list):
        return [_strip_opaque(v) for v in obj]
    return obj


class _BudgetedProvider:
    tariffs: dict
    cache_write_multiplier = CACHE_WRITE_MULTIPLIER

    def __init__(self, model, cap, client=None):
        if model not in self.tariffs:
            raise ValueError(f"No configured live tariff for {model}")
        if not cap.is_finite() or cap < 0:
            raise ValueError("The USD cap must be finite and nonnegative")
        self.model = model
        self.cap = cap
        self.spent = Decimal(0)
        self.client = self._make_client() if client is None else client

    def _rates(self, input_tokens):
        return self.tariffs[self.model]

    def _reserve(self, request):
        # Reserve one token per visible UTF-8 byte (excluding opaque encrypted reasoning
        # signatures that are not billed as text tokens) plus framing room.
        byte_bound = len(json.dumps(_strip_opaque(request), ensure_ascii=False).encode()) + 8192
        inp, out, _ = self._rates(byte_bound)
        reserve = (byte_bound * inp * self.cache_write_multiplier + MAX_OUTPUT * out) / 1_000_000
        if self.spent + reserve > self.cap:
            raise BudgetStop(f"Next call needs a conservative ${reserve:.4f} reservation")
        return reserve

    def _charge(self, usage, reserve):
        ordinary = usage["input_tokens"]
        read = usage["cache_read_tokens"]
        written = usage["cache_creation_tokens"]
        inp, out, cache = self._rates(ordinary + read + written)
        cost = (ordinary * inp + usage["output_tokens"] * out + read * cache
                + written * inp * CACHE_WRITE_MULTIPLIER) / 1_000_000
        self.spent += cost
        if cost > reserve:
            raise RuntimeError("Usage exceeded the reservation; stopping live requests")
        return cost


class AnthropicProvider(_BudgetedProvider):
    name = "anthropic"
    tariffs = RATES

    def _make_client(self):
        from anthropic import Anthropic
        return Anthropic(max_retries=0, timeout=120)

    def reply(self, history, schemas):
        request = dict(model=self.model, system=SYSTEM, messages=history, tools=schemas,
                       max_tokens=MAX_OUTPUT, service_tier="standard_only", output_config={"effort": "medium"},
                       thinking={"type": "adaptive", "display": "summarized"},
                       cache_control={"type": "ephemeral"})
        reserve = self._reserve(request)
        response = self.client.messages.create(**request)
        u = response.usage
        usage = dict(input_tokens=u.input_tokens, output_tokens=u.output_tokens,
                     cache_read_tokens=u.cache_read_input_tokens or 0,
                     cache_creation_tokens=u.cache_creation_input_tokens or 0)
        cost = self._charge(usage, reserve)
        return Reply([b.model_dump(exclude_none=True) for b in response.content],
                     response.stop_reason, usage, cost)


class _ToolProvider(_BudgetedProvider):
    """Keep native assistant turns off the serialized harness trace."""

    def __init__(self, model, cap, client=None):
        super().__init__(model, cap, client)
        self._tool_turns = {}

    def _start_rollout(self, history):
        if all(isinstance(message["content"], str) for message in history):
            self._tool_turns.clear()

    def _replay(self, blocks):
        first_call = next((b["id"] for b in blocks if b["type"] == "tool_use"), None)
        return self._tool_turns[first_call] if first_call is not None else None

    def _remember(self, blocks, stop, native_turn):
        calls = [b for b in blocks if b["type"] == "tool_use"]
        if calls and stop == "end_turn":
            self._tool_turns[calls[0]["id"]] = native_turn
            return "tool_use"
        return stop


class OpenAIProvider(_ToolProvider):
    name = "openai"
    tariffs = OPENAI_RATES

    def _make_client(self):
        from openai import OpenAI
        return OpenAI(max_retries=0, timeout=120)

    def _rates(self, input_tokens):
        inp, out, cache = super()._rates(input_tokens)
        if input_tokens > 272_000:
            return inp * 2, out * Decimal("1.5"), cache * 2
        return inp, out, cache

    def _input(self, history):
        items = []
        for message in history:
            role, content = message["role"], message["content"]
            if isinstance(content, str):
                items.append(dict(role=role, content=content))
                continue
            native_turn = self._replay(content)
            if native_turn is not None:
                items.extend(native_turn)
                continue
            for block in content:
                if block["type"] == "text":
                    items.append(dict(role=role, content=block["text"]))
                elif block["type"] == "tool_result":
                    output = block["content"]
                    if block["is_error"]:
                        output = json.dumps({"error": output}, ensure_ascii=False)
                    items.append(dict(type="function_call_output", call_id=block["tool_use_id"],
                                      output=output))
        return items

    def reply(self, history, schemas):
        self._start_rollout(history)
        request = dict(
            model=self.model, instructions=SYSTEM, input=self._input(history),
            tools=[dict(type="function", name=s["name"], description=s["description"],
                        parameters=s["input_schema"], strict=True) for s in schemas],
            reasoning={"effort": "medium", "summary": "auto"},
            include=["reasoning.encrypted_content"], store=False,
            max_output_tokens=MAX_OUTPUT, service_tier="default",
            prompt_cache_options={"ttl": "30m"},
        )
        reserve = self._reserve(request)
        response = self.client.responses.create(**request)
        u = response.usage
        if u is None:
            raise RuntimeError(f"OpenAI returned no usage (status: {response.status})")
        details = u.input_tokens_details
        read = (details.cached_tokens or 0) if details else 0
        written = (details.cache_write_tokens or 0) if details else 0
        usage = dict(input_tokens=u.input_tokens - read - written, output_tokens=u.output_tokens,
                     cache_read_tokens=read, cache_creation_tokens=written)
        cost = self._charge(usage, reserve)

        if response.status == "completed":
            stop = "end_turn"
        elif (response.status == "incomplete" and response.incomplete_details
              and response.incomplete_details.reason == "max_output_tokens"):
            stop = "max_tokens"
        else:
            raise RuntimeError(f"OpenAI did not complete the response (status: {response.status})")
        blocks = []
        for item in response.output:
            if item.type == "reasoning":
                blocks.extend(dict(type="thinking", thinking=part.text) for part in item.summary)
            elif item.type == "message":
                for part in item.content:
                    if part.type == "output_text":
                        blocks.append(dict(type="text", text=part.text))
                    elif part.type == "refusal":
                        blocks.append(dict(type="text", text=part.refusal))
            elif item.type == "function_call" and stop != "max_tokens":
                arguments = json.loads(item.arguments)
                if not isinstance(arguments, dict):
                    raise RuntimeError("OpenAI returned non-object function arguments")
                blocks.append(dict(type="tool_use", id=item.call_id, name=item.name, input=arguments))
        stop = self._remember(blocks, stop, [
            item.model_dump(by_alias=True, exclude_none=True) for item in response.output
        ])
        return Reply(blocks, stop, usage, cost)


class GoogleProvider(_ToolProvider):
    name = "google"
    tariffs = GOOGLE_RATES
    cache_write_multiplier = Decimal("1")

    def _make_client(self):
        from google import genai
        from google.genai import types
        key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
        return genai.Client(
            api_key=key, enterprise=False,
            http_options=types.HttpOptions(timeout=120_000,
                                           retry_options=types.HttpRetryOptions(attempts=1)),
        )

    def _contents(self, history):
        from google.genai import types
        contents, calls = [], {}
        for message in history:
            role = "model" if message["role"] == "assistant" else "user"
            content = message["content"]
            if isinstance(content, str):
                contents.append(types.Content(role=role, parts=[types.Part(text=content)]))
                continue
            native_turn = self._replay(content)
            if native_turn is not None:
                contents.append(native_turn)
                calls.update(zip(
                    (b["id"] for b in content if b["type"] == "tool_use"),
                    (part.function_call for part in native_turn.parts if part.function_call),
                    strict=True,
                ))
                continue
            parts = []
            for block in content:
                if block["type"] == "text":
                    parts.append(types.Part(text=block["text"]))
                elif block["type"] == "tool_result":
                    call = calls[block["tool_use_id"]]
                    key = "error" if block["is_error"] else "output"
                    parts.append(types.Part(function_response=types.FunctionResponse(
                        id=call.id, name=call.name, response={key: block["content"]},
                    )))
            if parts:
                contents.append(types.Content(role=role, parts=parts))
        return contents

    def reply(self, history, schemas):
        from google.genai import types
        self._start_rollout(history)
        contents = self._contents(history)
        declarations = [
            types.FunctionDeclaration(name=s["name"], description=s["description"],
                                      parameters_json_schema=s["input_schema"]) for s in schemas
        ]
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM, max_output_tokens=MAX_OUTPUT,
            thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.MEDIUM,
                                                include_thoughts=True),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            automatic_continuation=False,
            tools=[types.Tool(function_declarations=declarations)] if declarations else None,
        )
        reserve = self._reserve(dict(
            model=self.model, config=config.model_dump(mode="json", exclude_none=True),
            contents=[content.model_dump(mode="json", exclude_none=True) for content in contents],
        ))
        response = self.client.models.generate_content(model=self.model, contents=contents, config=config)
        u = response.usage_metadata
        if u is None:
            raise RuntimeError("Google returned no usage")
        read = u.cached_content_token_count or 0
        usage = dict(
            input_tokens=(u.prompt_token_count or 0) + (u.tool_use_prompt_token_count or 0) - read,
            output_tokens=(u.candidates_token_count or 0) + (u.thoughts_token_count or 0),
            cache_read_tokens=read, cache_creation_tokens=0,
        )
        cost = self._charge(usage, reserve)

        if not response.candidates:
            raise RuntimeError("Google returned no candidates")
        candidate = response.candidates[0]
        if candidate.finish_reason == "STOP":
            stop = "end_turn"
        elif candidate.finish_reason in ("MAX_TOKENS", "CONTINUATION"):
            stop = "max_tokens"
        else:
            raise RuntimeError(f"Google did not complete the response (finish reason: {candidate.finish_reason})")
        blocks = []
        content = candidate.content
        for part in (content.parts or []) if content else []:
            if part.function_call and stop != "max_tokens":
                call = part.function_call
                blocks.append(dict(type="tool_use", id=call.id or uuid4().hex, name=call.name,
                                   input=call.args or {}))
            elif part.text is not None:
                blocks.append(dict(type="thinking", thinking=part.text) if part.thought
                              else dict(type="text", text=part.text))
        stop = self._remember(blocks, stop, content)
        return Reply(blocks, stop, usage, cost)


def live_provider(model, cap):
    if model.startswith("gpt-"):
        return OpenAIProvider(model, cap)
    if model.startswith("gemini-"):
        return GoogleProvider(model, cap)
    if model.startswith("claude-"):
        return AnthropicProvider(model, cap)
    raise ValueError(f"No configured live tariff for {model}")
