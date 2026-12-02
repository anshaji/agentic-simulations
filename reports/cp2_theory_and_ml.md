> **Corrected on 2026-12-01 after an external review.** This note is kept as written at the time. What changed: the 'wording ratchet' reading is withdrawn; the 0.44 reliability has a wide interval (0.28 to 0.65) and does not give a prediction ceiling; the past-answer weight is estimated from training-fold correlations that include round-4 answers; the 85% completeness figure depends on the scoring convention. See [cp5_review_and_revision.md](cp5_review_and_revision.md) and the current tables in `results/`.

# CP2 report: wording check, theory model, reliability

## Final CP2 results (Dec 1, after Akash approved the revised theory and scikit-learn)

| Predictor (cross-fitted, N = 3,695) | MAE | vs. median | Completeness |
|---|---|---|---|
| Population median | 1.034 | 0 | 0% |
| OLS: own K-3 answer + sex | 1.010 | −0.024 | 22% |
| OLS: + births, sons, marriage | 0.939 | −0.095 | 87% |
| **Theory, revised: fixed noise weight + 4 terms** | **0.941** | −0.093 | **85% [71%, 99%]** |
| Gradient boosting, 20 features | 0.925 | −0.109 | 100% (benchmark) |

- **Pitch line:** a four-parameter model built from two economic mechanisms, with the weight on past answers set by the measurement model rather than fitted, captures **about 85%** of what gradient boosting on 20 features captures. Its gap to ML is 0.016 children.
- **Every revised term has the predicted sign:** each child born by K-3 adds +0.29 to later desire (adaptive preferences); each birth above the K-3 desire adds +0.19 (the ratchet); having no son yet adds +0.13 (son preference); women are −0.38 below men.
- **Sobering for everyone, AI agents included:** the whole predictable range is small. The best model improves on the population median by only about 0.11 children of MAE, which is what a reliability of 0.44 implies. **For the AI agents, the honest bar is "beat 0.94, and get close to 0.925," not "be right".**
- Note: gradient boosting has the best MAE but a slightly worse RMSE (1.47 vs 1.45), because it was trained on absolute error. I'll report both.
- Environment: scikit-learn 1.9.1 and pandas 3.1.2 in `poc/.venv` (git-ignored). Run everything with `.venv/bin/python -I`.

---

*The sections below are the first-pass CP2 report, kept for the record.*

*2026-12-01 (Claude). Code: `cp2.py` (+ schooling added in `build_panel.py`). Full output: `results/cp2.md`. Strict design: K-1 to K-3 information only.*

## 1. The single most useful finding: one answer is mostly noise

The three-wave (Heise) model gives a reliability of **0.44** for a single answer to "how many children do you want?" The *underlying* preference is fairly stable (0.70 from K-2 to K-3, 0.76 from K-3 to K-4). People's preferences don't swing much; their answers do.

Why this matters for Simile:
- It explains CP1: carry-forward loses to the population median because more than half of any one answer is noise. The best predictor shrinks it heavily (the theory model puts 0.56 on the past average).
- **It caps any predictor, AI agents included.** If the K-4 answer is itself about 44% signal, no model can correlate with it much above √0.44 ≈ 0.66. Agents should be scored against that ceiling, not against perfection. This is Simile's "noisy human ground truth" problem, with a number on it.
- Caveat: the model assumes equal noise across rounds and uncorrelated errors. The wording change (below) strains the first assumption.

## 2. Wording or period effect: partly yes

- **Change regressed on years between interviews:** K-3 to K-4 has an intercept (the jump) of +0.38 (SE 0.28) and +0.05 per extra year (SE 0.04). K-2 to K-3 shows −0.07 and +0.03. Neither estimate is precise.
- **Same age, different survey:** at ages 30–31, K-4 respondents want **0.16–0.31 more children** than K-3 respondents of the same age.
- **The ratchet is the clearest wording effect.** K-4 asks for the total "including any you have now." The 4% of people whose K-3 births already exceeded their K-3 desire raised their answer by **+2.56**, against +0.65 for everyone else. Part of the "rise in desires" is people being asked to count children they already have.
- **Reading:** of the roughly 0.7-child mean rise, something like 0.2–0.3 looks like a survey or period shift and the rest looks like ageing plus updating. For the write-up, report it as "a mix, not cleanly separable", with the ratchet as the clear mechanical part.

## 3. Theory model: the draft and what it taught

| Predictor | MAE | vs. median |
|---|---|---|
| Population median | 1.034 | 0 |
| OLS: own K-3 answer + sex | 1.010 | −0.024 |
| OLS: + births, sons, marriage (CP1 best) | **0.939** | −0.095 |
| Theory model, draft | 0.947 | −0.087 |
| Gradient boosting | *not run (see below)* | |

**Draft structure:** K-4 desire = a + b·(average of past answers) + mechanisms. The mechanisms are a ratchet for births above desire, "room" (desired births still to come), no son yet, unmarried, sex, schooling and age.

**Sign test:**
- **Confirmed:** past average 0.56 (between 0 and 1, as noise implies); ratchet positive (+0.31); schooling negative (−0.04 per grade, the quantity–quality trade-off); no son yet slightly positive (+0.06, weak).
- **Rejected:** "room" is *negative* (−0.14). Holding past desire fixed, people who have had *more* births raise their desire more. That is **adaptive preferences** (desires catch up with realized fertility, i.e. after-the-fact rationalization), not forward-looking planning. Müller et al. find something similar, and so does your DHS paper: a daughter raises the desired number of daughters.
- The draft roughly ties the CP1 regression and does not beat it.

## Proposed revision (needs your approval)

Rebuild the theory model around two named mechanisms:
1. **Noisy measurement:** shrink past answers by the estimated reliability (fixed from the Heise numbers, not fitted). That makes it a theory constraint rather than a free coefficient.
2. **Adaptive preferences:** desire at the next round = weighted past preference + γ·(births realized so far) + δ·(ratchet), plus a son-composition term (your DHS mechanism).

Drop "room", age and the other "?" terms unless they earn their place. The point is not to beat machine learning on MAE. It is a model with about 4 interpretable parameters whose completeness against ML we can report. If it captures most of what ML captures, that is a strong pitch line.

## Blocker: the ML benchmark

scikit-learn isn't installed in any Python on this machine. To run gradient boosting (and the completeness score), I'd make a project-local environment in `poc/.venv` and install scikit-learn from PyPI (~12 MB plus dependencies). Nothing system-wide changes.

## Decisions for you

1. Approve the revised theory structure (noisy measurement + adaptive preferences)?
2. Approve installing scikit-learn into `poc/.venv` from PyPI?
3. After both, I finish CP2 (revised theory + completeness), then the CP3 AI pilot on 100 people.
