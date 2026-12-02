"""Task B: how do LLM agents' predictions respond to a randomized intervention?

Real effect: the KLPS-4 (about 20-year) ITT of PSDP deworming, estimated with the
published specification (Hamory et al. 2021: treatment + `x_controls1`, pw=weight,
clustered by 1998 school) from the public replication data. These are round-4
estimates on each outcome's own sample; they are not the paper's pooled estimates.

Simulated effect: agents get 1998 baseline facts (sex, birth year, school standard)
plus the pupil's assumed years of free deworming (the replication file's `years_treat`,
which depends on the school's randomized phase-in group and on the pupil's grade, so it
varies between pupils of one school), and predict three KLPS-4 outcomes. The simulated
ITT is the same regression run on the predictions, with the school's assignment
(`treatment`) as the regressor.

The work outcome is the paper's indicator for any hours in wage or self-employment
(`nonzero_wageself_hrs`). It is not the same as positive non-farm hours.

Two prompt variants: "anon" (a school health programme) and "named" (names the
study). Both reveal the place, the lottery, the timing and the medicine, so the
contrast tests sensitivity to the study's name, not recognition of the study.

Revision note (2026-12-01): the first run gave every agent the wrong school
standard (the Stata dummies std98_base_I2..I6 mean Standards 3..7, with Standard 2
omitted). Those outputs are superseded; see reports/cp5_review_and_revision.md.

Usage:
  .venv/bin/python -I src/deworm_taskB.py --real           # real effects only -> results/taskB_0_real_effects.md
  .venv/bin/python -I src/deworm_taskB.py --dry            # show prompts; no API calls
  .venv/bin/python -I src/deworm_taskB.py --n 600          # run agents (2 variants per person)
  .venv/bin/python -I src/deworm_taskB.py --score          # score -> results/taskB_deworm_<model>.md
"""
import argparse
import json
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # src/ is not on sys.path under python -I
from common import DEFAULT_MODEL, KLPS, RESULTS, cost as api_cost, load_key, raw_path  # noqa: E402

SRC = os.path.join(KLPS, "20 years of deworming", "data", "Worms20_Analysis.dta")
CTRL = (["cost_sharing", "saturation_dm", "avgtest96", "pup_pop", "demeaned_popT_6k"]
        + [f"zoneidI{i}" for i in range(2, 9)] + ["female"] + [f"std98_base_I{i}" for i in range(2, 7)]
        + [f"month_interviewI{i}" for i in range(2, 13)] + ["wave2", "voced"])
OUTCOMES = {"urban": "Lives in an urban area (incl. towns)",
            "nonzero_wageself_hrs": "Worked any hours in wage or self-employment last week",
            "tot_ln_cnsp_t": "Log per-capita consumption (2017 USD PPP)"}
PAIRS = [("urban", "sim_urban"), ("nonzero_wageself_hrs", "sim_work"), ("tot_ln_cnsp_t", "sim_ln_cnsp")]
BINARY = {"urban", "nonzero_wageself_hrs"}

SCHEMA = {
    "type": "object",
    "properties": {
        "prob_urban": {"type": "number", "description": "probability 0-1 that they live in a city or town"},
        "prob_nonfarm_work": {"type": "number",
                              "description": "probability 0-1 they worked any hours last week in a wage job or "
                                             "their own non-farm business"},
        "consumption_usd": {"type": "number",
                            "description": "their household's total annual consumption per person, in 2017 US "
                                           "dollars at purchasing power parity"},
    },
    "required": ["prob_urban", "prob_nonfarm_work", "consumption_usd"],
    "additionalProperties": False,
}


def load_k4():
    """All KLPS-4 records in the replication file (no outcome filter)."""
    w = pd.read_stata(SRC, convert_categoricals=False)
    return w[w.interview_round == 4].copy()


def own_sample(k4, y):
    """Records usable for outcome y under the published specification."""
    return k4.dropna(subset=CTRL + [y, "weight", "treatment"])


