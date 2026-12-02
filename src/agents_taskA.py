"""Task A: LLM agents predict a person's round-4 desired number of children from
round 1-3 information.

Three persona types x three prompt wordings per person:
  demo    - demographics only
  full    - demographics + their own earlier answers and life history to round 3
  theory  - full + a short note on how stated fertility preferences behave
Each call returns a probability for each answer 0..10+ and a single most likely answer.

The only round-4 information in a prompt is the interview year (2018-2021).
The personas and prompts below are kept as they were run. Known issue, left in
place so the code matches the saved outputs: schooling is the highest grade attended
but is worded "completed". (The first run labelled Forms 5-6 "some post-secondary"
for 9 of the 1,000 people; those 9 were re-run with the label below.)

Usage:
  .venv/bin/python -I src/agents_taskA.py --dry                              # example prompts, no API calls
  .venv/bin/python -I src/agents_taskA.py --n 100                            # the pilot (demo, full)
  .venv/bin/python -I src/agents_taskA.py --n 1000 --kinds demo,full,theory  # the main run
Needs ANTHROPIC_API_KEY in the environment (never printed or stored here).
Only short text personas are sent; no IDs. Raw outputs go to data/raw/ (git-ignored).
"""
import argparse
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
import sys as _sys  # src/ is not on sys.path under python -I
_sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DEFAULT_MODEL, raw_path, cost as api_cost, load_key  # noqa: E402
K4_Q = ("Today, if you could choose exactly, how many children do you want to have in total, "
        "including any you have now?")

SCHEMA = {
    "type": "object",
    "properties": {
        "probabilities": {
            "type": "array", "items": {"type": "number"},
            "description": "11 probabilities for answers 0,1,...,9 and 10-or-more; they should sum to 1"},
        "point_answer": {"type": "integer", "description": "the single most likely answer, 0-10"},
    },
    "required": ["probabilities", "point_answer"],
    "additionalProperties": False,
}

WORDINGS = {
    "w1_roleplay": ("You are role-playing the person described below, a participant in a long-running "
                    "survey in Busia County, western Kenya. Answer as they would, not as you would."),
    "w2_forecast": ("You are a social scientist forecasting how a specific survey respondent in Busia County, "
                    "western Kenya answered a question. Use everything you know about how people's answers "
                    "to such questions behave over time."),
    "w3_interview": ("Below is background on a respondent in a panel survey in Busia County, western Kenya, "
                     "followed by the next interview question. Predict this respondent's answer."),
}

RELIG = {1: "Catholic", 2: "Anglican", 3: "Protestant (other)", 4: "Muslim"}  # partial; others -> omitted


def yesno(x):
    return {1: "yes", 2: "no"}.get(x)


def persona(r, kind):
    sex = "woman" if r.base_female == 1 else "man"
    lines = [f"- A {sex} born in {int(r.base_yob)}" if pd.notna(r.base_yob) else f"- A {sex}"]
    if pd.notna(r.grade_k3):
        g = int(r.grade_k3)
        # grades 9-14 are Forms 1-6 (13 and 14 are Forms 5 and 6 on code sheet G6)
        lines.append("- Schooling: " + (f"completed Standard {g}" if g <= 8 else f"completed Form {g-8}"))
    if pd.notna(r.evermarried_k3):
        lines.append(f"- Ever married (as of {int(r.year_k3)}): {yesno(r.evermarried_k3) or 'unknown'}")
    if pd.notna(r.urban_k3):
        lines.append(f"- Lived in an urban area in {int(r.year_k3)}: {'yes' if r.urban_k3 == 1 else 'no'}")
    if kind in ("full", "theory"):
        lines.append(f"- Children born by {int(r.year_k3)}: {int(r.births_k3)} "
                     f"({int(r.sons_k3)} son(s), {int(r.daughters_k3)} daughter(s))")
        if pd.notna(r.des_k2) and pd.notna(r.year_k2):
            lines.append(f"- In {int(r.year_k2)}, asked how many children they would like to have, "
                         f"they said {int(r.des_k2)}")
        lines.append(f"- In {int(r.year_k3)}, asked how many children in total they would like (including "
                     f"any already born), they said {int(r.des_k3)}")
        if pd.notna(r.earn12m_usd_k3):
            lines.append(f"- Earnings in the 12 months before the {int(r.year_k3)} interview: "
                         f"about {int(round(r.earn12m_usd_k3, -1))} US dollars (2017 dollars)")
        if pd.notna(r.trust_k2):
            lines.append(f"- In {int(r.year_k2) if pd.notna(r.year_k2) else 'an earlier round'}, said most people "
                         f"can be trusted: {yesno(r.trust_k2) or 'unknown'}")
    return "\n".join(lines)


