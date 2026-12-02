> **Corrected on 2026-12-01 after an external review.** This note is kept as written at the time. What changed: every deworming persona in this run had the wrong school standard, so Part 1's agent results are superseded by a corrected re-run; the 'a third of the size' and '10x false precision' claims are withdrawn; the tail and 'worth N respondents' results in Part 2 are withdrawn. The interpretations below are superseded too: the +4.1 point work effect was estimated on people with all three outcomes, not the full sample (+3.1 on the outcome's own sample), and the outcome is wage or self-employment, not "non-farm work"; reliability is not a ceiling on prediction; and agents beat the population median without the theory note once their distributions are scored. See [cp5_review_and_revision.md](cp5_review_and_revision.md) and the current tables in `results/`.

# CP4 report: deworming test and the 1,000-person run

*2026-12-01 (Claude). Code: `deworm.py`, `agents.py`, `score_cp3.py`. Tables: `results/deworm.md`, `results/cp3_pilot.md` (now 1,000 people). Model `claude-opus-5-5`, effort low.*

## Part 1: do agents reproduce a randomized treatment effect? (Task B)

**Set-up.** The real effect is the 20-year (KLPS-4) intention-to-treat effect of the PSDP deworming programme. It is re-estimated from the public replication data with the paper's own specification (treatment + `x_controls1`, survey weights, SEs clustered by 1998 school; N = 4,018). The agents (600 people, 300 per arm) see only 1998 facts: sex, birth year, school standard, and how many years of free deworming their school gave. They predict three 2017–19 outcomes. The simulated effect is the same regression run on the agents' predictions. A second prompt names the famous study, to test whether the model answers from memory. Cost: 1,200 calls, $3.87, no failures.

| Outcome | Real effect (full sample) | Agent effect, anonymous | Agent effect, study named | Real level | Agent level |
|---|---|---|---|---|---|
| Lives in a city or town | **+5.3 pts** (SE 3.1) | +1.7 pts (SE 0.3) | +0.3 pts (SE 0.4) | 53% | 34% |
| Worked in wage or non-farm self-employment last week | **+4.1 pts** (SE 2.3) | +1.5 pts (SE 0.3) | +0.8 pts (SE 0.3) | 70% | 49% |
| Log consumption per person | +0.07 (SE 0.05, imprecise) | −0.04 (SE 0.03) | −0.02 (SE 0.03) | 7.32 | 7.22 |

*Real effects here are from KLPS-4 alone. The paper's headline numbers pool rounds and differ; do not quote these as the paper's estimates.*

**Findings**

1. **Right direction, about a third of the size.** Agents predict that deworming raises urban residence and non-farm work, as in reality, but at about 30–40% of the real effect. On consumption they predict the wrong sign, though the real effect is itself imprecise.
2. **Falsely precise.** The agents' effects have SEs about 10 times smaller than the real ones (0.3 vs 3.1 points). A simulated experiment produces smooth, confident predictions, so its "significance" means nothing about the real world. An evaluator has to judge a simulated effect against the real sampling uncertainty, not against its own.
3. **No sign of answering from memory, if anything the reverse.** Naming the famous study made the predicted effects *smaller*, not larger. Contamination does not explain the results here.
4. **Levels are badly off in a stereotyped direction.** Agents put this cohort at 34% urban and 49% in non-farm work. The truth is 53% and 70%. They picture rural Kenyans as staying rural and farming, which is the subgroup-stereotype failure Pew reports.
5. **Little individual information.** Correlations between agent predictions and real outcomes are 0.04–0.31, which is expected from a three-fact persona.

**What this says for Simile's causal question** ("when do simulated responses to interventions match observed behavior?"): here the simulation gets the *sign* of the effect right, but underestimates its size, overstates its precision and misplaces the baseline level. A customer who used it to decide "does this programme work?" would get a directionally right but understated and over-confident answer.

## Part 2: 1,000-person run (Task A, three agents)

**Set-up.** 1,000 people (500 women, 500 men; a superset of the 100 pilot people). Three agents (demographics only, full history, full history + theory paragraph) × three wordings = 9,000 calls. No failures or refusals. This run cost $31.05; with the pilot and deworming, all API calls so far total about $39.50. The results file `results/cp3_pilot.md` keeps its old name.