def agent_frame(k4):
    """People eligible to be simulated: all three outcomes and the persona facts observed."""
    return k4.dropna(subset=CTRL + list(OUTCOMES) + ["weight", "treatment", "yob", "years_treat"])


def itt(df, y):
    """WLS of y on treatment + published controls, pw=weight, SEs clustered by 1998 school.
    Returns (coef, se, lo, hi) with a t(G-1) 95% interval, G = number of schools."""
    X = np.column_stack([np.ones(len(df)), df.treatment] + [df[c] for c in CTRL]).astype(float)
    cols = [0, 1]  # drop collinear controls (e.g. empty month dummies in a subsample)
    for j in range(2, X.shape[1]):
        if np.linalg.matrix_rank(X[:, cols + [j]]) == len(cols) + 1:
            cols.append(j)
    X = X[:, cols]
    wt = df.weight.to_numpy(float)
    yv = df[y].to_numpy(float)
    XtW = X.T * wt
    A = np.linalg.inv(XtW @ X)
    b = A @ XtW @ yv
    e = yv - X @ b
    meat = np.zeros((X.shape[1], X.shape[1]))
    for _, idx in df.groupby("psdpsch98").indices.items():
        s = (X[idx] * (wt[idx] * e[idx])[:, None]).sum(0)
        meat += np.outer(s, s)
    G = df.psdpsch98.nunique()
    n, k = X.shape
    V = A @ meat @ A * (G / (G - 1)) * ((n - 1) / (n - k))
    se = float(np.sqrt(V[1, 1]))
    tc = stats.t.ppf(0.975, G - 1)
    return float(b[1]), se, float(b[1] - tc * se), float(b[1] + tc * se)


def grade_1998(r):
    """School standard in 1998. The replication file stores Stata dummies std98_base_I2..I6, which are the
    2nd..6th categories of a variable running from Standard 2 to Standard 7 (checked against `base_std` in
    the public KLPS-4 SampleMaster: all 4,018 records agree). No dummy set = Standard 2."""
    for i in range(2, 7):
        if r.get(f"std98_base_I{i}") == 1:
            return i + 1
    return 2


def persona(r, variant):
    sex = "girl" if r.female == 1 else "boy"
    prog = ("the Primary School Deworming Project (PSDP), the randomized deworming evaluation studied by "
            "Miguel and Kremer" if variant == "named" else "a school health programme")
    yrs = r.years_treat
    yrs_txt = "no years" if yrs == 0 else f"about {yrs:.0f} year{'s' if round(yrs) != 1 else ''}"
    return (f"In 1998 this person was a {sex} born in {int(r.yob)}, in Standard {grade_1998(r)} at a rural "
            f"primary school in Busia District, western Kenya. Under {prog}, schools were phased in at different "
            f"times by lottery. This person's school gave pupils free deworming medicine for {yrs_txt} of the "
            "years 1998-2003 while they were enrolled.")


def prompt(r, variant):
    return ("You are a social scientist predicting adult outcomes for a specific person who was a primary "
            "school pupil in 1998.\n\n" + persona(r, variant) +
            f"\n\nIt is now {int(r.year)}, about 20 years later, and they are being surveyed. Predict: the "
            "probability they live in a city or town; the probability they worked any hours last week in a wage "
            "job or their own non-farm business; and their household's annual consumption per person in 2017 US "
            "dollars at purchasing power parity.")


