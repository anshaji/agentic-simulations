# CP5: independent review and revision

*2026-12-01. The first version of this project was audited by a second AI agent that was given the code, the saved model outputs and the source data, and asked to look for errors, leakage and overclaiming. This note records what it found, what was rechecked, and what changed. The same agent then audited the revised version twice more; those rounds are at the end. The current numbers are in `results/` and the write-up.*

## Errors that changed results

| # | What was wrong | How it was confirmed | What changed |
|---|---|---|---|
| 1 | **Every deworming persona had the wrong school standard.** The replication file stores Stata dummies `std98_base_I2..I6`. They mean Standards 3 to 7, with Standard 2 omitted. The code read them as Standards 2 to 6 and called the omitted group "Standard 1 or 7-8". | Cross-tabulated against `base_std` in the public KLPS-4 SampleMaster: 0 of 4,018 matched before the fix, 4,018 of 4,018 after. | `grade_1998()` in `src/deworm_taskB.py`. Both models were re-run on the same 600 people (2,400 calls, $5.91). The old outputs are in `data/raw/superseded/`. |
| 2 | **The "agents lose the 5+ tail" result used single answers, not probabilities.** The share wanting five or more children was counted from each agent's most likely answer. A simulated survey should average the probabilities. | Recomputed from the saved outputs: 28% to 46% from probabilities against 9% to 20% from single answers for the four full-history agents (real: 32.3%). | `src/score_taskA.py` rewritten. Population quantities now come from the distributions, with single answers shown separately. The "worth N respondents" metric is removed. |
| 3 | **"Agent effects are 10x too precise" was an artifact.** Regressing smooth probabilities on treatment gives tiny standard errors. | Simulated one yes/no draw per agent 500 times: the standard error is about 6 points, similar to the real data. | New table in the Task B results. The claim is withdrawn. |
| 4 | **"Agents get a third of the real effect" was not established.** | On the same 600 people the real-minus-agent difference has a 95% interval of about ±12.5 points. | Task B now reports that difference with its interval and says the design cannot rank the effects. |
| 5 | **The "wording ratchet" was a misreading.** Round 4 was said to newly count children already born. Both round-3 questionnaires already did. | Read both round-3 questionnaires. The rise is +0.66 where the wording differed more and +0.78 where it was nearly the same. | Claim withdrawn. The +2.56 jump among people with births above their stated desire is now described as a floor effect that cannot be separated from regression to the mean. |

## Corrections to samples and estimates

- **Cohort.** Round 4 stores Q54 in two fields. The 3,695 are the people assigned the version that asks it before the recall questions; 958 more were assigned the version that asks it after them. The 3,695 stay the target (their answers were not primed by recall). The 958 are now a held-out test of the benchmarks (median 1.03, theory model 0.91, boosting 0.89).
- **Dates.** Round-4 interviews for this module ran 2018-2021, not 2017-19. The forecast horizon is 5 to 8 years. The prompts gave the interview year, which is the one piece of round-4 information agents saw.
- **Real deworming effects.** Now estimated on each outcome's own sample (urban +5.4 points, work +3.1, log consumption +0.063), not only on people with all three outcomes (the work effect was +4.1 there). "300 treatment schools" was wrong: it is 300 treated people in 48 schools and 300 control people in 25.
- **Levels in Task B** are unweighted sample means for the 600 simulated people, with paired, school-clustered intervals.
- **Consumption prompt** now says "2017 US dollars at purchasing power parity", matching the real variable.
- **Schooling codes.** Round-3 codes 201-214 are documented on code sheet G6 (213 and 214 are Forms 5 and 6). The mapping was right except for the persona label on those two codes, which said "some post-secondary" for 9 of the 1,000 people. Those 9 were re-run on both models with the correct label (162 calls, $0.47; old outputs in `data/raw/superseded/`). Accuracy figures moved by at most 0.002 children, shares by at most 0.1 points and subgroup figures by at most 0.01.

## Claims that were softened

