"""Build a person-level panel of stated fertility desires (KLPS-2, -3, -4) plus
round 1-3 covariates for personas. Reads the public KLPS files in place.
Writes respondent-level data to data/ (git-ignored) only.

Target and cohort. Round 4 stores Q54 ("how many children do you want in total")
in two mutually exclusive fields: about 80% of respondents were assigned the version
that asks it before the recall questions (`s19_54howmany_1`), about 20% the version
that asks it after them (`s19_54howmany_2`). `des_k4` is the first group (the
prediction target used throughout, since those answers were not primed by the recall
questions). `des_k4b` is the second group, used only as an out-of-cohort test of the
statistical benchmarks. Not everyone in the second group has a recorded Q60 or Q61 answer
(`recall_k4`), so "after the recall questions" describes the assigned order.

Run:  .venv/bin/python -I src/build_panel.py
"""
import os
import numpy as np
import pandas as pd

import sys as _sys  # src/ is not on sys.path under python -I
_sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import KLPS  # noqa: E402
R = KLPS.rstrip("/") + "/"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
NONNUM = {44: "as_many_as_possible", 98: "code_98_undocumented", 99: "dont_know"}


def rd(path, cols, cats=False):
    return pd.read_stata(R + path, columns=cols, convert_categoricals=cats)


def desire(s):
    """Split a desired-children answer into a numeric value and a non-numeric code."""
    code = s.where(s.isin(list(NONNUM))).map(NONNUM)
    num = s.where(~s.isin(list(NONNUM)))
    return num, code


# --- desires ---------------------------------------------------------------
k2 = rd("KLPS2_public/KLPS2_I-Module_PUBLIC_2021-05.dta",
        ["pupid", "s1_7year", "s17_2_14totalchildren", "s17_1_1married", "s14_2_trust"])
k3 = rd("KLPS3_public/KLPS3_I-Module_PUBLIC_2022-02.dta",
        ["pupid", "s1_8year", "survey_wave", "s18_2_26numtoday", "s18_1_1married", "s18_1_10stillmar_1",
         "s3_1d_urbanindicator", "s16_2lastrelig_code", "s15_25demken", "s11_1_1lottery5k"])
k4 = rd("KLPS4_public/KLPS4_I-Module_PUBLIC_2025-12.dta",
        ["pupid", "s1_8year", "s19_54howmany_1", "s19_54howmany_2", "s8_26dem_kenya",
         "s19_60howmany_1", "s19_61howmany_1", "s19_60howmany_2", "s19_61howmany_2"])

p = pd.DataFrame({"pupid": pd.concat([k2.pupid, k3.pupid, k4.pupid]).unique()})
for k, df, col, yr in [("k2", k2, "s17_2_14totalchildren", "s1_7year"),
                       ("k3", k3, "s18_2_26numtoday", "s1_8year"),
                       ("k4", k4, "s19_54howmany_1", "s1_8year")]:
    num, code = desire(df[col])
    t = pd.DataFrame({"pupid": df.pupid, f"des_{k}": num, f"nonnum_{k}": code,
                      f"asked_{k}": df[col].notna(), f"year_{k}": df[yr]})
    p = p.merge(t, on="pupid", how="left")

# second Q54 field (the version that asks Q54 after the recall questions), whether a
# recall answer (Q60 or Q61) was recorded, and the K-3 questionnaire wave. The wave is
# the one recorded in the K-3 I-module itself (`survey_wave`); the Status file's
# `klps_wave` is the assigned tracking wave and differs for a few respondents.
numb, codeb = desire(k4["s19_54howmany_2"])
recall = k4[["s19_60howmany_1", "s19_61howmany_1", "s19_60howmany_2", "s19_61howmany_2"]].notna().any(axis=1)
p = p.merge(pd.DataFrame({"pupid": k4.pupid, "des_k4b": numb, "nonnum_k4b": codeb,
                          "asked_k4b": k4["s19_54howmany_2"].notna(), "recall_k4": recall}),
            on="pupid", how="left")
p = p.merge(k3[["pupid", "survey_wave"]].rename(columns={"survey_wave": "wave_k3"}), on="pupid", how="left")

# --- K3 fertility history (lifetime roster in K3) ---------------------------
roster = [c for c in pd.read_stata(R + "KLPS3_public/KLPS3_I-Module_PUBLIC_2022-02.dta",
                                   iterator=True).variable_labels()
          if c.startswith(("s18_2_6birthstatus_", "s18_2_11boygirl_", "s18_2_13stillalive_"))]
# Only column 1 carries value labels; columns 2-6 are raw codes. Use raw codes
# throughout: birthstatus 1 = live birth; boygirl 1 = boy, 2 = girl (checked
# against column 1's labels). The roster has 6 pregnancy columns.
fr = rd("KLPS3_public/KLPS3_I-Module_PUBLIC_2022-02.dta", ["pupid"] + roster)
idx = sorted({c.rsplit("_", 1)[1] for c in roster if c.startswith("s18_2_6birthstatus_")}, key=int)
lb = {i: fr[f"s18_2_6birthstatus_{i}"] == 1 for i in idx}
live = sum(lb[i].astype(int) for i in idx)
boys = sum((lb[i] & (fr[f"s18_2_11boygirl_{i}"] == 1)).astype(int) for i in idx)
girls = sum((lb[i] & (fr[f"s18_2_11boygirl_{i}"] == 2)).astype(int) for i in idx)
p = p.merge(pd.DataFrame({"pupid": fr.pupid, "births_k3": live, "sons_k3": boys,
                          "daughters_k3": girls}), on="pupid", how="left")

