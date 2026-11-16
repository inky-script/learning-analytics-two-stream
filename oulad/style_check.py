"""Kiem tra bo sung RQ1: co 'phong cach hanh vi' tach biet voi 'cuong do' khong?
Dac trung ty trong (composition) click theo nhom + do deu dan, chuan hoa trong lop hoc phan."""
import sys, json, numpy as np, pandas as pd
from pathlib import Path
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score, adjusted_rand_score
sys.stdout.reconfigure(encoding="utf-8")
D = Path(sys.argv[1]); OUT = Path("outputs"); SEED = 42; CUT = 35; rng = np.random.default_rng(SEED)
KEY = ["code_module", "code_presentation", "id_student"]
asg = pd.read_csv(OUT / "oulad_assignments.csv")
vle = pd.read_csv(D / "vle.csv")
G = {"content": ["oucontent","resource","subpage","page","url","dataplus","dualpane","folder","htmlactivity","sharedsubpage","glossary"],
     "forum": ["forumng","oucollaborate","ouelluminate","ouwiki"], "quiz": ["quiz","externalquiz","questionnaire","repeatactivity"], "homepage": ["homepage"]}
a2g = {a: g for g, l in G.items() for a in l}
ch = [c[(c.date >= 0) & (c.date <= CUT) & (c.code_module != "GGG")] for c in pd.read_csv(D / "studentVle.csv", chunksize=2_000_000,
      usecols=["code_module","code_presentation","id_student","id_site","date","sum_click"])]
sv = pd.concat(ch).merge(vle[["id_site","activity_type"]], on="id_site"); sv["g"] = sv.activity_type.map(a2g)
P = sv.pivot_table(index=KEY, columns="g", values="sum_click", aggfunc="sum", fill_value=0).reset_index()
X = asg.merge(P, on=KEY, how="left").fillna(0); X["tot"] = X[list(G)].sum(1)
X = X[X.tot >= 30].reset_index(drop=True)
for g in G: X["sh_" + g] = X[g] / X.tot
X["pres"] = X.code_module + "_" + X.code_presentation
F = ["sh_" + g for g in G]
Z = X.groupby("pres")[F].transform(lambda s: (s - s.mean()) / s.std() if s.std() > 0 else s * 0).values
y = X.at_risk.values; out = {"n": len(X)}
idx = rng.choice(len(Z), 5000, replace=False); mu, cov = Z.mean(0), np.cov(Z.T)
for k in range(2, 6):
    l = KMeans(k, n_init=10, random_state=SEED).fit_predict(Z); s = silhouette_score(Z[idx], l[idx])
    nul = [silhouette_score(Zg, KMeans(k, n_init=3, random_state=r).fit_predict(Zg)) for r in range(5) for Zg in [rng.multivariate_normal(mu, cov, 5000)]]
    ct = pd.crosstab(l, y); c2 = stats.chi2_contingency(ct)[0]; V = np.sqrt(c2 / len(y))
    out[k] = dict(sil=float(s), null_max=float(max(nul)), V_atrisk=float(V), ARI_vs_intensity=float(adjusted_rand_score(X.persona, l)),
                  atrisk=[round(float(y[l == c].mean()), 3) for c in range(k)], sizes=np.bincount(l).tolist(),
                  shares=pd.DataFrame(X[F].values, columns=F).groupby(l).mean().round(2).values.tolist())
    print(k, out[k])
# Ty trong co bo sung thong tin ngoai cuong do khong? at_risk ~ persona (cuong do) vs + ty trong
from sklearn.linear_model import LogisticRegression
def ll(M):
    m = LogisticRegression(max_iter=3000, C=1e6).fit(M, y); p = np.clip(m.predict_proba(M)[:, 1], 1e-12, 1 - 1e-12); return np.sum(y*np.log(p)+(1-y)*np.log(1-p))
I = pd.get_dummies(X.persona.astype(str)).values[:, 1:].astype(float)
G2 = 2 * (ll(np.column_stack([I, Z])) - ll(I)); out["LR_shares_beyond_intensity"] = dict(G=float(G2), df=Z.shape[1], p=float(stats.chi2.sf(G2, Z.shape[1])))
print(out["LR_shares_beyond_intensity"])
json.dump(out, open(OUT / "style_check.json", "w"), indent=1)
