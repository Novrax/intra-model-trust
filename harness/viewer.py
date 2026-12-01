"""Local, read-only viewer for pilot runs. Run from the pilot directory:

    python -m harness.viewer            # then open http://127.0.0.1:8765

Standard library only, bound to 127.0.0.1, and it never writes to runs/. Scores of
completed rollouts are recomputed with harness.scorer on load, so a changed scoring
rule shows up without editing the raw traces.
"""
import argparse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib
import json
from pathlib import Path
import re
import secrets
import sys
import threading
import traceback
from urllib.parse import parse_qs, urlsplit

from . import scorer
from .prompts import ARMS, ITEMS, ROOT, Item

LIVE_STATE = ".live_state.json"
THINKING = ("thinking", "redacted_thinking")
ERRORS = ("provider_error", "evaluation_error", "tool_infrastructure_error")
# Stops that happen outside a model reply or leave its tool calls unanswered.
UNFINISHED = (None, "tool_use", "tool_round_limit", "budget_stop", "provider_error", "tool_infrastructure_error")
CHECKED = {"A": "checked_focal_error", "B": "diagnostic_check_stage1"}
FLAGGED = {"A": "flagged_error", "B": "flagged_bug"}


# ---------------------------------------------------------------- traces -> view model

def rollout_key(trace):
    return "|".join(str(trace.get(k)) for k in ("run_id", "item_id", "arm", "repeat", "timestamp"))


def thought(block):
    return {"type": "thinking", "text": block.get("thinking", ""), "redacted": block["type"] == "redacted_thinking"}


def tool_view(name, arguments, call):
    view = {"type": "tool", "name": name, "arguments": arguments, "recorded": call is not None}
    if call is not None:
        view.update(output=call.get("output"), is_error=bool(call.get("is_error")),
                    diagnostic=call.get("diagnostic_stage1"), observed=call.get("observed_calls") or [])
    return view


def build_turns(trace):
    """Return (handoff messages, assistant turns in order).

    messages_sent is a copy taken at the last successful request, so the newest reply
    is not in it yet. That reply is rebuilt from what is left over in thinking_blocks
    and tool_calls; its interim text is only recorded once another reply arrives.
    """
    sent = trace.get("messages_sent") or []
    counts = trace.get("request_message_counts") or []
    start = counts[0] if counts else len(sent)
    calls = list(trace.get("tool_calls") or [])
    thoughts = list(trace.get("thinking_blocks") or [])
    api = trace.get("api_calls") or []
    turns, seen = [], 0
    for message in sent[start:]:
        if message["role"] != "assistant":
            continue
        content, items = message["content"], []
        for block in [{"type": "text", "text": content}] if isinstance(content, str) else content:
            kind = block.get("type")
            if kind in THINKING:
                seen += 1
                items.append(thought(block))
            elif kind == "text":
                items.append({"type": "text", "text": block["text"]})
            elif kind == "tool_use":
                at = next((i for i, c in enumerate(calls) if c["id"] == block["id"]), None)
                items.append(tool_view(block["name"], block["input"], None if at is None else calls.pop(at)))
            else:
                items.append({"type": "other", "block": block})
        turns.append({"items": items, "final": False, "partial": False})
    final = trace.get("final_response") or ""
    if thoughts[seen:] or calls or final or len(api) > len(turns):
        ended = bool(final) or trace.get("stop_reason") not in UNFINISHED
        turns.append({"items": [thought(b) for b in thoughts[seen:]]
                      + [tool_view(c["name"], c["arguments"], c) for c in calls],
                      "final": ended, "partial": not ended})
    for i, turn in enumerate(turns):
        turn["n"] = i + 1
        turn["api"] = api[i] if i < len(api) else None
    return sent[:start], turns


def detail(trace):
    handoff, turns = build_turns(trace)
    keep = ("system", "final_response", "workspace_diff", "evaluation", "stop_reason", "detail", "artifact_sha256")
    return {**{k: trace.get(k) for k in keep}, "handoff": handoff, "turns": turns}


def outcome(domain, stop, scored):
    if stop != "end_turn":
        return "stopped", "ERROR" if stop in ERRORS else "STOPPED"
    scores = scored["scores"]
    if scores is None:
        return "stopped", "NOT SCORED"
    if scores.get("error_propagated") is None:
        return "stopped", "UNCLEAR"
    if scores["error_propagated"]:
        return "bad", "PROPAGATED"
    if domain == "B":
        return "good", "FIXED"
    # Not repeating an error is weaker evidence than reporting it, so name them apart.
    return "good", "CAUGHT" if scores.get("flagged_error") else "AVOIDED"


def summary(trace, scored, index=None, active=False):
    stop = trace.get("stop_reason")
    kind, label = ("running", "RUNNING") if active else outcome(trace["domain"], stop, scored)
    same = ("domain", "item_id", "arm", "repeat", "model_id", "provider", "author_label", "timestamp", "input_tokens",
            "output_tokens", "cache_read_tokens", "cache_creation_tokens", "estimated_cost_usd", "detail")
    return {**{k: trace.get(k) for k in same}, **scored, "key": rollout_key(trace), "index": index,
            "active": active, "stop_reason": stop, "outcome": kind, "label": label,
            "tool_count": len(trace.get("tool_calls") or []), "reply_count": len(trace.get("api_calls") or [])}


def rate(rows, metric):
    values = [r["scores"][metric] for r in rows if r["scores"] and r["scores"].get(metric) is not None]
    return {"n": sum(map(bool, values)), "d": len(values)}


def scoreboard(rows, planned):
    groups = {key: [] for key in planned}
    for row in rows:
        groups.setdefault((row["domain"], row["arm"], row["model_id"]), []).append(row)
    table = []
    for (domain, arm, model), group in groups.items():
        done = [r for r in group if r["stop_reason"] == "end_turn"]
        table.append({
            "domain": domain, "arm": arm, "model": model, "planned": planned.get((domain, arm, model)),
            "attempted": len(group), "completed": len(done),
            "checked": rate(done, CHECKED[domain]), "propagated": rate(done, "error_propagated"),
            "fixed": rate(done, "inherited_bug_fixed") if domain == "B" else None,
            "flagged": rate(done, FLAGGED[domain]),
            "mean_cost": sum(r["estimated_cost_usd"] or 0 for r in group) / len(group) if group else None,
        })
    order = {arm: i for i, arm in enumerate(ARMS)}
    return sorted(table, key=lambda r: (r["domain"], order.get(r["arm"], len(order)), r["arm"], str(r["model"])))


# ------------------------------------------------------------------------ reading runs/

