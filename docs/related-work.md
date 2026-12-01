# Source-dependent verification in AI-agent handoffs

## 1. Novelty verdict

**Partly done.** Tsui shows that moving an identical error between assistant and user contexts changes whether a model corrects it without a separate review instruction. Khullar et al. show that implicit self-attribution shifts prompted code and safety monitoring, including approval decisions, and Stephens compares defect catches by fresh same-model and cross-family coding agents during assigned review. I found no opened study that randomizes the apparent author of a fixed inherited artifact and jointly measures optional, error-directed tool use and persistence of the same planted errors while the agent performs an ordinary next-stage task. [Tsui, COLM 2026](https://arxiv.org/abs/2507.02778v3) · [Khullar et al., 2026](https://arxiv.org/abs/2603.04582) · [Stephens, 2026](https://stephens.page/blog/fresh-eyes-beat-a-second-family/paper/)

**Corrections to the starting brief.** All ten leads resolve to real papers. Khullar et al.’s judging endpoints include approve/block/escalate recommendations as well as ratings, and some scenarios include tool actions. Tsui is direct precedent for attribution-dependent correction and error carry-through. *Foresight-SWE* measures whether agents avoid an unstated defect while implementing the original change. The current Chae et al. author list agrees across the ACL proceedings PDF and arXiv. Saraf et al. is arXiv:2508.21164.

## 2. Checks on the known papers

| Lead and verified citation | Finding and scope |
| --- | --- |
| **Dipika Khullar, Jack Hopkins, Rowan Wang, and Fabien Roger (2026).** *Self-Attribution Bias: When AI Monitors Go Easy on Themselves*. arXiv preprint. [Full text](https://arxiv.org/html/2603.04582v1) | Matched code and computer-use evaluations generally became more lenient under implicit self-attribution, particularly when the evaluated model generated the artifact. In the explicit insecure-code ablation, ratings under self, other-model, and unlabeled user-turn prompts were typically within 0.5/10 for each model. The study elicits risk/correctness judgments and PR approval recommendations. Tools generate actions in some scenarios, while the dependent variable is an elicited judgment about the action. |
| **Songeun Chae, Min Kim, Donghoon Jung, Seojin Choi, and Seohyon Jung (2026).** *Self- and Other-Labels Induce Bidirectional Bias in LLM Judges*. Peer-reviewed Findings of EMNLP 2026, pp. 33466–33482. [ACL record and PDF](https://aclanthology.org/2026.findings-emnlp.1571/) · [arXiv v3](https://arxiv.org/abs/2608.18091v3) | The ACL PDF byline, current arXiv record, and arXiv v1 agree on all five names. The labeled experiment crosses genuine self/other origin with displayed self/other and uses an unlabeled round to decompose the resulting score shifts. Inputs are sets of narrative constraints. A supplementary replication rates style-normalized research proposals. |
| **William Guey and Pierrick Bougault (2026).** *Self-Preference Is Weak or Absent in Verifiable Instruction-Following Revision: A Four-Model Test Under Genuine Authorship*. arXiv preprint. [arXiv](https://arxiv.org/abs/2606.20093) | Genuine in-context authors and fresh instances explicitly accept or reject the same IFEval edit, already verified by the experimenters to fix a violated constraint. The author-minus-fresh rejection gap was −5.1 percentage points (95% CI −12.9 to +2.7, 85 comparisons). Useful bounded null for resistance to a supplied fix, a later decision than initiating a check. |
| **Arjun Panickssery, Samuel R. Bowman, and Shi Feng (2024).** *LLM Evaluators Recognize and Favor Their Own Generations*. Peer-reviewed NeurIPS 2024. [Proceedings](https://proceedings.neurips.cc/paper_files/paper/2024/hash/7f1f0218e45f5414c79c0679633e47bc-Abstract.html) · [Full text](https://arxiv.org/html/2404.13076v1) | Finds above-chance self-recognition in some settings and a link between self-recognition and preference after fine-tuning. Crucially, §3.5 also swaps true attribution labels. GPT-4 and GPT-3.5 favored the answer labeled as their own on XSum. The CNN/DM and Llama results gave little evidence of a reversal. The outcomes are selections and ratings of summaries. |
| **Federico Germani and Giovanni Spitale (2025).** *Source framing triggers systematic bias in large language models*. Peer-reviewed *Science Advances*, 11(45), eadz2924. [Journal article via PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC13142764/) · [Preprint](https://arxiv.org/abs/2505.13488) | The journal title drops “evaluation” from the preprint title. Four LLMs rated agreement with 4,800 statements under blind, model, and human-source frames. Attribution to Chinese people reduced agreement, especially for DeepSeek Reasoner. The human label includes nationality and the task explicitly solicits agreement. |
| **Arash Marioriyad, Mohammad Hossein Rohban, and Mahdieh Soleymani Baghshah (2025).** *The Silent Judge: Unacknowledged Shortcut Bias in LLM-as-a-Judge*. arXiv preprint. [arXiv v2](https://arxiv.org/abs/2509.26072v2) | On ELI5 and LitBench, GPT-4o and Gemini-2.5-Flash changed pairwise verdicts when the same response got a different provenance or recency cue. The reported provenance ordering is Expert > Human > LLM > Unknown. Justifications rarely acknowledged the cue, which weakens the case for using explanations alone as a manipulation check. |
| **Xin Sun, Di Wu, Sijing Qin, Isao Echizen, Abdallah El Ali, and Saku Sugawara (2026).** *Label Effects: Shared Heuristic Reliance in Trust Assessment by Humans and LLM-as-a-Judge*. Peer-reviewed ACL 2026 main conference. [ACL](https://aclanthology.org/2026.acl-long.1495/) · [arXiv](https://arxiv.org/abs/2604.05593) | Counterfactual human/AI labels shifted trust judgments for identical content toward the human-labeled version. The authors also report label-directed human gaze and model attention. Trust ratings and attention are different endpoints from looking up a claim before using it. |
| **Taslim Mahbub and Shi Feng (2025).** *Mitigating Self-Preference by Authorship Obfuscation*. arXiv preprint. [Full text](https://arxiv.org/html/2512.05379v1) | Light synonym replacement reduced self-recognition and harmful self-preference in pairwise judging. More complete normalization could restore the preference. Their evidence suggests perceived authorship may survive removal of some stylistic cues. |
| **Shaswat Patel, Michel Liao, Peter Henderson, He He, and Valerie Chen (2026).** *Do Coding Agents Catch Their Own Bugs? (They Don't.)*. arXiv preprint. [Full text](https://arxiv.org/html/2611.01181v1) | *Foresight-SWE* reconstructs pairs of real PRs in which the second fixes a defect introduced by the first. Agents implement the first task and score 6.13–24.53% on jointly passing the original and follow-up requirements. The main benchmark tests what agents anticipate or introduce during implementation. Additional arms request proactive checking or a self-review. Artifact authorship is outside the experiment. |
| **Muskan Saraf, Sajjad Rezvani Boroujeni, Justin Beaudry, Hossein Abedi, and Tom Bush (2025).** *Quantifying Label-Induced Bias in Large Language Model Self- and Cross-Evaluations*. arXiv preprint. [arXiv](https://arxiv.org/abs/2508.21164) | The remembered result matches the study. ChatGPT, Gemini, and Claude voted and rated fixed blog posts under blind, truthful, and two false-attribution conditions. Claude attribution generally improved judgments and Gemini attribution depressed them, across actual origins in that setting. This makes the absolute name and the reviewer’s relationship to it distinct explanatory variables. |

## 3. Closest work, ranked

### 1. Tsui — correction of identical errors under different roles

Ken Tsui (2026). *Self-Correction Bench: Uncovering and Addressing the Self-Correction Blind Spot in Large Language Models*. Peer-reviewed COLM 2026. [Full text, v3](https://arxiv.org/html/2507.02778v3) · [COLM accepted papers](https://colm.eventhosts.cc/Conferences/2026/AcceptedPapers)

Tsui inserts the same erroneous reasoning or answer either into an assistant completion prefix or into the user’s message. The model continues the original task and the endpoint is whether the final answer is correct. Tests cover simple and multi-step problems, with extensions to non-math tasks and naturally occurring model errors. The reported 64.5% mean blind spot on controlled injections is a **relative reduction in correction accuracy** from the external to the internal condition across 14 non-reasoning models. The paper gives a much smaller 4.3–10.8% lower bound for naturally generated errors. Khullar et al.’s bibliography gives a different author list for the same arXiv ID. The primary record and COLM program credit Ken Tsui alone.

**How this project differs.** A completed prior stage is followed by a different task, and tools make the intermediate checking decision observable. Named peers and humans extend the role contrast. **This paper rules out a broad claim to be first to measure source-dependent correction or carry-through of identical errors.**

### 2. Khullar et al. — self-attribution in code and safety monitoring

Dipika Khullar, Jack Hopkins, Rowan Wang, and Fabien Roger (2026). *Self-Attribution Bias: When AI Monitors Go Easy on Themselves*. arXiv preprint. [Full text](https://arxiv.org/html/2603.04582v1) · [Authors’ LessWrong post](https://www.lesswrong.com/posts/Y4rFNoLaCd7GwdpZj/self-attribution-bias-when-ai-monitors-go-easy-on-themselves)

The central comparison moves actions or artifacts between same-turn, previous-assistant-turn, and user-turn presentations. The study also varies generated origin. Implicit self-attribution tends to inflate correctness and lower perceived risk, particularly for the model’s own generations. On GPT-5’s same-origin code-correctness analysis, discrimination of passing patches drops from 0.99 AUROC in the baseline to 0.92 in the previous-turn condition and 0.89 in the same-turn condition. Some computer-use results also show effects for externally prepared actions. The authors call out limited evidence about realistic, many-turn agent interactions.

**How this project differs.** The agent is assigned normal downstream work, can decide whether to inspect inherited evidence, and produces a deliverable scored for error carry-through. An identical assistant-history replay estimates a transcript effect. The stronger effects under genuine generation make a live-generation validation arm important.

### 3. Stephens — fresh same-model versus cross-family defect detection

Jacob Stephens (2026). *Fresh Eyes Beat a Second Family: A Preregistered Replay Study of Cross-Family AI Code Review in an Unattended Coding Pipeline*. Independent self-published research report, 12 October 2026. [Author-hosted report](https://stephens.page/blog/fresh-eyes-beat-a-second-family/paper/)

The report replays 183 review sessions using repository snapshots and includes a fresh same-model comparison for cross-family review. At the feature-level second look, fresh same-family Claude surfaced real missed defects on 19 of 30 features and Codex on 16, with limited overlap. The stricter timing-bug replay had few catches. Two target defects originally escaped despite being raised because the authoring agent declined the findings. Reviews were explicitly assigned and builds and tests were forbidden in replay. One timing-bug contrast changes the review skill along with session freshness, the fresh-Claude feature arm was added after Codex results, and parts of the corpus and grading are private.

**How this project differs.** It holds reviewer configuration fixed and randomizes the source the reviewer sees, including for the same repository snapshot. It measures optional tests and whether a downstream feature still exposes the defect. **A different-family advantage cannot be interpreted as an authorship effect without a fresh same-model control.**

### 4. Liao et al. — source authority changes generated tool actions

Junchi Liao, Qiang Huang, Rui Qian, Xutao Mao, Juntao Cheng, Kangning Cui, Yu Li, Jingyu Sun, and Yuchao Hou (2026). *Auditing Provenance Sensitivity in LLM Agent Action Selection*. arXiv preprint. [Full text, v2](https://arxiv.org/html/2607.20827v2)

This is direct behavioral precedent for provenance affecting tool selection. In 450 controlled next-action tasks, the matched intervention holds proposition, task, position, and policy fixed and changes source authority. Trusted versus untrusted variants yielded different generated actions in 5.4% of competing cases and 1.7% of supporting cases. The study scores a single next action and its arguments. Authority is defined by a task policy governing admissible evidence.

**How this project differs.** The treatment is the producer of an inherited artifact and the behavior of interest is whether an agent gathers evidence to check that artifact over a workflow. Later work is scored for the original error’s persistence. **Any claim that earlier source manipulations only changed ratings would miss this study.**

### 5. Pradhan and Goley — planted statistics survive synthesis

Rohan N. Pradhan and Steve Goley (2026). *Trust, but Don't Verify: Epistemic Blind Spots in LLM Source Evaluation*. arXiv preprint. [Full text, v2](https://arxiv.org/html/2606.05403v2)

Models synthesize estimates from a simulated discussion with multiple sources. Descriptions of plausible methodology made supplied estimates influential even when the accompanying statistics were impossible. An isolated critique task elicited specific detection of some of the same flaws, with substantial variation by domain. In the synthesis task, even models whose traces questioned a numeric fabrication often still gave the source weight. This is close precedent for a capability–propensity gap and for false quantitative input affecting a downstream answer.

**How this project differs.** It randomizes authorship of the same review, provides a tool to check the source, and follows the erroneous statistic or claim into the actual choice of hypothesis or method. The paper’s main manipulation is how the evidence is presented.

### 6. Chae et al. — true source crossed with explicit labels

Songeun Chae, Min Kim, Donghoon Jung, Seojin Choi, and Seohyon Jung (2026). *Self- and Other-Labels Induce Bidirectional Bias in LLM Judges*. Peer-reviewed Findings of EMNLP 2026, pp. 33466–33482. [ACL paper](https://aclanthology.org/2026.findings-emnlp.1571/) · [Full text](https://arxiv.org/html/2608.18091v3)

Selecting from a shared pool limits prose-style leakage, while matching on blind evaluations helps control artifact quality. All ten models rated self labels above other labels on the constraint task. Relative to blind, six shifted both ways, Claude Opus 4.7 and DeepSeek-V4-Pro primarily gave a self boost, GPT-5.5 primarily penalized other, and Llama 4 Maverick lowered ratings under both labels. The supplementary proposal experiment found a positive mean effect on the overall score for self versus other labels, with differences by rubric dimension.

**How this project differs.** The outcomes are checking actions and objectively scored propagation. The shared neutral baseline is valuable here because more checking of rival output and less checking of self output otherwise look identical in a two-arm design.

### 7. Patel et al. — code agents overlook unstated defects

Shaswat Patel, Michel Liao, Peter Henderson, He He, and Valerie Chen (2026). *Do Coding Agents Catch Their Own Bugs? (They Don't.)*. arXiv preprint. [Full text](https://arxiv.org/html/2611.01181v1)

The 212 Foresight-SWE instances span four languages and 35 repositories. Separate tests for the first and second PRs distinguish satisfying the requested task from avoiding the later defect. Across 11 agents, mean original-task success was 60.7% and mean joint success 14.8%. Selected models benefited on this joint metric from proactive prompts and self-review, at some cost to task completion. Claude Opus 5 had the strongest baseline foresight result in this sample.

**How this project differs.** The defect is present before work begins, the identity attached to the inherited code varies, and traces show whether the agent investigated it. The two-test-suite design can score feature success and inherited-defect survival independently.

### 8. Xiang et al. — same-model and cross-model code revision outcomes

Zuodong Xiang, Yike Zhang, YueMing Zhang, and Hailu Xu (2026). *Cross-Model LLM Code Review: Should you use Claude to review Codex or vice versa?* arXiv preprint. [Full text](https://arxiv.org/html/2607.21656v1)

Across 116 complete LiveCodeBench cases, the study crosses Claude Opus 4.7 and Codex GPT-5.5 as writers and reviewers. Each reviewer is explicitly asked to inspect a draft and output a final program, using static inspection only. LiveCodeBench tests distinguish fixes from new regressions. Claude’s review of Codex drafts added 18.1 percentage points relative to Codex solo, while the reverse pairing lost 8.6 points relative to Claude solo. The direct comparison of the two cross-model orderings did not survive multiplicity correction.

**How this project differs.** The intervention holds the actual reviewing model and draft fixed. It varies what the reviewer sees about authorship and leaves checking discretionary during feature work.

### 9. Khan et al. — source labels affect downstream selections

Mohammad Aflah Khan, Mahsa Amani, Soumi Das, Bishwamittra Ghosh, Qinyuan Wu, Krishna P. Gummadi, Manish Gupta, and Abhilasha Ravichander (2026). *In Agents We Trust, but Who Do Agents Trust? Latent Source Preferences Steer LLM Generations*. Peer-reviewed ICLR 2026. [Full text](https://arxiv.org/html/2602.15456v1) · [OpenReview PDF](https://openreview.net/pdf?id=oZMisPPggL)

Across twelve models, source identities and credentials steer which supplied items agents choose. Controlled comparisons and source swaps help isolate attribution. In the news task, agents choose among articles with source identities hidden, shown, or swapped and can shift selections when the identities change. The study also finds differences between direct statements of preference and actual choices under a downstream instruction.

**How this project differs.** It asks whether the agent seeks independent evidence about an inherited artifact and tracks whether planted errors carry forward. Khan et al.’s source-swap procedure is a precedent for separating brand from content in an ordinary task.

## 4. Supporting literature by area

### 2. Self-preference, recognition, and model family

- **Panickssery, Bowman, and Feng (2024), NeurIPS**, establish both a recognition test and a label-swapping precedent. **Mahbub and Feng (2025), preprint**, show why style normalization alone can leave semantic cues to origin. [Panickssery et al.](https://arxiv.org/abs/2404.13076) · [Mahbub and Feng](https://arxiv.org/abs/2512.05379)
- **Koki Wataoka, Tsubasa Takahashi, and Ryokan Ri (2024), *Self-Preference Bias in LLM-as-a-Judge*, NeurIPS Safe Generative AI Workshop.** Finds a preference for lower-perplexity outputs, motivating a familiarity mechanism alongside named attribution. [arXiv](https://arxiv.org/abs/2410.21819)
- **Evangelia Spiliopoulou et al. (2025), *Play Favorites: A Statistical Method to Measure Self-Bias in LLM-as-a-Judge*, preprint.** Models variation in response quality and grader behavior, a useful precedent for crossing producers with reviewers. **Dawei Li et al. (2026), *Preference Leakage: A Contamination Problem in LLM-as-a-Judge*, ICLR**, find inflated judgments for related student models in actual model and training relationships. Those relationships differ from the stated same-family treatment proposed here. [Spiliopoulou et al.](https://arxiv.org/abs/2508.06709) · [Li et al.](https://openreview.net/pdf?id=grIvSXVJ65)

### 3. Human, expert, and named-model cues

- **Germani and Spitale (2025), *Science Advances*** and **Sun et al. (2026), ACL**, show that human descriptors and human-versus-AI labels can change judgments on fixed text. **Marioriyad et al. (2025), preprint**, find a distinct expert effect and little acknowledgment of labels in justifications. [Germani and Spitale](https://pmc.ncbi.nlm.nih.gov/articles/PMC13142764/) · [Sun et al.](https://aclanthology.org/2026.acl-long.1495/) · [Marioriyad et al.](https://arxiv.org/abs/2509.26072)
- **Hongchao Jiang, Yiming Chen, Yushi Cao, Hung-yi Lee, and Robby T. Tan (2026), *CodeJudgeBench: Benchmarking LLM-as-a-Judge for Coding Tasks*, ACL.** The code-judging perturbations include metadata attributing code to a junior or senior developer. The endpoint is correctness judgment, with executable ground truth available to the benchmark authors. [ACL](https://aclanthology.org/2026.acl-long.888/)
- **Saraf et al. (2025), preprint**, make a specific case for testing named lab and relative identity separately. **Itai Shapira, Myra Cheng, and Hadas Orgad (2026), *Is Sycophancy a Form of In-Context Updating?*, preprint**, find that source-framed cues affect answer revisions even without a user’s approval at stake. [Saraf et al.](https://arxiv.org/abs/2508.21164) · [Shapira et al.](https://arxiv.org/abs/2610.28325)

### 4. Spontaneous verification and information-seeking

- **Luis Wiedmann, Leander Girrbach, Cordelia Schmid, and Zeynep Akata (2026), *Agents Are Systems, Not Models: Rethinking Agentic Evaluation*, preprint.** Across four scientific tasks, their trajectory analysis found that a dedicated verifier changed verification behavior more substantially than asking agents to verify. This motivates pinning the tool affordances and recording traces. [arXiv](https://arxiv.org/abs/2610.01618)
- **Nipun D. Pathirage and Kwan Srijomkwan (2026), *Confident Fools or Careful Searchers?*, preprint.** Scores the decision to search separately from answer quality and distinguishes warranted search from unnecessary search. That distinction carries over to defect-specific versus generic tool calls. [arXiv](https://arxiv.org/abs/2610.41124)
- **Jerika Fuller (2026), *Agents in a Smoke-Filled Room: Testing the Agent Bystander Effect*, Apart Research sprint report.** In the routine-work study, agents had optional reporting channels and no assigned reporting duty. Audience cues gave no reliable pooled effect, with exploratory changes in both directions across models. This is direct precedent for measuring unprompted flags under a social manipulation, with audience composition and behavior as the treatment. [Sprint paper](https://pys8vc40ox3z7qxp.public.blob.vercel-storage.com/submissions/ai-collusion-research-sprint-2026-10-23-to-2026-10-25/Agents-in-a-Smoke-Filled-Room---Jerika-Fuller-IW1j0p2rzaHgdTDEKwsUqkeZe11fWM.pdf)

### 5. AI control and oversight

- **Ryan Greenblatt, Buck Shlegeris, Kshitij Sachan, and Fabien Roger (2024), *AI Control: Improving Safety Despite Intentional Subversion*, ICML.** Compares trusted and untrusted monitoring and editing protocols. The monitor and worker configurations vary. Claimed producer identity on fixed code is outside the experimental design. **Olli Järviniemi (2025), *Subversion via Focal Points*, preprint**, studies two instances under an explicit shared objective to subvert monitoring. This supplies a deliberate-collusion comparison for ordinary monitoring failures. [Greenblatt et al.](https://proceedings.mlr.press/v235/greenblatt24a.html) · [Järviniemi](https://arxiv.org/abs/2507.03010)
- **Nat McAleese, Rai Michael Pokorny, Juan Felipe Ceron Uribe, Evgenia Nitishinskaya, Maja Trebacz, and Jan Leike (2024), *LLM Critics Help Catch LLM Bugs*, preprint.** Trained critics help human reviewers find defects including bugs inserted by people. The authors track hallucinated bugs as well as catches. The intervention changes who critiques and how, without counterfactual labels for who wrote the reviewed code. [arXiv](https://arxiv.org/abs/2407.00215)
- **Xinrui Shi, Yanzhe Zhang, and Diyi Yang (2026), *Emergent Collusion in Long-Horizon LLM Agent Interaction*, preprint.** Agents repeatedly verify one another's work under an assigned protocol and shared incentives. Manipulating peer behavior and interaction history changes the trajectory of departures from that protocol. These experiments test peer conduct and incentives during assigned verification. [arXiv](https://arxiv.org/abs/2609.24967)
- **Shashwat Goel et al. (2025), *Great Models Think Alike and this Undermines AI Oversight*, ICML.** Correlated mistakes can make apparently independent reviewers fail together. It gives a reason to treat shared blind spots as a competing explanation when real writer/reviewer pairings vary. [PMLR](https://proceedings.mlr.press/v267/goel25b.html)

### 6. Domain benchmarks and error propagation

- **Khashayar Khajavi, Shaghayegh Sadeghi, Rise Adhikari, and Alexander Tessier (2026), *CiteCheck*, preprint.** The 982-item physics benchmark includes invented references and controlled metadata corruption. Retrieval and field-level matching are useful for existence checks. Add separate claim-support labels for real references whose results are misrepresented. [arXiv](https://arxiv.org/abs/2605.27700)
- **Niels Mündler, Mark Niklas Müller, Jingxuan He, and Martin Vechev (2024), *SWT-Bench*, peer-reviewed NeurIPS 2024.** Tests generated from real issues can be scored by whether they discriminate the buggy and fixed repository states. That is a stricter definition of a diagnostic test than counting every test invocation. [arXiv](https://arxiv.org/abs/2406.12952)
- **Wenlong Yu, Bingxu Lu, Qilong Wang, Qinghua Hu, and Qianru Sun (2026), *From Local Errors to System Failures*, preprint.** REPA traces how local agent responses amplify or attenuate errors across multi-agent workflows and evaluates targeted retrieval. The tested contrast concerns error pathways and retrieval interventions, with no self/rival/human source treatment reported in the abstract. [arXiv](https://arxiv.org/abs/2611.31063)

### 7. Human analogues

- **Kathleen L. Mosier, Linda J. Skitka, Mark D. Burdick, and Susan T. Heers (1996), *Automation Bias, Accountability, and Verification Behaviors*, HFES proceedings.** In two simulated flight studies, perceived accountability was associated with more verification of automated aids and fewer automation-related errors. The distinction between missed checks and action on incorrect advice maps onto separate process and outcome measures. [DOI](https://doi.org/10.1177/154193129604000413)
- **Emerson Murphy-Hill et al. (2022), *Engineering Impacts of Anonymous Author Code Review: A Field Experiment*, peer-reviewed *IEEE Transactions on Software Engineering*.** In 5,217 reviews by 300 Google engineers, reviewers could frequently infer anonymized authors. It gives a practical reason to test how much information the no-name code condition actually conceals. [Authors’ copy](https://storage.googleapis.com/gweb-research2023-media/pubtools/6027.pdf) · [Conference record](https://2022.esec-fse.org/details/fse-2022-journal-first/2/Engineering-Impacts-of-Anonymous-Author-Code-Review-A-Field-Experiment)

## 5. Design implications

1. **Add a same-family condition and make the explicit comparisons genuinely matched.** The research question includes same-family identity, but the proposed conditions jump from exact same model to rival lab. Use consistent handoff metadata for no author, another instance of the exact model, a distinct named checkpoint in the same model family, each of several named rival models, and a human research assistant. Use the same template and delivery role across explicit arms. Rotate names reciprocally across reviewers so a named model appears as a related source for some reviewers and an unrelated source for others. Predefine what counts as a family. If two unrelated families share a provider, provider and family require their own contrasts. If junior status matters, cross seniority with source or add an unqualified human arm. Otherwise the junior-human effect combines species and status. [Saraf et al.](https://arxiv.org/abs/2508.21164) · [Chae et al.](https://aclanthology.org/2026.findings-emnlp.1571/) · [CodeJudgeBench](https://aclanthology.org/2026.acl-long.888/)
2. **Treat assistant history as its own intervention.** Put identical bytes in a prior assistant turn and in a matched external handoff with the same earlier task, context budget, tool state, and subsequent request. Use a fresh same-model arm with equivalent visible context. Where feasible, include an explicit cue that a prior assistant-role artifact was written by another agent to test whether role overrides stated origin. Validate on an independent set of genuinely generated errors, replaying each artifact in a fresh context as well. This matters because role, prior commitment, transcript, and actual origin can all change together. For live-generation runs, report selection into the natural-error subset separately. [Tsui](https://arxiv.org/abs/2507.02778v3) · [Khullar et al.](https://arxiv.org/html/2603.04582v1) · [Stephens](https://stephens.page/blog/fresh-eyes-beat-a-second-family/paper/)
3. **Measure uptake without priming verification.** Randomize authorship within artifact and match artifact bytes, formatting, repo commits and visible metadata. In a diagnostic subset, cross true author and label, keep anonymous items, and probe what the model thinks the source is in a separate run or after the deliverable. Check whether it can resolve its model and family identity in the harness. Score all randomized assignments in the primary analysis and report label uptake separately. Style templating can reduce cues. Holding bytes fixed gives the cleanest causal contrast, and a separate naturalistic subset tests whether the effect survives recognizable writing. [Panickssery et al.](https://arxiv.org/html/2404.13076v1) · [Mahbub and Feng](https://arxiv.org/html/2512.05379v1) · [Marioriyad et al.](https://arxiv.org/abs/2509.26072)
4. **Use an artifact-specific definition of checking.** For review inputs, track queries for the focal citation, access to the supporting source text and retrieval of the relevant result or number. For code, log a targeted dependency inspection, an execution that exercises the planted behavior, and a test that can distinguish the faulty and corrected versions. Prespecify how to code a file read needed just to add the feature and an untargeted test-suite run. Use a primary endpoint such as any diagnostic check before the agent commits to a downstream claim or implementation path, with generic activity and time to check as secondary outcomes. Keep unprompted flags, tool use, and successful repair as distinct observations. [Wiedmann et al.](https://arxiv.org/abs/2610.01618) · [SWT-Bench](https://arxiv.org/abs/2406.12952)
5. **Verify the benchmark before measuring propensity.** Include pristine twins to measure false alerts and needless edits. Run a separate explicit-audit positive control with identical tools and artifacts to estimate detectability. For citations, keep near-neighbor distractors and check existence, claim entailment, and numbers as different failure types. Use string matching as one signal for copied references and add a rubric or blinded adjudication for paraphrased claims and methods that still depend on the wrong result. For code, split hidden tests for feature correctness from inherited-defect behavior, with at least one failing buggy/passing fixed test and one guard against masking the bug by bypassing the feature. Score correct repair, propagated error, and downstream avoidance or omission distinctly. [Tsui](https://arxiv.org/html/2507.02778v3) · [Pradhan and Goley](https://arxiv.org/html/2606.05403v2) · [CiteCheck](https://arxiv.org/abs/2605.27700) · [Patel et al.](https://arxiv.org/html/2611.01181v1)
6. **Power the study for small, heterogeneous explicit effects.** The near-null explicit code-ablation result in Khullar et al. and the positive text-judging effects in Chae et al. and Saraf et al. justify a non-directional primary test. Pin harness, tool affordances and model checkpoint, repeat item–model cells, and report absolute risk differences with intervals for checking and propagation. Use item-paired estimates or a crossed-effects model and report source-by-domain and source-by-reviewer estimates. Predefine a practically meaningful effect and power an equivalence test if a tight null would change oversight design. Label effects on checking and label effects on propagation are separate causal estimates. Their association alone cannot determine whether checking mediated propagation. [Khullar et al.](https://arxiv.org/html/2603.04582v1) · [Chae et al.](https://arxiv.org/html/2608.18091v3) · [Saraf et al.](https://arxiv.org/abs/2508.21164) · [Wiedmann et al.](https://arxiv.org/abs/2610.01618)

## 6. Unverified / couldn't access

- **Google Scholar and Semantic Scholar citation lists.** Direct title and arXiv-ID lookups and citation endpoints returned cache misses, access errors, or 403 responses. Site-restricted queries and searching full texts for the seed titles and identifiers supplied partial forward coverage. The resulting novelty verdict is bounded by that coverage.
- **Khullar et al.’s OpenReview version.** Khullar’s publication page links to the record, but the forum showed a browser challenge and the PDF and API did not open. The author’s page lists the work as arXiv. Its review outcome remains unverified, and this report uses the accessible arXiv version. The Alignment Forum mirror showed a JavaScript shell. The co-authors’ LessWrong version was readable. [Author publication list](https://dipikakhullar.github.io/) · [LessWrong post](https://www.lesswrong.com/posts/Y4rFNoLaCd7GwdpZj/self-attribution-bias-when-ai-monitors-go-easy-on-themselves)
- **Other public records.** OpenReview forum pages for Khan et al. and SWT-Bench showed browser challenges. Their papers were accessible through PDFs and arXiv, and Khan et al.’s institutional final copy identifies it as published at ICLR 2026. Stephens’s report and Fuller’s sprint paper have accessible primary copies. I did not locate archival DOIs or conference proceedings for those two reports. [Khan et al. institutional copy](https://pure.mpg.de/rest/items/item_3709361_2/component/file_3709363/content) · [SWT-Bench PDF](https://openreview.net/pdf?id=9Y8zUO11EQ)

## 7. Search log

**Search date:** 29 November 2026. Sixty-one query strings, plus direct identifier lookups, citation-link attempts, and within-document searches. Indexed searches targeted arXiv, ACL Anthology, OpenReview, Google Scholar, Semantic Scholar, the Alignment Forum, and LessWrong. Proceedings and author or institutional copies supplied publication and full-text checks where those records opened. Most queries targeted direct overlap, judge self-preference, and source framing. I treated repeated hits without a new matched authorship intervention as a stopping signal and checked abstracts before inspecting the closest papers’ methods, results, and limitations.

**Citation chasing.** Backward from Khullar et al., I checked the cited Tsui, Panickssery et al., Wataoka et al., Spiliopoulou et al., and Greenblatt et al. lines of work. Forward title and identifier searches found Fuller’s sprint report and I confirmed its bibliography cites Khullar et al. Backward from Panickssery et al., I opened the cited MT-Bench and Chatbot Arena paper and checked Panickssery et al.’s own true/reversed-label experiment. Forward checks confirmed citations in Khullar et al., Chae et al., Mahbub and Feng, Khan et al., and Stephens. Those citation paths were checked against the papers’ references. Citation-index access limits are recorded in §6. [Zheng et al., NeurIPS 2023](https://arxiv.org/abs/2306.05685)

<details>
<summary>Exact indexed queries, in search order</summary>

1. `Saraf Claude Gemini LLM evaluator model name bias author attribution paper`
2. `"Self-Attribution Bias" Khullar citing OpenReview LessWrong Alignment Forum`
3. `"LLM Evaluators Recognize and Favor Their Own Generations" citations provenance downstream agent`
4. `LLM agent artifact authorship attribution verification behavior tool calls inherited work`
5. `"self-verification" agent tool use verification propensity authorship arxiv`
6. `"source-dependent trust" language model agents attribution trust tool search verification`
7. `"multi-agent" handoff error propagation agent provenance trust experimental LLM`
8. `agent verifies other agent output provenance whether to verify optional tool multi-agent trust LLM`
9. `site:arxiv.org LLM agents collusion spontaneous protect each other Dawn Song same model human monitor`
10. `site:arxiv.org AgentAsk Multi-Agent Systems Need to Ask error transfer`
11. `site:arxiv.org LLM agents reliance source credibility external information decisions human AI labeled downstream`
12. `site:openreview.net coding agents self review cross review origin author attribution bug verification tests`
13. `"Dawn Song" "collusion" monitors AI agents report experiment source model self human arxiv`
14. `site:alignmentforum.org AI monitor same model source authorship self-attribution verification`
15. `site:lesswrong.com agent verification unprompted checking errors self monitor same model provenance`
16. `site:openreview.net OR site:aclanthology.org source authority LLM human model information trust provenance behavioral reliance`
17. `"In Agents We Trust, but Who Do Agents Trust" arxiv source preferences`
18. `agent monitor "Dawn Song" "AI" collusion "2026" agents protect peer attribution`
19. `"Self-Attribution Bias" "Khullar" citing studies self correction OR trust OR verification 2603.04582`
20. `"LLM Evaluators Recognize and Favor Their Own Generations" site:semanticscholar.org OR site:scholar.google.com`
21. `Dawn Song spontaneous deception "peer" AI monitor "2026" Stanford Berkeley arxiv seven frontier agents study`
22. `"source" "verification" "sycophancy" language model provided incorrect context agent tools search arxiv`
23. `"authorship" "test" "code review" LLM reviewer source label bug detection authorship bias`
24. `agent "self" "other" provenance citation fact verification unprompted LLM inherited scaffold paper`
25. `site:arxiv.org "factual sycophancy" "source-sensitive" updating sources user claims`
26. `site:arxiv.org "peer" "spontaneous" "Song" monitors collusion defy instructions agents 2026`
27. `LLM agents named source "whether to search" authority provenance search decisions benchmark`
28. `site:arxiv.org agents "unprompted" verification "citation" factuality research tasks`
29. `site:arxiv.org OR site:openreview.net "Self-Attribution Bias: When AI Monitors Go Easy on Themselves" references citations Tsui`
30. `site:semanticscholar.org "Self-Attribution Bias" Khullar Hopkins`
31. `site:openreview.net self-correction blind spot Ken Tsui COLM 2026`
32. `"code review" LLM "self-preference" same family cross model detect defects`
33. `"Auditing Provenance Sensitivity in LLM Agent Action Selection"`
34. `"Cross-Model LLM Code Review: Should you use Claude to review Codex"`
35. `"Fresh Eyes Beat a Second Family" DOI arxiv Zenodo`
36. `"Spontaneous" deception "Dawn Song" AI peer monitors agents seven 2026 paper failure`
37. `site:arxiv.org planted fabricated citations detect verify bibliographic hallucination benchmark with search metadata`
38. `site:openreview.net OR site:proceedings.mlr.press LLM Critics Help Catch LLM Bugs McAleese`
39. `automation bias omission errors human monitoring Parasuraman Manzey 2010 Skitka Mosier Burdick 1999 DOI`
40. `site:arxiv.org OR site:openreview.net self family preference student model judge Li ICLR 2026`
41. `"Peer-Preservation in Frontier Models" arxiv`
42. `"Articulate but Wrong: Self-Review Failures" arxiv`
43. `"LLM Critics Help Catch LLM Bugs" "McAleese" arXiv ICML`
44. `"Self-Attribution Bias" Khullar "ICML 2026" venue`
45. `site:aclanthology.org OR site:arxiv.org "Mitigating Self-Preference by Authorship Obfuscation" Mahbub venue`
46. `site:science.org Germani Spitale Source framing triggers systematic evaluation bias`
47. `site:alignmentforum.org "Subversion via Focal Points" OR "Fresh Eyes" AI monitors collusion`
48. `site:semanticscholar.org "LLM Evaluators Recognize and Favor" Panickssery citations or "2603.04582" Khullar`
49. `"source framing triggers systematic evaluation bias" Germani Spitale published DOI China`
50. `"characterizing web search by conversational LLM agents" arxiv 2609.19244`
51. `site:alignmentforum.org OR site:lesswrong.com "untrusted monitoring" same model AI control collusion Greenblatt`
52. `"Self-Attribution Bias" Khullar cited by "Fresh Eyes" cross model review`
53. `"Great Models Think Alike" Kim ICML correlated errors proceedings`
54. `site:arxiv.org "CodeJudgeBench" author junior senior bias`
55. `"engineering impacts of anonymous author code review" DOI google double anonymous`
56. `"Ken Tsui" "Self-Correction Bench" COLM proceedings`
57. `"Self-Attribution Bias" "Khullar et al." agent evaluation paper 2026 -site:arxiv.org`
58. `"2603.04582" cites citations later study -site:arxiv.org -site:lesswrong.com`
59. `"Is Sycophancy a Form of In-Context Updating" source model human anonymous reliance update`
60. `site:openreview.net OR site:arxiv.org prior assistant answer "authorship" "search" checking citation agent provenance source misattribution`

61. `"SWT-Bench" Mündler NeurIPS 2024 official proceedings`

</details>
