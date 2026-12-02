> **Corrected on 2026-12-01 after an external review.** This note is kept as written at the time. What changed: the 'tails collapse' and 'worth N respondents' results came from single answers, not the agents' probabilities, and are withdrawn; pilot numbers are not used in the write-up. The interpretations below are superseded too: the theory note was written after the benchmark analysis of this cohort, so it is not free of outcome information; and the results describe what agents output (single answers that repeat the last answer), not what an agent "believes". See [cp5_review_and_revision.md](cp5_review_and_revision.md) and the current tables in `results/`.

# CP3 report: AI-agent pilot (100 people)

*2026-12-01 (Claude). Code: `agents.py`, `score_cp3.py`. Full tables: `results/cp3_pilot.md`. Raw outputs in `data/agent_raw.jsonl` (git-ignored). 600 calls, 0 failures or refusals, cost **$2.11**. Model `claude-opus-5-5`, effort low, strict design (K-1 to K-3 information only).*

## Update: option B, the theory-informed agent (same 100 people, 300 calls, $1.36)

The third agent gets the full-history persona plus one paragraph that states the mechanisms in words only: answers are noisy, preferences adapt to births, the question counts children already born, and people overrate their own stability. It contains no numbers estimated from the K-4 answers, so nothing from the holdout leaks in. The text is `THEORY_NOTE` in `agents.py`.

| Paired comparison (per person, averaged over 3 wordings) | MAE difference [95% CI] |
|---|---|
| Theory agent minus full-history agent | **−0.087 [−0.153, −0.020]** |
| Theory agent minus population median | −0.010 [−0.180, +0.163] |
| Theory agent minus theory model (no AI) | +0.004 [−0.111, +0.123] |

- **Theory measurably improves the agent.** Its point-answer MAE falls from 0.81 to 0.73, and the paired interval excludes zero. The downward bias shrinks by about a third (−0.48 to −0.33). **Among parents of 3+ children the bias disappears** (−0.33 to +0.06), which is exactly where adaptation to realized births should matter most.
- **It does not beat the simple benchmarks.** With theory, the agent only ties the population median and the four-parameter theory model. At this sample size, an LLM agent adds nothing that the small economic model does not already deliver.
- **What remains:** a smaller bias among the childless and the more educated (−0.5); a tail share of 5+ at 15% vs 32% real (better than 11%, still compressed); prompt sensitivity unchanged (14%).
- **Pitch sentence:** "Giving the agent a short statement of how preferences adapt cut its error by about 10% and removed its bias for parents of large families. It still only matched a four-parameter economic model, so the binding constraint is not the AI but the noise in the ground truth."

---

**Compare within this table only.** The 100 pilot people happen to be easier than the full sample: the population median's error is 0.73 here vs 1.03 in CP2.

## Headline numbers (MAE, children)

| Predictor | MAE [95% CI] |
|---|---|
| Population median | 0.73 [0.59, 0.89] |
| Theory model | 0.72 [0.57, 0.86] |
| Gradient boosting | **0.60** [0.47, 0.75] |
| Agent, demographics only | 0.70 [0.55, 0.86] |
| Agent, full history: point answer | 0.81 [0.61, 0.99] |
| Agent, full history: median of its own distribution | 0.66 [0.49, 0.84] |

With 100 people every interval overlaps, so no ranking is settled yet. The patterns below are clear and consistent, though.

## Five findings

1. **The demographics-only agent "wins" by repeating the average.** Its point answers barely vary (SD 0.29, against 1.07 in real answers): it says about 4 for almost everyone. Its acceptable MAE is the trap the role description names: an agent that looks accurate because it repeats averages. Its population is wrong where it matters: it puts 0% on "5 or more" (truth 32%).
2. **The full-history agent believes stated preferences are stable, which is the "illusion of stable preferences" again.** It anchors on the person's earlier answer and predicts **about 0.5 children too low** in every subgroup. Real desires drifted up between rounds, because they adapt to realized births and because of the K-4 wording ratchet. The theory model carries those mechanisms, but the agent does not. Müller et al. found that *people* think their desires are stable when they are not; the AI makes the same mistake.
3. **It fails exactly where the mechanism bites.** The full agent does worse than the population median for the ever married (0.95 vs 0.73), parents of 1–2 children (0.82 vs 0.56) and parents of 3+ (0.98 vs 0.83). It does as well as or better than the median for the never married and the childless (0.57–0.62), where little updating happens.
4. **Its distribution knows more than its single answer.** The median of the full agent's own probability distribution (0.66) beats its point answer (0.81). The point answer sits on the past answer, while the distribution spreads toward the truth. Practical lesson for Simile: score and use the distribution, not the modal answer.
5. **The tails collapse.** Both agents put almost nothing on 5+ children (0–11% vs 32% real). This matches Pew's finding that synthetic samples compress variation and express too little spread.

Also: answers are stable across the three prompt wordings (they differ for 13% of person-persona pairs, by 0.14 children on average). So the failures above come from the model's assumptions, not from how it was asked.

## "Worth how many real respondents?" (rough at N = 100)

| Quantity | Truth | Know-nothing constant | Theory | Agent demo | Agent full |
|---|---|---|---|---|---|
| Mean desired children | 4.11 | 4.00 (212) | 4.12 (1000+) | 4.40 (29) | 3.99 (179, range 54–1000+) |
| Women minus men gap | −0.31 | 0.00 (121) | −0.43 (731) | −0.14 (355) | −0.37 (1000+, range 98–1000+) |
| Share wanting 5+ | 0.32 | 0.00 (<5) | 0.28 (112) | 0.00 (<5) | 0.11 (<5) |

Read against the constant row. On the mean and the gap, even a know-nothing guess scores "worth 100–200 respondents", because the truth is close to the guess. The full agent beats that only on the gap, and with a wide range. **On the tail share, the agents are worth fewer than 5 real respondents.** A population estimate can look fine on the average while being useless for a decision that depends on the tail (for example, "how many people want large families?").

## What this says for the pitch

The pilot gives a sharp, honest story. **AI agents built from past answers reproduce people's own false belief that their preferences are stable. A small economic model of how preferences adapt fixes exactly the cases where the agents fail.** It touches every item in the role: ground truth that is itself noisy, a benchmark that rewards repeating averages, failure maps by subgroup, and a decision-relevant "worth N respondents" metric.

## Options for CP4 (your call)

| Option | What | Cost | Value |
|---|---|---|---|
| A. Full run | All 3,695 people, the same 2 agents × 3 wordings | ≈ $80 (22K calls at $0.0035) | Tight CIs; the findings become claims. |
| B. Theory-informed agent | A third persona: full history plus one paragraph stating the adaptive-preference and noise mechanisms. Pilot on the same 100 first | ≈ $1 pilot | Tests whether theory fixes the agent's bias. The strongest pitch result if it works. |
| C. Task B (deworming) | Do agents reproduce a randomized treatment effect? | ≈ $5–10 plus build time | Covers the causal area. |

**Recommended order: B (pilot), then A with all three agents (≈ $120), then C if time allows.**