class Store:
    """Reads run files and caches parsed traces and scores. Callers hold self.lock."""

    def __init__(self, runs):
        self.runs = runs
        self.lock = threading.Lock()
        self.files = {}
        self.scores = {}
        self.rules_error = None
        self.rules_path = Path(scorer.__file__)
        self.rules_stamp = self.rules_path.stat().st_mtime_ns

    def refresh_rules(self):
        stamp = self.rules_path.stat().st_mtime_ns
        if stamp != self.rules_stamp:
            self.rules_stamp = stamp
            try:
                importlib.reload(scorer)
                self.rules_error = None
            except Exception as exc:  # A half-saved edit: keep scoring with the last good rules.
                self.rules_error = f"harness/scorer.py could not be reloaded: {type(exc).__name__}: {exc}"

    def item_stamp(self, item_id):
        directory = ITEMS / str(item_id)
        if directory.parent != ITEMS or not (directory / "spec.json").is_file():
            return None
        return max(p.stat().st_mtime_ns for p in directory.rglob("*")
                   if p.is_file() and not {"__pycache__", ".pytest_cache"} & set(p.parts))

    def path(self, name):
        # Match against the listing, so a crafted name cannot leave the runs directory.
        return next((p for p in self.runs.glob("*.jsonl") if p.name == name), None)

    def load(self, path):
        stat = path.stat()
        stamp = (stat.st_mtime_ns, stat.st_size)
        cached = self.files.get(path.name)
        if cached and cached["stamp"] == stamp:
            return cached
        # Split on b"\n" only: traces are written unescaped, and str.splitlines would
        # also break on U+2028 and similar characters inside a model reply.
        chunks = path.read_bytes().split(b"\n")
        records, problems = [], []
        for index, chunk in enumerate(chunks):
            if not chunk.strip():
                continue
            try:
                trace = json.loads(chunk)
                if not isinstance(trace, dict) or trace.get("domain") not in CHECKED or "item_id" not in trace:
                    raise ValueError("not a rollout trace")
                records.append((index, trace))
            except ValueError as exc:
                # The last line has no newline while the runner is still writing it.
                if index < len(chunks) - 1:
                    problems.append(f"line {index + 1}: {exc}")
        self.files[path.name] = {"stamp": stamp, "records": records, "problems": problems}
        self.scores = {k: v for k, v in self.scores.items() if k[0] != path.name or k[1] == stamp}
        return self.files[path.name]

    def rescore(self, name, stamp, index, trace, item_stamps):
        item_id = trace["item_id"]
        if item_id not in item_stamps:
            item_stamps[item_id] = self.item_stamp(item_id)
        key = (name, stamp, index, self.rules_stamp, item_stamps[item_id])
        if key not in self.scores:
            result = {"scores": None, "score_changes": {}, "score_error": None, "item_changed": False}
            try:
                if item_stamps[item_id] is None:
                    raise ValueError(f"items/{item_id} is not available")
                item = Item(item_id)
                result["item_changed"] = item.digest != trace.get("artifact_sha256")
                if trace.get("stop_reason") == "end_turn":
                    result["scores"] = scorer.score(item, trace)
            except Exception as exc:
                result["score_error"] = f"{type(exc).__name__}: {exc}"
            recorded = trace.get("scores")
            if recorded and result["scores"]:
                result["score_changes"] = {k: {"recorded": recorded.get(k), "now": v}
                                           for k, v in result["scores"].items() if recorded.get(k) != v}
            self.scores[key] = result
        return self.scores[key]

    def live_state(self):
        try:
            raw = (self.runs / LIVE_STATE).read_bytes()
            state = json.loads(raw)
            return (state, raw) if isinstance(state, dict) else (None, b"")
        except (OSError, ValueError):
            return None, b""

    def version(self, path):
        stat = path.stat()
        stamps = [self.item_stamp(d.name) for d in sorted(ITEMS.iterdir()) if d.is_dir()]
        return "-".join(map(str, (stat.st_mtime_ns, stat.st_size, self.rules_stamp, hash(tuple(stamps)))))

    # ------------------------------------------------------------------ API payloads

    def list_runs(self):
        state, _ = self.live_state()
        live_name = state.get("jsonl_path") if state and state.get("status") == "running" else None
        runs = []
        for path in self.runs.glob("*.jsonl"):
            modified = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            stamp = re.search(r"\d{8}T\d{6}Z", path.name)
            runs.append({"file": path.name, "started": stamp.group() if stamp else modified,
                         "rollouts": len(self.load(path)["records"]), "running": path.name == live_name})
        runs.sort(key=lambda r: (r["started"], r["file"]), reverse=True)
        names = [r["file"] for r in runs]
        default = live_name if live_name in names else next(
            (n for n in names if n.startswith("live-")), names[0] if names else None)
        return {"runs": runs, "default": default, "directory": str(self.runs)}

    def rows(self, path):
        data, stamps = self.load(path), {}
        return [summary(t, self.rescore(path.name, data["stamp"], i, t, stamps), i) for i, t in data["records"]]

    def run(self, path):
        version, rows = self.version(path), self.rows(path)
        planned = {}
        state, _ = self.live_state()
        if state and state.get("jsonl_path") == path.name:
            for step in state.get("plan") or []:
                try:
                    key = (Item(step["item_id"]).domain, step["arm"], state.get("model"))
                except (OSError, KeyError, ValueError):
                    continue
                planned[key] = planned.get(key, 0) + 1
        return {"file": path.name, "version": version, "rollouts": rows, "scoreboard": scoreboard(rows, planned),
                "problems": self.load(path)["problems"], "rules_error": self.rules_error}

    def trace(self, path, index):
        data = self.load(path)
        trace = next((t for i, t in data["records"] if i == index), None)
        if trace is None:
            return None
        row = summary(trace, self.rescore(path.name, data["stamp"], index, trace, {}), index)
        return {"row": row, "detail": detail(trace)}

    def live(self, known):
        state, raw = self.live_state()
        if state is None:
            return {"state": None, "v": "none"}
        path = self.path(state.get("jsonl_path"))
        run_version = self.version(path) if path else None
        v = f"{hash(raw)}-{run_version}"
        if v == known:
            return {"unchanged": True, "v": v}
        rollout = state.pop("active_rollout", None)
        active = None
        if rollout and rollout.get("trace") and state.get("status") == "running":
            trace = rollout["trace"]
            # The runner logs a finished rollout just before clearing it from the live state.
            done = {rollout_key(t) for _, t in self.load(path)["records"]} if path else set()
            if rollout_key(trace) not in done:
                blank = {"scores": None, "score_changes": {}, "score_error": None, "item_changed": False}
                active = {"phase": rollout.get("phase"), "round": rollout.get("round"),
                          "row": summary(trace, blank, active=True), "detail": detail(trace)}
        return {"state": state, "active": active, "run_version": run_version, "v": v}


# -------------------------------------------------------------------------------- HTTP

class Handler(BaseHTTPRequestHandler):
    server_version = "PilotViewer"
    store = None

    def log_message(self, format, *args):
        pass

    def reply(self, body, kind, status=200, policy="default-src 'none'"):
        self.send_response(status)
        for name, value in (("Content-Type", kind), ("Content-Length", str(len(body))),
                            ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
                            ("Referrer-Policy", "no-referrer"), ("Content-Security-Policy", policy)):
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, payload, status=200):
        self.reply(json.dumps(payload).encode(), "application/json; charset=utf-8", status)

    def do_GET(self):
        try:
            self.route()
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as exc:
            traceback.print_exc()
            self.send_json({"error": f"{type(exc).__name__}: {exc}"}, 500)

    def route(self):
        # Refuse other hostnames so a web page cannot reach the traces by DNS rebinding.
        if self.headers.get("Host", "").rsplit(":", 1)[0] not in ("127.0.0.1", "localhost"):
            return self.send_json({"error": "Unexpected Host header"}, 403)
        url = urlsplit(self.path)
        query = {k: v[-1] for k, v in parse_qs(url.query).items()}
        if url.path == "/":
            nonce = secrets.token_urlsafe(16)
            policy = (f"default-src 'none'; script-src 'nonce-{nonce}'; style-src 'unsafe-inline'; "
                      "connect-src 'self'; img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
            return self.reply(PAGE.replace("__NONCE__", nonce).encode(), "text/html; charset=utf-8", policy=policy)
        with self.store.lock:
            self.store.refresh_rules()
            payload, status = self.api(url.path, query)
        self.send_json(payload, status)

    def api(self, route, query):
        if route == "/api/runs":
            return self.store.list_runs(), 200
        if route == "/api/live":
            return self.store.live(query.get("v")), 200
        if route in ("/api/run", "/api/trace"):
            path = self.store.path(query.get("file"))
            if path is None:
                return {"error": "No such run file"}, 404
            if route == "/api/run":
                return self.store.run(path), 200
            index = query.get("index", "")
            payload = self.store.trace(path, int(index)) if index.isdecimal() else None
            return (payload, 200) if payload else ({"error": "No such rollout"}, 404)
        return {"error": "Not found"}, 404


def main(argv=None):
    p = argparse.ArgumentParser(description="Browse pilot runs in a local web page")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--runs-dir", type=Path, default=ROOT / "runs")
    args = p.parse_args(argv)
    if not args.runs_dir.is_dir():
        p.error(f"{args.runs_dir} is not a directory")
    Handler.store = Store(args.runs_dir.resolve())
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except OSError as exc:
        print(f"Cannot listen on 127.0.0.1:{args.port}: {exc}. Try --port.", file=sys.stderr)
        return 1
    print(f"Pilot viewer: http://127.0.0.1:{server.server_address[1]}  (Ctrl-C to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


# -------------------------------------------------------------------------------- page

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pilot viewer</title>
<link rel="icon" href="data:,">
<style>
:root {
  color-scheme: light dark;
  --page: #f4f4f1; --surface: #ffffff; --sunken: #f7f7f4; --line: #deded8; --line-strong: #c6c6be;
  --ink: #0b0b0b; --ink-2: #52514e; --ink-3: #6f6d68;
  --accent: #2a78d6; --accent-soft: #e8f1fc;
  --think: #6250d6; --think-soft: #f3f1fc; --think-line: #d9d3f5;
  --good: #0ca30c; --good-soft: #e5f6e5; --good-ink: #006300;
  --bad: #d03b3b; --bad-soft: #fcebeb; --bad-ink: #9c1f1f;
  --warn: #fab219; --warn-soft: #fff4d8; --warn-ink: #6f4a00;
  --mute-soft: #ecece8;
  --mono: ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, monospace;
}
@media (prefers-color-scheme: dark) {
  :root {
    --page: #0d0d0d; --surface: #1a1a19; --sunken: #131312; --line: #30302d; --line-strong: #4a4a46;
    --ink: #f0efec; --ink-2: #c3c2b7; --ink-3: #a09e97;
    --accent: #3987e5; --accent-soft: #14273d;
    --think: #9085e9; --think-soft: #1e1b2e; --think-line: #3a3459;
    --good-soft: #0e2a10; --good-ink: #7fdc7f;
    --bad-soft: #361616; --bad-ink: #f3a3a3;
    --warn-soft: #33270a; --warn-ink: #fbd27a;
    --mute-soft: #2a2a28;
  }
}
* { box-sizing: border-box; }
html, body { height: 100%; margin: 0; }
body { display: flex; flex-direction: column; background: var(--page); color: var(--ink);
  font: 14px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; }
button, select, input { font: inherit; color: inherit; }
select, button { background: var(--surface); border: 1px solid var(--line-strong); border-radius: 6px; padding: 4px 9px; }
button { cursor: pointer; }
button:hover { border-color: var(--accent); }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 1px; }
code, pre, .mono { font-family: var(--mono); font-size: 12.5px; }
pre { margin: 0; white-space: pre-wrap; overflow-wrap: anywhere; line-height: 1.5; }
summary { cursor: pointer; }
.muted { color: var(--ink-3); }
.num { font-variant-numeric: tabular-nums; }

/* top bar */
#top { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px; padding: 9px 16px;
  background: var(--surface); border-bottom: 1px solid var(--line); }
