"""
Pilot toan luong RQ1 -> RQ2 -> RQ3 tren OULAD (Kuzilek, Hlosta & Zdrahal, 2017; CC-BY 4.0).

Thiet ke chong ro ri thong tin:
  * Moc canh bao som CUTOFF = ngay 35 cua khoa hoc. Moi dac trung chi dung du lieu co ngay <= CUTOFF.
  * Loai SV da rut (date_unregistration <= CUTOFF) va hoc phan GGG (bai danh gia dau tien o ngay 61).
RQ1 - Behavior Personas: K-Means tren 6 dac trung hanh vi VLE (log1p, chuan hoa TRONG tung lop hoc phan).
RQ2 - Risk Profiles   : K-Means tren 7 dac trung hoc thuat/kinh te - xa hoi (KHONG co bien hanh vi VLE,
                        KHONG co gioi tinh/tuoi/khuyet tat/vung - chi dung hau nghiem). Target = final_result.
RQ3 - Ma tran Persona x Risk tren CUNG sinh vien, kiem chung bang ty le Withdrawn/Fail thuc te.
Chay: python oulad_pipeline.py <thu_muc_OULAD>
"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans, HDBSCAN
from sklearn.mixture import GaussianMixture
from sklearn.metrics import silhouette_score, calinski_harabasz_score, davies_bouldin_score, adjusted_rand_score, roc_auc_score
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.tree import DecisionTreeClassifier

SEED = 42; CUTOFF = 35
D = Path(sys.argv[1] if len(sys.argv) > 1 else "F:/datasets/oulad")
OUT = Path(__file__).resolve().parent / "outputs"; OUT.mkdir(exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8"); pd.set_option("display.width", 230); pd.set_option("display.max_columns", 40)
plt.rcParams.update({"figure.dpi": 150, "font.size": 9})
rng = np.random.default_rng(SEED); R = {"cutoff_day": CUTOFF}
KEY = ["code_module", "code_presentation", "id_student"]

# ====================================================================== 0. Doc & loc quan the
si = pd.read_csv(D / "studentInfo.csv"); reg = pd.read_csv(D / "studentRegistration.csv")
vle = pd.read_csv(D / "vle.csv"); ass = pd.read_csv(D / "assessments.csv"); sa = pd.read_csv(D / "studentAssessment.csv")
base = si.merge(reg, on=KEY, how="left")
R["n_raw"] = len(base)
m_ggg = base.code_module.eq("GGG"); m_wd = base.date_unregistration.le(CUTOFF)
R["excluded_GGG"] = int(m_ggg.sum()); R["excluded_withdrawn_before_cutoff"] = int((m_wd & ~m_ggg).sum())
pop = base[~m_ggg & ~m_wd].copy().reset_index(drop=True)
R["n"] = len(pop); R["n_students_unique"] = int(pop.id_student.nunique()); R["n_presentations"] = int(pop[["code_module", "code_presentation"]].drop_duplicates().shape[0])
pop["at_risk"] = pop.final_result.isin(["Withdrawn", "Fail"]).astype(int)
R["final_result"] = pop.final_result.value_counts().reindex(["Distinction", "Pass", "Fail", "Withdrawn"]).tolist()
print(f"Quan the: {R['n']} luot dang ky ({R['n_students_unique']} SV, {R['n_presentations']} lop hoc phan); "
      f"loai GGG {R['excluded_GGG']}, loai rut truoc ngay {CUTOFF}: {R['excluded_withdrawn_before_cutoff']}")

# ====================================================================== 1. Dac trung hanh vi (RQ1)
GROUP = {"content": ["oucontent", "resource", "subpage", "page", "url", "dataplus", "dualpane", "folder", "htmlactivity", "sharedsubpage", "glossary"],
         "forum": ["forumng", "oucollaborate", "ouelluminate", "ouwiki"],
         "quiz": ["quiz", "externalquiz", "questionnaire", "repeatactivity"],
         "homepage": ["homepage"]}
act2grp = {a: g for g, acts in GROUP.items() for a in acts}
sv_chunks = []
for ch in pd.read_csv(D / "studentVle.csv", usecols=["code_module", "code_presentation", "id_student", "id_site", "date", "sum_click"],
                      dtype={"id_student": "int32", "id_site": "int32", "date": "int16", "sum_click": "int32"}, chunksize=2_000_000):
    sv_chunks.append(ch[(ch.date <= CUTOFF) & (ch.code_module != "GGG")])
sv = pd.concat(sv_chunks, ignore_index=True); del sv_chunks
sv = sv.merge(vle[["id_site", "activity_type"]], on="id_site", how="left"); sv["grp"] = sv.activity_type.map(act2grp)
R["vle_rows_used"] = len(sv)
clicks = sv[sv.date >= 0].pivot_table(index=KEY, columns="grp", values="sum_click", aggfunc="sum", fill_value=0)
active = sv[sv.date >= 0].groupby(KEY).date.nunique().rename("active_days")
pre = sv[sv.date < 0].groupby(KEY).sum_click.sum().rename("prestart_clicks")
B = pop[KEY].merge(clicks.reset_index(), on=KEY, how="left").merge(active.reset_index(), on=KEY, how="left").merge(pre.reset_index(), on=KEY, how="left").fillna(0)
for g in GROUP: B[g] = B.get(g, 0)
BRAW = ["content", "forum", "quiz", "homepage", "active_days", "prestart_clicks"]
B["total_clicks"] = B[["content", "forum", "quiz", "homepage"]].sum(1)
R["no_vle_activity_pct"] = float((B.total_clicks == 0).mean() * 100)
# log1p roi chuan hoa z TRONG tung lop hoc phan (khu anh huong thiet ke hoc phan / muc phoi nhiem)
BL = B[BRAW].copy()
for c in ["content", "forum", "quiz", "homepage", "prestart_clicks"]: BL[c] = np.log1p(BL[c])
BL["pres"] = B.code_module + "_" + B.code_presentation
XB = BL.groupby("pres")[BRAW].transform(lambda s: (s - s.mean()) / s.std() if s.std() > 0 else s * 0).values
R["behavior_desc"] = B[BRAW + ["total_clicks"]].describe().T.round(2).reset_index().rename(columns={"index": "feature"}).to_dict("records")
print("Hanh vi (tho):\n", B[BRAW + ["total_clicks"]].describe().T.round(1))

# ====================================================================== 2. Dac trung rui ro (RQ2)
IMD = {"0-10%": 0, "10-20": 1, "10-20%": 1, "20-30%": 2, "30-40%": 3, "40-50%": 4, "50-60%": 5, "60-70%": 6, "70-80%": 7, "80-90%": 8, "90-100%": 9}
EDU = {"No Formal quals": 0, "Lower Than A Level": 1, "A Level or Equivalent": 2, "HE Qualification": 3, "Post Graduate Qualification": 4}
A = pop[KEY].copy()
A["imd"] = pop.imd_band.map(IMD); R["imd_missing_pct"] = float(A.imd.isna().mean() * 100); A["imd"] = A.imd.fillna(A.imd.median())
A["education"] = pop.highest_education.map(EDU)
A["prev_attempts"] = pop.num_of_prev_attempts.clip(upper=3)
A["credits_log"] = np.log(pop.studied_credits)
A["reg_lead_days"] = (-pop.date_registration).clip(0, 200).fillna((-pop.date_registration).median())
early = ass[(ass.date <= CUTOFF) & (ass.assessment_type != "Exam")][["id_assessment", "code_module", "code_presentation"]]
due = pop[KEY].merge(early, on=["code_module", "code_presentation"])
sub = due.merge(sa[sa.date_submitted <= CUTOFF][["id_assessment", "id_student", "score"]], on=["id_assessment", "id_student"], how="left")
sub["submitted"] = sub.score.notna(); sub["score0"] = sub.score.fillna(0)
agg = sub.groupby(KEY).agg(n_due=("id_assessment", "size"), early_submit_rate=("submitted", "mean"), early_score=("score0", "mean")).reset_index()
A = A.merge(agg, on=KEY, how="left")
R["n_due_early"] = A.n_due.describe().round(2).to_dict()
RISK = ["imd", "education", "prev_attempts", "credits_log", "reg_lead_days", "early_score", "early_submit_rate"]
VI = {"imd": "Chỉ số IMD (0 = thiếu thốn nhất)", "education": "Trình độ học vấn (0–4)", "prev_attempts": "Số lần học lại",
      "credits_log": "log(tín chỉ đăng ký)", "reg_lead_days": "Đăng ký trước khai giảng (ngày)", "early_score": "Điểm TB bài đánh giá sớm (0–100)",
      "early_submit_rate": "Tỷ lệ nộp bài đánh giá sớm",
      "content": "Click nội dung", "forum": "Click diễn đàn", "quiz": "Click quiz", "homepage": "Click trang chủ",
      "active_days": "Số ngày hoạt động (0–35)", "prestart_clicks": "Click trước khai giảng"}
R["labels"] = VI
XR = StandardScaler().fit_transform(A[RISK])
R["risk_desc"] = A[RISK].describe().T.round(2).reset_index().rename(columns={"index": "feature"}).to_dict("records")
print("Rui ro (tho):\n", A[RISK].describe().T.round(2))


# ====================================================================== tien ich
def jaccard(a, b): return len(a & b) / len(a | b)


def stability(X, ref, k, B=10, frac=.5):
    J = np.zeros((B, k)); aris = []
    for b in range(B):
        idx = np.sort(rng.choice(len(X), int(frac * len(X)), replace=False))
        lb = KMeans(k, n_init=5, random_state=int(rng.integers(1e6))).fit_predict(X[idx]); aris.append(adjusted_rand_score(ref[idx], lb))
        for c in range(k):
            a = set(idx[ref[idx] == c]); J[b, c] = max(jaccard(a, set(idx[lb == e])) for e in range(k))
    return float(np.mean(aris)), J.mean(0)


def select_k(X, name):
    rows = []; samp = rng.choice(len(X), 6000, replace=False)
    for k in range(2, 9):
        km = KMeans(k, n_init=10, random_state=SEED).fit(X); l = km.labels_
        ari, J = stability(X, l, k)
        gm = GaussianMixture(k, n_init=2, random_state=SEED).fit(X[samp])
        rows.append(dict(k=k, inertia=km.inertia_, silhouette=silhouette_score(X[samp], l[samp]), calinski_harabasz=calinski_harabasz_score(X, l),
                         davies_bouldin=davies_bouldin_score(X, l), stab_ARI=ari, min_jaccard=float(J.min()), gmm_BIC=gm.bic(X[samp]),
                         min_cluster_pct=float(np.bincount(l).min() / len(l) * 100)))
        print(name, {k_: round(v, 3) if isinstance(v, float) else v for k_, v in rows[-1].items()})
    sel = pd.DataFrame(rows).set_index("k"); sel.round(4).to_csv(OUT / f"{name}_k_selection.csv")
    ok = sel[(sel.index > 2) & (sel.min_jaccard >= .75)]
    K = int((ok if len(ok) else sel[sel.index > 2]).silhouette.idxmax())
    return sel, K


def gaussian_null(X, labels, k, reps=10, n=4000):
    idx = rng.choice(len(X), n, replace=False); real = silhouette_score(X[idx], labels[idx])
    mu, cov = X.mean(0), np.cov(X.T); nul = []
    for r in range(reps):
        Z = rng.multivariate_normal(mu, cov, n); nul.append(silhouette_score(Z, KMeans(k, n_init=5, random_state=r).fit_predict(Z)))
    return dict(real=float(real), null_mean=float(np.mean(nul)), null_max=float(np.max(nul)))


def cramers_v(a, b):
    ct = pd.crosstab(a, b); c2, p, dof, ex = stats.chi2_contingency(ct)
    return dict(chi2=float(c2), p=float(p), dof=int(dof), V=float(np.sqrt(c2 / (ct.values.sum() * (min(ct.shape) - 1)))), min_expected=float(ex.min())), ct, ex


def adj_resid(ct, ex):
    n = ct.values.sum(); rs = ct.sum(1).values[:, None] / n; cs = ct.sum(0).values[None, :] / n
    return (ct - ex) / np.sqrt(ex * (1 - rs) * (1 - cs))


def order_labels(labels, score):
    """Danh lai nhan 0..k-1 theo diem tang dan."""
    k = labels.max() + 1; s = [score[labels == c].mean() for c in range(k)]; m = {o: n for n, o in enumerate(np.argsort(s))}
    return np.array([m[l] for l in labels])


cv = StratifiedKFold(5, shuffle=True, random_state=SEED); y = pop.at_risk.values
def cv_auc(X):
    p = cross_val_predict(LogisticRegression(max_iter=3000), X, y, cv=cv, method="predict_proba")[:, 1]; return float(roc_auc_score(y, p))
def onehot(l): return pd.get_dummies(pd.Series(l).astype(str)).values.astype(float)
FR = ["Distinction", "Pass", "Fail", "Withdrawn"]

# ====================================================================== 3. RQ1
sel1, K1 = select_k(XB, "rq1"); R["rq1_k_selection"] = sel1.round(4).reset_index().to_dict("records"); R["K1"] = K1
km1 = KMeans(K1, n_init=50, random_state=SEED).fit(XB)
lab1 = order_labels(km1.labels_, XB.sum(1))
ari1, J1 = stability(XB, lab1, K1, B=20); R["rq1_stability"] = dict(ARI=ari1, jaccard=J1.tolist())
R["rq1_null"] = gaussian_null(XB, lab1, K1)
# HDBSCAN tren mau con de doi chieu (thuat toan mat do)
hs = rng.choice(len(XB), 6000, replace=False); hl = HDBSCAN(min_cluster_size=150, min_samples=20).fit_predict(XB[hs])
R["rq1_hdbscan"] = dict(n_clusters=int(len(set(hl)) - (1 if -1 in hl else 0)), noise_pct=float((hl == -1).mean() * 100),
                        ARI_vs_kmeans_nonnoise=float(adjusted_rand_score(lab1[hs][hl >= 0], hl[hl >= 0])) if (hl >= 0).any() else None)
prof1 = pd.DataFrame(XB, columns=BRAW).groupby(lab1).mean()
med1 = B[BRAW + ["total_clicks"]].groupby(lab1).median()
t1, ct1, ex1 = cramers_v(lab1, pop.final_result)
ct1 = ct1[FR]; rp1 = ct1.div(ct1.sum(1), axis=0) * 100
R["rq1"] = dict(sizes=np.bincount(lab1).tolist(), z=prof1.round(3).values.tolist(), median=med1.round(1).values.tolist(), chi2=t1,
                outcome_pct=rp1.round(1).values.tolist(), at_risk=[float(y[lab1 == c].mean()) for c in range(K1)],
                adj_resid=adj_resid(ct1, pd.DataFrame(ex1, index=ct1.index, columns=pd.crosstab(lab1, pop.final_result).columns)[FR]).round(2).values.tolist(),
                auc_persona=cv_auc(onehot(lab1)), auc_behavior_features=cv_auc(XB))
print("\nRQ1 K =", K1, "stab", round(ari1, 3), np.round(J1, 2), "null", R["rq1_null"], "HDBSCAN", R["rq1_hdbscan"])
print("z:\n", prof1.round(2)); print("median:\n", med1); print("outcome %:\n", rp1.round(1)); print("chi2", t1)

# ====================================================================== 4. RQ2
sel2, K2 = select_k(XR, "rq2"); R["rq2_k_selection"] = sel2.round(4).reset_index().to_dict("records"); R["K2"] = K2
km2 = KMeans(K2, n_init=50, random_state=SEED).fit(XR)
# danh so theo diem bai danh gia som tang dan (KHONG dung Target)
lab2 = order_labels(km2.labels_, A.early_score.values + 50 * A.early_submit_rate.values)
ari2, J2 = stability(XR, lab2, K2, B=20); R["rq2_stability"] = dict(ARI=ari2, jaccard=J2.tolist())
R["rq2_null"] = gaussian_null(XR, lab2, K2)
prof2z = pd.DataFrame(XR, columns=RISK).groupby(lab2).mean(); prof2 = A[RISK].groupby(lab2).mean()
t2, ct2, ex2 = cramers_v(lab2, pop.final_result)
ctf = ct2[FR]; rp2 = ctf.div(ctf.sum(1), axis=0) * 100
exdf = pd.DataFrame(ex2, index=ct2.index, columns=ct2.columns)[FR]
tb, ctb, exb = cramers_v(lab2, y)
def wilson(k_, n_, z=1.96):
    ph = k_ / n_; den = 1 + z * z / n_; c = (ph + z * z / (2 * n_)) / den; h = z * np.sqrt(ph * (1 - ph) / n_ + z * z / (4 * n_ * n_)) / den; return [c - h, c + h]
R["rq2"] = dict(sizes=np.bincount(lab2).tolist(), mean=prof2.round(3).values.tolist(), z=prof2z.round(3).values.tolist(), chi2=t2, chi2_binary=tb,
                observed=ctf.values.tolist(), expected=exdf.round(1).values.tolist(), adj_resid=adj_resid(ctf, exdf).round(2).values.tolist(),
                outcome_pct=rp2.round(1).values.tolist(),
                at_risk=[dict(rate=float(y[lab2 == c].mean()), ci=wilson(y[lab2 == c].sum(), (lab2 == c).sum()), n=int((lab2 == c).sum())) for c in range(K2)],
                auc_cluster=cv_auc(onehot(lab2)), auc_risk_features=cv_auc(XR), base_rate=float(y.mean()))
print("\nRQ2 K =", K2, "stab", round(ari2, 3), np.round(J2, 2), "null", R["rq2_null"])
print("mean:\n", prof2.round(2)); print("outcome %:\n", rp2.round(1)); print("chi2", t2, "binary", tb)
print("AUC cluster", R["rq2"]["auc_cluster"], "features", R["rq2"]["auc_risk_features"])

# ====================================================================== 5. RQ3 - CUNG sinh vien
cross = pd.crosstab(lab1, lab2); risk_cell = pd.crosstab(lab1, lab2, values=y, aggfunc="mean")
wd_cell = pd.crosstab(lab1, lab2, values=pop.final_result.eq("Withdrawn").astype(int).values, aggfunc="mean")
def ll(X):
    m = LogisticRegression(max_iter=5000, C=1e6).fit(X, y); p = np.clip(m.predict_proba(X)[:, 1], 1e-12, 1 - 1e-12)
    return float(np.sum(y * np.log(p) + (1 - y) * np.log(1 - p)))
P1, P2 = onehot(lab1)[:, 1:], onehot(lab2)[:, 1:]
inter = np.column_stack([P1[:, i] * P2[:, j] for i in range(P1.shape[1]) for j in range(P2.shape[1])])
l_r, l_rp, l_rpi, l_p = ll(P2), ll(np.column_stack([P2, P1])), ll(np.column_stack([P2, P1, inter])), ll(P1)
def lr(l0, l1, df): G = 2 * (l1 - l0); return dict(G=float(G), df=int(df), p=float(stats.chi2.sf(G, df)))
R["rq3"] = dict(n=cross.values.tolist(), at_risk=risk_cell.round(4).values.tolist(), withdrawn=wd_cell.round(4).values.tolist(),
                crosstab_V=cramers_v(lab1, lab2)[0],
                LR_persona_added_to_risk=lr(l_r, l_rp, P1.shape[1]), LR_risk_added_to_persona=lr(l_p, l_rp, P2.shape[1]),
                LR_interaction=lr(l_rp, l_rpi, inter.shape[1]),
                auc_persona_only=R["rq1"]["auc_persona"], auc_risk_only=R["rq2"]["auc_cluster"],
                auc_persona_plus_risk=cv_auc(np.column_stack([P1, P2])), auc_cells=cv_auc(onehot(lab1 * 10 + lab2)),
                auc_all_raw_features=cv_auc(np.column_stack([XB, XR])))
print("\nRQ3 n:\n", cross); print("at-risk %:\n", (risk_cell * 100).round(1)); print({k: v for k, v in R["rq3"].items() if k.startswith(("LR", "auc", "crosstab"))})

# Luat nguong goc (cay nong) de dien dat IF-THEN cho tung truc
def tree_rules(Xraw, lab, cols, depth=3, leaf=200):
    t = DecisionTreeClassifier(max_depth=depth, min_samples_leaf=leaf, random_state=SEED)
    acc = float((cross_val_predict(t, Xraw, lab, cv=cv) == lab).mean()); t.fit(Xraw, lab); tr = t.tree_; out = []
    def walk(n, conds):
        if tr.children_left[n] == -1:
            v = tr.value[n][0]; v = v / v.sum(); out.append(dict(conds=conds, cls=int(v.argmax()), n=int(tr.n_node_samples[n]), purity=float(v.max()))); return
        f = cols[tr.feature[n]]; th = float(tr.threshold[n]); walk(tr.children_left[n], conds + [f"{f} ≤ {th:.2f}"]); walk(tr.children_right[n], conds + [f"{f} > {th:.2f}"])
    walk(0, []); return acc, out
braw_view = B[BRAW].copy()
for c in BRAW: braw_view[c + "_pct"] = BL.groupby("pres")[c].rank(pct=True).values if c in BL else 0
acc1, rules1 = tree_rules(braw_view[[c + "_pct" for c in BRAW]].values, lab1, [c + "_pct" for c in BRAW])
acc2, rules2 = tree_rules(A[RISK].values, lab2, RISK)
R["rq1_tree"] = dict(cv_accuracy=acc1, rules=rules1); R["rq2_tree"] = dict(cv_accuracy=acc2, rules=rules2)
print("Tree RQ1 acc", round(acc1, 3), "RQ2 acc", round(acc2, 3))

# Hau nghiem cong bang
R["fairness"] = {}
for nm, l in [("persona", lab1), ("risk", lab2)]:
    R["fairness"][nm] = {v: cramers_v(l, pop[v])[0]["V"] for v in ["gender", "age_band", "disability", "region"]}
print("Fairness V:", R["fairness"])

# ====================================================================== 6. Hinh
def ksel_fig(sel, K, name, title):
    fig, ax = plt.subplots(1, 4, figsize=(14, 3.2)); ks = sel.index
    ax[0].plot(ks, sel.inertia, "o-", c="#2a6f97"); ax[0].set(title="Elbow (WCSS)", xlabel="k")
    ax[1].plot(ks, sel.silhouette, "o-", c="#c1121f"); ax[1].set(title="Silhouette (↑)", xlabel="k")
    ax[2].plot(ks, sel.gmm_BIC, "o-", c="#6a994e"); ax[2].set(title="BIC – GMM (↓)", xlabel="k")
    ax[3].plot(ks, sel.stab_ARI, "o-", c="#7b2cbf", label="ARI"); ax[3].plot(ks, sel.min_jaccard, "s--", c="#f4a261", label="Jaccard nhỏ nhất")
    ax[3].axhline(.75, c="grey", ls=":", lw=.8); ax[3].set(title="Độ ổn định (mẫu con 50%)", xlabel="k"); ax[3].legend(fontsize=7)
    for a in ax: a.grid(alpha=.3); a.axvline(K, ls="--", c="grey", lw=1)
    fig.suptitle(title, fontsize=10); fig.tight_layout(); fig.savefig(OUT / f"{name}_k_selection.png"); plt.close(fig)
ksel_fig(sel1, K1, "f01_rq1", "RQ1 – Lựa chọn số cụm hành vi"); ksel_fig(sel2, K2, "f03_rq2", "RQ2 – Lựa chọn số cụm rủi ro")

def heat(Z, rows, cols, txt, title, fn, w=8.5):
    fig, ax = plt.subplots(figsize=(w, 1.2 + .55 * len(rows)))
    im = ax.imshow(Z, cmap="RdBu_r", vmin=-1.5, vmax=1.5, aspect="auto")
    ax.set_xticks(range(len(cols)), cols, rotation=25, ha="right", fontsize=8); ax.set_yticks(range(len(rows)), rows, fontsize=8)
    for i in range(len(rows)):
        for j in range(len(cols)): ax.text(j, i, txt[i][j], ha="center", va="center", fontsize=7.5)
    fig.colorbar(im, label="z (trong lớp học phần)" if "RQ1" in title else "z"); ax.set_title(title, fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / fn); plt.close(fig)
heat(prof1.values, [f"B{c+1}" for c in range(K1)], [VI[c] for c in BRAW],
     [[f"{prof1.iloc[i, j]:+.2f}\n(md {med1.iloc[i, j]:.0f})" for j in range(len(BRAW))] for i in range(K1)], "RQ1 – Hồ sơ hành vi (z; trung vị thô)", "f02_rq1_profiles.png")
heat(prof2z.values, [f"R{c+1}" for c in range(K2)], [VI[c] for c in RISK],
     [[f"{prof2z.iloc[i, j]:+.2f}\n({prof2.iloc[i, j]:.1f})" for j in range(len(RISK))] for i in range(K2)], "RQ2 – Hồ sơ rủi ro (z; giá trị TB)", "f04_rq2_profiles.png")

def outcome_bar(rp, rows, fn, title):
    fig, ax = plt.subplots(figsize=(7, 1.1 + .5 * len(rows))); left = np.zeros(len(rows))
    for col, colr in zip(FR, ["#2a9d8f", "#8ab17d", "#f4a261", "#d62828"]):
        ax.barh(rows, rp[col].values, left=left, color=colr, label=col)
        for i, v in enumerate(rp[col].values):
            if v > 6: ax.text(left[i] + v / 2, i, f"{v:.0f}%", ha="center", va="center", color="white", fontsize=8)
        left += rp[col].values
    ax.invert_yaxis(); ax.set_xlabel("% lượt đăng ký"); ax.legend(ncol=4, loc="lower center", bbox_to_anchor=(.5, 1.0), fontsize=8)
    ax.set_title(title, fontsize=10, pad=24); fig.tight_layout(); fig.savefig(OUT / fn); plt.close(fig)
outcome_bar(rp1, [f"B{c+1}" for c in range(K1)], "f05_rq1_outcomes.png", "Kết cục theo persona hành vi")
outcome_bar(rp2, [f"R{c+1}" for c in range(K2)], "f06_rq2_outcomes.png", "Kết cục theo hồ sơ rủi ro")

fig, ax = plt.subplots(figsize=(1.6 + 1.3 * K2, 1.3 + .8 * K1))
im = ax.imshow(risk_cell.values * 100, cmap="Reds", vmin=0, vmax=100, aspect="auto")
ax.set_xticks(range(K2), [f"R{c+1}" for c in range(K2)]); ax.set_yticks(range(K1), [f"B{c+1}" for c in range(K1)])
for i in range(K1):
    for j in range(K2):
        v = risk_cell.values[i, j] * 100; ax.text(j, i, f"{v:.0f}%\n(n={cross.values[i, j]})", ha="center", va="center", fontsize=8, color="white" if v > 55 else "black")
fig.colorbar(im, label="% Withdrawn + Fail"); ax.set(xlabel="Hồ sơ rủi ro (RQ2)", ylabel="Persona hành vi (RQ1)", title="RQ3 – Tỷ lệ rủi ro thực tế theo ô Persona × Risk")
fig.tight_layout(); fig.savefig(OUT / "f07_rq3_matrix.png"); plt.close(fig)

pd.DataFrame({**{k: pop[k] for k in KEY}, "persona": lab1, "risk": lab2, "final_result": pop.final_result, "at_risk": y}).to_csv(OUT / "oulad_assignments.csv", index=False)
json.dump(R, open(OUT / "results.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=float)
print("\nDa luu:", OUT)