| Predictor (1,000 people) | MAE [95% CI] |
|---|---|
| Population median | 1.01 [0.94, 1.09] |
| OLS: + births, sons, marriage | 0.89 [0.83, 0.95] |
| Theory model (4 terms, no AI) | 0.89 [0.83, 0.95] |
| Gradient boosting | 0.89 [0.82, 0.96] |
| Agent, demographics only | 0.98 |
| Agent, full history: point / distribution median | 0.98 / 0.90 |
| **Agent, full history + theory: point / distribution median** | 0.93 / **0.87** [0.81, 0.94] |

**Paired comparisons (same people, 95% CI):**

| Comparison | MAE difference |
|---|---|
| Theory agent vs full agent (point answers) | **−0.052 [−0.075, −0.028]** |
| Theory agent vs full agent (distribution medians) | −0.030 [−0.057, −0.002] |
| Theory agent (distribution) vs population median | **−0.137 [−0.191, −0.082]** |
| Theory agent (distribution) vs theory model, no AI | −0.019 [−0.052, +0.012] (tie) |
| Theory agent (distribution) vs gradient boosting | −0.016 [−0.049, +0.016] (tie) |
| Full agent (point) vs population median | −0.029 [−0.084, +0.026] (tie) |

**Findings (the pilot patterns hold, now with tight intervals)**

1. **The best agent ties the best non-AI models; it does not beat them.** That agent is full history + theory, scored on the median of its own probability distribution. It is clearly better than the population median (−0.14), and level with the 4-parameter theory model and gradient boosting.
2. **The theory paragraph reliably helps** (−0.05 on point answers, with a CI well clear of zero). **Scoring the distribution instead of the single answer also helps** (0.98 to 0.90 for the full agent). Together they take the agent from "no better than the average" to "as good as the best model".
3. **The downward bias persists at scale.** The full agent is −0.6 children too low, the theory agent −0.4. The theory agent cuts the bias among parents of 3+ from −0.67 to −0.27; parents of 1–2 children stay biased (−0.64). Men are harder to predict than women for every method.
4. **The demographics agent is the "repeat the average" trap in pure form:** point-answer SD 0.32 against 1.54 in real answers.
5. **Population quantities: the 4-parameter model beats every agent.**

| Quantity | Truth | Constant | Theory model | Agent demo | Agent full | Agent theory |
|---|---|---|---|---|---|---|
| Mean desired children | 4.11 | 4.00 (worth 199) | 4.12 (1000+) | 4.39 (35) | 3.94 (86) | 4.21 (238) |
| Women minus men gap | −0.31 | 0.00 (113) | −0.36 (1000+) | −0.10 (258) | −0.14 (348) | −0.11 (266) |
| Share wanting 5+ | 0.32 | 0.00 (<5) | 0.28 (95) | 0.01 (<5) | 0.09 (<5) | 0.14 (7) |

   The agents roughly halve the gender gap and lose most of the upper tail. On the 5+ share, the best agent is worth about 7 real respondents; the theory model is worth about 95.
6. **Robust to wording:** answers change across wordings for 14% of person-persona pairs, and mean answers move by less than 0.1 child.

## What the whole proof of concept now says

- **Individual prediction (Simile's "beyond population baselines"):** an LLM agent beats the population average only when it is given theory and scored on its distribution. Even then, it only matches a 4-parameter economic model. The ceiling is set by noise in the ground truth (reliability 0.44), not by the AI.
- **Population estimates:** agents compress variation (gender gap halved, the 5+ tail lost) and sit near the average. A know-nothing constant looks "worth" 100–200 respondents on the mean, so this metric needs the constant check.
- **Interventions (deworming):** agents get the direction right, about a third of the size, with false precision and stereotyped baseline levels.
- **One-line pitch:** *"I tested AI agents the way an economist tests a model: against noisy ground truth, a theory benchmark, and a real randomized experiment. They get directions right but compress variation, understate effects and anchor on stated preferences. A one-paragraph theory of how preferences adapt closes much of the gap."*

## Before CP5 (write-up and repo)

- Tell Miguel about the project before anything is public: it uses his team's data and the PSDP study.
- Optional robustness checks: a second model (e.g. Sonnet 5.5) to see whether the patterns are model-specific, about $15; and the full 3,695 sample, about $90 more.
