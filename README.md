# When can a simulated person be trusted?

**Testing LLM agents against a Kenyan panel and a randomized experiment**

Akash Shaji · December 2026 · Two-page write-up: [`writeup/writeup.pdf`](writeup/writeup.pdf)

AI agents built from people's data are being used to stand in for survey respondents. This project asks the evaluator's question: **when are their answers good enough to act on, and how would we know?** It tests agents against two kinds of ground truth from the public Kenya Life Panel Survey (KLPS):

- **Task A: individuals over time.** Given a person's records from survey rounds 1–3 (2003–2014), predict their answer in round 4 (2018–2021) to *"If you could choose exactly, how many children do you want in total?"* The cohort is 3,695 people; agents were run on 1,000 of them (a 100-person pilot, then 900 more).
- **Task B: a real intervention.** Given 1998 facts and the pupil's assumed years of free deworming (worded in the prompt as the years the school gave free medicine while the pupil was enrolled; the order in which schools were phased in was randomized), predict adult outcomes about 20 years later. 600 people: 300 treated in 48 schools, 300 control in 25.

## Motivation

Simulations of people are often built from a single snapshot: an interview, a survey, a record of past choices. That works only if the preferences in the snapshot are the ones that drive later behavior. Two bodies of evidence suggest the assumption is fragile.

First, stated preferences respond to experience. In Demographic and Health Surveys from 82 countries, Anttila-Hughes, Borden, Shaji, Lamson and Jina (in preparation) find that a first-born daughter raises the number of daughters a mother says she wants. Second, people often do not see their own preferences change. In the Kenya Life Panel Survey, women's fertility desires were quite unstable across three waves over nine years, yet most perceived their desires as stable, and few expected the increases that were in fact common (Müller, Hamory, Johnson-Hanks and Miguel, 2022).

If preferences drift and people underestimate the drift, an agent built from one snapshot faces two risks. It may reproduce a person's answers today and miss how they will change. It may also carry the person's own sense of stability forward and repeat the last answer.

This repository tests that on the same panel. Agents built from a person's earlier survey rounds predict the same question five to eight years later. The result bears the concern out for single answers: full-history agents repeated the person's previous answer 72–76% of the time, against 32% for real people, and came out about half a child too low.

## Main findings

| | Finding |
|---|---|
| The decision sets the verdict | On the share who want five or more children (real: 32.3%), Claude Sonnet 5.5 with full history predicts 33.4%, which is **1.1 points** too high (95% CI −1.5 to +3.7). With a one-paragraph theory note added to the prompt, it predicts 46.4%, which is **14.1 points** too high (11.6 to 16.7). The rise is about 13 points in all three prompt wordings. On the 900 people outside the pilot, single-answer error rates the two prompts alike (0.96 and 0.93 children) and would have missed the shift. Scores built from the probabilities caught it. |
| Benchmarks for that number | Carrying each person's round-3 answer forward is 21 points off. A cross-fitted average of other cohort members' round-4 answers is within 0.1 points. So Sonnet with full history met a five-point tolerance that stale data missed and that the cohort's own round-4 rate also met. How agents perform where no survey can be run was not tested. |
| Individual prediction | On the 900 people outside the pilot, the best agent of each model has a mean absolute error of **0.89** children. The four-slope theory model has 0.91 (0.89 rounded) and gradient boosting 0.92 (0.91 rounded). Against the theory model the paired differences include zero: no clear difference. Against boosting as fitted, Sonnet's best agent is ahead by 0.03 (−0.06 to −0.001); once boosting is rounded the interval includes zero. The best configuration per model was picked on this evaluation, which favours the agents. All beat the population median (1.04). |
| Ground truth is noisy | A person's own last answer predicts worse than the population median (1.15 vs 1.03). One answer has an estimated reliability of 0.44 (95% CI 0.28 to 0.65). |
| Single answers vs distributions | Asked for a single most likely answer, full-history agents without the theory note repeat the person's previous answer 72–76% of the time (real people: 32%; 50–65% with the note) and come out about half a child too low. Their probability distributions mostly do not share this. |
| Averages can hide a nearly empty model | The demographics-only agent answers "about 4" for nearly everyone (SD 0.3–0.4 vs 1.5 real). Its answers correlate 0.24–0.28 with the real ones, against 0.5 with full history. |
| Interventions | Agents place this cohort **23–30 points** too rural and about 20 points too low on work in a wage job or self-employment. Their implied deworming effects (+1.5 points for Opus, about +0.3 for Sonnet, with a prompt that does not name the study) cannot be ranked against the real ones (+5.4 and +3.1 points, both with wide intervals): on the same 600 people the difference has an interval of about ±12.5 points. |
| A methods trap | Regressing on agents' probabilities gives standard errors of 0.2–0.5 points. With one yes/no answer per agent, as a respondent would give, the standard error is about 6 points, similar to the real data. |

