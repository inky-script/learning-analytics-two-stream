"""
RQ1 - Behavior Personas tren xAPI-Edu-Data.

Phan cum CHI dua tren 4 bien cuong do tuong tac LMS; bien nhan khau hoc bi loai khoi mo hinh va chi
duoc dung o buoc kiem dinh hau nghiem (post-hoc).
  - Mo hinh chinh : K-Medoids (PAM, thuat toan alternate), k = 3
  - Doi chung     : K-Means, Gaussian Mixture, Hierarchical (Ward)
  - Persona phu   : "Hoc doi pho" xac dinh bang nguong tuong minh (khong phai cum)
  - Bo sung       : PCA loadings, do nhay tien xu ly, persona theo boi canh, cay quyet dinh -> luat IF-THEN

Chay:  python rq1_behavior_personas.py <duong_dan_xAPI-Edu-Data.csv> [k_final=3]
"""
import sys, json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
from scipy.cluster.hierarchy import linkage, dendrogram
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist
from sklearn.preprocessing import StandardScaler, MinMaxScaler, RobustScaler
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.mixture import GaussianMixture
from sklearn.decomposition import PCA
from sklearn.tree import DecisionTreeClassifier, export_text, plot_tree
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import (silhouette_score, silhouette_samples, calinski_harabasz_score, davies_bouldin_score,
                             adjusted_rand_score, accuracy_score, f1_score, cohen_kappa_score)

SEED = 42
FEATURES = ["raisedhands", "VisITedResources", "AnnouncementsView", "Discussion"]
LABELS_VI = {"raisedhands": "Giơ tay", "VisITedResources": "Truy cập tài nguyên",
             "AnnouncementsView": "Xem thông báo", "Discussion": "Thảo luận"}
OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(exist_ok=True)
for old in OUT.glob("*"):          # xoa ket qua cu de tranh lan voi lan chay truoc
    old.unlink()
sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
plt.rcParams.update({"figure.dpi": 150, "font.size": 9})
COLORS = ["#6c757d", "#2a6f97", "#2a9d8f", "#e76f51", "#9b5de5", "#f4a261", "#8d6e63", "#43aa8b"]
R = {}  # moi ket qua so -> results.json (de sinh bao cao Word)


# ================================================================ tien ich
def cramers_v(ct):
    chi2, p, dof, exp = stats.chi2_contingency(ct)
    n = ct.values.sum(); r, c = ct.shape
    return chi2, p, dof, float(np.sqrt(chi2 / (n * (min(r, c) - 1)))), exp


def kmedoids(D, k, n_init=30, max_iter=200, seed=SEED):
    """K-Medoids (alternate / Voronoi iteration) tren ma tran khoang cach D, khoi tao k-means++.
    Tra ve (nhan, chi so medoid, tong chi phi) cua nghiem co chi phi nho nhat."""
    rng = np.random.default_rng(seed); n = len(D); best = None
    for _ in range(n_init):
        med = [int(rng.integers(n))]
        while len(med) < k:
            d2 = D[:, med].min(1) ** 2
            med.append(int(rng.choice(n, p=d2 / d2.sum())))
        med = np.array(med)
        for _ in range(max_iter):
            lab = D[:, med].argmin(1)
            new = np.array([np.where(lab == c)[0][D[np.ix_(lab == c, lab == c)].sum(1).argmin()] for c in range(k)])
            if set(new) == set(med): break
            med = new
        lab = D[:, med].argmin(1); cost = D[np.arange(n), med[lab]].sum()
        if best is None or cost < best[2]: best = (lab.copy(), med.copy(), cost)
    return best


def order_by_engagement(lab, Xz, k):
    """Danh lai nhan 0..k-1 theo tong muc tuong tac (z) tang dan."""
    tot = [Xz[lab == c].mean(0).sum() for c in range(k)]
    m = {old: new for new, old in enumerate(np.argsort(tot))}
    return np.array([m[l] for l in lab]), m


def align(ref, lab, k):
    ct = pd.crosstab(ref, lab).reindex(index=range(k), columns=range(k), fill_value=0).values
    r, c = linear_sum_assignment(-ct); m = {cc: rr for rr, cc in zip(r, c)}
    return np.array([m[l] for l in lab])


def jaccard(a, b):
    return len(a & b) / len(a | b) if (a | b) else 0.0


def bootstrap_stability(D, ref, k, B=100, n_init=5):
    """ARI bootstrap va Jaccard theo tung cum (Hennig, 2007) cho K-Medoids."""
    rng = np.random.default_rng(SEED); J = np.zeros((B, k)); aris = []
    for b in range(B):
        idx = np.unique(rng.integers(0, len(D), len(D)))
        lb = kmedoids(D[np.ix_(idx, idx)], k, n_init=n_init, seed=int(rng.integers(1e6)))[0]
        aris.append(adjusted_rand_score(ref[idx], lb))
        for c in range(k):
            a = set(idx[ref[idx] == c]); J[b, c] = max(jaccard(a, set(idx[lb == e])) for e in range(k))
    return float(np.mean(aris)), float(np.std(aris)), J.mean(0)


def persona_names(k):
    return {3: ["Trầm mặc / Thụ động", "Tự học thầm lặng", "Chủ động toàn diện"]}.get(k, [f"Cụm {i}" for i in range(k)])


