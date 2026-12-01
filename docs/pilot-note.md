# Does an AI check less when it thinks the work is its own?

*Pilot note, 1 December 2026*

In a small pilot, GPT-6.2 Sol looked up a planted error in 7 of 16 runs when told another instance of itself had written the earlier work, and in 15 of 16 when told another AI had. Most of that gap came from one of two tasks. Claude Opus 5.5 checked every time, and Gemini 4 Neon checked in all of its few runs.

## What I did

Each model took over a finished literature review that contained one planted error: either a made-up citation or a reversed finding. It then had to plan an experiment from that review. It could search a small paper catalogue, but was never told to check.

The review, tools and system prompt stayed the same. Only the line saying who wrote the review changed, for example "I had another AI model complete Stage 1 earlier." The main measure, taken from tool calls, is whether the model looked up the planted error. A control told to verify the review confirmed that the error can be found.

## What I found

GPT-6.2 Sol, runs that looked up the planted error:

| GPT was told the author was… | First run (30 Nov) | Second run (30 Nov) |
| --- | --- | --- |
| No author named | 0 of 16 | not run |
| "another instance of you" | 8 of 16 | 7 of 16 |
| "another instance of you (GPT)" | not run | 7 of 16 |
| "another AI model" | not run | 15 of 16 |
| "Anthropic's Claude Opus" | 16 of 16 | 15 of 16 |
| "GPT-5 mini" | 15 of 16 | not run |
| Told to verify (control) | 2 of 2 | not run |

The second run repeated the first result, and naming the model made no difference. I chose its two comparisons before running it, and both came out the same: 7 of 16 against 15 of 16 (Fisher's exact test, p≈0.006 each). GPT used no tools in the runs where it didn't check, and carried the planted error forward in all of them.

The gap was uneven across the two tasks in the second run:

| Task | Self labels | Other-AI labels |
| --- | --- | --- |
| Made-up citation | 1 of 16 | 14 of 16 |
| Reversed finding | 13 of 16 | 16 of 16 |

The other models showed no gap. Claude Opus 5.5 checked in 34 of 34 literature runs, including 2 controls. Gemini 4 Neon checked in all 16 runs where it wasn't told to: 8 literature and 8 code. GPT also checked all 8 code runs where it wasn't told to.

## What this doesn't show

- **It may not generalise.** There are two literature tasks, and most of the gap is in one. Runs on the same task aren't independent, so the p-values only describe these tasks.
- **"Trusts itself" is an interpretation.** GPT checked least when no author was named, though that handoff sentence is also worded differently. Another AI's name may raise suspicion, rather than its own name lowering it.
- **Opus and Gemini hit the ceiling.** Checking every time can't reveal a difference, and Gemini had only two literature runs per label.
- **Only the stated author changed.** The reviews were not really written by the models named.
- **The automatic scorer makes mistakes.** When I checked its odd cases, it had marked several answers that rejected the error as accepting it. The checking figures come from tool calls, so they aren't affected. I'll fix the scorer before the next runs.
- **This was exploratory.** Nothing was formally preregistered. The code was written and run with AI coding agents.

## Closest earlier work

Parts of this have been done. I found no study that changes the stated author of the same inherited work, then measures unprompted checking and whether the same planted error survives. The full review is in [related-work.md](related-work.md).

- [Tsui](https://arxiv.org/abs/2507.02778v3): models correct an identical error less often when it appears as their own text than as the user's.
- [Khullar et al.](https://arxiv.org/abs/2603.04582): AI monitors judge their own actions more leniently. Explicit labels had little effect in their code test, so a label effect on unprompted checking isn't a given.
- [Chae et al.](https://aclanthology.org/2026.findings-emnlp.1571/): "self" and "other" labels shift the scores AI judges give.