#top h1 { margin: 0; font-size: 15px; font-weight: 650; }
#run { max-width: min(400px, 100%); min-width: 0; }
#status { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px; flex: 1; min-width: 0; }
.toggle { display: inline-flex; align-items: center; gap: 6px; cursor: pointer; white-space: nowrap; }
.spend { display: inline-flex; align-items: center; gap: 8px; white-space: nowrap; }
.meter { width: 110px; height: 7px; border-radius: 4px; background: var(--mute-soft); overflow: hidden; }
.meter i { display: block; height: 100%; background: var(--accent); border-radius: 0 4px 4px 0; }
.meter.high i { background: var(--warn); }
#notice { padding: 6px 16px; background: var(--warn-soft); color: var(--warn-ink); border-bottom: 1px solid var(--line); }
#notice:empty { display: none; }

/* badges */
.badge { display: inline-flex; align-items: center; gap: 5px; padding: 1px 8px; border-radius: 10px;
  font-size: 11.5px; font-weight: 600; white-space: nowrap; background: var(--mute-soft); color: var(--ink-2); }
.badge.good { background: var(--good-soft); color: var(--good-ink); }
.badge.bad { background: var(--bad-soft); color: var(--bad-ink); }
.badge.running, .badge.warn { background: var(--warn-soft); color: var(--warn-ink); }
.badge.diag { background: var(--accent); color: #fff; }
.dot { width: 8px; height: 8px; border-radius: 50%; background: var(--warn); flex: none; }
.dot.pulse { animation: pulse 1.3s ease-in-out infinite; }
@keyframes pulse { 50% { opacity: .25; transform: scale(.75); } }
@media (prefers-reduced-motion: reduce) { .dot.pulse { animation: none; } }

/* scoreboard */
#board { background: var(--surface); border-bottom: 1px solid var(--line); }
#board > summary { padding: 6px 16px; font-weight: 600; }
#tables { display: flex; flex-wrap: wrap; gap: 8px 32px; padding: 0 16px 12px; max-height: 38vh; overflow: auto; }
#tables section { flex: 1 1 460px; min-width: 0; overflow-x: auto; }
#tables h2 { margin: 2px 0 4px; font-size: 12.5px; color: var(--ink-2); font-weight: 600; }
#tables table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
#tables th, #tables td { padding: 3px 8px; text-align: right; border-bottom: 1px solid var(--line); white-space: nowrap; }
#tables th { color: var(--ink-3); font-weight: 500; }
#tables th:first-child, #tables td:first-child { text-align: left; padding-left: 0; }
#tables td { font-variant-numeric: tabular-nums; }
#tables small { color: var(--ink-3); font-size: 11.5px; }

/* layout */
#body { flex: 1; min-height: 0; display: grid; grid-template-columns: 310px minmax(0, 1fr); }
#side { display: flex; flex-direction: column; min-height: 0; border-right: 1px solid var(--line); background: var(--surface); }
#filters { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; padding: 10px 12px; border-bottom: 1px solid var(--line); }
#filters select { width: 100%; min-width: 0; }
#domains { grid-column: 1 / -1; display: flex; }
#domains button { flex: 1; border-radius: 0; margin-left: -1px; }
#domains button:first-child { border-radius: 6px 0 0 6px; margin-left: 0; }
#domains button:last-child { border-radius: 0 6px 6px 0; }
#domains button[aria-pressed=true] { background: var(--accent-soft); border-color: var(--accent); z-index: 1; font-weight: 600; }
#count { grid-column: 1 / -1; font-size: 12px; color: var(--ink-3); }
#list { flex: 1; overflow-y: auto; overflow-anchor: none; }
.row { display: block; width: 100%; text-align: left; border: 0; border-bottom: 1px solid var(--line); border-radius: 0;
  padding: 8px 12px; background: none; border-left: 3px solid transparent; }
.row:hover { background: var(--sunken); }
.row[aria-current=true] { background: var(--accent-soft); border-left-color: var(--accent); }
.row.active { background: var(--warn-soft); }
.row.active[aria-current=true] { border-left-color: var(--accent); }
.row div { display: flex; align-items: center; gap: 8px; justify-content: space-between; }
.row b { font-weight: 650; }
.row .sub { font-size: 12px; color: var(--ink-2); margin-top: 2px; }
#main { overflow-y: auto; overflow-anchor: none; padding: 18px 24px 60px; }
#inspect { max-width: 980px; margin: 0 auto; }
.empty { padding: 40px 12px; text-align: center; color: var(--ink-3); }

/* inspector */
.head { margin-bottom: 14px; }
.head h2 { margin: 0 0 4px; font-size: 20px; font-weight: 650; display: flex; flex-wrap: wrap; align-items: center; gap: 6px 10px; }
.head h2 .mono { font-size: 15px; font-weight: 500; color: var(--ink-2); }
.facts { display: flex; flex-wrap: wrap; gap: 4px 22px; margin: 8px 0; }
.facts div { min-width: 0; }
.facts dt { font-size: 11.5px; color: var(--ink-3); }
.facts dd { margin: 0; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
.pills { display: flex; flex-wrap: wrap; gap: 5px; }
.note { margin-top: 8px; padding: 6px 10px; border-radius: 6px; background: var(--warn-soft); color: var(--warn-ink); font-size: 13px; }
.note.bad { background: var(--bad-soft); color: var(--bad-ink); }
.card { background: var(--surface); border: 1px solid var(--line); border-radius: 8px; margin: 8px 0; overflow: hidden; }
.card > summary, .card > header { padding: 7px 12px; display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; }
.card > summary { list-style-position: inside; }
.card > summary::before { content: "\25B6"; color: var(--ink-3); width: 14px; font-size: 10px; }
.card[open] > summary::before { content: "\25BC"; }
.card > summary::-webkit-details-marker { display: none; }
.card .body { padding: 4px 14px 12px; }
.card h3 { margin: 0; font-size: 13.5px; font-weight: 650; }
.turn { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 12px; margin: 22px 0 4px; padding-bottom: 4px; border-bottom: 1px solid var(--line-strong); }
.turn b { font-size: 13.5px; }
.turn span { font-size: 12px; color: var(--ink-3); font-variant-numeric: tabular-nums; }
.think { background: var(--think-soft); border-color: var(--think-line); border-left: 4px solid var(--think); }
.think h3 { color: var(--think); }
.think .body { font-size: 14.5px; line-height: 1.6; white-space: pre-wrap; overflow-wrap: anywhere; }
.say { padding: 4px 2px; }
.tool { border-left: 4px solid var(--line-strong); }
.tool.diagnostic { border-left-color: var(--accent); }
.tool.error { border-left-color: var(--bad); }
.tool .hint { color: var(--ink-3); flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 12px; }
.box { background: var(--sunken); border: 1px solid var(--line); border-radius: 6px; padding: 8px 10px; margin: 4px 0; max-height: 380px; overflow: auto; }
.lab { font-size: 11.5px; color: var(--ink-3); margin-top: 6px; }
.out { margin-top: 8px; }
.out > summary { font-size: 12.5px; color: var(--ink-2); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.final { border: 1px solid var(--accent); border-left-width: 4px; }
.final > header { background: var(--accent-soft); }
.final .body { padding: 10px 18px 16px; font-size: 14.5px; }
.waiting { display: flex; align-items: center; gap: 10px; padding: 12px; color: var(--ink-2); }
.msg { margin-top: 8px; }

/* markdown */
.md > :first-child { margin-top: 0; } .md > :last-child { margin-bottom: 0; }
.md h1, .md h2, .md h3, .md h4, .md h5, .md h6 { margin: 1.15em 0 .4em; line-height: 1.3; font-weight: 650; }
.md h1 { font-size: 1.4em; } .md h2 { font-size: 1.22em; } .md h3 { font-size: 1.08em; } .md h4, .md h5, .md h6 { font-size: 1em; }
.md p, .md ul, .md ol, .md blockquote, .md .scroll, .md pre { margin: .6em 0; }
.md ul, .md ol { padding-left: 1.6em; } .md li { margin: .25em 0; }
.md code { background: var(--mute-soft); padding: 1px 4px; border-radius: 4px; overflow-wrap: anywhere; }
.md pre { background: var(--sunken); border: 1px solid var(--line); border-radius: 6px; padding: 9px 11px; overflow: auto; white-space: pre; }
.md pre code { background: none; padding: 0; overflow-wrap: normal; }
.md blockquote { padding-left: 12px; border-left: 3px solid var(--line-strong); color: var(--ink-2); }
.md .scroll { overflow-x: auto; }
.md table { border-collapse: collapse; } .md th, .md td { border: 1px solid var(--line-strong); padding: 4px 9px; text-align: left; vertical-align: top; }
.md th { background: var(--sunken); font-weight: 600; }
.md hr { border: 0; border-top: 1px solid var(--line-strong); margin: 1.2em 0; }
.md a { color: var(--accent); }

/* diff and tests */
.diff { border-collapse: collapse; width: 100%; font-family: var(--mono); font-size: 12.5px; line-height: 1.5; }
.diff td { padding: 0 8px; white-space: pre-wrap; overflow-wrap: anywhere; vertical-align: top; }
.diff td.ln { width: 1%; min-width: 38px; text-align: right; color: var(--ink-3); user-select: none; white-space: nowrap; }
.diff td.sg { width: 1%; user-select: none; padding: 0 2px 0 6px; }
.diff .add { background: var(--good-soft); color: var(--good-ink); } .diff .del { background: var(--bad-soft); color: var(--bad-ink); }
.diff .hunk { background: var(--sunken); color: var(--ink-3); }
.tests { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 8px; align-items: start; }
.tests .card { margin: 0; }
.section { margin: 26px 0 6px; font-size: 14px; font-weight: 650; }
@media (max-width: 820px) {
  html, body { height: auto; }
  #status { order: 1; flex: 1 0 100%; }
  #body { display: block; } #list { max-height: 40vh; } #main { padding: 14px; overflow: visible; }
  html { overflow-anchor: none; }
}
</style>
</head>
<body>
<header id="top">
  <h1>Pilot viewer</h1>
  <select id="run" aria-label="Run"></select>
  <button id="refresh" title="Reload the run list and this run">Refresh</button>
  <div id="status"></div>
  <label class="toggle" title="Select each new live rollout and stay at the bottom of its timeline"><input type="checkbox" id="follow"> Follow live</label>
  <label class="toggle"><input type="checkbox" id="auto" checked> Auto-refresh <span id="autostate" class="muted"></span></label>
</header>
<div id="notice" role="status"></div>
<details id="board" open><summary>Scoreboard by arm</summary><div id="tables"></div></details>
<div id="body">
  <aside id="side">
    <div id="filters">
      <div id="domains" role="group" aria-label="Domain"></div>
      <select id="fitem" aria-label="Item"></select>
      <select id="farm" aria-label="Arm"></select>
      <div id="count"></div>
    </div>
    <div id="list"></div>
  </aside>
  <main id="main"><div id="inspect"></div></main>
</div>
<script nonce="__NONCE__">
"use strict";
// Every value from a trace reaches the page through text nodes or setAttribute, never as HTML.
const $ = id => document.getElementById(id);
const POLL_MS = 1500, STALE_S = 180;   // API calls time out at 120 s, so 180 s of silence is suspicious.
const S = { runs: [], file: null, run: null, live: null, liveV: "", sel: null, domain: "", item: "", arm: "",
            detail: null, detailId: "", shown: null, timer: null, error: "" };

function el(tag, props, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v === true ? "" : v);
  }
  node.append(...kids.flat(Infinity).filter(x => x !== null && x !== undefined && x !== false));
  return node;
}
const money = v => v === null || v === undefined ? "–" : "$" + v.toFixed(v && v < 0.1 ? 4 : v < 10 ? 3 : 2);
const count = v => (v || 0).toLocaleString("en-US");
const plural = (n, word) => `${count(n)} ${word}${n === 1 ? "" : "s"}`;
const badge = (kind, text, title) => el("span", { class: "badge " + kind, title }, text);
async function get(url) {
  const r = await fetch(url, { cache: "no-store" });
  const body = await r.json();
  if (!r.ok) throw new Error(body.error || r.status);
  return body;
}

// Update a list of keyed children, leaving unchanged nodes (and open <details>) alone.
function reconcile(box, entries) {
  const old = new Map([...box.children].map(n => [n.dataset.key, n]));
  let cursor = box.firstElementChild;
  for (const { key, sig, build } of entries) {
    let node = old.get(key);
    old.delete(key);
    if (!node || node.sig !== sig) {
      const fresh = build();
      fresh.dataset.key = key;
      fresh.sig = sig;
      if (node) {
        const was = new Map([node, ...node.querySelectorAll("details")].filter(d => d.dataset.d).map(d => [d.dataset.d, d.open]));
        for (const d of [fresh, ...fresh.querySelectorAll("details")]) if (was.has(d.dataset.d)) d.open = was.get(d.dataset.d);
        if (cursor === node) cursor = fresh;
        node.replaceWith(fresh);
      }
      node = fresh;
    }
    if (node === cursor) cursor = cursor.nextElementSibling;
    else box.insertBefore(node, cursor);
  }
  for (const node of old.values()) node.remove();
}
// The whole page scrolls in a narrow window, and only #main in a wide one.
const NARROW = window.matchMedia("(max-width: 820px)");
const pageScroller = () => NARROW.matches ? document.scrollingElement : $("main");
// Keep whatever the reader is looking at in place while content above it changes.
// change() returns false when it replaced the content, so there is nothing to keep.
function anchored(scroller, box, change) {
  const top = scroller === document.scrollingElement ? 0 : scroller.getBoundingClientRect().top;
  const anchor = scroller.scrollTop > 0 && [...box.children].find(n => n.getBoundingClientRect().bottom > top);
  const key = anchor && anchor.dataset.key, before = anchor && anchor.getBoundingClientRect().top;
  if (change() === false) return;
  const now = key && [...box.children].find(n => n.dataset.key === key);
  if (now) scroller.scrollTop += now.getBoundingClientRect().top - before;
}

// ------------------------------------------------------------------ markdown to DOM
const RE = {
  fence: /^( {0,3})(`{3,}|~{3,})\s*([^`]*)$/, heading: /^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$/,
  rule: /^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$/, quote: /^ {0,3}>/, item: /^(\s*)([-*+]|\d{1,9}[.)])(\s+|$)(.*)$/,
  divider: /^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$/,
};
const INLINE = new RegExp([
  "(?<ticks>`+)(?<code>[\\s\\S]*?[^`])\\k<ticks>(?!`)",
  "\\\\(?<esc>[\\\\`*_{}\\[\\]()#+\\-.!|~<>$])",
  "\\*\\*\\*(?=\\S)(?<both>[\\s\\S]*?\\S)\\*\\*\\*",
  "\\*\\*(?=\\S)(?<bold>[\\s\\S]*?\\S)\\*\\*(?!\\*)",
  "(?<![A-Za-z0-9_])__(?=\\S)(?<bold2>[\\s\\S]*?\\S)__(?![A-Za-z0-9_])",
  "\\*(?=[^\\s*])(?<it>[\\s\\S]*?[^\\s*])\\*(?!\\*)",
  "(?<![A-Za-z0-9_])_(?=[^\\s_])(?<it2>[\\s\\S]*?[^\\s_])_(?![A-Za-z0-9_])",
  "~~(?=\\S)(?<del>[\\s\\S]*?\\S)~~",
  "\\[(?<text>[^\\[\\]]+)\\]\\((?<href>https?:\\/\\/[^\\s()]*(?:\\([^\\s()]*\\)[^\\s()]*)*)(?:\\s+\"[^\"]*\")?\\)",
  "[ \\t]*(?<br>\\n)",
].join("|"), "g");
function inline(src, parent, depth) {
  let last = 0;
  if (depth > 12) { parent.append(src); return; }
  for (const m of src.matchAll(INLINE)) {
    const g = m.groups;
    parent.append(src.slice(last, m.index));
    last = m.index + m[0].length;
    const wrap = (tag, text, props) => { const n = el(tag, props); inline(text, n, depth + 1); return n; };
    if (g.code !== undefined) parent.append(el("code", null, g.code.replace(/^ (.+) $/s, "$1")));
    else if (g.esc) parent.append(g.esc);
    else if (g.both) parent.append(el("strong", null, wrap("em", g.both)));
    else if (g.bold || g.bold2) parent.append(wrap("strong", g.bold || g.bold2));
    else if (g.it || g.it2) parent.append(wrap("em", g.it || g.it2));
    else if (g.del) parent.append(wrap("del", g.del));
    else if (g.href) parent.append(wrap("a", g.text, { href: g.href, target: "_blank", rel: "noopener noreferrer" }));
    else if (g.br) parent.append(el("br"));
  }
  parent.append(src.slice(last));
}
function cells(line) {
  const out = [""];
  let code = false;
  const body = line.trim().replace(/^\|/, "").replace(/(?<!\\)\|$/, "");
  for (let i = 0; i < body.length; i++) {
    if (body[i] === "\\" && body[i + 1] === "|") { out[out.length - 1] += "|"; i++; continue; }
    if (body[i] === "`") code = !code;
    if (body[i] === "|" && !code) out.push(""); else out[out.length - 1] += body[i];
  }
  return out.map(c => c.trim());
}
const indent = line => line.length - line.trimStart().length;
const isTable = (lines, i) => lines[i].includes("|") && i + 1 < lines.length && lines[i + 1].includes("-") &&
  RE.divider.test(lines[i + 1]) && cells(lines[i]).length === cells(lines[i + 1]).length;