Three rounds of independent audit shaped this version. The first found errors that changed results. The later rounds reproduced every table, narrowed several claims and corrected one disclosure. [`reports/cp5_review_and_revision.md`](reports/cp5_review_and_revision.md) lists every change.

## Repository layout

```
README.md                 this file
writeup/                  two-page write-up (LaTeX source + PDF)
run_all.sh                reproduce everything (add --with-agents to re-call the API)
requirements.txt
src/
  common.py               paths, model prices, API-key loading
  build_panel.py          person-level panel from KLPS rounds 1-4 (desires, births, schooling, ...)
  baselines.py            Task A: cross-fitted simple baselines (median, carry-forward, OLS)
  theory_and_ml.py        Task A: descriptives, theory model, gradient boosting, reliability, held-out cohort
  agents_taskA.py         Task A: LLM agents (demographics / full history / + theory note) x 3 wordings
  score_taskA.py          Task A: accuracy, paired comparisons, population quantities, subgroups
  deworm_taskB.py         Task B: real effects (published specification), agent run, comparison
results/                  aggregate results only (markdown tables), one file per step and model
reports/                  checkpoint notes written while the project ran, including the review and revision
data/                     git-ignored: panel, cross-fitted predictions, raw model outputs
```

## Reproducing

1. Download the public KLPS rounds 1–4 and the *Twenty-Year Economic Impacts of Deworming* replication data from the [KLPS Harvard Dataverse](https://dataverse.harvard.edu/dataverse/KLPS) (CC0). Point `KLPS_DIR` at the folder (default `~/Desktop/KLPS/KLPS-public-datasets`).
2. `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
3. `bash run_all.sh` rebuilds every result that needs no API call (panel, baselines, theory model, gradient boosting, real deworming effects) and rescores any agent outputs in `data/raw/`.
   `bash run_all.sh --with-agents` also calls the Claude API (`ANTHROPIC_API_KEY`). The two models together cost about $60.
4. The write-up: `cd writeup && pdflatex writeup.tex`.

Raw model outputs contain respondent-level predictions and are not in the repository, so the agent tables in `results/` can be regenerated only by re-running the agents.

## Design choices and limits

- **Holdout.** Agents and models see round 1–3 information only, plus the round-4 interview year. Births between rounds 3 and 4 are excluded.
- **Cohort.** The target is the answer of the 3,695 people assigned the questionnaire version that asks the question before round 4's recall questions. The 958 people assigned the other order are a held-out test of the statistical benchmarks (165 of them have no recorded answer to recall questions 60 or 61).
- **Scale.** Agents answer 0 to 10+. Means and gaps count real answers above 10 (3 of the 1,000) as 10. The distribution median is the lower median.
- **Cross-fitting.** Every statistical model is fitted on other people (5 folds). The theory model's weight on past answers comes from correlations that include other people's round-4 answers, and its structure was revised once after it was first fitted to this cohort.
- **Pilot.** The first 100 people informed two choices (scoring the distribution, adding the theory note). Results are shown for the 900 others and for all 1,000.
- **Personas as run.** Schooling is the highest standard or form attended but is worded "completed". It leaves out college and university, which 148 of the 1,000 had attended by round 3 (the round-3 school-type records show this; their errors are no larger than other people's, see the subgroup tables). The effect of supplying it is unknown. Earnings were labelled "2017 dollars"; the source is in 2017 US dollars at purchasing power parity. For most Task A calls the model that served the call was not recorded; for Task B it was.
- **Scope.** Agents are built from survey records, not long interviews, and the people are from rural western Kenya. Task B is one intervention with modest, imprecisely estimated effects.
- **Privacy.** Only short text personas, with no IDs, are sent to the API. Respondent-level data and raw outputs stay in `data/` and are never committed.

## Credits and data

KLPS: Edward Miguel, Michael Walker and the KLPS team (CEGA, UC Berkeley). Cohort profile: Hsu, Miguel, Ochieng & Walker (2026), *IJE* 55(4). Deworming replication data: Hamory, Miguel, Walker, Kremer & Baird (2021), *PNAS* 118(14). Fertility-preference instability: Müller, Hamory, Johnson-Hanks & Miguel (2022), *Population Studies*. Agent design follows Park et al. (2024), *Generative Agent Simulations of 1,000 People*. Completeness measure: Fudenberg, Kleinberg, Liang & Mullainathan (2022), *JPE*.

The analysis code was written with Claude Code (agentic coding), and a second AI agent audited the work in three rounds. The research design, the theory model and the checks are the author's. This is an independent project, not a KLPS or CEGA output.