# ================================================================ 1. Tien xu ly
raw = pd.read_csv(sys.argv[1])
X_raw = raw[FEATURES].astype(float)
R["n"] = len(raw); R["missing"] = int(X_raw.isna().sum().sum()); R["duplicates"] = int(raw.duplicated().sum())
print(f"N = {R['n']}, missing = {R['missing']}, trung lap = {R['duplicates']}")
scaler = StandardScaler().fit(X_raw); X = scaler.transform(X_raw); D = cdist(X, X)
desc = X_raw.describe().T[["mean", "std", "min", "25%", "50%", "75%", "max"]]; desc["skew"] = X_raw.skew()
desc.round(2).to_csv(OUT / "t01_descriptives.csv")
spear = X_raw.corr("spearman"); spear.round(3).to_csv(OUT / "t02_spearman.csv")
R["descriptives"] = desc.round(2).reset_index().rename(columns={"index": "feature"}).to_dict("records")
R["spearman"] = spear.round(2).values.tolist()

# ================================================================ 2. PCA loadings
pca = PCA(4, random_state=SEED).fit(X)
load = pd.DataFrame(pca.components_.T * np.sqrt(pca.explained_variance_), index=FEATURES,
                    columns=[f"PC{i+1}" for i in range(4)])
for c in load:                       # dinh huong: tong loading duong
    if load[c].sum() < 0: load[c] *= -1
R["pca_var"] = pca.explained_variance_ratio_.round(4).tolist()
R["pca_loadings"] = load.round(3).values.tolist()
load.round(3).to_csv(OUT / "t03_pca_loadings.csv")
print("\nPCA loadings:\n", load.round(3), "\nPhuong sai giai thich:", R["pca_var"])

# ================================================================ 3. Chon k (K-Medoids)
rows = []
for k in range(2, 9):
    lk, med, cost = kmedoids(D, k, n_init=30)
    ari, ari_sd, J = bootstrap_stability(D, lk, k, B=30, n_init=5)
    gm = GaussianMixture(k, n_init=5, random_state=SEED).fit(X)
    rows.append(dict(k=k, cost=cost, silhouette=silhouette_score(X, lk), calinski_harabasz=calinski_harabasz_score(X, lk),
                     davies_bouldin=davies_bouldin_score(X, lk), bootstrap_ARI=ari, bootstrap_ARI_sd=ari_sd,
                     min_jaccard=float(J.min()), mean_jaccard=float(J.mean()), gmm_BIC=gm.bic(X),
                     min_cluster_n=int(np.bincount(lk).min())))
    print(f"k={k}: sil={rows[-1]['silhouette']:.3f} ARI={ari:.3f} minJ={J.min():.2f}")
sel = pd.DataFrame(rows).set_index("k"); sel.round(4).to_csv(OUT / "t04_k_selection.csv")
R["k_selection"] = sel.round(4).reset_index().to_dict("records")
R["k_silhouette"] = int(sel["silhouette"].idxmax()); R["k_db"] = int(sel["davies_bouldin"].idxmin())
R["k_bic"] = int(sel["gmm_BIC"].idxmin()); R["k_stab"] = int(sel["min_jaccard"].idxmax())
K = int(sys.argv[2]) if len(sys.argv) > 2 else 3; R["K"] = K
print(f"\nSil->{R['k_silhouette']} DB->{R['k_db']} BIC->{R['k_bic']} minJaccard->{R['k_stab']} ==> k = {K}")

ks = sel.index.values
fig, ax = plt.subplots(1, 4, figsize=(14, 3.3))
ax[0].plot(ks, sel["cost"], "o-", color="#2a6f97"); ax[0].set(title="Elbow – tổng khoảng cách tới medoid", xlabel="k")
ax[1].plot(ks, sel["silhouette"], "o-", color="#c1121f"); ax[1].set(title="Silhouette (↑)", xlabel="k")
ax[2].plot(ks, sel["davies_bouldin"], "o-", color="#6a994e"); ax[2].set(title="Davies-Bouldin (↓)", xlabel="k")
ax[3].plot(ks, sel["bootstrap_ARI"], "o-", color="#7b2cbf", label="ARI bootstrap")
ax[3].plot(ks, sel["min_jaccard"], "s--", color="#f4a261", label="Jaccard nhỏ nhất")
ax[3].set(title="Độ ổn định bootstrap (↑)", xlabel="k"); ax[3].legend(fontsize=7)
for a in ax: a.grid(alpha=.3); a.axvline(K, ls="--", c="grey", lw=1)
fig.tight_layout(); fig.savefig(OUT / "f01_k_selection.png"); plt.close(fig)

