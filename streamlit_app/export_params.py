"""Xuat tham so cho app.py: thong so chuan hoa THEO LOP HOC PHAN (giong het luc train) + centroid.
Chay: python export_params.py <thu_muc_OULAD>  -> params.json
"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd

D = Path(sys.argv[1]); HERE = Path(__file__).resolve().parent; OU = HERE.parent / "oulad/outputs"; CUT = 35
KEY = ["code_module", "code_presentation", "id_student"]
M = json.loads((OU / "dashboard_model.json").read_text()); R = json.loads((OU / "results.json").read_text(encoding="utf-8"))
S = json.loads((OU / "style_check.json").read_text())
asg = pd.read_csv(OU / "oulad_assignments.csv"); vle = pd.read_csv(D / "vle.csv")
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
pres = (B.code_module + " " + B.code_presentation).values
stats = {}
for p in sorted(set(pres)):
    sub = L[pres == p]; raw = B[BF][pres == p]
    stats[p] = {"n": int(len(sub)), "mean": sub.mean().round(6).tolist(), "std": sub.std(ddof=1).round(6).tolist(),   # pandas std (ddof=1) nhu luc train
                "median_raw": raw.median().round(1).tolist()}
# Kiem tra: chuan hoa theo tham so nay + centroid -> trung nhan persona
Z = np.zeros((len(L), 6))
for p, s in stats.items():
    m = pres == p; sd = np.array(s["std"]); sd[sd == 0] = np.inf
    Z[m] = (L[m].values - np.array(s["mean"])) / sd
C = np.array(M["behavior_centroids_z"]); lab = np.argmin(((Z[:, None, :] - C[None]) ** 2).sum(2), 1)
chk = float((lab == asg.persona.values).mean()); print("Tai tao nhan persona:", chk)
out = dict(behavior_features=BF, class_stats=stats, behavior_centroids_z=M["behavior_centroids_z"],
           risk_features=M["risk_features"], risk_mean=M["risk_mean"], risk_std=M["risk_std"], risk_centroids_z=M["risk_centroids_z"],
           cell_at_risk=M["cell_at_risk"], cell_n=M["cell_n"], persona_at_risk=M["persona_at_risk"], risk_at_risk=M["risk_at_risk"], base_rate=M["base_rate"],
           style_shares=S["3"]["shares"], style_at_risk=S["3"]["atrisk"], n_train=R["n"], check_persona=chk)
json.dump(out, open(HERE / "params.json", "w", encoding="utf-8"), indent=1)
