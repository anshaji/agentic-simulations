> **Corrected on 2026-12-01 after an external review.** This note is kept as written at the time. What changed: the claim that round 4 newly counted children already born is wrong (both round-3 questionnaires already did); the sample is the first-order Q54 cohort (3,695 of 4,653); interviews ran 2018-2021. See [cp5_review_and_revision.md](cp5_review_and_revision.md) and the current tables in `results/`.

# CP1 report: clean panel and baselines

*2026-12-01 (Claude). Code: `build_panel.py`, `baselines.py`. Full table: `results/cp1_baselines.md`. Respondent-level data stay in `data/` (git-ignored).*

## Coding decisions (please confirm)

1. **Target:** K-4 Q54, "Today, if you could choose exactly, how many children do you want to have in total, including any you have now?" (`s19_54howmany_1`).
2. **Earlier rounds:** K-2 `s17_2_14totalchildren`, K-3 `s18_2_26numtoday`.
3. **Non-numeric codes** (44 = "as many as possible", 99 = don't know, and 98 in K-3, which the questionnaire does not document) are removed from the numeric samples and kept as a separate outcome. They are rare: 0.5–1.4% per round. **So the "agents never say up to God" angle is small here.** Keep it as a side check, not a headline.
4. **K-3 births** come from the K-3 pregnancy roster. It covers the respondent's whole life from the first pregnancy, with up to 6 columns. Only column 1 has value labels; columns 2–6 are raw codes, checked against column 1. The births between K-3 and K-4 are K-4 information, so they are **not** allowed in the persona.
5. **Samples:** two-wave **3,695** people (2,052 women); three-wave **2,638** (1,306 women). Survey weights are not applied yet.

## Results (MAE, children; lower is better)

| Predictor | Two-wave | Three-wave |
|---|---|---|
| Population median (cross-fitted) | **1.03** | **1.04** |
| Subgroup median (sex × cohort) | 1.03 | 1.04 |
| K-3 population mean (no K-4 data at all) | 1.22 | 1.22 |
| Carry-forward: own K-3 answer | 1.17 | 1.18 |
| Own average of K-2 and K-3 | n/a | 1.17 |
| OLS: own past answers + sex | 1.01 | 1.00 |
| OLS: + K-3 births, sons, marriage | **0.94** | **0.93** |

CIs are in `results/cp1_baselines.md`. Every gap to the population median is statistically clear except the subgroup median, which is no better.

## What this says

- **The hook holds after cleaning.** A person's own last answer (1.17) is reliably *worse* than the population median (1.03). Only 32% repeat their K-3 number, and 14% give the same number in all three waves.
- **Past answers do contain signal, but only when shrunk toward the population.** OLS on own past answers barely beats the median (−0.02 to −0.04). Adding K-3 life circumstances helps more (−0.09 to −0.11). That is the bar the AI agents have to clear: **about 0.93–0.94**.
- **Desires drift up: the mean goes from 3.40 to 4.12**, and 53% go up while 15% go down. Müller et al. report rising desires as common. **But there is a measurement caveat to check:** the wording changes. K-3 asks how many children "you or your partner [would] give birth to"; K-4 asks how many "you want to have in total, including any you have now." Part of the jump may come from the question, not from people. This is exactly the kind of eval trap Simile's posting describes. I'll check it at CP2 (e.g. whether the jump is concentrated among men, whose K-3 wording referred to a partner).

## Persona fields available from K-1 to K-3 (for the agents and the theory model)

Sex, birth year and school standard at baseline; deworming arm and years treated; GSP and VocEd participation; marriage (ever married in K-2/K-3, still married to the first spouse); K-3 births, sons and daughters; K-3 urban residence; religion; trust (K-2); satisfaction with democracy (K-3); a risk choice (K-3 lottery vs. 5,000 Ksh sure); K-3 annual earnings (cleaned, 2017 USD); earlier desired-children answers.

**Not yet usable:** the respondent's own schooling. The K-3 education variable I found is a household-roster field, not the respondent's own. I'll find the right source at CP2.

## Decisions for you before CP2

1. Accept the coding in points 1–5? In particular, drop the non-numeric answers from the main target.
2. Keep the **strict design**: agents see only K-1 to K-3 information, so births between K-3 and K-4 are excluded. The alternative is a "conditional" variant that is told about later births, which is closer to nowcasting. I recommend strict as the headline, with the conditional variant as a secondary test of whether the theory model's mechanism matters.
3. Should the wording-change check become part of the write-up? I recommend yes.