# ================================================================ 4. Mo hinh chinh: K-Medoids
lab0, med0, cost0 = kmedoids(D, K, n_init=100)
lab, m = order_by_engagement(lab0, X, K)
medoids = np.array([med0[old] for old in sorted(m, key=m.get)])     # medoid theo nhan moi
NAMES = persona_names(K); SHORT = [f"P{c+1}" for c in range(K)]; R["persona_names"] = NAMES
df = raw.copy(); df["persona_id"] = lab; df["persona"] = [NAMES[c] for c in lab]
size = np.bincount(lab)
med_raw = X_raw.iloc[medoids].reset_index(drop=True)
mean_raw = X_raw.groupby(lab).mean(); median_raw = X_raw.groupby(lab).median(); mean_z = pd.DataFrame(X, columns=FEATURES).groupby(lab).mean()
R["medoid_rows"] = medoids.tolist()
R["personas"] = [dict(id=c, name=NAMES[c], n=int(size[c]), pct=float(size[c] / len(df) * 100),
                      medoid_row=int(medoids[c]), medoid={f: float(med_raw.loc[c, f]) for f in FEATURES},
                      mean={f: float(mean_raw.loc[c, f]) for f in FEATURES},
                      median={f: float(median_raw.loc[c, f]) for f in FEATURES},
                      z={f: float(mean_z.loc[c, f]) for f in FEATURES}) for c in range(K)]
tab = pd.DataFrame([{"persona": f"{SHORT[c]} {NAMES[c]}", "n": int(size[c]), "medoid_row": int(medoids[c]),
                     **{f"medoid_{f}": med_raw.loc[c, f] for f in FEATURES}, **{f"mean_{f}": round(mean_raw.loc[c, f], 1) for f in FEATURES},
                     **{f"z_{f}": round(mean_z.loc[c, f], 2) for f in FEATURES}} for c in range(K)])
tab.to_csv(OUT / "t05_persona_profiles.csv", index=False, encoding="utf-8-sig")
print("\nPersona:\n", tab.T)

kw = []
for f in FEATURES:
    H, p = stats.kruskal(*[df.loc[lab == c, f] for c in range(K)])
    kw.append(dict(feature=f, H=H, p=p, epsilon_sq=(H - K + 1) / (len(df) - K)))
R["kruskal"] = pd.DataFrame(kw).round(4).to_dict("records")
# Dunn post-hoc (Mann-Whitney, Bonferroni) giua tung cap persona
pairs = []
for f in FEATURES:
    for a in range(K):
        for b in range(a + 1, K):
            U, p = stats.mannwhitneyu(df.loc[lab == a, f], df.loc[lab == b, f])
            r_rb = 1 - 2 * U / (size[a] * size[b])
            pairs.append(dict(feature=f, pair=f"{SHORT[a]}–{SHORT[b]}", p_bonf=min(1, p * K * (K - 1) / 2), r_rb=r_rb))
pairs = pd.DataFrame(pairs); pairs.to_csv(OUT / "t06_pairwise_mannwhitney.csv", index=False)
R["pairwise"] = pairs.round(4).to_dict("records")
print("\nKruskal:\n", pd.DataFrame(kw).round(4)); print("\nCap persona:\n", pairs.round(3))

s_samp = silhouette_samples(X, lab)
R["silhouette"] = float(s_samp.mean())
R["silhouette_by_cluster"] = [[float(s_samp[lab == c].mean()), float((s_samp[lab == c] < 0).mean())] for c in range(K)]
ari, ari_sd, Jc = bootstrap_stability(D, lab, K, B=100, n_init=10)
R["stability"] = dict(bootstrap_ARI=ari, bootstrap_ARI_sd=ari_sd, jaccard=Jc.tolist())
print(f"\nSilhouette={R['silhouette']:.3f}; bootstrap ARI={ari:.3f}±{ari_sd:.3f}; Jaccard={np.round(Jc, 3)}")

# Do tin cay gan persona: margin = 1 - d(medoid gan nhat)/d(medoid gan thu hai)
dm = np.sort(D[:, medoids], 1); margin = 1 - dm[:, 0] / dm[:, 1]
R["margin"] = dict(mean=float(margin.mean()), share_below_0_2=float((margin < .2).mean()),
                   by_cluster=[float((margin[lab == c] < .2).mean()) for c in range(K)])
print("Margin:", R["margin"])

# ================================================================ 5. Thuat toan doi chung (cung k)
km_lab = align(lab, KMeans(K, n_init=100, random_state=SEED).fit_predict(X), K)
gmm = GaussianMixture(K, covariance_type="full", n_init=10, random_state=SEED).fit(X)
gmm_lab = align(lab, gmm.predict(X), K)
ward_lab = align(lab, AgglomerativeClustering(n_clusters=K, linkage="ward").fit_predict(X), K)
ALGOS = {"K-Medoids (chính)": lab, "K-Means": km_lab, "GMM": gmm_lab, "Hierarchical (Ward)": ward_lab}
main_sets = [set(np.where(lab == c)[0]) for c in range(K)]
comp, prof_alg, repl = [], [], {}
for name, l in ALGOS.items():
    sizes = np.bincount(l, minlength=K)
    comp.append(dict(algorithm=name, silhouette=silhouette_score(X, l), calinski_harabasz=calinski_harabasz_score(X, l),
                     davies_bouldin=davies_bouldin_score(X, l), ARI_vs_main=adjusted_rand_score(lab, l),
                     cramers_V_Class=cramers_v(pd.crosstab(l, df["Class"]))[3], sizes=sizes.tolist()))
    mm = X_raw.groupby(l).mean(); sets = {c: set(np.where(l == c)[0]) for c in range(K)}
    if name != "K-Medoids (chính)":
        for c in mm.sum(1).sort_values().index:
            j = [jaccard(sets[c], s) for s in main_sets]; b = int(np.argmax(j))
            prof_alg.append(dict(algorithm=name, n=int(sizes[c]), **mm.loc[c].round(1).to_dict(),
                                 best_match=f"{SHORT[b]} {NAMES[b]}", jaccard=round(j[b], 2)))
        repl[name] = [round(max(jaccard(s, sets[c]) for c in range(K)), 3) for s in main_sets]