- **Reliability.** 0.44 has a bootstrap interval of 0.28 to 0.65 and rests on equal error variances and uncorrelated errors. It is no longer presented as a ceiling on prediction.
- **"85% completeness"** depends on scoring. Rounding predictions to whole children gives 103%. Both are reported.
- **"Ties"** became "no clear difference", with the paired interval shown. An interval that includes zero is not evidence of equivalence.
- **"Fixed, not fitted" noise weight.** The weight on past answers is computed from training-fold correlations that include other people's round-4 answers. The model also has four slopes and an intercept. Its structure was revised after the first draft was fitted to this cohort.
- **The theory note** was written after that analysis, and Müller et al. (2022) studied this panel through round 3. Its gain is not a clean out-of-sample test of theory. The cleanest evidence is the 900 people outside the pilot: −0.050 (95% CI −0.075 to −0.023) on Opus single answers.
- **Mechanisms.** The results describe behavior (single answers repeat the round-3 answer 72-76% of the time; levels are too rural). They do not identify anchoring or stereotyping as causes. Naming the study tests sensitivity to its name, not recognition.
- **Gender gap.** The earlier claim that agents halve the women-minus-men gap is dropped: the errors' intervals include zero.

## Fixes to the repository

- `src/build_panel.py` creates `data/` (a fresh checkout used to fail at the first write).
- `run_all.sh` writes the real deworming effects without any model outputs (`results/taskB_0_real_effects.md`).
- The paired-comparison table is generated by `src/score_taskA.py`.
- Both agent scripts now record the model that served each call and whether a fallback ran.

## Known issues left in place

- **Task A persona wording** is kept as run so the code matches the saved outputs: schooling is the highest grade attended but is worded "completed". It leaves out college and university, which 148 of the 1,000 had attended by round 3 (see the third review below), and earnings were labelled "2017 dollars" without the purchasing-power-parity convention of the source (754 of the 1,000 personas have an earnings line). The effect of supplying either correctly is unknown.
- **Task A served model** was not recorded for the original calls (fallback on refusal was enabled). All 18,000 calls ended normally. Where it was recorded (the 162 re-run Task A calls and all 2,400 Task B calls), every call was served by the requested model.
- **Pilot reuse.** The 100 pilot people are inside the 1,000. Results are shown for the 900 outside the pilot and for all 1,000.

## What survived

- Individual prediction: the best agent of each model shows no clear difference from the four-slope theory model, and both beat the population median.
- A person's own last answer predicts worse than the population median.
- The demographics-only agent gives nearly the same single answer to everyone.

## What the first review added

Scoring the 5+ share from the probabilities, which the first review asked for, produced the result the write-up now leads with. On the share wanting five or more children, Sonnet with full history is within 1.1 points (95% CI −1.5 to +3.7). Adding the theory note moves it 14.1 points off (11.6 to 16.7). Whether the simulation is good enough depends on the decision it is used for.

## Second review (same day, of the revised version)

The reviewer reproduced all seven result tables from the code and the saved outputs, and stress-tested the 5+ result: the theory note raises Sonnet's forecast share by 12.4 to 13.5 points in each of the three wordings, on the 900 and on all 1,000. Every finding below was rechecked before it was applied. None needed a new model run.

| # | Finding | What changed |
|---|---|---|
| 1 | **"Individual accuracy would not have told them which" was too broad.** The two prompts look alike only on single-answer error (0.96 and 0.93). On the same 900 people the note worsened the distribution-median error by 0.069 (0.026 to 0.112) and the Brier score for "wants 5+" by 0.018 (0.009 to 0.028). | Claim narrowed to single-answer error. The scorer now reports the Brier comparison and the shift by wording. Two benchmarks with no model were added: round-3 answers carried forward (11.2%, 21 points off) and the round-4 answers of other cohort members (32.2%, within 0.1 points). |
| 2 | **The Task B work outcome was mislabelled "non-farm work".** It is any hours in wage or self-employment. A positive-non-farm-hours indicator differs for 13 of 4,135 people and gives +4.1 points (−0.7 to +9.0) against +3.1. The persona input is the pupil's assumed years of free deworming, which varies within 72 of the 73 sampled schools. | Labels corrected everywhere. The Task B tables state both points. The regressions already used the school's assignment. |
| 3 | **Means compared a capped scale with an uncapped one.** Agents' "10+" counted as 10; three real answers are above 10. | Means, gaps and bias now count real answers above 10 as 10. Real mean 4.14 → 4.12, gap −0.25 → −0.21. Mean errors move by 0.02; the 5+ shares do not move. |
| 4 | **The wording comparison used the assigned tracking wave.** Three people differ from the questionnaire's own wave field. | Wave counts 1,809 / 1,886 → 1,806 / 1,889; the rises stay +0.66 / +0.78. The heading no longer says wording is ruled out in general. The 958 are described as assigned to the recall-first order (165 have no recorded answer to recall questions 60 or 61). |
| 5 | **Exact 50% ties in the distribution median depended on floating-point rounding** (8 Sonnet calls, 2 Opus calls). | Lower median with a tolerance. Sonnet moves in the third decimal (demographics 1.016 → 1.014, theory note 0.959 → 0.958 on the 900). The log score is labelled as clipped. |
| 6 | **"The paired differences include zero" did not hold for one comparison.** Sonnet full history against boosting as fitted: −0.031 (−0.060 to −0.001). | "No clear difference" is now limited to the theory model, the boosting comparison is stated, and the write-up says the best configuration per model was picked on this evaluation. "Match" is gone from the Finding 1 heading. |
| 7 | **"Carries no information" was too strong for the demographics-only agent.** Its answers correlate 0.24 (Opus) and 0.28 (Sonnet) with the real ones. The 72-76% repetition rate applies without the theory note (65% and 50% with it). | Reworded to "strongly compresses differences between people". Both qualifications added. |
| 8 | **Two persona limits were not disclosed:** post-secondary schooling and the earnings currency convention. | Disclosed (see "Known issues" above). The schooling count given at this stage, 2 of the 1,000, was wrong; the third review corrected it. |

