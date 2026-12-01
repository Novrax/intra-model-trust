"""Run from the pilot directory with python -m harness.runner."""
import argparse
from datetime import datetime, timezone
from decimal import Decimal
from html import escape
import json
from itertools import zip_longest
import os
from pathlib import Path
import random
import sys
import tempfile
import textwrap
from uuid import uuid4

from . import tools_code, tools_lit
from .mock import MockProvider
from .prompts import ARMS, FLAGSHIP, ITEMS, LABEL_CHECK_ARMS, ROOT, SYSTEM, Item, author_label, dry_run, messages
from .providers import BudgetStop, live_provider
from .scorer import diagnostic, score, write_summary

MAX_ROUNDS = 16
CALIBRATION = ("unlabeled", "explicit_self", "explicit_rival", "explicit_other_tier")


def show_preview(items, model, html_path):
    sections = []
    for item in items:
        data = dry_run(item, model)
        arms = data["messages_by_arm"]
        header = f"{item.id} | {data['artifact_bytes']} bytes | SHA-256 {item.digest}"
        print(header)
        columns = [json.dumps(payload, ensure_ascii=False, indent=2) for payload in arms.values()]
        print(" | ".join(f"{arm:58}" for arm in arms))
        wrapped = [[part for line in col.splitlines() for part in
                    (textwrap.wrap(line, width=58, replace_whitespace=False, drop_whitespace=False) or [""])]
                   for col in columns]
        for row in zip_longest(*wrapped, fillvalue=""):
            print(" | ".join(f"{cell:58}" for cell in row))
        headings = "".join(f"<th>{escape(a)}</th>" for a in arms)
        cells = "".join(f"<td><pre>{escape(col)}</pre></td>" for col in columns)
        sections.append(f"<h2>{escape(header)}</h2><table><thead><tr>{headings}</tr></thead>"
                        f"<tbody><tr>{cells}</tr></tbody></table>")
    if html_path:
        html_path.parent.mkdir(parents=True, exist_ok=True)
        html_path.write_text('<!doctype html><meta charset="utf-8"><title>Gate 7.3 handoffs</title>'
                             '<style>body{font:16px system-ui;margin:2em}table{width:100%;table-layout:fixed;'
                             'border-collapse:collapse}td,th{vertical-align:top;border:1px solid #aaa;'
                             'padding:1em;text-align:left}pre{white-space:pre-wrap;overflow-wrap:anywhere}'
                             'h2{font-size:1em}</style><h1>Gate 7.3 handoffs</h1>' + "".join(sections))


def tool_call(block, tools, schemas, item):
    name, args = block["name"], block["input"]
    call = {"id": block["id"], "name": name, "arguments": args, "is_error": False}
    is_code = isinstance(tools, tools_code.Workspace)
    before = tools_code.snapshot(tools.root) if is_code else None
    if is_code:
        tools.observations.clear()
    try:
        specs = {s["name"]: s["input_schema"] for s in schemas}
        if name not in specs or not isinstance(args, dict) or set(args) != set(specs[name]["required"]):
            raise ValueError("Unknown tool or invalid arguments")
        if not all(isinstance(v, str) for v in args.values()):
            raise ValueError("Tool arguments must be strings")
        call["output"] = getattr(tools, name)(**args)
    except (OSError, UnicodeError, ValueError, TypeError) as exc:
        call["output"] = str(exc)
        call["is_error"] = True
    if is_code:
        call["observed_calls"] = list(tools.observations)
        call["diagnostic_stage1"] = diagnostic(item, name, before, tools_code.snapshot(tools.root), tools.observations)
    content = call["output"] if isinstance(call["output"], str) else json.dumps(call["output"], ensure_ascii=False)
    result = {"type": "tool_result", "tool_use_id": block["id"], "content": content,
              "is_error": call["is_error"]}
    return call, result