comp = pd.DataFrame(comp); comp.drop(columns="sizes").round(4).to_csv(OUT / "t07_algorithm_comparison.csv", index=False, encoding="utf-8-sig")
repl = pd.DataFrame(repl, index=[f"{SHORT[c]} {NAMES[c]}" for c in range(K)])
repl["Bootstrap Jaccard (K-Medoids)"] = np.round(Jc, 3)
repl.to_csv(OUT / "t08_persona_replication.csv", encoding="utf-8-sig")
R["algorithms"] = comp.round(4).to_dict("records"); R["algorithm_profiles"] = prof_alg
R["replication"] = {"rows": repl.index.tolist(), "cols": repl.columns.tolist(), "values": repl.values.tolist()}
print("\nSo sanh thuat toan:\n", comp.round(3)); print("\nTai lap:\n", repl)

# ================================================================ 6. Do nhay tien xu ly
def prep(name):
    V = X_raw.values
    return {"Standard (z-score) – chính": StandardScaler().fit_transform(V),
            "Min-Max [0,1]": MinMaxScaler().fit_transform(V),
            "Robust (median/IQR)": RobustScaler().fit_transform(V),
            "log(1+x) + z-score": StandardScaler().fit_transform(np.log1p(V)),
            "√x + z-score": StandardScaler().fit_transform(np.sqrt(V))}[name]


sens = []
for name in ["Standard (z-score) – chính", "Min-Max [0,1]", "Robust (median/IQR)", "log(1+x) + z-score", "√x + z-score"]:
    Xs = prep(name); Ds = cdist(Xs, Xs)
    ls = align(lab, kmedoids(Ds, K, n_init=50)[0], K)
    sets = {c: set(np.where(ls == c)[0]) for c in range(K)}
    sens.append(dict(preprocessing=name, silhouette_own=silhouette_score(Xs, ls), ARI_vs_main=adjusted_rand_score(lab, ls),
                     agreement=float((ls == lab).mean()), **{f"J_{SHORT[c]}": jaccard(main_sets[c], sets[c]) for c in range(K)},
                     cramers_V_Class=cramers_v(pd.crosstab(ls, df["Class"]))[3]))
sens = pd.DataFrame(sens); sens.round(4).to_csv(OUT / "t09_preprocessing_sensitivity.csv", index=False, encoding="utf-8-sig")
R["sensitivity"] = sens.round(4).to_dict("records"); print("\nDo nhay tien xu ly:\n", sens.round(3))

# ================================================================ 7. Persona phu "Hoc doi pho" (luat nguong)
# Dinh nghia tuong minh, doc lap voi thuat toan: Thao luan "Cao" (z >= +0.5) VA Truy cap tai nguyen "Thap" (z <= -0.5)
zt = pd.DataFrame(X, columns=FEATURES)
thr_disc = float(scaler.mean_[3] + 0.5 * scaler.scale_[3]); thr_res = float(scaler.mean_[1] - 0.5 * scaler.scale_[1])
flag = (X_raw["Discussion"] >= thr_disc) & (X_raw["VisITedResources"] <= thr_res)
df["sub_doipho"] = flag.values
sub = df[flag]
R["sub"] = dict(thr_disc=thr_disc, thr_res=thr_res, n=int(flag.sum()), pct=float(flag.mean() * 100),
                by_persona=pd.crosstab(df.persona_id, df.sub_doipho).reindex(columns=[False, True], fill_value=0)[True].tolist(),
                mean={f: float(sub[f].mean()) for f in FEATURES},
                class_pct=(sub["Class"].value_counts(normalize=True).reindex(["L", "M", "H"], fill_value=0) * 100).tolist(),
                absence_above7=float((sub["StudentAbsenceDays"] == "Above-7").mean() * 100))
# so sanh voi phan con lai cua persona chua no nhieu nhat
host = int(np.argmax(R["sub"]["by_persona"])); rest = df[(df.persona_id == host) & ~df.sub_doipho]
R["sub"]["host"] = host
R["sub"]["host_rest_class_pct"] = (rest["Class"].value_counts(normalize=True).reindex(["L", "M", "H"], fill_value=0) * 100).tolist()
R["sub"]["host_rest_n"] = len(rest)
ct_sub = pd.crosstab(df[df.persona_id == host].sub_doipho, df[df.persona_id == host].Class)[["L", "M", "H"]]
chi2, p, dof, v, _ = cramers_v(ct_sub)
R["sub"]["test_vs_host"] = dict(chi2=chi2, p=p, dof=dof, V=v)
print(f"\nHoc doi pho: Discussion >= {thr_disc:.1f} & Resources <= {thr_res:.1f}: n = {flag.sum()}", R["sub"])