# --- other K2/K3 covariates -------------------------------------------------
p = p.merge(k2[["pupid", "s17_1_1married", "s14_2_trust"]].rename(
    columns={"s17_1_1married": "evermarried_k2", "s14_2_trust": "trust_k2"}), on="pupid", how="left")
p = p.merge(k3[["pupid", "s18_1_1married", "s18_1_10stillmar_1", "s3_1d_urbanindicator",
                "s16_2lastrelig_code", "s15_25demken", "s11_1_1lottery5k"]].rename(columns={
    "s18_1_1married": "evermarried_k3", "s18_1_10stillmar_1": "stillmarried1_k3",
    "s3_1d_urbanindicator": "urban_k3", "s16_2lastrelig_code": "religion_k3",
    "s15_25demken": "demsat_k3", "s11_1_1lottery5k": "risk_lottery5k_k3"}), on="pupid", how="left")
p = p.merge(k4[["pupid", "s8_26dem_kenya"]].rename(columns={"s8_26dem_kenya": "demsat_k4"}),
            on="pupid", how="left")

# --- baseline / design variables ------------------------------------------
sm = rd("KLPS4_public/KLPS4_SampleMaster_PUBLIC_2025-12.dta",
        ["pupid", "base_female", "base_yob", "base_std", "psdp", "psdp_treat", "gsp", "voced",
         "klps_popweight"])
p = p.merge(sm, on="pupid", how="left")
w = rd("20 years of deworming/data/Worms20_Analysis.dta",
       ["pupid", "interview_round", "years_treat", "tot_earn12m_t", "tot_cnsp_t"])
p = p.merge(w.groupby("pupid").years_treat.first().reset_index(), on="pupid", how="left")
p = p.merge(w[w.interview_round == 3][["pupid", "tot_earn12m_t"]].rename(
    columns={"tot_earn12m_t": "earn12m_usd_k3"}), on="pupid", how="left")

# --- respondent's own schooling by K-3: highest standard/form ATTENDED in the K-2
# and K-3 school-year histories. K-2 codes 1-12 (Std 1-8, Form 1-4). K-3 codes
# 101-112 are the same scale + 100. K-3 codes 201-214 are the second series on code
# sheet G6 (201-207 = Std 1-7, 209-214 = Form 1-6) and are mapped as code - 200, so
# 13 and 14 mean Form 5 and Form 6. 998/999 dropped. Known issues: the Task A
# personas (as run) call this grade "completed"; and they leave out post-secondary
# schooling. That is recorded in two places the grade above ignores: a few
# post-secondary codes in the level field (115-120 and 215-220, flagged in
# `postsec_k3`), and, for most people, the K-3 school-type field (`s8_1_7schtype_YYYY`,
# unlabelled in the data; the questionnaire gives 1 = primary, 2 = secondary,
# 3 = college, 4 = bible school, 5 = vocational training, 6 = university, 7 = other),
# flagged in `college_k3` (college or university) and `secschool_k3` (secondary).
# About 15% of the 1,000 simulated people attended college or university by round 3.
import re
f2 = "KLPS2_public/KLPS2_I-Module_PUBLIC_2021-05.dta"
f3 = "KLPS3_public/KLPS3_I-Module_PUBLIC_2022-02.dta"
l2 = [c for c in pd.read_stata(R + f2, iterator=True).variable_labels() if re.match(r"s5_1_4level\d{4}", c)]
l3 = [c for c in pd.read_stata(R + f3, iterator=True).variable_labels() if re.match(r"s8_1_8level_\d{4}", c)]
e2 = rd(f2, ["pupid"] + l2).set_index("pupid")[l2]
e3 = rd(f3, ["pupid"] + l3).set_index("pupid")[l3]
g2 = e2.where((e2 >= 1) & (e2 <= 12)).max(axis=1)
v3 = e3.where((e3 >= 101) & (e3 <= 112)) - 100
w3 = e3.where((e3 >= 201) & (e3 <= 214)) - 200
g3 = pd.concat([v3, w3], axis=1).max(axis=1)
grade = pd.concat([g2.rename("a"), g3.rename("b")], axis=1).max(axis=1).rename("grade_k3").reset_index()
p = p.merge(grade, on="pupid", how="left")
# flag for any post-secondary code (K-2 15-20; K-3 115-120 and 215-220), which the grade above ignores
ps2 = e2.where((e2 >= 15) & (e2 <= 20)).notna().any(axis=1)
ps3 = e3.where(((e3 >= 115) & (e3 <= 120)) | ((e3 >= 215) & (e3 <= 220))).notna().any(axis=1)
postsec = (pd.concat([ps2.rename("a"), ps3.rename("b")], axis=1).fillna(False).any(axis=1)
           .rename("postsec_k3").reset_index())
p = p.merge(postsec, on="pupid", how="left")
tcols = [c for c in pd.read_stata(R + f3, iterator=True).variable_labels() if re.match(r"s8_1_7schtype_\d{4}$", c)]
t3 = rd(f3, ["pupid"] + tcols).set_index("pupid")[tcols]
p = p.merge(pd.DataFrame({"college_k3": t3.isin([3, 6]).any(axis=1),
                          "secschool_k3": (t3 == 2).any(axis=1)}).reset_index(), on="pupid", how="left")

os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
p.to_pickle(os.path.join(HERE, "data", "panel.pkl"))
print("panel rows:", len(p))
