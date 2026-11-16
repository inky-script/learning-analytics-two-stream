"""Xuat tham so mo hinh OULAD (centroid, thong so chuan hoa, ty le rui ro tung o) cho Dashboard demo.
Tai tao dac trung y het oulad_pipeline.py roi lay trung binh theo nhan da gan (= centroid K-Means).
Chay: python export_model.py <thu_muc_OULAD>
"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd

D = Path(sys.argv[1]); OUT = Path(__file__).resolve().parent / "outputs"; CUT = 35
KEY = ["code_module", "code_presentation", "id_student"]
R = json.loads((OUT / "results.json").read_text(encoding="utf-8")); S = json.loads((OUT / "style_check.json").read_text())
asg = pd.read_csv(OUT / "oulad_assignments.csv")
si = pd.read_csv(D / "studentInfo.csv"); reg = pd.read_csv(D / "studentRegistration.csv")
ass = pd.read_csv(D / "assessments.csv"); sa = pd.read_csv(D / "studentAssessment.csv"); vle = pd.read_csv(D / "vle.csv")
pop = asg[KEY].merge(si, on=KEY, how="left").merge(reg, on=KEY, how="left")

# ---- rui ro (giong pipeline)
IMD = {"0-10%": 0, "10-20": 1, "10-20%": 1, "20-30%": 2, "30-40%": 3, "40-50%": 4, "50-60%": 5, "60-70%": 6, "70-80%": 7, "80-90%": 8, "90-100%": 9}
EDU = {"No Formal quals": 0, "Lower Than A Level": 1, "A Level or Equivalent": 2, "HE Qualification": 3, "Post Graduate Qualification": 4}
A = pop[KEY].copy(); A["imd"] = pop.imd_band.map(IMD); A["imd"] = A.imd.fillna(A.imd.median())
A["education"] = pop.highest_education.map(EDU); A["prev_attempts"] = pop.num_of_prev_attempts.clip(upper=3)
A["credits_log"] = np.log(pop.studied_credits); A["reg_lead_days"] = (-pop.date_registration).clip(0, 200).fillna((-pop.date_registration).median())
early = ass[(ass.date <= CUT) & (ass.assessment_type != "Exam")][["id_assessment", "code_module", "code_presentation"]]
due = pop[KEY].merge(early, on=["code_module", "code_presentation"])
sub = due.merge(sa[sa.date_submitted <= CUT][["id_assessment", "id_student", "score"]], on=["id_assessment", "id_student"], how="left")
sub["submitted"] = sub.score.notna(); sub["score0"] = sub.score.fillna(0)
A = A.merge(sub.groupby(KEY).agg(early_submit_rate=("submitted", "mean"), early_score=("score0", "mean")).reset_index(), on=KEY, how="left")
RISK = ["imd", "education", "prev_attempts", "credits_log", "reg_lead_days", "early_score", "early_submit_rate"]
mu, sd = A[RISK].mean(), A[RISK].std(ddof=0)
cz = ((A[RISK] - mu) / sd).groupby(asg.risk.values).mean()

# ---- hanh vi: centroid trong khong gian z-trong-lop; demo nhap PHAN VI trong lop -> z ~ Phi^-1(p)
G = {"content": ["oucontent","resource","subpage","page","url","dataplus","dualpane","folder","htmlactivity","sharedsubpage","glossary"],
     "forum": ["forumng","oucollaborate","ouelluminate","ouwiki"], "quiz": ["quiz","externalquiz","questionnaire","repeatactivity"], "homepage": ["homepage"]}
a2g = {a: g for g, l in G.items() for a in l}
sv = pd.concat([c[(c.date <= CUT) & (c.code_module != "GGG")] for c in pd.read_csv(D / "studentVle.csv", chunksize=2_000_000,
                usecols=["code_module","code_presentation","id_student","id_site","date","sum_click"])]).merge(vle[["id_site","activity_type"]], on="id_site")
sv["g"] = sv.activity_type.map(a2g)
P = sv[sv.date >= 0].pivot_table(index=KEY, columns="g", values="sum_click", aggfunc="sum", fill_value=0)
act = sv[sv.date >= 0].groupby(KEY).date.nunique().rename("active_days"); pre = sv[sv.date < 0].groupby(KEY).sum_click.sum().rename("prestart_clicks")
B = asg[KEY].merge(P.reset_index(), on=KEY, how="left").merge(act.reset_index(), on=KEY, how="left").merge(pre.reset_index(), on=KEY, how="left").fillna(0)
BF = ["content", "forum", "quiz", "homepage", "active_days", "prestart_clicks"]
L = B[BF].copy()
for c in ["content", "forum", "quiz", "homepage", "prestart_clicks"]: L[c] = np.log1p(L[c])
pres = B.code_module + "_" + B.code_presentation
Z = L.groupby(pres)[BF].transform(lambda s: (s - s.mean()) / s.std() if s.std() > 0 else s * 0)
bz = Z.groupby(asg.persona.values).mean()
# kiem tra: gan lai theo centroid co trung voi nhan khong
def nearest(M, C): return np.argmin(((M[:, None, :] - C[None, :, :]) ** 2).sum(2), 1)
chk_b = float((nearest(Z.values, bz.values) == asg.persona.values).mean()); chk_r = float((nearest(((A[RISK] - mu) / sd).values, cz.values) == asg.risk.values).mean())
print("Tai tao nhan theo centroid: persona", round(chk_b, 4), "risk", round(chk_r, 4))
# trung vi tho moi lop de demo hien thi tham chieu
model = dict(cutoff_day=CUT, behavior_features=BF, risk_features=RISK,
             behavior_centroids_z=bz.round(4).values.tolist(), risk_centroids_z=cz.round(4).values.tolist(),
             risk_mean=mu.round(4).tolist(), risk_std=sd.round(4).tolist(),
             cell_at_risk=R["rq3"]["at_risk"], cell_n=R["rq3"]["n"], persona_at_risk=R["rq1"]["at_risk"],
             risk_at_risk=[a["rate"] for a in R["rq2"]["at_risk"]], base_rate=R["rq2"]["base_rate"],
             style_shares=S["3"]["shares"], style_at_risk=S["3"]["atrisk"], check=dict(persona=chk_b, risk=chk_r),
             # bang tra: phan vi trong lop (0..100) -> z, theo tung bien hanh vi
             behavior_pct_to_z={c: np.quantile(Z[c].values, np.linspace(0, 1, 101)).round(4).tolist() for c in BF})
json.dump(model, open(OUT / "dashboard_model.json", "w"), indent=1)
print(json.dumps({k: model[k] for k in ["behavior_centroids_z", "risk_centroids_z", "risk_mean", "risk_std"]}, indent=0))
