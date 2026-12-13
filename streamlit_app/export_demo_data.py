"""Bo sung du lieu cho Dashboard (ghi them vao params.json):
  * overview  : thong ke tong hop theo hoc phan / lop hoc phan (chi so dem, khong co du lieu ca nhan)
  * methods   : chi so danh gia mo hinh lay tu results.json, style_check.json
  * demo_class: mot lop mau THAT tu OULAD (id da duoc thay bang ma SV001...) gom dac trung tho + ket qua thuc te,
                dung cho trang "Danh sach canh bao ca lop" va de kiem chung tai tao nhan.
Chay: python export_demo_data.py [thu_muc_OULAD]
"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd

D = Path(sys.argv[1] if len(sys.argv) > 1 else "F:/datasets/oulad")
HERE = Path(__file__).resolve().parent; OU = HERE.parent / "oulad/outputs"
CUT = 35; KEY = ["code_module", "code_presentation", "id_student"]; DEMO = ("BBB", "2014J"); N_DEMO = 150; SEED = 7
sys.stdout.reconfigure(encoding="utf-8")
P = json.loads((HERE / "params.json").read_text(encoding="utf-8"))
R = json.loads((OU / "results.json").read_text(encoding="utf-8")); S = json.loads((OU / "style_check.json").read_text())
asg = pd.read_csv(OU / "oulad_assignments.csv")
OUTC = ["Distinction", "Pass", "Fail", "Withdrawn"]

# ---------------------------------------------------------------- 1. Tong quan (chi so dem)
asg["pres"] = asg.code_module + " " + asg.code_presentation
def summary(df):
    cell = np.zeros((3, 5), int); bad = np.zeros((3, 5), int)
    for (p, r), g in df.groupby(["persona", "risk"]): cell[p, r] = len(g); bad[p, r] = int(g.at_risk.sum())
    return {"n": int(len(df)), "at_risk": int(df.at_risk.sum()), "cell_n": cell.tolist(), "cell_bad": bad.tolist(),
            "outcomes": [int((df.final_result == o).sum()) for o in OUTC],
            "persona_outcomes": [[int(((df.persona == i) & (df.final_result == o)).sum()) for o in OUTC] for i in range(3)],
            "risk_outcomes": [[int(((df.risk == j) & (df.final_result == o)).sum()) for o in OUTC] for j in range(5)]}
overview = {"all": summary(asg), "module": {m: summary(g) for m, g in asg.groupby("code_module")},
            "pres": {p: summary(g) for p, g in asg.groupby("pres")}, "outcome_names": OUTC}

# ---------------------------------------------------------------- 2. Chi so phuong phap
q1, q2, q3 = R["rq1"], R["rq2"], R["rq3"]
methods = {
    "k1": R["rq1_k_selection"], "k2": R["rq2_k_selection"],
    "null": {"Cường độ hành vi (k = 3)": [R["rq1_null"]["real"], R["rq1_null"]["null_mean"], R["rq1_null"]["null_max"]],
             "Phong cách học (k = 3)": [S["3"]["sil"], S["3"].get("null_mean", None), S["3"]["null_max"]],
             "Hồ sơ rủi ro (k = 5)": [R["rq2_null"]["real"], R["rq2_null"]["null_mean"], R["rq2_null"]["null_max"]]},
    "stability": {"persona_ARI": R["rq1_stability"]["ARI"], "risk_ARI": R["rq2_stability"]["ARI"], "risk_jaccard": R["rq2_stability"]["jaccard"]},
    "chi2": {"persona": q1["chi2"], "risk": q2["chi2_binary"], "risk4": q2["chi2"]},
    "auc": {"Chỉ persona (RQ1)": q3["auc_persona_only"], "Chỉ hồ sơ rủi ro (RQ2)": q3["auc_risk_only"],
            "Persona + hồ sơ rủi ro (RQ3)": q3["auc_persona_plus_risk"], "13 đặc trưng gốc (tham chiếu)": q3["auc_all_raw_features"]},
    "lr": {"persona_added_to_risk": q3["LR_persona_added_to_risk"], "risk_added_to_persona": q3["LR_risk_added_to_persona"], "interaction": q3["LR_interaction"]},
    "fairness": R["fairness"], "tree_acc": [R["rq1_tree"]["cv_accuracy"], R["rq2_tree"]["cv_accuracy"]],
    "n_raw": R["n_raw"], "excl_wd": R["excluded_withdrawn_before_cutoff"], "excl_ggg": R["excluded_GGG"],
    "n_students": R["n_students_unique"], "n_pres": R["n_presentations"],
}

# ---------------------------------------------------------------- 3. Lop mau that (dac trung tho, giong het pipeline)
si = pd.read_csv(D / "studentInfo.csv"); reg = pd.read_csv(D / "studentRegistration.csv")
ass = pd.read_csv(D / "assessments.csv"); sa = pd.read_csv(D / "studentAssessment.csv"); vle = pd.read_csv(D / "vle.csv")
base = si.merge(reg, on=KEY, how="left")
pop = base[~base.code_module.eq("GGG") & ~base.date_unregistration.le(CUT)].copy().reset_index(drop=True)
IMD = {"0-10%": 0, "10-20": 1, "10-20%": 1, "20-30%": 2, "30-40%": 3, "40-50%": 4, "50-60%": 5, "60-70%": 6, "70-80%": 7, "80-90%": 8, "90-100%": 9}
EDU = {"No Formal quals": 0, "Lower Than A Level": 1, "A Level or Equivalent": 2, "HE Qualification": 3, "Post Graduate Qualification": 4}
imd_med = pop.imd_band.map(IMD).median(); reg_med = (-pop.date_registration).median()   # gia tri thay khuyet tinh tren TOAN quan the nhu luc train
cls = pop[(pop.code_module == DEMO[0]) & (pop.code_presentation == DEMO[1])].copy()
A = cls[KEY].copy()
A["imd"] = cls.imd_band.map(IMD).fillna(imd_med); A["education"] = cls.highest_education.map(EDU)
A["prev_attempts"] = cls.num_of_prev_attempts.clip(upper=3); A["studied_credits"] = cls.studied_credits
A["reg_lead_days"] = (-cls.date_registration).clip(0, 200).fillna(reg_med)
early = ass[(ass.date <= CUT) & (ass.assessment_type != "Exam")][["id_assessment", "code_module", "code_presentation"]]
due = cls[KEY].merge(early, on=["code_module", "code_presentation"])
sub = due.merge(sa[sa.date_submitted <= CUT][["id_assessment", "id_student", "score"]], on=["id_assessment", "id_student"], how="left")
sub["submitted"] = sub.score.notna(); sub["score0"] = sub.score.fillna(0)
agg = sub.groupby(KEY).agg(early_submit_rate=("submitted", "mean"), early_score=("score0", "mean")).reset_index()
A = A.merge(agg, on=KEY, how="left").fillna({"early_submit_rate": 0, "early_score": 0})
GROUP = {"content": ["oucontent", "resource", "subpage", "page", "url", "dataplus", "dualpane", "folder", "htmlactivity", "sharedsubpage", "glossary"],
         "forum": ["forumng", "oucollaborate", "ouelluminate", "ouwiki"], "quiz": ["quiz", "externalquiz", "questionnaire", "repeatactivity"], "homepage": ["homepage"]}
a2g = {a: g for g, l in GROUP.items() for a in l}
sv = pd.concat([c[(c.code_module == DEMO[0]) & (c.code_presentation == DEMO[1]) & (c.date <= CUT)]
                for c in pd.read_csv(D / "studentVle.csv", chunksize=2_000_000)]).merge(vle[["id_site", "activity_type"]], on="id_site")
sv["g"] = sv.activity_type.map(a2g)
clk = sv[sv.date >= 0].pivot_table(index=KEY, columns="g", values="sum_click", aggfunc="sum", fill_value=0)
act = sv[sv.date >= 0].groupby(KEY).date.nunique().rename("active_days"); pre = sv[sv.date < 0].groupby(KEY).sum_click.sum().rename("prestart_clicks")
B = cls[KEY].merge(clk.reset_index(), on=KEY, how="left").merge(act.reset_index(), on=KEY, how="left").merge(pre.reset_index(), on=KEY, how="left").fillna(0)
for g in GROUP: B[g] = B.get(g, 0)
full = A.merge(B, on=KEY).merge(asg[KEY + ["persona", "risk", "final_result"]], on=KEY)
demo = full.sample(N_DEMO, random_state=SEED).reset_index(drop=True)
demo.insert(0, "ma_sv", [f"SV{i + 1:03d}" for i in range(len(demo))])
cols = ["ma_sv", "content", "forum", "quiz", "homepage", "active_days", "prestart_clicks",
        "imd", "education", "prev_attempts", "studied_credits", "reg_lead_days", "early_submit_rate", "early_score",
        "persona", "risk", "final_result"]
demo = demo[cols]
for c in ["content", "forum", "quiz", "homepage", "active_days", "prestart_clicks", "imd", "education", "prev_attempts", "studied_credits", "reg_lead_days"]:
    demo[c] = demo[c].astype(int)
demo["early_submit_rate"] = demo.early_submit_rate.round(3); demo["early_score"] = demo.early_score.round(1)
print(f"Lop mau {' '.join(DEMO)}: {len(full)} SV, lay {len(demo)}; ket qua:", demo.final_result.value_counts().to_dict())
P["overview"] = overview; P["methods"] = methods
P["demo_class"] = {"pres": " ".join(DEMO), "columns": cols, "rows": demo.values.tolist()}
json.dump(P, open(HERE / "params.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
demo.drop(columns=["persona", "risk", "final_result"]).to_csv(HERE / "lop_mau_BBB_2014J.csv", index=False)
print("Da ghi params.json va lop_mau_BBB_2014J.csv")