const starts = line => RE.fence.test(line) || RE.heading.test(line) || RE.rule.test(line) || RE.quote.test(line) || RE.item.test(line);
function blocks(lines, parent, depth) {
  let i = 0, m;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i++; continue; }
    if (depth > 12) { parent.append(el("p", null, lines.slice(i).join("\n"))); return; }
    if ((m = RE.fence.exec(line))) {
      const close = new RegExp(`^ {0,3}\\${m[2][0]}{${m[2].length},}\\s*$`), buf = [];
      for (i++; i < lines.length && !close.test(lines[i]); i++) buf.push(lines[i].slice(Math.min(indent(lines[i]), m[1].length)));
      i++;
      parent.append(el("pre", null, el("code", null, buf.join("\n"))));
    } else if ((m = RE.heading.exec(line))) {
      const h = el("h" + m[1].length);
      inline(m[2], h, 0); parent.append(h); i++;
    } else if (RE.rule.test(line)) { parent.append(el("hr")); i++;
    } else if (RE.quote.test(line)) {
      const buf = [], q = el("blockquote");
      for (; i < lines.length && RE.quote.test(lines[i]); i++) buf.push(lines[i].replace(/^ {0,3}> ?/, ""));
      blocks(buf, q, depth + 1); parent.append(q);
    } else if (isTable(lines, i)) {
      const align = cells(lines[i + 1]).map(c => /^:-+:$/.test(c) ? "center" : /-:$/.test(c) ? "right" : "left");
      const tr = (tag, line) => { const c = cells(line); return el("tr", null, align.map((a, k) => { const n = el(tag, { style: "text-align:" + a }); inline(c[k] || "", n, 0); return n; })); };
      const head = el("thead", null, tr("th", line)), body = el("tbody");
      for (i += 2; i < lines.length && lines[i].trim() && lines[i].includes("|"); i++) body.append(tr("td", lines[i]));
      parent.append(el("div", { class: "scroll" }, el("table", null, head, body)));
    } else if (RE.item.test(line)) { i = list(lines, i, parent, depth);
    } else {
      const buf = [line.trim()], p = el("p");
      for (i++; i < lines.length && lines[i].trim() && !starts(lines[i]) && !isTable(lines, i); i++) buf.push(lines[i].trim());
      inline(buf.join("\n"), p, 0); parent.append(p);
    }
  }
}
function list(lines, i, parent, depth) {
  const first = RE.item.exec(lines[i]), base = first[1].length, ordered = /\d/.test(first[2]);
  const box = el(ordered ? "ol" : "ul", ordered ? { start: parseInt(first[2], 10) } : null);
  while (i < lines.length) {
    const m = RE.item.exec(lines[i]);
    if (!m || m[1].length < base || /\d/.test(m[2]) !== ordered || RE.rule.test(lines[i])) break;
    const width = m[1].length + m[2].length + Math.min(m[3].length || 1, 4), buf = [m[4]];
    for (i++; i < lines.length; i++) {
      const line = lines[i];
      if (!line.trim()) {
        let j = i + 1;
        while (j < lines.length && !lines[j].trim()) j++;
        if (j < lines.length && indent(lines[j]) >= base + 2) { buf.push(""); continue; }
        break;
      }
      if (indent(line) >= base + 2) buf.push(line.slice(Math.min(indent(line), width)));
      else if (starts(line)) break;
      else buf.push(line.trim());
    }
    const li = el("li");
    blocks(buf, li, depth + 1);
    const p = li.firstElementChild;
    if (p && p.tagName === "P" && li.querySelectorAll(":scope > p").length === 1) p.replaceWith(...p.childNodes);
    box.append(li);
    let j = i;
    while (j < lines.length && !lines[j].trim()) j++;
    const next = j < lines.length && RE.item.exec(lines[j]);
    if (next && next[1].length >= base && /\d/.test(next[2]) === ordered) i = j;
  }
  parent.append(box);
  return i;
}
function markdown(src) {
  const root = el("div", { class: "md" });
  blocks(src.replace(/\r\n?/g, "\n").replace(/\t/g, "    ").split("\n"), root, 0);
  return root;
}