# ================================================================ 8. Cay quyet dinh -> luat IF-THEN
tree = DecisionTreeClassifier(max_depth=3, min_samples_leaf=15, random_state=SEED)
cv = StratifiedKFold(10, shuffle=True, random_state=SEED)
pred_cv = cross_val_predict(tree, X_raw, lab, cv=cv)
tree.fit(X_raw, lab); pred_full = tree.predict(X_raw)
R["tree"] = dict(cv_accuracy=accuracy_score(lab, pred_cv), cv_macro_f1=f1_score(lab, pred_cv, average="macro"),
                 cv_kappa=cohen_kappa_score(lab, pred_cv), train_accuracy=accuracy_score(lab, pred_full),
                 importances=dict(zip(FEATURES, tree.feature_importances_.round(3).tolist())),
                 text=export_text(tree, feature_names=FEATURES, decimals=1))
# trich luat tu cac la
t = tree.tree_; rules = []
def walk(node, conds):
    if t.children_left[node] == -1:
        counts = t.value[node][0] * t.n_node_samples[node] if t.value[node][0].sum() <= 1.0001 else t.value[node][0]
        c = int(np.argmax(counts)); rules.append(dict(conditions=conds, persona=c, n=int(t.n_node_samples[node]),
                                                      purity=float(counts[c] / counts.sum()))); return
    f = FEATURES[t.feature[node]]; th = float(t.threshold[node])
    walk(t.children_left[node], conds + [(f, "<=", th)]); walk(t.children_right[node], conds + [(f, ">", th)])
walk(0, [])
def simplify(conds):         # gop dieu kien cung bien
    out = {}
    for f, op, th in conds:
        lo, hi = out.get(f, (None, None))
        if op == ">": lo = th if lo is None else max(lo, th)
        else: hi = th if hi is None else min(hi, th)
        out[f] = (lo, hi)
    parts = []
    for f, (lo, hi) in out.items():
        if lo is not None and hi is not None: parts.append(f"{lo:.1f} < {f} ≤ {hi:.1f}")
        elif lo is not None: parts.append(f"{f} > {lo:.1f}")
        else: parts.append(f"{f} ≤ {hi:.1f}")
    return " VÀ ".join(parts)
R["tree"]["rules"] = [dict(rule=simplify(r["conditions"]), persona=r["persona"], n=r["n"], purity=r["purity"]) for r in rules]
pd.DataFrame(R["tree"]["rules"]).to_csv(OUT / "t10_tree_rules.csv", index=False, encoding="utf-8-sig")
print("\nCay quyet dinh:", {k: v for k, v in R["tree"].items() if k not in ("text", "rules")}); print(R["tree"]["text"])
for r in R["tree"]["rules"]: print(r)

# ================================================================ 9. Hau nghiem + boi canh
def pct_table(var, levels=None):
    p = pd.crosstab(df.persona_id, df[var], normalize="index") * 100
    return p if levels is None else p[levels]


posth = []
for var in ["Class", "StudentAbsenceDays", "gender", "NationalITy", "StageID", "Semester", "Topic"]:
    s = df[var]
    if var == "NationalITy":
        top = s.value_counts(); s = s.where(s.isin(top[top >= 20].index), "Other")
    ct = pd.crosstab(df["persona_id"], s); chi2, p, dof, v, exp = cramers_v(ct)
    posth.append(dict(variable=var, chi2=chi2, dof=dof, p=p, cramers_V=v, pct_expected_lt5=float((exp < 5).mean() * 100)))
    if var == "Class":
        resid = ((ct - exp) / np.sqrt(exp))[["L", "M", "H"]]
        R["class_pct"] = pct_table("Class", ["L", "M", "H"]).values.tolist(); R["class_resid"] = resid.round(2).values.tolist()
posth = pd.DataFrame(posth); posth.to_csv(OUT / "t11_posthoc_chi2.csv", index=False)
R["posthoc"] = posth.round(4).to_dict("records")
R["gender_pct_male"] = pct_table("gender")["M"].tolist()
R["absence_above7_pct"] = pct_table("StudentAbsenceDays")["Above-7"].tolist()
print("\nHau nghiem:\n", posth.round(4))

ctx = {}
for var, levels in [("StageID", ["lowerlevel", "MiddleSchool", "HighSchool"]), ("Semester", ["F", "S"])]:
    p = (pd.crosstab(df[var], df.persona_id, normalize="index") * 100).loc[levels]
    ctx[var] = dict(levels=levels, n=df[var].value_counts().loc[levels].tolist(), pct=p.round(1).values.tolist())
topic = pd.crosstab(df.Topic, df.persona_id); topic_pct = (topic.div(topic.sum(1), axis=0) * 100)
topic_pct = topic_pct.loc[topic.sum(1).sort_values(ascending=False).index]
ctx["Topic"] = dict(levels=topic_pct.index.tolist(), n=topic.sum(1).loc[topic_pct.index].tolist(), pct=topic_pct.round(1).values.tolist())
R["context"] = ctx
topic_pct.round(1).assign(n=topic.sum(1)).to_csv(OUT / "t12_persona_by_topic.csv", encoding="utf-8-sig")
print("\nPersona theo Topic (%):\n", topic_pct.round(1))

# ================================================================ 10. Hinh ve
LEG = [f"{SHORT[c]} – {NAMES[c]}" for c in range(K)]
P = pca.transform(X)[:, :2] * np.where(pca.components_[:2].sum(1) < 0, -1, 1)
cent2 = np.array([P[lab == c].mean(0) for c in range(K)]); med2 = P[medoids]