Smaller corrections: the K4 row of the baseline table is labelled as the first Q54 field; "rounding helps every model" excludes the constant median; Task B headline effects are labelled as the prompt that does not name the study; the yes/no standard error is given as "about 6 points (5.7 to 6.5), similar to 6.3"; the earlier "9% to 23%" in this note was a first-version statistic and is replaced by the current range.

## Third review (same day)

The reviewer again reproduced all seven tables and passed the scale fix, the tie rule, the benchmark calculations, the Task B numbers and publication safety. Each point below was rechecked before it was applied. None needed a new model run.

| # | Finding | What changed |
|---|---|---|
| 1 | **The schooling disclosure was wrong.** "2 of the 1,000" counted only post-secondary codes in the standard/form field. The round-3 questionnaire records college and university in a separate school-type field (unlabelled in the data; codes from the questionnaire). By that field 147 of the 1,000 attended college or university by round 3, 148 with the two already flagged. Their personas gave a Form level (135), a Standard level (7) or no schooling line (5). The reviewer's own counts are one higher (148 and "at least 149"); the difference could not be traced. | The panel now carries `college_k3` and `secschool_k3` (used by no model and no persona). Education subgroups use them: primary-only 479 → 470, secondary-or-more 415 → 429, plus a new row for the 148. Their errors are no larger than other people's. Disclosures corrected in the write-up, README and table footers. The saved forecasts are valid for the personas that were sent; the effect of supplying college attendance is unknown. |
| 2 | **The cohort benchmark needed a tighter label and a weaker conclusion.** It is cross-fitted, each training fold includes other members of the 1,000, and its interval holds the fitted rates fixed. Using only the 2,695 cohort members outside the 1,000 gives 32.2% as well. The sentence "the agents' value is where [a survey] cannot be run" claimed something the study did not test. | Row relabelled "cross-fitted round-4 cohort average". The write-up now states what was observed: Sonnet with full history met the five-point tolerance, carry-forward missed it, the cohort's own round-4 rate met it, and performance where no survey can be run was not tested. |
| 3 | **"No recorded recall answer" was too broad.** Of the 165 with no answer to questions 60 or 61, 113 answered question 62 or 62a. | Wording changed to "no recorded answer to recall questions 60 or 61". |
| 4 | **Finding 2 mixed samples without saying so** (shares on the 1,000, individual scores on the 900). | The individual scores are labelled as from the 900. "13 points in each wording" became "about 13 points in every wording" (the six estimates span 12.4 to 13.5). |
| 5 | **Two phrases went beyond the evidence:** "broke Sonnet's distribution" and "the most common accuracy score". | Now "pushed Sonnet's 5+ estimate outside the tolerance" and "the error of the agents' single best answers". |
| 6 | **The benchmark table called births a hard lower bound.** 94 of the 3,695 gave a round-4 total below their round-3 births. | Reworded: the rise among people with births above their stated desire is compatible with a floor effect and with regression to the mean, and the comparison cannot distinguish them. |
| 7 | **Task B wording.** | The tables say how the prompt worded assumed exposure, and the dose table is labelled an association per assumed year, not a randomized comparison. |
| 8 | **The banners on the CP3 and CP4 notes covered numbers but not interpretations.** | Banners widened. The notes themselves stay as written. |

## Spend

Task A: $34.52 (Opus) + $17.27 (Sonnet), plus $0.47 to re-run 9 people. Task B first run: $5.80 (superseded). Task B corrected run: $5.91. Total about $64.