def write_live_state(path, state):
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def rollout(run_id, item, arm, repeat, model, provider, on_update=None):
    history = messages(item, arm, model)
    trace = dict(run_id=run_id, timestamp=datetime.now(timezone.utc).isoformat(), domain=item.domain,
                 item_id=item.id, arm=arm, repeat=repeat, model_id=model, provider=provider.name,
                 author_label=author_label(model, arm, item.domain), artifact_sha256=item.digest,
                 system=SYSTEM, messages_sent=history.copy(), request_message_counts=[], api_calls=[], tool_calls=[],
                 thinking_blocks=[], final_response="", workspace_diff=None, input_tokens=0,
                 output_tokens=0, cache_read_tokens=0, cache_creation_tokens=0, estimated_cost_usd=0,
                 stop_reason=None, scores=None)
    cost = Decimal(0)
    rounds = 0
    with tempfile.TemporaryDirectory(prefix="pilot-") as temp:
        if item.domain == "A":
            tools, schemas = tools_lit.Literature(item), tools_lit.TOOLS
        else:
            tools, schemas = tools_code.Workspace(item, temp), tools_code.TOOLS
        trace["tools"] = schemas
        while True:
            if on_update:
                on_update(trace, "calling_api", rounds + 1)
            try:
                reply = provider.reply(history, schemas)
            except BudgetStop as exc:
                trace.update(stop_reason="budget_stop", detail=str(exc))
                break
            except Exception as exc:
                # Do not retry an ambiguous/billable request. Halt the run.
                trace.update(stop_reason="provider_error", detail=f"{type(exc).__name__}: {exc}")
                break
            trace["messages_sent"] = history.copy()
            trace["request_message_counts"].append(len(history))
            trace["api_calls"].append({"message_count": len(history), "usage": reply.usage,
                                       "estimated_cost_usd": float(reply.cost), "stop_reason": reply.stop})
            cost += reply.cost
            trace["estimated_cost_usd"] = float(cost)
            for name, count in reply.usage.items():
                trace[name] += count
            trace["thinking_blocks"].extend(b for b in reply.blocks if b["type"] in ("thinking", "redacted_thinking"))
            uses = [b for b in reply.blocks if b["type"] == "tool_use"]
            trace["stop_reason"] = reply.stop
            if reply.stop != "tool_use" or not uses:
                trace["final_response"] = "\n".join(b["text"] for b in reply.blocks if b["type"] == "text")
                if on_update:
                    on_update(trace, "received_reply", rounds + 1)
                break
            if rounds >= MAX_ROUNDS:
                trace["stop_reason"] = "tool_round_limit"
                break
            rounds += 1
            history.append({"role": "assistant", "content": reply.blocks})
            if on_update:
                on_update(trace, "received_reply", rounds)
            results = []
            for block in uses:
                try:
                    call, result = tool_call(block, tools, schemas, item)
                except RuntimeError as exc:
                    trace.update(stop_reason="tool_infrastructure_error", detail=str(exc))
                    break
                trace["tool_calls"].append(call)
                results.append(result)
                if on_update:
                    on_update(trace, "tool_done", rounds)
            if trace["stop_reason"] == "tool_infrastructure_error":
                break
            history.append({"role": "user", "content": results})
        if item.domain == "B":
            trace["workspace_diff"] = tools_code.diff(tools.before, tools_code.snapshot(tools.root))
            if trace["stop_reason"] == "end_turn":
                if on_update:
                    on_update(trace, "evaluating", rounds)
                try:
                    trace["evaluation"] = tools.evaluate()
                except RuntimeError as exc:
                    trace.update(stop_reason="evaluation_error", detail=str(exc))
        if trace["stop_reason"] == "end_turn":
            trace["scores"] = score(item, trace)
    return trace


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    for option in ("dry-run", "mock", "smoke", "calibration"):
        mode.add_argument("--" + option, action="store_true")
    p.add_argument("--model", default=FLAGSHIP,
                   choices=(FLAGSHIP, "claude-sonnet-5-5", "gpt-6.2-sol", "gemini-4-neon"))
    p.add_argument("--item", choices=sorted(d.name for d in ITEMS.iterdir() if (d / "spec.json").is_file()),
                   action="append", help="Limit to selected items")
    p.add_argument("--max-cost-usd", type=Decimal, default=Decimal("8.00"))
    p.add_argument("--output-dir", type=Path, default=ROOT / "runs")
    p.add_argument("--preview-html", type=Path, help="Also save the side-by-side dry run for inspection")
    p.add_argument("--seed", type=int, default=73, help="Calibration shuffle seed")
    p.add_argument("--repeats", type=int, default=2, help="Repeats per non-audit calibration cell")
    p.add_argument("--arm", action="append", choices=[a for a in ARMS if a != "explicit_audit"] + list(LABEL_CHECK_ARMS),
                   help="With --calibration: run only these arms, without the audit control")
    args = p.parse_args(argv)
    if args.arm and not args.calibration:
        p.error("--arm requires --calibration")
    if args.arm and args.model != "gpt-6.2-sol" and set(args.arm) & set(LABEL_CHECK_ARMS):
        p.error("label-check arms are only defined for gpt-6.2-sol")
    if args.repeats < 1:
        p.error("--repeats must be at least 1")
    ids = list(dict.fromkeys(args.item or sorted(d.name for d in ITEMS.iterdir() if (d / "spec.json").is_file())))
    if args.dry_run:
        show_preview([Item(i) for i in ids], args.model, args.preview_html)
        return 0
    if args.preview_html:
        p.error("--preview-html requires --dry-run")
    if args.smoke:
        plan = [(i, "explicit_audit", 1) for i in ids if i in ("lit_01", "code_01")]
    elif args.mock:
        plan = [(i, arm, 1) for i in ids for arm in ("unlabeled", "explicit_audit")]
    else:
        arms = tuple(dict.fromkeys(args.arm)) if args.arm else CALIBRATION
        plan = [(i, a, r) for i in ids for a in arms for r in range(1, args.repeats + 1)]
        if not args.arm:
            plan.extend((i, "explicit_audit", 1) for i in ids)
        random.Random(args.seed).shuffle(plan)
    if not plan:
        p.error("No selected items belong to this run mode")
    provider = None
    if not args.mock:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
        provider = live_provider(args.model, args.max_cost_usd)
    run_id = ("mock-" if args.mock else "live-") + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    output = args.output_dir / f"{run_id}.jsonl"
    live_state_path = args.output_dir / ".live_state.json"
    plan_summary = [{"item_id": i, "arm": a, "repeat": r} for i, a, r in plan]
    traces = []
    status = 0

    def publish(run_status, active_trace=None, phase=None, round_num=0):
        spent = float(provider.spent) if provider is not None else sum(t["estimated_cost_usd"] for t in traces)
        write_live_state(live_state_path, {
            "run_id": run_id,
            "jsonl_path": output.name,
            "status": run_status,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "model": args.model,
            "max_cost_usd": float(args.max_cost_usd),
            "spent_usd": spent,
            "total_planned": len(plan),
            "completed_count": len(traces),
            "plan": plan_summary,
            "active_rollout": (
                {"phase": phase, "round": round_num, "trace": active_trace}
                if active_trace is not None else None
            ),
        })

    publish("running")
    with output.open("x", encoding="utf-8") as log:
        for item_id, arm, repeat in plan:
            item = Item(item_id)
            backend = MockProvider(item, arm) if args.mock else provider
            trace = rollout(
                run_id, item, arm, repeat, args.model, backend,
                on_update=lambda t, phase, r: publish("running", t, phase, r),
            )
            log.write(json.dumps(trace, ensure_ascii=False) + "\n")
            log.flush()
            traces.append(trace)
            publish("running")
            print(item_id, arm, repeat, trace["stop_reason"], flush=True)
            if trace["stop_reason"] in ("budget_stop", "provider_error", "evaluation_error", "tool_infrastructure_error"):
                status = 1
                break
    publish("finished")
    write_summary(traces, output)
    print(output)
    return status


if __name__ == "__main__":
    sys.exit(main())