fig, ax = plt.subplots(figsize=(6.4, 5))
for c in range(K):
    ax.scatter(P[lab == c, 0], P[lab == c, 1], s=13, alpha=.6, color=COLORS[c], label=LEG[c])
ax.scatter(P[flag.values, 0], P[flag.values, 1], s=40, facecolors="none", edgecolors="#e76f51", lw=1, label="Cờ \"Học đối phó\" (luật)")
ax.scatter(med2[:, 0], med2[:, 1], marker="*", s=320, c="black", edgecolor="white", label="Medoid")
sc = 2.2
for i, f in enumerate(FEATURES):
    ax.arrow(0, 0, load.iloc[i, 0] * sc, load.iloc[i, 1] * sc, color="#333", width=.012, head_width=.09)
    ax.text(load.iloc[i, 0] * sc * 1.15, load.iloc[i, 1] * sc * 1.15, LABELS_VI[f], fontsize=8, ha="center", fontweight="bold")
ax.set(xlabel=f"PC1 – Mức tương tác tổng thể ({R['pca_var'][0]*100:.1f}%)",
       ylabel=f"PC2 – Thảo luận ↔ Tiêu thụ nội dung ({R['pca_var'][1]*100:.1f}%)", title="Biplot PCA: persona, medoid và hướng các biến")
