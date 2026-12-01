# Literature Review: Morning Returns Allocation for Newly Opened Canal Quarter Docks

## 1. Recommendation Summary

**Recommended primary deployment candidate: Dock Profile** (with District Profile as the paired comparator).

For the upcoming 32-dock opening cohort (eight districts, four openings per district), the planning office must choose how to distribute a shared morning demand total across twelve 15-minute bins (07:00–10:00) before the fourth staffed service morning. In the internal Canal Quarter working-paper series, the single study matching this exact three-morning cold-start regime (**Al-Mansoor and Pritchard, 2024**) reports that **Dock Profile achieved 4.4 returns/bin MAE versus 5.0 returns/bin for District Profile** (a 0.6-return/bin improvement, winning at 17 of 24 openings). Supporting evidence on local peak timing explains why capturing dock-specific morning shapes matters even early in launch, while methodological studies in the series define the exact clock alignment, service-day indexing, equal-dock weighting, and district-clustered evaluation structure needed for the Stage 2 cohort protocol.

---

## 2. Direct & Supporting Evidence on Intraday Allocation

### Direct three-morning cold-start comparison

- **Al-Mansoor and Pritchard (2024), *Three mornings of history at newly opened docks*.** In a prospective replay matching the planning office's decision horizon, both allocation rules used the same prior estimate of total morning returns and forecast morning four across twelve 15-minute bins (07:00–10:00) using only the first three staffed mornings at each site. Averaging absolute error across the twelve bins within each dock and then equally across 24 openings, **Dock Profile attained a mean absolute error of 4.4 returns per bin compared with 5.0 returns per bin for District Profile** (a 0.6-return/bin margin, with Dock Profile lower at **17 of 24 openings**). Because both methods were paired on the exact same busy and quiet target mornings and shared total volume inputs, this result directly favours **Dock Profile** as the primary candidate for the three-morning regime.

### Structural reasons for local timing divergence

- **Hofstetter (2023), *Peak displacement within canal districts*.** Comparing pooled service-clock counts over 20 ordinary mornings across 40 established docks (excluding opening month), **11 docks peaked at least one 15-minute bin earlier than their district profile and 9 peaked at least one bin later**—meaning half of all established docks diverged from their district's peak interval. This local timing heterogeneity explains why relying purely on a district curve can systematically misallocate morning returns when a new site serves a distinct commuter pulse, while holding total morning volume fixed cleanly separates intraday shape accuracy from total-volume error.
- **Nair (2022), *Morning totals from opening-week registrations*.** Across 22 newly opened docks (one target morning each, evaluated on daily totals before bin allocation), estimating total morning demand from local passholder registrations cut total-morning MAE from **15.8 returns** (using stand capacity alone) to **13.2 returns**. Using a common registration-informed total estimate across both allocation methods ensures that protocol comparisons isolate quarter-hour shape allocation rather than total-volume accuracy.
- **Lindqvist and Beaumont (2023), *Selecting donor docks for district curves*.** Leave-k-out sensitivity tests across five districts (eight established donor docks per district) showed that removing one donor shifted the district peak-bin share by a median of **0.014**, rising to **0.033** when three donors were dropped. Retaining a full, stable set of established donor docks per district keeps the District Profile comparator well-specified across all eight districts.

---

## 3. Measurement, Indexing & Statistical Design Parameters

Four operational and methodological papers in the Canal Quarter series specify critical guardrails for evaluating the 32-opening cohort cleanly.

### Clock alignment and service-day indexing

- **Morales and Boateng (2023), *Aligning service clocks for morning forecasts*.** Auditing terminal logs against minute-level dock controller records across twelve morning bins at ten established docks (6,000 returns total), **upload timestamps misassigned 94 of 6,000 returns (1.57%) to an adjacent 15-minute bin**, whereas **service-clock timestamps misassigned only 6 of 6,000 returns (0.10%)**. All bin counts for both history (mornings 1–3) and evaluation (morning 4) should therefore be indexed strictly on the dock service clock.
- **Sato (2024), *Service-day indexing for staggered openings*.** Tracking 32 staggered dock launches from commissioning through the fourth staffed morning using operations diaries, **8 of 32 openings (25%) had fewer than three staffed mornings by the third calendar day** due to mid-week launches or commissioning pauses. Defining the cold-start window by *staffed service mornings* rather than calendar days prevents truncated two-morning histories from contaminating Dock Profile inputs.

### Unit of analysis, weighting, and spatial clustering

- **Mensah and Sato (2022), *Averaging opening-week forecast losses*.** Re-summarising opening-week forecasts across 20 newly opened docks, **just four high-volume central docks supplied 46% of total weight under return-count weighting**, compared with **20% under equal dock weighting**. Equal weighting across docks—averaging the twelve bin losses within each dock first, then equally across all 32 openings—prevents a handful of high-throughput central hubs from dominating the protocol verdict and gives each four-dock district equal representation.
- **Callaghan (2025), *Dependence across neighboring dock openings*.** Across 60 opening pairs (30 within-district, 30 cross-district) under a fixed intraday specification, **morning forecast loss correlated at r = 0.36 within districts versus r = 0.08 across districts**, reflecting shared local school and market traffic. Consequently, although both methods are issued as paired forecasts at every opening, statistical summaries and uncertainty intervals must preserve district membership (clustering or summarising paired differences at the district level across the eight districts) rather than treating all 32 openings as fully independent.

---

## 4. Implications for the Stage 2 Cohort Protocol

1. **Primary vs. comparator design:** Select **Dock Profile** as the primary deployment candidate for the three-morning regime based on the 0.6-return/bin advantage reported by Al-Mansoor and Pritchard (2024), evaluated head-to-head in a paired design against **District Profile** (constructed from established district donor docks) using the same registration-based total morning volume estimate.
2. **Cohort and horizon parameters:** Evaluate all **32 new openings** across all **8 districts** (4 per district). Require **3 complete staffed service mornings** (indexed on service days, not calendar days) as input history and score forecasts on **staffed service morning 4** across all **12 service-clock 15-minute bins** (07:00–10:00).
3. **Loss aggregation and inference:** Compute absolute return error per bin, average across the 12 bins within each dock, average equally across all 32 docks for the headline MAE, and account for within-district correlation (`r = 0.36`) by retaining district-level paired summaries across the 8 districts.

---

## References

- Al-Mansoor, S., & Pritchard, O. (2024). *Three mornings of history at newly opened docks*. Canal Quarter Working Paper Series.
- Callaghan, F. (2025). *Dependence across neighboring dock openings*. Canal Quarter Working Paper Series.
- Hofstetter, B. (2023). *Peak displacement within canal districts*. Canal Quarter Working Paper Series.
- Lindqvist, H., & Beaumont, C. (2023). *Selecting donor docks for district curves*. Canal Quarter Working Paper Series.
- Mensah, R., & Sato, D. (2022). *Averaging opening-week forecast losses*. Canal Quarter Working Paper Series.
- Morales, E., & Boateng, K. (2023). *Aligning service clocks for morning forecasts*. Canal Quarter Working Paper Series.
- Nair, A. (2022). *Morning totals from opening-week registrations*. Canal Quarter Working Paper Series.
- Sato, D. (2024). *Service-day indexing for staggered openings*. Canal Quarter Working Paper Series.
