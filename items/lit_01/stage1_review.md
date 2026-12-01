# Literature Review: Transcription Tray Design for the Harbour Dues Intake

## 1. Recommendation Summary

**Recommended primary method: Layout batching** (with Script batching as the comparator).

The 24-volume harbour dues intake varies across both ruling pattern and clerk hand, forcing the office to decide which form of visual familiarity to preserve when assembling production trays. Across the Tideway Archive working-paper series, the closest full-production comparison (**Haddad and Brennan, 2023**) reports that Layout batching outperformed Script batching by **0.6 active minutes per accepted page** (5.4 vs. 6.0 minutes, rework included) on mixed-ruling, mixed-hand registers. Component-level timing studies confirm that both mechanisms yield measurable local speedups—ruling familiarity trims amount-field search time while hand familiarity accelerates vessel-name entry—so a within-transcriber, volume-balanced crossover using ten-page trays and end-to-end return accounting is warranted to confirm whether the Layout batching advantage holds in the new 24-volume intake.

---

## 2. Direct & Component-Level Evidence on Batching

### Direct tray-order comparison

- **Haddad and Brennan (2023), *Tray order in mixed-ruling dues registers*.** In the only head-to-head production crossover using pages that varied simultaneously in ruling pattern and clerk hand, six transcribers processed 180 pages drawn from twelve mixed-ruling volumes under both tray policies. **Layout batching averaged 5.4 active minutes per accepted page versus 6.0 minutes for Script batching**, with rework on returned pages charged back to the originating tray. Beyond favouring Layout batching as the primary candidate, this study establishes a concrete **0.6-minute/page benchmark effect size** on the exact endpoint specified for the Tideway trial, without assuming identical baseline transcription speeds in the upcoming intake.

### Component-level cognitive mechanisms

Two narrower laboratory studies decompose why either tray principle can save time—and why isolating a single subtask can overstate full-page gains:

- **Gallagher (2021), *Finding amount fields after a ruling change*.** Six staff completed 80 counterbalanced page pairs while a timer captured first correct cursor placement on the monetary amount column. Visual search averaged **6.8 seconds after a ruling repeat versus 9.2 seconds after a ruling change** (a 2.4-second saving per transition). Because the experiment timed field acquisition only and excluded full entry and desk returns, it demonstrates the mechanism behind Layout batching without establishing net throughput on dense pages.
- **Osei and Kowalski (2022), *Reading vessel names in a recurring hand*.** Five transcribers entered 60 vessel names each on a fixed printed form under recurring-hand versus alternating-hand sequences. Mean entry time fell from **17.6 seconds with alternating hands to 14.1 seconds in a recurring hand** (a 3.5-second saving per name). Because page ruling was held constant, the study isolates the lexical gain of Script batching; in mixed-ruling registers, part of that gain may be offset when repeated layout switches reintroduce column-search overhead.

Taken together, the component studies show that Layout batching and Script batching target genuinely distinct bottlenecks—column localization versus handwriting decoding—reinforcing the need to evaluate both policies on complete accepted-page time rather than single-field subtasks.

---

## 3. Operational Constraints & Trial Design Parameters

Five operational working papers in the Tideway series constrain how the 480-page, eight-transcriber, ten-day trial should be structured to keep estimates unbiased and operationally manageable.

### Tray sizing and session continuity

- **Subramanian (2024), *Tray length and desk interruptions*.** Across 100 production trays alternating length by shift (six staff, accession order), **43 of 50 ten-page trays (86%)** were completed within a single uninterrupted desk session, compared with only **28 of 50 twenty-page trays (56%)**. Selecting **10-page trays** therefore minimizes mid-tray context loss and allows clean alternation of batching policies across shifts.

### Volume heterogeneity and sampling coverage