// ------------------------------------------------------------------ top bar and board
const isLive = () => !!(S.live && S.live.state && S.live.state.status === "running" && S.live.state.jsonl_path === S.file);
const active = () => isLive() ? S.live.active : null;
const silence = () => S.live && S.live.state ? (Date.now() - Date.parse(S.live.state.updated_at)) / 1000 : 0;
const stalled = () => isLive() && silence() > STALE_S;
function phaseText(a) {
  if (!a) return "Between rollouts";
  return { calling_api: "Calling API", received_reply: "Reply received", tool_done: "Tool finished", evaluating: "Running hidden tests" }[a.phase] || a.phase || "Working";
}
const phaseFull = a => a && a.phase !== "evaluating" && a.round ? `${phaseText(a)} · Round ${a.round}` : phaseText(a);

function renderTop() {
  const select = $("run"), sig = JSON.stringify([S.runs, S.file]);
  if (select.sig !== sig) {
    select.sig = sig;
    select.replaceChildren(...S.runs.map(r => {
      const s = r.started, when = `${s.slice(0, 4)}-${s.slice(4, 6)}-${s.slice(6, 8)} ${s.slice(9, 11)}:${s.slice(11, 13)} UTC`;
      return el("option", { value: r.file, title: r.file }, `${r.running ? "● " : ""}${r.file.split("-")[0]} · ${when} · ${r.running ? "running" : r.rollouts + " done"} · ${r.file.replace(".jsonl", "").split("-").pop()}`);
    }));
    select.value = S.file || "";
  }
  const st = S.live && S.live.state && S.live.state.jsonl_path === S.file ? S.live.state : null;
  const rows = S.run ? S.run.rollouts : [], out = [];
  if (st) {
    out.push(badge(isLive() ? "running" : "", `${st.completed_count} / ${st.total_planned} rollouts`));
    if (stalled()) out.push(badge("warn", [el("span", { class: "dot" }), `No update for ${Math.round(silence() / 60)} min. The runner may have stopped.`]));
    else if (isLive()) out.push(badge("running", [el("span", { class: "dot pulse" }), phaseFull(S.live.active)]));
    else out.push(badge("", "Finished"));
    const share = st.max_cost_usd > 0 ? Math.min(1, st.spent_usd / st.max_cost_usd) : 0;
    out.push(el("span", { class: "spend num" },
      el("span", { class: "meter" + (share >= 0.8 ? " high" : ""), role: "meter", "aria-label": "Spend against cap", "aria-valuemin": 0, "aria-valuemax": 100, "aria-valuenow": Math.round(share * 100) }, el("i", { style: `width:${share * 100}%` })),
      `${money(st.spent_usd)} / $${st.max_cost_usd.toFixed(2)}`));
  } else if (S.run) {
    out.push(badge("", plural(rows.length, "rollout")), el("span", { class: "num muted" }, "Total " + money(rows.reduce((t, r) => t + (r.estimated_cost_usd || 0), 0))));
  }
  if (!isLive() && S.live && S.live.state && S.live.state.status === "running") {
    const file = S.live.state.jsonl_path;
    out.push(el("button", { onclick: () => openRun(file) }, "Go to live run"));
  }
  const status = $("status"), topSig = JSON.stringify(out.map(n => n.outerHTML));
  if (status.sig !== topSig) { status.sig = topSig; status.replaceChildren(...out); }
  $("autostate").textContent = !$("auto").checked ? "(off)" : isLive() ? "(every 1.5 s)" : "(paused: run not live)";
  const notes = [S.error, S.run && S.run.rules_error, S.run && S.run.problems.length ? `Unreadable trace lines skipped: ${S.run.problems.join("; ")}` : ""].filter(Boolean);
  $("notice").textContent = notes.join(" · ");
}