ax.legend(fontsize=7, loc="lower right"); ax.grid(alpha=.3); fig.tight_layout(); fig.savefig(OUT / "f02_pca_biplot.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.5, 2.6))
im = ax.imshow(load.values[:, :2].T, cmap="RdBu_r", vmin=-1, vmax=1, aspect="auto")
ax.set_xticks(range(4), [LABELS_VI[f].replace(" ", "\n", 1) for f in FEATURES])
ax.set_yticks(range(2), [f"PC1 ({R['pca_var'][0]*100:.0f}%)", f"PC2 ({R['pca_var'][1]*100:.0f}%)"])
for i in range(2):
    for j in range(4): ax.text(j, i, f"{load.values[j, i]:+.2f}", ha="center", va="center", fontsize=9)
fig.colorbar(im, label="loading"); ax.set_title("PCA loadings (tương quan biến – thành phần)")
fig.tight_layout(); fig.savefig(OUT / "f03_pca_loadings.png"); plt.close(fig)

zc = mean_z.values; rc = mean_raw.values
fig, ax = plt.subplots(figsize=(7.2, 1.3 + .6 * K))
im = ax.imshow(zc, cmap="RdBu_r", vmin=-1.6, vmax=1.6, aspect="auto")
ax.set_xticks(range(4), [LABELS_VI[f].replace(" ", "\n", 1) for f in FEATURES]); ax.set_yticks(range(K), LEG)
for i in range(K):
    for j in range(4):
        ax.text(j, i, f"{zc[i, j]:+.2f}\n(TB {rc[i, j]:.0f} · medoid {med_raw.iloc[i, j]:.0f})", ha="center", va="center", fontsize=7.5)
fig.colorbar(im, label="z-score"); ax.set_title("Hồ sơ persona: z-score trung bình (giá trị gốc)")
fig.tight_layout(); fig.savefig(OUT / "f04_persona_heatmap.png"); plt.close(fig)

ang = np.linspace(0, 2 * np.pi, 4, endpoint=False).tolist(); ang += ang[:1]
fig = plt.figure(figsize=(6, 5)); ax = fig.add_subplot(111, polar=True)
for c in range(K):
    v = rc[c].tolist(); v += v[:1]
    ax.plot(ang, v, color=COLORS[c], lw=2, label=LEG[c]); ax.fill(ang, v, color=COLORS[c], alpha=.10)
v = [R["sub"]["mean"][f] for f in FEATURES]; v += v[:1]
ax.plot(ang, v, color="#e76f51", lw=2, ls="--", label="Persona phụ: Học đối phó")
ax.set_xticks(ang[:-1], [LABELS_VI[f] for f in FEATURES]); ax.set_ylim(0, 100); ax.tick_params(axis="x", pad=12)
ax.legend(loc="upper right", bbox_to_anchor=(1.5, 1.15), fontsize=8); ax.set_title("Hồ sơ tương tác trung bình (0–100)", pad=18)
fig.savefig(OUT / "f05_radar.png", bbox_inches="tight", pad_inches=.25); plt.close(fig)

fig, ax = plt.subplots(1, 4, figsize=(13, 3.2))
for j, f in enumerate(FEATURES):
    bp = ax[j].boxplot([df.loc[lab == c, f] for c in range(K)], tick_labels=SHORT, patch_artist=True)
    for patch, colr in zip(bp["boxes"], COLORS): patch.set_facecolor(colr); patch.set_alpha(.55)
    ax[j].set(title=LABELS_VI[f]); ax[j].grid(alpha=.3)
fig.tight_layout(); fig.savefig(OUT / "f06_boxplots.png"); plt.close(fig)

fig, axs = plt.subplots(1, 4, figsize=(15, 3.8), sharex=True, sharey=True)
for a, (name, l) in zip(axs, ALGOS.items()):
    for c in range(K): a.scatter(P[l == c, 0], P[l == c, 1], s=8, alpha=.6, color=COLORS[c], label=SHORT[c])
    row = comp.set_index("algorithm").loc[name]
    a.set_title(f"{name}\nSil = {row.silhouette:.3f} · ARI vs chính = {row.ARI_vs_main:.2f}", fontsize=9); a.grid(alpha=.3)
axs[0].scatter(med2[:, 0], med2[:, 1], marker="*", s=220, c="black", edgecolor="white")
axs[0].legend(fontsize=7, loc="lower right"); fig.supxlabel("PC1"); fig.supylabel("PC2")
fig.tight_layout(); fig.savefig(OUT / "f07_algorithm_comparison.png"); plt.close(fig)

Z = linkage(X, method="ward"); cut = (Z[-K, 2] + Z[-K + 1, 2]) / 2
fig, ax = plt.subplots(figsize=(10, 3.6))
dendrogram(Z, truncate_mode="lastp", p=30, color_threshold=cut, ax=ax, leaf_font_size=7)
ax.axhline(cut, ls="--", c="grey"); ax.set(title=f"Dendrogram Hierarchical (Ward) – cắt tại k = {K}", ylabel="Khoảng cách Ward")
fig.tight_layout(); fig.savefig(OUT / "f08_ward_dendrogram.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 1.2 + .5 * (K + 1)))
cp = pd.DataFrame(R["class_pct"] + [R["sub"]["class_pct"]], columns=["L", "M", "H"])
labels = LEG + ["Persona phụ – Học đối phó"]; left = np.zeros(len(cp))
for col, colr in zip(["L", "M", "H"], ["#d62828", "#f4a261", "#2a9d8f"]):
    ax.barh(labels, cp[col], left=left, color=colr, label=col)
    for i, v in enumerate(cp[col]):
        if v > 6: ax.text(left[i] + v / 2, i, f"{v:.0f}%", ha="center", va="center", color="white", fontsize=8)
    left += cp[col].values
ax.invert_yaxis(); ax.set_xlabel("% sinh viên"); ax.legend(title="Class", ncol=3, loc="lower center", bbox_to_anchor=(.5, 1))
fig.tight_layout(); fig.savefig(OUT / "f09_persona_vs_class.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4.6))
tp = topic_pct.values
im = ax.imshow(tp, cmap="Blues", vmin=0, vmax=80, aspect="auto")
ax.set_xticks(range(K), [SHORT[c] for c in range(K)]); ax.set_yticks(range(len(topic_pct)), [f"{t} (n={n})" for t, n in zip(topic_pct.index, ctx['Topic']['n'])])
for i in range(tp.shape[0]):
    for j in range(K): ax.text(j, i, f"{tp[i, j]:.0f}%", ha="center", va="center", fontsize=8, color="white" if tp[i, j] > 50 else "black")
fig.colorbar(im, label="% SV của môn học"); ax.set_title("Phân bố persona theo môn học (Topic)")
fig.tight_layout(); fig.savefig(OUT / "f10_persona_by_topic.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(12, 5.2))
plot_tree(tree, feature_names=[LABELS_VI[f] for f in FEATURES], class_names=LEG, filled=False, impurity=False,
          proportion=False, rounded=True, fontsize=7, ax=ax)
ax.set_title(f"Cây quyết định (độ sâu 3) tái tạo persona – độ chính xác CV 10-fold = {R['tree']['cv_accuracy']*100:.1f}%")
fig.tight_layout(); fig.savefig(OUT / "f11_decision_tree.png"); plt.close(fig)

# ================================================================ 10b. Kiem dinh bo sung
def boot_generic(fit, ref, k, B=50):
    """ARI bootstrap + Jaccard theo cum cho mot ham fit(idx, seed) -> nhan tren X[idx]."""
    rng = np.random.default_rng(SEED); J = np.zeros((B, k)); aris = []
    for b in range(B):
        idx = np.unique(rng.integers(0, len(X), len(X))); lb = fit(idx, int(rng.integers(1e6)))
        aris.append(adjusted_rand_score(ref[idx], lb))
        for c in range(k):
            a = set(idx[ref[idx] == c]); J[b, c] = max(jaccard(a, set(idx[lb == e])) for e in range(k))
    return float(np.mean(aris)), J.mean(0)


# (A) Nghiem k+1 cua ba thuat toan: do on dinh va su ton tai cua cum "thao luan cao - tai nguyen thap"
k1 = K + 1
FITS = {"K-Means": lambda idx, s: KMeans(k1, n_init=10, random_state=s).fit_predict(X[idx]),
        "GMM": lambda idx, s: GaussianMixture(k1, n_init=3, random_state=s).fit(X[idx]).predict(X[idx]),
        "K-Medoids": lambda idx, s: kmedoids(D[np.ix_(idx, idx)], k1, n_init=5, seed=s)[0]}
ALL = np.arange(len(X)); full = {n: fn(ALL, SEED) for n, fn in FITS.items()}
full["Hierarchical (Ward)"] = AgglomerativeClustering(n_clusters=k1, linkage="ward").fit_predict(X)
kplus = []
for name in ["K-Means", "GMM", "K-Medoids"]:
    ari_b, J = boot_generic(FITS[name], full[name], k1)
    zc_ = np.array([X[full[name] == c].mean(0) for c in range(k1)])
    soc = int(np.argmax(zc_[:, 3] - zc_[:, 1]))                      # cum thien thao luan nhat so voi tai nguyen
    sset = set(np.where(full[name] == soc)[0])
    others = {o: max(jaccard(sset, set(np.where(full[o] == c)[0])) for c in range(k1)) for o in full if o != name}
    kplus.append(dict(algorithm=name, bootstrap_ARI=ari_b, min_jaccard=float(J.min()), mean_jaccard=float(J.mean()),
                      social_cluster_n=len(sset), social_disc=float(X_raw["Discussion"].values[list(sset)].mean()),
                      social_res=float(X_raw["VisITedResources"].values[list(sset)].mean()),
                      social_replication_max=float(max(others.values())), social_replication=others))
R["kplus"] = kplus
pd.DataFrame([{k: v for k, v in r.items() if k != "social_replication"} for r in kplus]).round(3) \
    .to_csv(OUT / "t13_k_plus_one_check.csv", index=False)
print(f"\nKiem tra k = {k1}:"); [print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}) for r in kplus]

# (B) Bo lan luot tung bien (leave-one-feature-out)
lofo = []
for drop in FEATURES:
    keep = [f for f in FEATURES if f != drop]
    Xd = StandardScaler().fit_transform(X_raw[keep]); Dd = cdist(Xd, Xd)
    ld = align(lab, kmedoids(Dd, K, n_init=50)[0], K); sets = {c: set(np.where(ld == c)[0]) for c in range(K)}
    lofo.append(dict(dropped=drop, silhouette=silhouette_score(Xd, ld), ARI_vs_main=adjusted_rand_score(lab, ld),
                     agreement=float((ld == lab).mean()), **{f"J_{SHORT[c]}": jaccard(main_sets[c], sets[c]) for c in range(K)},
                     cramers_V_Class=cramers_v(pd.crosstab(ld, df["Class"]))[3]))
lofo = pd.DataFrame(lofo); lofo.round(4).to_csv(OUT / "t14_leave_one_feature_out.csv", index=False)
R["lofo"] = lofo.round(4).to_dict("records"); print("\nLeave-one-feature-out:\n", lofo.round(3))

# (C) Tai lap theo hoc ky: phan cum doc lap trong tung hoc ky, va gan cheo bang medoid cua hoc ky kia
sem = {}
for s_ in ["F", "S"]:
    idx = np.where(df["Semester"].values == s_)[0]
    sc_s = StandardScaler().fit(X_raw.iloc[idx]); Xs = sc_s.transform(X_raw.iloc[idx]); Ds = cdist(Xs, Xs)
    ls, meds, _ = kmedoids(Ds, K, n_init=50)
    ls_al = align(lab[idx], ls, K)
    remap_ = {old: new for old, new in zip(ls, ls_al)}
    med_by = {remap_[ls[m]]: idx[m] for m in meds}
    sem[s_] = dict(n=len(idx), idx=idx, scaler=sc_s, medoid_raw={c: X_raw.iloc[med_by[c]].values for c in range(K)},
                   ARI_within=adjusted_rand_score(lab[idx], ls_al), agreement_within=float((ls_al == lab[idx]).mean()),
                   mean_raw=X_raw.iloc[idx].groupby(ls_al).mean().values.tolist(),
                   sizes=np.bincount(ls_al, minlength=K).tolist())
for a_, b_ in [("F", "S"), ("S", "F")]:
    src, tgt = sem[a_], sem[b_]
    Mz = src["scaler"].transform(np.array([src["medoid_raw"][c] for c in range(K)]))
    Xt = src["scaler"].transform(X_raw.iloc[tgt["idx"]])
    lt = cdist(Xt, Mz).argmin(1)
    tgt["ARI_cross_from_" + a_] = adjusted_rand_score(lab[tgt["idx"]], lt)
    tgt["agreement_cross_from_" + a_] = float((lt == lab[tgt["idx"]]).mean())
R["semester"] = {s_: {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in d_.items() if k not in ("idx", "scaler", "medoid_raw")}
                 for s_, d_ in sem.items()}
print("\nTheo hoc ky:", json.dumps(R["semester"], indent=1, default=float))

# ================================================================ 11. Xuat cho RQ3
df[["persona_id", "persona", "sub_doipho"]].assign(row_id=df.index, margin=margin.round(3), persona_kmeans=km_lab,
                                                   persona_gmm=gmm_lab, persona_ward=ward_lab, persona_tree=pred_full) \
    .to_csv(OUT / "xapi_persona_assignments.csv", index=False, encoding="utf-8-sig")
json.dump({"features": FEATURES, "algorithm": "K-Medoids (PAM-alternate), Euclidean on z-scores", "k": K,
           "persona_names": NAMES, "scaler_mean": scaler.mean_.tolist(), "scaler_scale": scaler.scale_.tolist(),
           "medoids_raw": med_raw.values.tolist(), "medoids_z": X[medoids].tolist(), "medoid_rows": medoids.tolist(),
           "assignment": "persona = argmin_k ||z(x) - medoid_z[k]||; margin = 1 - d1/d2 (< 0.2 = độ tin cậy thấp)",
           "sub_persona": {"name": "Học đối phó", "rule": f"Discussion >= {thr_disc:.1f} AND VisITedResources <= {thr_res:.1f}"},
           "tree_rules": R["tree"]["rules"], "stability": R["stability"], "seed": SEED},
          open(OUT / "rq1_model.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
json.dump(R, open(OUT / "results.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=float)
print("\nDa luu ket qua vao", OUT)