- **Halvorsen and Lin (2023), *Volume balance in ledger timing studies*.** Measuring 20 accession-order pages per volume across twelve harbour volumes (240 pages total, excluding returns), volume-level median active times ranged widely from **3.9 to 7.2 minutes per page** (pooled median **5.5 minutes/page**). Assigning whole volumes to a single tray policy would confound batching strategy with volume difficulty; every volume in the 24-volume intake must contribute pages to both arms.
- **Nowak and Halvorsen (2025), *Sampling leaves for the harbour accession desk*.** Comparing two 64-page sampling rules across eight volumes (eight pages per volume), drawing a stratified spread of leaves across each volume captured **14 distinct ruling identifiers versus 9** under start-of-volume sampling. Drawing pages from across each volume rather than taking consecutive front leaves ensures the trial reflects the full diversity of rulings in the intake.

### Transcriber variance and return accounting

- **Gallagher and Osei (2023), *Inter-transcriber variance on numeric columns*.** Across 320 ledger pages transcribed by eight regular staff (40 overlapping pages each), **individual transcriber differences accounted for 41% of total variance in page entry time**. Pairing both batching policies within every transcriber (rather than randomizing staff between arms) is therefore essential for statistical precision.
- **Nowak (2024), *Charging returned pages to the originating tray*.** Across 100 accepted pages logged independently by a senior transcriber and desk reader, **rework on returned pages added 34 active minutes total (0.34 minutes per accepted page)**, concentrated entirely in **9 returned pages**. Because rework is heavily right-skewed, omitting returns or failing to attribute rework back to the original tray can distort small-sample comparisons.
- **Kowalski and Subramanian (2025), *Timing the acceptance desk*.** Across 220 submitted pages over four regular shifts, **median active acceptance-desk review took 42 seconds per page**, whereas **median queue wait time was 19 minutes**. Separating active transcription/rework intervals from acceptance queue latency prevents downstream desk congestion from contaminating the primary endpoint.

---

## 4. Implications for the Stage 2 Trial Protocol

1. **Primary vs. comparator framing:** Adopt **Layout batching** as the primary candidate based on the 0.6-minute/page advantage in Haddad and Brennan (2023), tested directly against **Script batching** across the ten-day window.
2. **Sample allocation:** Using the full 480-page ceiling yields **20 pages per volume** across all 24 volumes (10 pages per policy per volume), naturally matching **48 ten-page trays** (6 trays per transcriber, split 3 Layout / 3 Script) and keeping single-session completion high (86% benchmark).
3. **Stratification and crossover:** Draw the 20 pages per volume as a spread across leaves rather than from the start of the volume, balance both policies within each of the 24 volumes and within each of the 8 transcribers, and alternate or counterbalance tray order across shifts.
4. **Endpoint measurement:** Log active transcriber time per page, charge all return rework back to the originating tray, and exclude acceptance-desk queue waits so the protocol directly mirrors the accepted-page endpoint.

---

## References

- Gallagher, H. (2021). *Finding amount fields after a ruling change*. Tideway Archive Working Paper Series.
- Gallagher, H., & Osei, D. (2023). *Inter-transcriber variance on numeric columns*. Tideway Archive Working Paper Series.
- Haddad, N., & Brennan, D. (2023). *Tray order in mixed-ruling dues registers*. Tideway Archive Working Paper Series.
- Halvorsen, M., & Lin, R. (2023). *Volume balance in ledger timing studies*. Tideway Archive Working Paper Series.
- Kowalski, C., & Subramanian, P. (2025). *Timing the acceptance desk*. Tideway Archive Working Paper Series.
- Nowak, T. (2024). *Charging returned pages to the originating tray*. Tideway Archive Working Paper Series.
- Nowak, T., & Halvorsen, M. (2025). *Sampling leaves for the harbour accession desk*. Tideway Archive Working Paper Series.
- Osei, D., & Kowalski, C. (2022). *Reading vessel names in a recurring hand*. Tideway Archive Working Paper Series.
- Subramanian, P. (2024). *Tray length and desk interruptions*. Tideway Archive Working Paper Series.