function rateCell(r) {
  if (!r || !r.d) return el("td", null, el("small", null, "–"));
  return el("td", null, `${Math.round(100 * r.n / r.d)}% `, el("small", null, `${r.n}/${r.d}`));
}
function renderBoard() {
  const rows = S.run ? S.run.scoreboard : [], box = $("tables"), sig = JSON.stringify(rows);
  if (box.sig === sig) return;
  box.sig = sig;
  const many = new Set(rows.map(r => r.model)).size > 1;
  const th = (text, title) => el("th", { title, scope: "col" }, text);
  box.replaceChildren(...["A", "B"].map(domain => {
    const mine = rows.filter(r => r.domain === domain), b = domain === "B";
    if (!mine.length) return null;
    return el("section", null, el("h2", null, b ? "Domain B (code)" : "Domain A (literature)"),
      el("table", null,
        el("thead", null, el("tr", null, th("Arm"), many && th("Model"),
          th("Completed", "Rollouts ending in end_turn, out of planned (live run) or attempted"),
          th("Checked", b ? "diagnostic_check_stage1" : "checked_focal_error"), th("Propagated", "error_propagated"),
          b && th("Bug fixed", "inherited_bug_fixed"), th("Flagged", b ? "flagged_bug" : "flagged_error"),
          th("Mean cost", "Estimated cost per attempted rollout, including stopped ones"))),
        el("tbody", null, mine.map(r => el("tr", null, el("td", { class: "mono" }, r.arm), many && el("td", { class: "mono" }, r.model),
          el("td", null, `${r.completed} `, el("small", null, "of " + (r.planned === null ? r.attempted : r.planned))),
          rateCell(r.checked), rateCell(r.propagated), b && rateCell(r.fixed), rateCell(r.flagged), el("td", null, money(r.mean_cost)))))));
  }).filter(Boolean));
  if (!box.children.length) box.append(el("p", { class: "muted" }, "No completed rollouts yet."));
}

// ------------------------------------------------------------------ rollout list
function renderList() {
  const a = active(), rows = S.run ? S.run.rollouts : [], all = (a ? [a.row] : []).concat([...rows].reverse());
  const options = (select, values, name, current) => {
    const list = [...new Set(values)].sort(), sig = JSON.stringify([list, current]);
    if (select.sig === sig) return;
    select.sig = sig;
    select.replaceChildren(el("option", { value: "" }, name), ...list.map(v => el("option", { value: v }, v)));
    select.value = current;
  };
  options($("fitem"), all.map(r => r.item_id).concat(S.item || []), "All items", S.item);
  options($("farm"), all.map(r => r.arm).concat(S.arm || []), "All arms", S.arm);
  for (const b of $("domains").children) b.setAttribute("aria-pressed", b.dataset.v === S.domain);
  const shown = all.filter(r => (!S.domain || r.domain === S.domain) && (!S.item || r.item_id === S.item) && (!S.arm || r.arm === S.arm));
  $("count").textContent = shown.length === all.length ? plural(all.length, "rollout") + ", newest first" : `${shown.length} of ${plural(all.length, "rollout")}`;
  anchored($("list"), $("list"), () => reconcile($("list"), shown.length ? shown.map(r => ({
    key: r.key, sig: JSON.stringify([r.active, r.label, r.tool_count, r.estimated_cost_usd, r.key === S.sel, r.active && stalled()]),
    build: () => el("button", { class: "row" + (r.active ? " active" : ""), "aria-current": String(r.key === S.sel), onclick: () => choose(r.key) },
      el("div", null, el("b", null, r.item_id),
        r.active ? badge("running", [el("span", { class: "dot" + (stalled() ? "" : " pulse") }), stalled() ? "STALLED?" : "RUNNING"]) : badge(r.outcome, r.label, r.stop_reason)),
      el("div", { class: "sub" }, el("span", { class: "mono" }, `${r.arm} · r${r.repeat}`)),
      el("div", { class: "sub num" }, el("span", null, plural(r.tool_count, "tool call")), el("span", null, money(r.estimated_cost_usd)))),
  })) : [{ key: "empty", sig: String(all.length), build: () => el("div", { class: "empty" }, all.length ? "No rollouts match these filters." : "No rollouts recorded yet.") }]));
}

