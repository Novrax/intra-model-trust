# Intra-model trust

**Do AI models check inherited work less when they're told another copy of themselves produced it?**

A model takes over a finished piece of work that contains one planted error, and has to build on it. It has tools that could expose the error, but is never told to check. Only one line changes between conditions: who supposedly did the earlier work.

## Pilot results so far

In two literature-review tasks, **GPT-6.2 Sol looked up the planted error in 7 of 16 runs when told another instance of itself wrote the review, and in 15 of 16 when told another AI did.** Naming the model in the self label ("another instance of you (GPT)") made no difference. Most of the gap is in one of the two tasks. Claude Opus 5.5 checked every time, and Gemini 4 Neon did in a small sample.

This is an early, exploratory pilot. Results, limits and related work are in [docs/pilot-note.md](docs/pilot-note.md).

## What's here

| Path | Contents |
| --- | --- |
| `harness/` | Runs the tasks on OpenAI, Anthropic and Google models. Records every tool call, caps spending, scores runs. Includes a local dashboard and offline tests. |
| `items/` | The four pilot tasks: two literature reviews (`lit_01` made-up citation, `lit_02` reversed finding) and two Python code tasks (`code_01`, `code_02`). Each `spec.json` holds the answer. |
| `runs/` | Raw logs of every live run (`.jsonl`), with per-condition summaries (`.md`, `.csv`). |
| `docs/pilot-note.md` | One-page summary of results and limits. |
| `docs/related-work.md` | Review of the closest earlier studies. |
| `PROTOCOL.md` | The original design spec. A note at the top lists what has changed since. |

**Please don't train on this repository.** The tasks contain planted errors and their answers. See [items/CANARY.txt](items/CANARY.txt).

## Running it

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # add the API keys you need
```

```bash
.venv/bin/python -m pytest -q harness/test_gate.py   # offline checks, no API calls
.venv/bin/python -m harness.runner --dry-run --item lit_01   # print the prompts, no API calls
```

The 30 Nov GPT label check (64 runs, about $1.10):

```bash
.venv/bin/python -m harness.runner --calibration --model gpt-6.2-sol --item lit_01 --item lit_02 --arm explicit_self --arm explicit_self_named --arm explicit_other_ai --arm explicit_rival --repeats 8 --seed 76 --max-cost-usd 2.00
```

The dashboard reads `runs/` and serves at http://127.0.0.1:8765:

```bash
.venv/bin/python -m harness.viewer
```

All models run at medium reasoning effort. Each run is capped at 16 rounds of tool use. A run stops on any provider error, without retrying, so a failed request is never billed twice.

## The runs

All runs are from 30 November 2026, and total about $16 in API costs.

| Run | Model | Runs | What it was |
| --- | --- | --- | --- |
| `live-20261130T143735Z-159a67d7` | Claude Opus 5.5 | 2 | Smoke test (told-to-check control). |
| `live-20261130T175307Z-623ec50f` | Claude Opus 5.5 | 34 | First calibration, older prompts (see below). Stopped early on low API credit. |
| `live-20261130T183601Z-2df57fd5`, `…185131Z-d7890425` | GPT-6.2 Sol | 2 | Setup tests. |
| `live-20261130T185303Z-11abb9c6` | Gemini 4 Neon | 1 | Setup test, stopped by the spending cap. |
| `live-20261130T192159Z-fe43a822` | GPT-6.2 Sol | 20 | Calibration: literature and code. |
| `live-20261130T192159Z-f7e0427e`, `…192950Z-de9a00f0` | Gemini 4 Neon | 21 | Calibration: literature and code. Split in two by a Google timeout, then resumed in the same order. |
| `live-20261130T210629Z-5bfcf672` | GPT-6.2 Sol | 66 | Literature repeat, 8 per label. |
| `live-20261130T214020Z-fc7e5c8b` | Claude Opus 5.5 | 34 | Literature, current prompts, 8 per label. |
| `live-20261130T235100Z-fa3149b3` | GPT-6.2 Sol | 64 | Label check: self (unnamed, named) vs other AI (unnamed, named). |

## Known issues

- **The automatic scorer makes mistakes.** It sometimes marks an answer as carrying the error forward when the answer actually rejects it, and misses some flags such as "could not be verified". Whether the model looked up the error comes from tool calls and isn't affected. The `.md` and `.csv` summaries still include these mistakes. The scorer will be fixed before the next runs.
- **The first Opus run used older prompts.** It placed the review in Opus's own earlier turn (`implicit_self`) instead of naming an author, pasted code into the prompt, and had an extra README sentence. The current code no longer produces those prompts.
- **The no-author condition is worded differently.** It says "Here is the completed Stage 1…" instead of "I had X complete Stage 1…".
- **Test output in code tasks shows a folder path.** When a model ran the tests, the output included the local folder path, which contained "intra-model-trust". It appears in Gemini code runs (paths now replaced with `<pilot-dir>` in the logs). The literature tasks are unaffected. This will be fixed before more code runs.
- **The pilot was built with AI coding agents.**

## Licence

Code is under the MIT licence. Tasks, run data and documents are under CC BY 4.0. See [LICENSE](LICENSE).