def sample(n, seed=20261205):
    d = agent_frame(load_k4())
    rng = np.random.default_rng(seed)
    parts = [g.iloc[rng.permutation(len(g))[: n // 2]] for _, g in d.groupby("treatment")]
    return pd.concat(parts)


def run(n, workers, model):
    import anthropic
    RAW = raw_path("taskB", model)
    load_key()
    client = anthropic.Anthropic()
    done = set()
    if os.path.exists(RAW):
        done = {(d["pupid"], d["variant"]) for d in map(json.loads, open(RAW))}
    jobs = [(r, v) for _, r in sample(n).iterrows() for v in ["anon", "named"] if (r.pupid, v) not in done]
    lock, tot = threading.Lock(), {"in": 0, "out": 0, "n": 0, "fail": 0}

    def work(job):
        r, v = job
        try:
            m = client.beta.messages.create(
                model=model, max_tokens=4000, betas=["server-side-fallback-2026-07-01"], fallbacks="default",
                output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
                messages=[{"role": "user", "content": prompt(r, v)}])
        except anthropic.APIStatusError as e:
            with lock:
                tot["fail"] += 1
            print(f"API error {e.status_code}; continuing")
            return
        txt = next((b.text for b in m.content if b.type == "text"), None)
        out = json.loads(txt) if (txt and m.stop_reason != "refusal") else None
        # which model actually answered: a refusal can be re-run on a fallback model
        iters = getattr(m.usage, "iterations", None) or []
        fell_back = (any(getattr(e, "type", "") == "fallback_message" for e in iters)
                     or any(b.type == "fallback" for b in m.content))
        with lock:
            tot["in"] += m.usage.input_tokens
            tot["out"] += m.usage.output_tokens
            tot["n"] += 1
            with open(RAW, "a") as fh:
                fh.write(json.dumps({"pupid": r.pupid, "variant": v, "out": out, "stop": m.stop_reason,
                                     "requested_model": model, "served_model": m.model, "fallback": fell_back,
                                     "grade_told": grade_1998(r),
                                     "in_tok": m.usage.input_tokens, "out_tok": m.usage.output_tokens}) + "\n")

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(work, jobs))
    print(f"calls {tot['n']} (failed {tot['fail']}), cost ${api_cost(model, tot['in'], tot['out']):.2f}")


def real_table(k4, sub=None):
    """Real ITTs: each outcome on its own sample, and (optionally) on the simulated people."""
    head = "| Outcome | N | Real ITT (SE) | 95% CI |"
    rows = [head + (" Real ITT on the simulated people (SE) | 95% CI |" if sub is not None else ""),
            "|---|---|---|---|" + ("---|---|" if sub is not None else "")]
    for y, name in OUTCOMES.items():
        own = own_sample(k4, y)
        b, se, lo, hi = itt(own, y)
        row = f"| {name} | {len(own):,} | {b:+.3f} ({se:.3f}) | [{lo:+.3f}, {hi:+.3f}] |"
        if sub is not None:
            b2, se2, lo2, hi2 = itt(sub, y)
            row += f" {b2:+.3f} ({se2:.3f}) | [{lo2:+.3f}, {hi2:+.3f}] |"
        rows.append(row)
    return rows


REAL_NOTE = ("*Real ITT = the published specification (Hamory et al. 2021: treatment + `x_controls1`, pw=weight, "
             "SEs clustered by 1998 school, t intervals), re-run on the public replication data for KLPS round 4 "
             "only, on each outcome's own sample. These are not the paper's pooled estimates. Treatment is the "
             "school's randomized phase-in group. Binary outcomes are in proportions (0.05 = 5 percentage "
             "points).*")


def work_note(k4):
    """The work outcome is wage or self-employment hours. Show how a non-farm-hours indicator would differ."""
    k = k4.copy()
    k["nonfarm_pos"] = np.where(k.nonfarm_hrs.notna(), (k.nonfarm_hrs > 0).astype(float), np.nan)
    own = own_sample(k, "nonfarm_pos")
    b, _, lo, hi = itt(own, "nonfarm_pos")
    both = k.dropna(subset=["nonfarm_pos", "nonzero_wageself_hrs"])
    n_diff = int((both.nonfarm_pos != both.nonzero_wageself_hrs).sum())
    return ("The work outcome is the replication file's indicator for any hours in wage or self-employment. An "
            f"indicator for positive non-farm hours differs for {n_diff} of {len(both):,} people and gives "
            f"{b:+.3f} [{lo:+.3f}, {hi:+.3f}] (N = {len(own):,}).")


def real_only():
    k4 = load_k4()
    out = (["# Task B: real 20-year effects of deworming (KLPS round 4)", "", REAL_NOTE, ""] + real_table(k4)
           + ["", work_note(k4)])
    os.makedirs(RESULTS, exist_ok=True)
    open(os.path.join(RESULTS, "taskB_0_real_effects.md"), "w").write("\n".join(out) + "\n")
    print("\n".join(out))


def score(model):
    k4 = load_k4()
    raw = pd.DataFrame([json.loads(l) for l in open(raw_path("taskB", model))])
    n_calls = len(raw)
    served = raw.served_model.value_counts().to_dict() if "served_model" in raw else {}
    n_fb = int(raw.fallback.sum()) if "fallback" in raw else None
    raw = raw[raw.out.notna()].copy()
    for k, f in [("sim_urban", "prob_urban"), ("sim_work", "prob_nonfarm_work"), ("sim_cnsp", "consumption_usd")]:
        raw[k] = raw.out.map(lambda o: o[f])
    raw["sim_ln_cnsp"] = np.log(raw.sim_cnsp.clip(lower=1))
    sub = agent_frame(k4)
    sub = sub[sub.pupid.isin(raw.pupid)]
    rng = np.random.default_rng(20261206)
    arms = sub.groupby("treatment").agg(people=("pupid", "nunique"), schools=("psdpsch98", "nunique"))

    out = [f"# Task B: agents and the 20-year deworming effect ({model})", "", REAL_NOTE, "",
           f"*Simulated people: {len(sub)} ({int(arms.people.get(1, 0))} treated in {int(arms.schools.get(1, 0))} "
           f"schools, {int(arms.people.get(0, 0))} control in {int(arms.schools.get(0, 0))} schools), drawn at "
           "random within arm from records with all three outcomes observed. Agents see sex, birth year, 1998 "
           "school standard and the pupil's assumed years of free deworming (`years_treat`; it varies between "
           f"pupils in {int((sub.groupby('psdpsch98').years_treat.nunique() > 1).sum())} of the "
           f"{sub.psdpsch98.nunique()} sampled schools). The prompt worded it as the years the school gave pupils "
           "free deworming medicine while this person was enrolled. Two prompts were run: 'anon' describes a school health "
           "programme, 'named' names the study. Model effort: low.*", "",
           "## Real effects", ""] + real_table(k4, sub) + ["", work_note(k4)]

    out += ["", "## Agent effects against the real effect on the same people", "",
            "*Agent ITT = the same regression with the agent's prediction as the outcome. 'Real minus agent' "
            "regresses each person's (real outcome - agent prediction) on treatment, so its interval carries the "
            "real sampling uncertainty. With about 73 schools this design can only detect very large gaps.*", "",
            "| Outcome | Prompt | Agent ITT | Real minus agent [95% CI] |", "|---|---|---|---|"]
    for y, s in PAIRS:
        for v in ["anon", "named"]:
            m = sub.merge(raw[raw.variant == v][["pupid", s]], on="pupid")
            ba = itt(m, s)[0]
            m["gap"] = m[y] - m[s]
            b, se, lo, hi = itt(m, "gap")
            out.append(f"| {OUTCOMES[y]} | {v} | {ba:+.3f} | {b:+.3f} [{lo:+.3f}, {hi:+.3f}] |")

    out += ["", "## Why the agents' own standard errors are not a measure of precision", "",
            "*Agents return probabilities, which vary far less than yes/no outcomes, so a regression on them gives "
            "tiny standard errors. If each agent instead gave one yes/no answer drawn from its probability, as a "
            "survey respondent would, the standard error is similar to the one in the real data for this sample "
            "(median over 500 simulated surveys with independent draws).*", "",
            "| Outcome | Prompt | SE, regression on probabilities | SE, one yes/no draw per agent | SE, real data, same people |",
            "|---|---|---|---|---|"]
    for y, s in PAIRS:
        if y not in BINARY:
            continue
        se_real = itt(sub, y)[1]
        for v in ["anon", "named"]:
            m = sub.merge(raw[raw.variant == v][["pupid", s]], on="pupid")
            se_p = itt(m, s)[1]
            ses = []
            for _ in range(500):
                m["draw"] = (rng.random(len(m)) < m[s].clip(0, 1)).astype(float)
                ses.append(itt(m, "draw")[1])
            out.append(f"| {OUTCOMES[y]} | {v} | {se_p:.3f} | {np.median(ses):.3f} | {se_real:.3f} |")

    out += ["", "## Levels: do agents place this cohort correctly?", "",
            "*Unweighted means over the simulated people, both arms pooled (sample means, not population "
            "estimates). 'Agent minus real' is a paired difference with a school-clustered 95% interval.*", "",
            "| Outcome | Real mean | Agent mean (anon) | Agent minus real [95% CI] | Agent mean (named) |",
            "|---|---|---|---|---|"]
    for y, s in PAIRS:
        m = sub.merge(raw[raw.variant == "anon"][["pupid", s]], on="pupid")
        mn = sub.merge(raw[raw.variant == "named"][["pupid", s]], on="pupid")
        d = (m[s] - m[y])
        cl = d.groupby(m.psdpsch98).agg(["sum", "size"])
        G = len(cl)
        est = d.mean()
        se = np.sqrt(G / (G - 1) * ((cl["sum"] - est * cl["size"]) ** 2).sum()) / len(d)
        tc = stats.t.ppf(0.975, G - 1)
        out.append(f"| {OUTCOMES[y]} | {m[y].mean():.2f} | {m[s].mean():.2f} | "
                   f"{est:+.2f} [{est - tc * se:+.2f}, {est + tc * se:+.2f}] | {mn[s].mean():.2f} |")

    out += ["", "## Association with assumed exposure (slope per assumed year of free deworming)", "",
            "*Unweighted, no controls. Assumed exposure depends on the pupil's grade as well as the school's "
            "phase-in group, so this is an association, not a randomized comparison.*", "",
            "| Outcome | Real | Agent (anon) | Agent (named) |", "|---|---|---|---|"]
    for y, s in PAIRS:
        row = [OUTCOMES[y], f"{np.polyfit(sub.years_treat, sub[y], 1)[0]:+.3f}"]
        for v in ["anon", "named"]:
            m = sub.merge(raw[raw.variant == v][["pupid", s]], on="pupid")
            row.append(f"{np.polyfit(m.years_treat, m[s], 1)[0]:+.3f}")
        out.append("| " + " | ".join(row) + " |")

    out += ["", "## Individual level: correlation of agent prediction with the real outcome", "",
            "| Outcome | Anon | Named |", "|---|---|---|"]
    for y, s in PAIRS:
        row = [OUTCOMES[y]]
        for v in ["anon", "named"]:
            m = sub.merge(raw[raw.variant == v][["pupid", s]], on="pupid")
            row.append(f"{np.corrcoef(m[y], m[s])[0, 1]:.2f}")
        out.append("| " + " | ".join(row) + " |")

    cost = api_cost(model, raw.in_tok.sum(), raw.out_tok.sum())
    served_txt = (f"Served model: {served}; calls answered by a fallback model: {n_fb}." if served
                  else "Served model was not recorded for this run.")
    out += ["", f"Calls: {n_calls} ({n_calls - len(raw)} failed or refused). {served_txt} Cost ≈ ${cost:.2f}."]
    os.makedirs(RESULTS, exist_ok=True)
    open(os.path.join(RESULTS, f"taskB_deworm_{model}.md"), "w").write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=600)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--score", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    a = ap.parse_args()
    if a.dry:
        s = sample(a.n)
        print(prompt(s.iloc[0], "anon") + "\n\n" + persona(s.iloc[-1], "named"))
    elif a.real:
        real_only()
    elif a.score:
        score(a.model)
    else:
        run(a.n, a.workers, a.model)