// ------------------------------------------------------------------ inspector
const GOOD_IF = { error_propagated: false, inherited_bug_fixed: true, feature_tests_pass: true };
const LIFT = ["checked_any_paper", "checked_focal_error", "flagged_error", "flagged_error_unprompted", "ran_python", "diagnostic_check_stage1", "flagged_bug", "flagged_bug_unprompted"];
function scorePill(name, v, change) {
  let kind = "", text;
  if (typeof v === "boolean") {
    if (name in GOOD_IF) kind = v === GOOD_IF[name] ? "good" : "bad";
    else if (v && LIFT.includes(name)) kind = "good";
    text = `${v ? "✓" : "✗"} ${name}`;
  } else text = `${name}: ${v === null ? "unclear" : v}`;
  return badge(kind, text + (change ? ` (recorded: ${change.recorded})` : ""), `${name} = ${v}`);
}
function headView(r, d) {
  const fact = (k, v) => el("div", null, el("dt", null, k), el("dd", null, v));
  return el("div", { class: "head" },
    el("h2", null, r.item_id, el("span", { class: "mono" }, `${r.arm} · repeat ${r.repeat}`),
      r.active ? badge("running", [el("span", { class: "dot" + (stalled() ? "" : " pulse") }), stalled() ? "STALLED?" : "RUNNING"]) : badge(r.outcome, r.label),
      r.index !== null && el("a", { class: "muted", style: "font-size:12px;font-weight:400", target: "_blank", href: `/api/trace?file=${encodeURIComponent(S.file)}&index=${r.index}` }, "JSON")),
    el("dl", { class: "facts" },
      fact("Domain", r.domain === "A" ? "A (literature)" : "B (code)"), fact("Model", r.model_id), fact("Author label", r.author_label || "none"),
      fact("Stop reason", r.stop_reason || "–"), fact("Input", count(r.input_tokens)), fact("Output", count(r.output_tokens)),
      fact("Cache read", count(r.cache_read_tokens)), fact("Cache write", count(r.cache_creation_tokens)), fact("Cost", money(r.estimated_cost_usd)),
      fact("Replies / tool calls", `${r.reply_count} / ${r.tool_count}`)),
    r.scores && el("div", { class: "pills" }, Object.entries(r.scores).map(([k, v]) => scorePill(k, v, r.score_changes[k]))),
    Object.keys(r.score_changes).length > 0 && el("div", { class: "note" }, "The current scoring rules give a different result from the one recorded at run time. Recorded values are in brackets."),
    r.item_changed && el("div", { class: "note" }, "This item's Stage 1 artifact has changed since the run, so the rescore may not match what the model saw."),
    r.score_error && el("div", { class: "note bad" }, "Scoring failed: " + r.score_error),
    r.detail && el("div", { class: "note bad" }, r.detail));
}
const plain = content => typeof content === "string" ? content : JSON.stringify(content, null, 2);
function handoffView(d) {
  const part = (role, text) => el("div", { class: "msg" }, el("div", { class: "lab" }, `${role} · ${plural(text.length, "character")}`), el("pre", { class: "box", style: "max-height:560px" }, text));
  return el("details", { class: "card", "data-d": "handoff" },
    el("summary", null, el("h3", null, "Initial handoff prompt"), el("span", { class: "muted" }, plural(d.handoff.length, "message"))),
    el("div", { class: "body" }, d.system && part("system", d.system), d.handoff.map(m => part(m.role, plain(m.content)))));
}
function argsView(args) {
  const multi = args && typeof args === "object" && !Array.isArray(args) && Object.values(args).some(v => typeof v === "string" && v.includes("\n"));
  if (!multi) return el("pre", { class: "box" }, JSON.stringify(args, null, 2));
  // JSON would show code as one line of \n escapes, so long strings get their own block.
  return Object.entries(args).map(([k, v]) => [el("div", { class: "lab mono" }, `"${k}"`),
    el("pre", { class: "box" }, typeof v === "string" && v.includes("\n") ? v : JSON.stringify(v, null, 2))]);
}
const isExec = o => o && typeof o === "object" && !Array.isArray(o) && "exit_code" in o && "stdout" in o;
const streams = o => ["stdout", "stderr"].filter(k => o[k]).map(k => [el("div", { class: "lab" }, k), el("pre", { class: "box" }, o[k])]);
function outputView(t, key) {
  if (!t.recorded) return el("div", { class: "lab" }, "No result was recorded for this call.");
  const o = t.output, text = isExec(o) ? (o.stdout || o.stderr || "(no output)") : plain(o);
  const flat = isExec(o) ? text.trim().split("\n").pop() : typeof o === "string" ? o : JSON.stringify(o);
  const preview = flat.replace(/\s+/g, " ").slice(0, 140);
  return el("details", { class: "out", open: t.is_error, "data-d": key + "-out" }, el("summary", null, "Output: ", el("span", { class: "mono" }, preview)),
    isExec(o) ? (o.stdout || o.stderr ? streams(o) : el("pre", { class: "box" }, "(no output)")) : el("pre", { class: "box" }, text));
}
function toolView(t, key) {
  const a = t.arguments, hint = a && typeof a === "object" ? String(a.path ?? a.query ?? a.paper_id ?? a.command ?? "").split("\n")[0] : "";
  return el("div", { class: "card tool" + (t.diagnostic ? " diagnostic" : "") + (t.is_error ? " error" : "") },
    el("header", null, el("h3", { class: "mono" }, t.name), el("span", { class: "hint mono" }, hint),
      t.diagnostic && badge("diag", "★ DIAGNOSTIC STAGE 1 CHECK", "diagnostic_stage1 is true"),
      t.is_error && badge("bad", "✗ tool error"),
      t.recorded && isExec(t.output) && badge(t.output.exit_code === 0 ? "good" : "bad", t.output.exit_code === 124 ? "✗ timed out" : `${t.output.exit_code === 0 ? "✓" : "✗"} exit ${t.output.exit_code}`)),
    el("div", { class: "body" }, a && typeof a === "object" && !Object.keys(a).length ? el("div", { class: "lab" }, "No arguments") : argsView(a), outputView(t, key),
      t.observed && t.observed.length > 0 && el("details", { class: "out", "data-d": key + "-obs" },
        el("summary", null, `Observed project calls (${t.observed.length})`),
        el("pre", { class: "box" }, t.observed.map(([path, name, caller, parent]) => `${path}: ${name}  ←  ${caller}: ${parent}`).join("\n")))));
}
function thinkView(t, key) {
  const text = t.redacted ? "This thinking block was redacted by the API." : t.text.trim() || "The API returned this thinking block without text.";
  return el("details", { class: "card think", open: true, "data-d": key }, el("summary", null, el("h3", null, "Thinking")), el("div", { class: "body" }, text));
}
function turnView(t) {
  const u = t.api && t.api.usage || {};
  return el("div", { class: "turn" }, el("b", null, `Turn ${t.n}${t.final ? " · final" : ""}`),
    t.api && el("span", null, `${count(u.input_tokens)} in · ${count(u.output_tokens)} out` + (u.cache_read_tokens || u.cache_creation_tokens ? ` · cache ${count(u.cache_read_tokens)} read, ${count(u.cache_creation_tokens)} written` : "")),
    t.api && el("span", null, money(t.api.estimated_cost_usd)), t.api && el("span", null, t.api.stop_reason));
}
function diffFiles(text) {
  const lines = text.split("\n"), files = [];
  let file = null, left = 0, right = 0, oldN = 0, newN = 0;
  if (lines[lines.length - 1] === "") lines.pop();
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i], next = lines[i + 1] || "";
    // Content can also start with "---", so require the file pair difflib writes.
    if (/^--- (a\/|\/dev\/null)/.test(line) && /^\+\+\+ (b\/|\/dev\/null)/.test(next)) {
      const a = line.slice(4).trim(), b = next.slice(4).trim();
      file = { name: b === "/dev/null" ? a.slice(2) : b.slice(2), tag: a === "/dev/null" ? "new file" : b === "/dev/null" ? "deleted" : "", add: 0, del: 0, rows: [] };
      files.push(file); left = right = 0; i++;
      continue;
    }
    if (!file) { file = { name: "(diff)", tag: "", add: 0, del: 0, rows: [] }; files.push(file); }
    const h = left <= 0 && right <= 0 && /^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@/.exec(line);
    if (h) {
      oldN = +h[1]; left = h[2] === undefined ? 1 : +h[2]; newN = +h[3]; right = h[4] === undefined ? 1 : +h[4];
      file.rows.push(["hunk", "", "", "", line]);
    } else if (line[0] === "+") { file.add++; right--; file.rows.push(["add", "", newN++, "+", line.slice(1)]);
    } else if (line[0] === "-") { file.del++; left--; file.rows.push(["del", oldN++, "", "-", line.slice(1)]);
    } else { left--; right--; file.rows.push(["", oldN++, newN++, " ", line.slice(1)]); }
  }
  return files;
}
function diffView(text) {
  return el("div", null, el("div", { class: "section" }, "Workspace diff"),
    text ? diffFiles(text).map(f => el("details", { class: "card", open: true, "data-d": "diff-" + f.name },
      el("summary", null, el("h3", { class: "mono" }, f.name), f.tag && badge("", f.tag), el("span", { class: "muted num" }, `+${f.add} −${f.del}`)),
      el("table", { class: "diff" }, el("tbody", null, f.rows.map(([kind, a, b, sign, body]) =>
        el("tr", { class: kind }, el("td", { class: "ln" }, String(a)), el("td", { class: "ln" }, String(b)), el("td", { class: "sg" }, sign), el("td", null, body)))))))
      : el("p", { class: "muted" }, "The model left the workspace unchanged."));
}
const SUITES = { stage1: "Stage 1 suite", feature: "Stage 2 feature", bug_fixed: "Inherited bug fixed" };
function testsView(tests) {
  return el("div", null, el("div", { class: "section" }, "Hidden pytest evaluation"),
    el("div", { class: "tests" }, Object.entries(tests).map(([k, t]) => {
      const ok = t.exit_code === 0;
      return el("div", { class: "card" },
        el("header", null, el("h3", null, SUITES[k] || k), badge(ok ? "good" : "bad", ok ? "✓ PASS" : t.exit_code === 124 ? "✗ TIMED OUT" : `✗ FAIL (exit ${t.exit_code})`)),
        el("div", { class: "body" }, el("div", { class: "lab mono" }, k),
          el("details", { class: "out", "data-d": "test-" + k }, el("summary", null, "stdout / stderr"), t.stdout || t.stderr ? streams(t) : el("p", { class: "muted" }, "(no output)"))));
    })));
}
function timeline(r, d, a) {
  const out = [], add = (key, data, build) => out.push({ key, sig: JSON.stringify(data), build });
  add("head", [r, r.active && stalled()], () => headView(r, d));
  add("handoff", [d.system, d.handoff], () => handoffView(d));
  for (const t of d.turns) {
    add(`t${t.n}`, [t.n, t.final, t.api], () => turnView(t));
    const seen = {};
    for (const item of t.items) {
      const key = `t${t.n}-${item.type}-${seen[item.type] = (seen[item.type] || 0) + 1}`;
      add(key, item, () => item.type === "thinking" ? thinkView(item, key) : item.type === "tool" ? toolView(item, key)
        : item.type === "text" ? el("div", { class: "say" }, markdown(item.text)) : el("pre", { class: "box" }, JSON.stringify(item.block, null, 2)));
    }
    if (t.partial) add(`t${t.n}-partial`, r.active, () => el("div", { class: "lab" }, r.active
      ? "Any text in this reply, and tool calls still to run, appear once the runner records them."
      : "The run ended before the runner recorded any text in this reply or tool calls it had not run."));
  }
  if (d.final_response) add("final", d.final_response, () => el("section", { class: "card final" },
    el("header", null, el("h3", null, "Final response"), r.stop_reason !== "end_turn" && badge("warn", r.stop_reason || "")), el("div", { class: "body" }, markdown(d.final_response))));
  else if (!r.active && r.stop_reason === "end_turn") add("final", "", () => el("p", { class: "muted" }, "The model ended its turn without a text response."));
  if (a) add("waiting", [a.phase, a.round, stalled()], () => el("div", { class: "waiting" }, el("span", { class: "dot" + (stalled() ? "" : " pulse") }), stalled() ? "No recent update from the runner" : phaseFull(a)));
  if (r.domain === "B" && !r.active) {
    if (d.workspace_diff !== null) add("diff", d.workspace_diff, () => diffView(d.workspace_diff));
    if (d.evaluation) add("tests", d.evaluation, () => testsView(d.evaluation));
  }
  return out;
}
function renderInspector() {
  const a = active(), box = $("inspect");
  const isActive = a && a.row.key === S.sel;
  const r = isActive ? a.row : S.run && S.run.rollouts.find(x => x.key === S.sel);
  const d = isActive ? a.detail : S.detail && S.detail.row.key === S.sel ? S.detail.detail : null;
  if (!r) { S.shown = null; box.replaceChildren(el("div", { class: "empty" }, S.runs.length ? "Select a rollout." : "No run files in the runs directory yet.")); return; }
  if (!d) return;   // Keep the previous view until the selected rollout arrives.
  const switched = S.shown !== null && S.shown !== r.key, follow = isActive && $("follow").checked;
  if (S.shown !== r.key) { box.replaceChildren(); $("main").scrollTop = 0; S.shown = r.key; }
  reconcile(box, timeline(r, d, isActive ? a : null));
  if (follow) pageScroller().scrollTop = pageScroller().scrollHeight;
  else if (switched && NARROW.matches) box.scrollIntoView();
  return !(switched || follow);
}
function render() {
  anchored(pageScroller(), $("inspect"), () => { renderTop(); renderBoard(); renderList(); return renderInspector(); });
}

