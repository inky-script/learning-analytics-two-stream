"""
Kiem tra "co y nghia that hay chi la chia so" cho RQ1 va RQ2 (chay sau run_pipeline.sh).

Ba loai bang chung:
 (1) CAU TRUC  - so silhouette that voi du lieu gia KHONG co cum:
       * hoan vi tung cot (giu phan phoi bien, pha tuong quan)
       * Gaussian da bien cung trung binh/hiep phuong sai (chi RQ1 - bien lien tuc)
     Neu silhouette that ~ du lieu gia => cum la cach CAT mot pho lien tuc, khong phai nhom tu nhien.
 (2) GIA TRI NGOAI - lien he voi ket cuc so voi:
       * phan hoach ngau nhien cung kich thuoc
       * cach xep hang DON GIAN theo 1 chieu (tong muc tuong tac / ty le mon dat)
 (3) GIA TRI GIA TANG - kiem dinh ty so hop ly (LR test): nhan cum co bo sung thong tin
     ve ket cuc ngoai bien don manh nhat khong?
Chay: python sense_check.py <xAPI-Edu-Data.csv>
"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
from scipy.spatial.distance import cdist
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score, roc_auc_score
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_predict, StratifiedKFold

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent; OUT = ROOT / "sense_check_outputs"; OUT.mkdir(exist_ok=True)
SEED = 42; rng = np.random.default_rng(SEED); RES = {}


def kmedoids(D, k, n_init=10, max_iter=100, seed=SEED):
    r = np.random.default_rng(seed); n = len(D); best = None
    for _ in range(n_init):
        med = [int(r.integers(n))]
        while len(med) < k:
            d2 = D[:, med].min(1).astype(float) ** 2; med.append(int(r.choice(n, p=d2 / d2.sum())))
        med = np.array(med)
        for _ in range(max_iter):
            lab = D[:, med].argmin(1)
            new = np.array([np.where(lab == c)[0][D[np.ix_(lab == c, lab == c)].sum(1).argmin()] for c in range(k)])
            if set(new) == set(med): break
            med = new
        lab = D[:, med].argmin(1); cost = D[np.arange(n), med[lab]].sum()
        if best is None or cost < best[1]: best = (lab, cost)
    return best[0]


def cramers_v(a, b):
    ct = pd.crosstab(a, b); c2 = stats.chi2_contingency(ct)[0]
    return float(np.sqrt(c2 / (ct.values.sum() * (min(ct.shape) - 1))))


def random_partition_v(sizes, y, B=1000):
    base = np.repeat(np.arange(len(sizes)), sizes); return np.array([cramers_v(rng.permutation(base), y) for _ in range(B)])


def lr_test(X0, X1, y):
    """LR test: mo hinh logistic (da lop neu can) X0 long trong X1."""
    def ll(X):
        m = LogisticRegression(max_iter=5000, C=1e6).fit(X, y); p = m.predict_proba(X)
        return np.log(p[np.arange(len(y)), np.searchsorted(m.classes_, y)]).sum(), m
    l0, m0 = ll(X0); l1, m1 = ll(X1)
    k = len(np.unique(y)) - 1; df = (X1.shape[1] - X0.shape[1]) * k
    G = 2 * (l1 - l0); return dict(G=float(G), df=int(df), p=float(stats.chi2.sf(G, df)))


# ====================================================================== RQ1
x = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "F:/xAPI-Edu-Data.csv")
F = ["raisedhands", "VisITedResources", "AnnouncementsView", "Discussion"]
Z = StandardScaler().fit_transform(x[F]); K1 = 3
lab1 = pd.read_csv(ROOT / "rq1/outputs/xapi_persona_assignments.csv")["persona_id"].values
sil_real = silhouette_score(Z, lab1)
null_perm, null_gauss = [], []
mu, cov = Z.mean(0), np.cov(Z.T)
for b in range(40):
    Zp = np.column_stack([rng.permutation(Z[:, j]) for j in range(Z.shape[1])])
    null_perm.append(silhouette_score(Zp, kmedoids(cdist(Zp, Zp), K1, n_init=5, seed=b)))
    Zg = rng.multivariate_normal(mu, cov, len(Z))
    null_gauss.append(silhouette_score(Zg, kmedoids(cdist(Zg, Zg), K1, n_init=5, seed=b)))
null_perm, null_gauss = np.array(null_perm), np.array(null_gauss)
y1 = x["Class"].values
V_real = cramers_v(lab1, y1)
eng = Z.sum(1); tert = pd.qcut(eng, 3, labels=False)
V_tert = cramers_v(tert, y1)
V_rand = random_partition_v(np.bincount(lab1), y1)
D1 = pd.get_dummies(lab1, drop_first=True).values.astype(float)
lr1 = lr_test(eng[:, None], np.column_stack([eng, D1]), y1)
# Thong tin ve thao luan: persona co bo sung ngoai muc tuong tac tong the khong (PC1)?
RES["RQ1"] = dict(silhouette_real=sil_real, null_perm_mean=null_perm.mean(), null_perm_p95=np.percentile(null_perm, 95),
                  null_gauss_mean=null_gauss.mean(), null_gauss_p95=np.percentile(null_gauss, 95),
                  p_vs_gauss=float((np.sum(null_gauss >= sil_real) + 1) / (len(null_gauss) + 1)),
                  V_persona=V_real, V_engagement_tertiles=V_tert, V_random_mean=V_rand.mean(), V_random_max=V_rand.max(),
                  LR_persona_beyond_engagement=lr1)
print("RQ1:", json.dumps(RES["RQ1"], indent=1, default=float))

# ====================================================================== RQ2
R2 = json.loads((ROOT / "rq2/outputs_weighted/results.json").read_text(encoding="utf-8"))
M2 = json.loads((ROOT / "rq2/outputs_weighted/rq2_model.json").read_text(encoding="utf-8"))
F2 = pd.read_csv(ROOT / "rq2/outputs_weighted/rq2_features.csv")
A2 = pd.read_csv(ROOT / "rq2/outputs_weighted/uci_risk_assignments.csv")
NUM, BIN, W = M2["numeric"], M2["binary"], R2["weights"]; LO, HI = M2["clip_low"], M2["clip_high"]; K2 = R2["K"]


def gower(Fd):
    n = len(Fd); D = np.zeros((n, n), dtype=np.float32)
    for v in NUM:
        a = Fd[v].clip(LO[v], HI[v]).values.astype(np.float32); D += np.float32(W[v]) * np.abs(a[:, None] - a[None, :]) / np.float32((HI[v] - LO[v]) or 1)
    for v in BIN:
        a = Fd[v].values; D += np.float32(W[v]) * (a[:, None] != a[None, :])
    return D


sub = np.sort(rng.choice(len(F2), 1500, replace=False))
Ds = gower(F2.iloc[sub].reset_index(drop=True))
sil2_real = silhouette_score(Ds, A2["risk_cluster"].values[sub], metric="precomputed")
null2 = []
for b in range(20):
    Fp = F2.iloc[sub].reset_index(drop=True).apply(lambda c: rng.permutation(c.values))
    Dp = gower(Fp); null2.append(silhouette_score(Dp, kmedoids(Dp, K2, n_init=4, seed=b), metric="precomputed"))
null2 = np.array(null2)
y2 = A2["Target"].values; lab2 = A2["risk_cluster"].values; drop = (y2 == "Dropout").astype(int)
V2 = cramers_v(lab2, y2)
ar_bins = pd.qcut(F2["cu1_approval_rate"].rank(method="first"), K2, labels=False)
V2_ar = cramers_v(ar_bins, y2)
V2_rand = random_partition_v(np.bincount(lab2), y2)
D2 = pd.get_dummies(lab2, drop_first=True).values.astype(float)
base2 = F2[["cu1_approval_rate", "cu1_grade"]].values
lr2 = lr_test(base2, np.column_stack([base2, D2]), drop)
# Muc thong tin giu lai: AUC du bao Dropout (CV 5-fold)
cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
def auc(X):
    p = cross_val_predict(LogisticRegression(max_iter=5000), StandardScaler().fit_transform(X), drop, cv=cv, method="predict_proba")[:, 1]
    return float(roc_auc_score(drop, p))
RES["RQ2"] = dict(silhouette_real_sub=sil2_real, null_perm_mean=null2.mean(), null_perm_p95=np.percentile(null2, 95),
                  V_clusters=V2, V_approval_rate_bins=V2_ar, V_random_mean=V2_rand.mean(), V_random_max=V2_rand.max(),
                  LR_clusters_beyond_approval_grade=lr2,
                  AUC_dropout_cluster_only=auc(D2), AUC_dropout_approval_grade=auc(base2),
                  AUC_dropout_all13_features=auc(F2.values), AUC_dropout_approval_grade_plus_cluster=auc(np.column_stack([base2, D2])))
print("RQ2:", json.dumps(RES["RQ2"], indent=1, default=float))
json.dump(RES, open(OUT / "sense_check.json", "w", encoding="utf-8"), indent=1, default=float)
