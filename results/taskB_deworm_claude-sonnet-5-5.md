# Task B: agents and the 20-year deworming effect (claude-sonnet-5-5)

*Real ITT = the published specification (Hamory et al. 2021: treatment + `x_controls1`, pw=weight, SEs clustered by 1998 school, t intervals), re-run on the public replication data for KLPS round 4 only, on each outcome's own sample. These are not the paper's pooled estimates. Treatment is the school's randomized phase-in group. Binary outcomes are in proportions (0.05 = 5 percentage points).*

*Simulated people: 600 (300 treated in 48 schools, 300 control in 25 schools), drawn at random within arm from records with all three outcomes observed. Agents see sex, birth year, 1998 school standard and the pupil's assumed years of free deworming (`years_treat`; it varies between pupils in 72 of the 73 sampled schools). The prompt worded it as the years the school gave pupils free deworming medicine while this person was enrolled. Two prompts were run: 'anon' describes a school health programme, 'named' names the study. Model effort: low.*

## Real effects

| Outcome | N | Real ITT (SE) | 95% CI | Real ITT on the simulated people (SE) | 95% CI |
|---|---|---|---|---|---|
| Lives in an urban area (incl. towns) | 4,121 | +0.054 (0.030) | [-0.005, +0.113] | +0.054 (0.063) | [-0.072, +0.180] |
| Worked any hours in wage or self-employment last week | 4,135 | +0.031 (0.023) | [-0.015, +0.076] | +0.070 (0.063) | [-0.055, +0.195] |
| Log per-capita consumption (2017 USD PPP) | 4,076 | +0.063 (0.052) | [-0.041, +0.168] | -0.068 (0.104) | [-0.275, +0.139] |

The work outcome is the replication file's indicator for any hours in wage or self-employment. An indicator for positive non-farm hours differs for 13 of 4,135 people and gives +0.041 [-0.007, +0.090] (N = 4,135).

## Agent effects against the real effect on the same people

*Agent ITT = the same regression with the agent's prediction as the outcome. 'Real minus agent' regresses each person's (real outcome - agent prediction) on treatment, so its interval carries the real sampling uncertainty. With about 73 schools this design can only detect very large gaps.*

| Outcome | Prompt | Agent ITT | Real minus agent [95% CI] |
|---|---|---|---|
| Lives in an urban area (incl. towns) | anon | +0.002 | +0.052 [-0.075, +0.179] |
| Lives in an urban area (incl. towns) | named | +0.005 | +0.049 [-0.078, +0.175] |
| Worked any hours in wage or self-employment last week | anon | +0.003 | +0.067 [-0.058, +0.193] |
| Worked any hours in wage or self-employment last week | named | +0.011 | +0.059 [-0.065, +0.183] |
| Log per-capita consumption (2017 USD PPP) | anon | +0.029 | -0.097 [-0.301, +0.107] |
| Log per-capita consumption (2017 USD PPP) | named | +0.041 | -0.109 [-0.317, +0.099] |

## Why the agents' own standard errors are not a measure of precision

*Agents return probabilities, which vary far less than yes/no outcomes, so a regression on them gives tiny standard errors. If each agent instead gave one yes/no answer drawn from its probability, as a survey respondent would, the standard error is similar to the one in the real data for this sample (median over 500 simulated surveys with independent draws).*

| Outcome | Prompt | SE, regression on probabilities | SE, one yes/no draw per agent | SE, real data, same people |
|---|---|---|---|---|
| Lives in an urban area (incl. towns) | anon | 0.002 | 0.059 | 0.063 |
| Lives in an urban area (incl. towns) | named | 0.002 | 0.057 | 0.063 |
| Worked any hours in wage or self-employment last week | anon | 0.003 | 0.065 | 0.063 |
| Worked any hours in wage or self-employment last week | named | 0.003 | 0.064 | 0.063 |

## Levels: do agents place this cohort correctly?

*Unweighted means over the simulated people, both arms pooled (sample means, not population estimates). 'Agent minus real' is a paired difference with a school-clustered 95% interval.*

| Outcome | Real mean | Agent mean (anon) | Agent minus real [95% CI] | Agent mean (named) |
|---|---|---|---|---|
| Lives in an urban area (incl. towns) | 0.57 | 0.27 | -0.30 [-0.34, -0.26] | 0.26 |
| Worked any hours in wage or self-employment last week | 0.67 | 0.45 | -0.22 [-0.26, -0.18] | 0.43 |
| Log per-capita consumption (2017 USD PPP) | 7.32 | 7.04 | -0.28 [-0.34, -0.22] | 7.06 |

## Association with assumed exposure (slope per assumed year of free deworming)

*Unweighted, no controls. Assumed exposure depends on the pupil's grade as well as the school's phase-in group, so this is an association, not a randomized comparison.*

| Outcome | Real | Agent (anon) | Agent (named) |
|---|---|---|---|
| Lives in an urban area (incl. towns) | +0.016 | +0.002 | +0.003 |
| Worked any hours in wage or self-employment last week | +0.006 | +0.002 | +0.004 |
| Log per-capita consumption (2017 USD PPP) | -0.007 | +0.015 | +0.019 |

## Individual level: correlation of agent prediction with the real outcome

| Outcome | Anon | Named |
|---|---|---|
| Lives in an urban area (incl. towns) | 0.05 | 0.00 |
| Worked any hours in wage or self-employment last week | 0.28 | 0.27 |
| Log per-capita consumption (2017 USD PPP) | -0.01 | -0.01 |

Calls: 1200 (0 failed or refused). Served model: {'claude-sonnet-5-5': 1200}; calls answered by a fallback model: 0. Cost ≈ $1.97.