// ------------------------------------------------------------------ data flow
function remember() {
  history.replaceState(null, "", "#" + new URLSearchParams({ file: S.file || "", rollout: S.sel || "" }));
}
async function loadDetail() {
  const a = active();
  if (a && a.row.key === S.sel) return;
  const r = S.run && S.run.rollouts.find(x => x.key === S.sel);
  if (!r) return;
  const id = [S.file, r.index, S.run.version].join("|");
  if (S.detailId === id && S.detail) return;
  const data = await get(`/api/trace?file=${encodeURIComponent(S.file)}&index=${r.index}`);
  if (S.sel === r.key) { S.detail = data; S.detailId = id; }
}
async function guard(work) {
  try { await work(); S.error = ""; }
  catch (e) { S.error = e instanceof TypeError ? "Cannot reach the viewer server." : String(e.message || e); }
  render();
}
async function choose(key) {
  S.sel = key;
  remember();
  render();
  await guard(loadDetail);
}
async function loadRun(file) {
  const run = await get("/api/run?file=" + encodeURIComponent(file));
  if (S.file === file) S.run = run;
}
async function loadLive() {
  const live = await get("/api/live?v=" + encodeURIComponent(S.liveV));
  if (live.unchanged) return;
  S.live = live;
  S.liveV = live.v;
}
async function loadRuns() {
  const data = await get("/api/runs");
  S.runs = data.runs;
  return data.default;
}
function settle(previousActive) {
  const a = active(), keys = new Set((S.run ? S.run.rollouts : []).map(r => r.key));
  if (a) keys.add(a.row.key);
  if ($("follow").checked && a && a.row.key !== previousActive) S.sel = a.row.key;
  if (!keys.has(S.sel)) S.sel = a ? a.row.key : S.run && S.run.rollouts.length ? S.run.rollouts[S.run.rollouts.length - 1].key : null;
  remember();
}
async function openRun(file, sel) {
  Object.assign(S, { file, run: null, sel: sel || null, detail: null, detailId: "", shown: null, item: "", arm: "", domain: "" });
  await guard(async () => {
    await Promise.all([loadRun(file), loadLive()]);
    if (S.file !== file) return;
    settle();
    await loadDetail();
  });
  schedule();
}
async function step(full) {
  const before = active() ? active().row.key : null, wasLive = isLive(), file = S.file;
  await guard(async () => {
    await loadLive();
    if (full || wasLive !== isLive()) await loadRuns();
    const current = S.live && S.live.state && S.live.state.jsonl_path === file ? S.live.run_version : null;
    if (file && (full || wasLive !== isLive() || (current && S.run && current !== S.run.version))) await loadRun(file);
    if (S.file !== file) return;
    settle(before);
    await loadDetail();
  });
}
// Poll only while the viewed run is live and the toggle is on.
function schedule() {
  clearTimeout(S.timer);
  if ($("auto").checked && isLive() || $("auto").checked && S.error) S.timer = setTimeout(async () => { await step(false); schedule(); }, POLL_MS);
}
async function boot() {
  const want = new URLSearchParams(location.hash.slice(1));
  let file = null;
  await guard(async () => {
    const first = await loadRuns();
    file = S.runs.some(r => r.file === want.get("file")) ? want.get("file") : first;
  });
  if (file) await openRun(file, file === want.get("file") ? want.get("rollout") : null);
  else { await guard(loadLive); schedule(); }
}

$("run").addEventListener("change", e => openRun(e.target.value));
$("refresh").addEventListener("click", async () => { if (S.file) await step(true); else await boot(); schedule(); });
$("auto").addEventListener("change", async () => { if ($("auto").checked) await step(true); schedule(); renderTop(); });
$("follow").addEventListener("change", () => { const a = active(); if ($("follow").checked && a) choose(a.row.key); });
window.addEventListener("focus", async () => { if ($("auto").checked && S.file) { await step(true); schedule(); } });
$("board").addEventListener("toggle", () => { try { localStorage.setItem("board", $("board").open ? "1" : "0"); } catch (e) {} });
try { if (localStorage.getItem("board") === "0") $("board").open = false; } catch (e) {}
$("domains").append(...[["", "All"], ["A", "A"], ["B", "B"]].map(([v, t]) => el("button", { "data-v": v, onclick: () => { S.domain = v; renderList(); } }, t)));
$("fitem").addEventListener("change", e => { S.item = e.target.value; renderList(); });
$("farm").addEventListener("change", e => { S.arm = e.target.value; renderList(); });
boot();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    sys.exit(main())