# Theory note. Mechanisms stated in words, with no numbers estimated from round-4 answers. It is
# not free of outcome information: it was written after the benchmark analysis of this cohort
# showed desires rising with births, and Muller et al. (2022) studied this panel through round 3.
THEORY_NOTE = (
    "What research on stated fertility preferences suggests (use it if it helps):\n"
    "- A single answer to 'how many children do you want' is a noisy measure. People's answers move around "
    "from one interview to the next even when their underlying preference changes little, so a past answer "
    "is informative but should not be copied as is.\n"
    "- Preferences adapt to experience: as people have more children, the number they say they want tends to "
    "rise toward, and sometimes past, the number they already have.\n"
    "- This question counts children already born, so the answer can never sensibly be below the number of "
    "children the person has by the time of the interview, including any born since the last interview.\n"
    "- People tend to believe their preferences are more stable than they turn out to be.")


def prompt(r, kind, wording):
    note = f"\n\n{THEORY_NOTE}" if kind == "theory" else ""
    return (f"{WORDINGS[wording]}\n\nRespondent background (information up to {int(r.year_k3)} only):\n"
            f"{persona(r, kind)}{note}\n\nThe interview is now taking place in {int(r.year_k4)}. "
            f'The interviewer asks: "{K4_Q}"\n\n'
            "Give a probability for each possible answer (0 through 9, and 10 or more) and the single most "
            "likely answer.")


def load_sample(n, seed=20261203):
    p = pd.read_pickle(os.path.join(HERE, "data", "panel.pkl"))
    s = p.dropna(subset=["des_k3", "des_k4", "base_female", "year_k3", "year_k4"])
    # stratified by sex, fixed seed, so the pilot people are a reproducible subset
    rng = np.random.default_rng(seed)
    parts = []
    for f in [0, 1]:
        g = s[s.base_female == f]
        parts.append(g.iloc[rng.permutation(len(g))[: n // 2 + (n % 2 if f == 1 else 0)]])
    return pd.concat(parts)


def call(client, text, model):
    r = client.beta.messages.create(
        model=model, max_tokens=4000,
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": text}],
    )
    # which model actually answered: a refusal can be re-run on a fallback model
    iters = getattr(r.usage, "iterations", None) or []
    served = {"served_model": r.model,
              "fallback": (any(getattr(e, "type", "") == "fallback_message" for e in iters)
                           or any(b.type == "fallback" for b in r.content))}
    if r.stop_reason == "refusal":
        return None, r.usage, "refusal", served
    txt = next((b.text for b in r.content if b.type == "text"), None)
    return (json.loads(txt) if txt else None), r.usage, r.stop_reason, served


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--kinds", default="demo,full", help="comma list of: demo, full, theory")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    a = ap.parse_args()
    sample = load_sample(max(a.n, 2))
    if a.dry:
        for kind in a.kinds.split(","):
            print(f"===== {kind} / w2_forecast =====\n{prompt(sample.iloc[0], kind, 'w2_forecast')}\n")
        return
    import anthropic
    load_key()
    client = anthropic.Anthropic()
    RAW = raw_path("taskA", a.model)
    done = set()
    if os.path.exists(RAW):
        for line in open(RAW):
            d = json.loads(line)
            done.add((d["pupid"], d["kind"], d["wording"]))
    jobs = [(r, k, w) for _, r in sample.head(a.n).iterrows() for k in a.kinds.split(",") for w in WORDINGS
            if (r.pupid, k, w) not in done]
    lock, tot = threading.Lock(), {"in": 0, "out": 0, "n": 0, "fail": 0}

    def work(job):
        r, k, w = job
        try:
            out, u, stop, served = call(client, prompt(r, k, w), a.model)
        except anthropic.APIStatusError as e:
            with lock:
                tot["fail"] += 1
            print(f"API error {e.status_code} on one call; continuing")
            return
        with lock:
            tot["in"] += u.input_tokens
            tot["out"] += u.output_tokens
            tot["n"] += 1
            with open(RAW, "a") as fh:
                fh.write(json.dumps({"pupid": r.pupid, "kind": k, "wording": w, "out": out, "stop": stop,
                                     "model": a.model, **served,
                                     "in_tok": u.input_tokens, "out_tok": u.output_tokens}) + "\n")

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work, jobs))
    cost = api_cost(a.model, tot["in"], tot["out"])
    print(f"calls {tot['n']} (failed {tot['fail']}), input tokens {tot['in']:,}, output tokens "
          f"{tot['out']:,}, cost ${cost:.2f}, per call ${cost/max(tot['n'],1):.4f}")


if __name__ == "__main__":
    main()
