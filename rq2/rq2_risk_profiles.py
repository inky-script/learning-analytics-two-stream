"""
RQ2 - Risk Profiles tren bo du lieu UCI "Predict Students' Dropout and Academic Success" (id 697).

- Bien muc tieu Target (Dropout / Enrolled / Graduate) duoc TACH RIENG, khong dua vao phan cum.
- Dau vao phan cum: dac trung kinh te - xa hoi va hoc thuat tai thoi diem nhap hoc + HOC KY 1.
  Toan bo bien hoc ky 2 bi loai (tranh ro ri thong tin tuong lai).
- Du lieu hon hop (lien tuc + nhi phan) -> khoang cach Gower + K-Medoids (nhat quan voi RQ1).
- Doi chieu cum x Target bang Chi-square, Cramer's V, phan du chuan hoa.

Chay: python rq2_risk_profiles.py <duong_dan_data.csv> [equal|weighted] [k_final]
  equal    : moi bien trong so bang nhau (Gower chuan)
  weighted : trong so theo NHOM bien - hoc thuat 50%, tai chinh 30%, ho tro/boi canh 20%
             (chia deu trong nhom) -> tranh de cac bien nhi phan (hoc bong, hoc xa nha) lan at
"""
import sys, json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
from sklearn.metrics import silhouette_score, silhouette_samples, adjusted_rand_score
from sklearn.decomposition import PCA
from sklearn.manifold import MDS

SEED = 42
SCHEME = sys.argv[2] if len(sys.argv) > 2 else "weighted"
OUT = Path(__file__).resolve().parent / f"outputs_{SCHEME}"; OUT.mkdir(exist_ok=True)
for old in OUT.glob("*"): old.unlink()
sys.stdout.reconfigure(encoding="utf-8"); pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
plt.rcParams.update({"figure.dpi": 150, "font.size": 9})
R = {}

# ================================================================ 1. Doc du lieu, tach Target
raw = pd.read_csv(sys.argv[1], sep=";", encoding="utf-8-sig")
raw.columns = [c.strip() for c in raw.columns]
target = raw["Target"].copy()                                   # BIEN PHU THUOC - giu rieng
X0 = raw.drop(columns=["Target"])
R["n"] = len(raw); R["target_counts"] = target.value_counts().reindex(["Dropout", "Enrolled", "Graduate"]).tolist()

# Ma hoc van cha/me thuoc bac dai hoc tro len (theo tu dien bien cua UCI 697)
HIGHER_ED = {2, 3, 4, 5, 6, 39, 40, 41, 42, 43, 44}
enr = X0["Curricular units 1st sem (enrolled)"]
F = pd.DataFrame({
    # ---- hoc thuat truoc nhap hoc
    "admission_grade": X0["Admission grade"],
    "prev_qual_grade": X0["Previous qualification (grade)"],
    # ---- hoc thuat hoc ky 1
    "cu1_enrolled": enr,
    "cu1_credited": X0["Curricular units 1st sem (credited)"],
    "cu1_approval_rate": np.where(enr > 0, X0["Curricular units 1st sem (approved)"] / enr.replace(0, np.nan), 0.0).clip(0, 1),
    "cu1_grade": X0["Curricular units 1st sem (grade)"],
    "cu1_evals_per_unit": np.where(enr > 0, X0["Curricular units 1st sem (evaluations)"] / enr.replace(0, np.nan), 0.0),
    "cu1_without_eval": X0["Curricular units 1st sem (without evaluations)"],
    # ---- kinh te - xa hoi (nhi phan)
    "debtor": X0["Debtor"],
    "tuition_up_to_date": X0["Tuition fees up to date"],
    "scholarship": X0["Scholarship holder"],
    "displaced": X0["Displaced"],
    "parent_higher_ed": (X0["Mother's qualification"].isin(HIGHER_ED) | X0["Father's qualification"].isin(HIGHER_ED)).astype(int),
})
NUM = ["admission_grade", "prev_qual_grade", "cu1_enrolled", "cu1_credited", "cu1_approval_rate", "cu1_grade", "cu1_evals_per_unit", "cu1_without_eval"]
BIN = ["debtor", "tuition_up_to_date", "scholarship", "displaced", "parent_higher_ed"]
VI = {"admission_grade": "Điểm xét tuyển", "prev_qual_grade": "Điểm bằng cấp trước", "cu1_enrolled": "Số môn đăng ký HK1",
      "cu1_credited": "Số môn được công nhận HK1", "cu1_approval_rate": "Tỷ lệ môn đạt HK1", "cu1_grade": "Điểm TB HK1 (0–20)",
      "cu1_evals_per_unit": "Số lần đánh giá / môn HK1", "cu1_without_eval": "Số môn không dự thi HK1",
      "debtor": "Đang nợ (Debtor)", "tuition_up_to_date": "Đóng học phí đúng hạn", "scholarship": "Có học bổng",
      "displaced": "Học xa nhà (Displaced)", "parent_higher_ed": "Cha/mẹ có bằng ĐH"}
EXCLUDED = {"Mục tiêu (tách riêng)": ["Target"],
            "Học kỳ 2 (rò rỉ thông tin tương lai)": [c for c in X0.columns if "2nd sem" in c],
            "Nhân khẩu học (chỉ dùng hậu nghiệm)": ["Gender", "Age at enrollment", "Nacionality", "International", "Marital status"],
            "Vĩ mô cấp khóa tuyển (không phải đặc trưng cá nhân)": ["Unemployment rate", "Inflation rate", "GDP"],
            "Định danh/hành chính, nhiều mức": ["Application mode", "Application order", "Course", "Daytime/evening attendance",
                                                "Previous qualification", "Mother's occupation", "Father's occupation",
                                                "Educational special needs"]}
GROUPS = {"Học thuật": NUM, "Tài chính": ["debtor", "tuition_up_to_date"],
          "Hỗ trợ / bối cảnh": ["scholarship", "displaced", "parent_higher_ed"]}
GW = {"Học thuật": .5, "Tài chính": .3, "Hỗ trợ / bối cảnh": .2}
if SCHEME == "weighted":
    W = {v: GW[g] / len(vs) for g, vs in GROUPS.items() for v in vs}
else:
    W = {v: 1 / (len(NUM) + len(BIN)) for v in NUM + BIN}
R["scheme"] = SCHEME; R["weights"] = W; R["groups"] = GROUPS; R["group_weights"] = GW if SCHEME == "weighted" else None
print("Trong so:", {k: round(v, 4) for k, v in W.items()})
R["features"] = {"numeric": NUM, "binary": BIN, "labels": VI}; R["excluded"] = EXCLUDED
F.to_csv(OUT / "rq2_features.csv", index=False)
print("Dac trung:\n", F.describe().T.round(2))

# ================================================================ 2. Khoang cach Gower (lien tuc: cat 1%/99%, chuan hoa theo khoang)
lo = F[NUM].quantile(.01); hi = F[NUM].quantile(.99)
Fn = F[NUM].clip(lo, hi, axis=1); rng_ = (hi - lo).replace(0, 1)
GOWER = dict(lo=lo.to_dict(), hi=hi.to_dict())


def gower_matrix(A_num, A_bin, B_num, B_bin):
    """Gower co trong so: lien tuc |a-b|/range (da cat 1%/99%), nhi phan: khac = 1; tong trong so = 1."""
    Dm = np.zeros((len(A_num), len(B_num)), dtype=np.float32)
    for j, c in enumerate(NUM):
        Dm += np.float32(W[c]) * np.abs(A_num[:, j][:, None] - B_num[:, j][None, :]).astype(np.float32) / np.float32(rng_[c])
    for j, c in enumerate(BIN):
        Dm += np.float32(W[c]) * (A_bin[:, j][:, None] != B_bin[:, j][None, :]).astype(np.float32)
    return Dm


An, Ab = Fn.values.astype(np.float32), F[BIN].values
D = gower_matrix(An, Ab, An, Ab)
print("Gower:", D.shape, float(D.mean()))


def kmedoids(Dm, k, n_init=10, max_iter=100, seed=SEED):
    rng = np.random.default_rng(seed); n = len(Dm); best = None
    for _ in range(n_init):
        med = [int(rng.integers(n))]
        while len(med) < k:
            d2 = Dm[:, med].min(1).astype(np.float64) ** 2; med.append(int(rng.choice(n, p=d2 / d2.sum())))
        med = np.array(med)
        for _ in range(max_iter):
            lab = Dm[:, med].argmin(1)
            new = np.array([np.where(lab == c)[0][Dm[np.ix_(lab == c, lab == c)].sum(1).argmin()] for c in range(k)])
            if set(new) == set(med): break
            med = new
        lab = Dm[:, med].argmin(1); cost = float(Dm[np.arange(n), med[lab]].sum())
        if best is None or cost < best[2]: best = (lab.copy(), med.copy(), cost)
    return best


def jaccard(a, b): return len(a & b) / len(a | b)


def stability(Dm, ref, k, B=15, frac=.8):
    """Lay mau con 80% khong hoan lai, phan cum lai, so sanh voi nghiem goc (ARI + Jaccard theo cum)."""
    rng = np.random.default_rng(SEED); J = np.zeros((B, k)); aris = []
    for b in range(B):
        idx = np.sort(rng.choice(len(Dm), int(frac * len(Dm)), replace=False))
        lb = kmedoids(Dm[np.ix_(idx, idx)], k, n_init=3, seed=int(rng.integers(1e6)))[0]
        aris.append(adjusted_rand_score(ref[idx], lb))
        for c in range(k):
            a = set(idx[ref[idx] == c]); J[b, c] = max(jaccard(a, set(idx[lb == e])) for e in range(k))
    return float(np.mean(aris)), J.mean(0)


def cramers_v(ct):
    chi2, p, dof, exp = stats.chi2_contingency(ct)
    return chi2, p, dof, float(np.sqrt(chi2 / (ct.values.sum() * (min(ct.shape) - 1)))), exp


# ================================================================ 3. Chon k (Target KHONG tham gia)
rows = []
for k in range(2, 9):
    lk, med, cost = kmedoids(D, k, n_init=8)
    ari, J = stability(D, lk, k)
    rows.append(dict(k=k, cost=cost, silhouette=float(silhouette_score(D, lk, metric="precomputed")),
                     stab_ARI=ari, min_jaccard=float(J.min()), min_cluster_n=int(np.bincount(lk).min())))
    print(rows[-1])
sel = pd.DataFrame(rows).set_index("k"); sel.round(4).to_csv(OUT / "t01_k_selection.csv")
R["k_selection"] = sel.round(4).reset_index().to_dict("records")
# Quy tac chon k: trong cac k > 2 co moi cum on dinh (Jaccard nho nhat >= 0.75), chon k co Silhouette cao nhat
ok = sel[(sel.index > 2) & (sel.min_jaccard >= .75)]
K = int(sys.argv[3]) if len(sys.argv) > 3 else int((ok if len(ok) else sel[sel.index > 2])["silhouette"].idxmax())
R["K"] = K; print("==> k =", K)

fig, ax = plt.subplots(1, 3, figsize=(12, 3.2)); ks = sel.index
ax[0].plot(ks, sel.cost, "o-", c="#2a6f97"); ax[0].set(title="Elbow – tổng khoảng cách Gower tới medoid", xlabel="k")
ax[1].plot(ks, sel.silhouette, "o-", c="#c1121f"); ax[1].set(title="Silhouette (↑)", xlabel="k")
ax[2].plot(ks, sel.stab_ARI, "o-", c="#7b2cbf", label="ARI"); ax[2].plot(ks, sel.min_jaccard, "s--", c="#f4a261", label="Jaccard nhỏ nhất")
ax[2].axhline(.75, c="grey", lw=.8, ls=":"); ax[2].set(title="Độ ổn định (mẫu con 80%)", xlabel="k"); ax[2].legend(fontsize=7)
for a in ax: a.grid(alpha=.3); a.axvline(K, ls="--", c="grey", lw=1)
fig.tight_layout(); fig.savefig(OUT / "f01_k_selection.png"); plt.close(fig)

# ================================================================ 4. Mo hinh cuoi
lab0, med0, _ = kmedoids(D, K, n_init=30)
# Xep cum theo ty le Dropout giam dan?  KHONG - Target chi duoc nhin SAU khi phan cum. Xep theo ty le mon dat HK1 tang dan.
order = np.argsort([F.loc[lab0 == c, "cu1_approval_rate"].mean() for c in range(K)])
m = {old: new for new, old in enumerate(order)}; lab = np.array([m[l] for l in lab0]); medoids = med0[order]
ari_s, J_s = stability(D, lab, K, B=30)
sil = silhouette_samples(D, lab, metric="precomputed")
R["stability"] = dict(ARI=ari_s, jaccard=J_s.tolist()); R["silhouette"] = float(sil.mean())
R["silhouette_by_cluster"] = [float(sil[lab == c].mean()) for c in range(K)]
print(f"Stability ARI={ari_s:.3f} Jaccard={np.round(J_s, 3)} silhouette={sil.mean():.3f}")

fin_flag = ((F.debtor == 1) | (F.tuition_up_to_date == 0)).astype(int)
R["fin_flag_pct"] = [float(fin_flag[lab == c].mean() * 100) for c in range(K)]
prof = F.groupby(lab).mean(); prof["n"] = np.bincount(lab); prof["pct"] = prof["n"] / len(F) * 100
med_tab = F.iloc[medoids].reset_index(drop=True)
R["profiles"] = [dict(id=c, n=int(prof.loc[c, "n"]), pct=float(prof.loc[c, "pct"]), medoid_row=int(medoids[c]),
                      mean={v: float(prof.loc[c, v]) for v in NUM + BIN}, medoid={v: float(med_tab.loc[c, v]) for v in NUM + BIN})
                 for c in range(K)]
prof.round(3).to_csv(OUT / "t02_cluster_profiles.csv"); med_tab.assign(row=medoids).to_csv(OUT / "t03_medoids.csv", index=False)
print("\nHo so cum (trung binh):\n", prof.round(2).T)
print("\nMedoid:\n", med_tab.T)
R["overall_mean"] = {v: float(F[v].mean()) for v in NUM + BIN}

# Kiem dinh tung bien giua cac cum (Kruskal cho lien tuc, Chi-square cho nhi phan)
tests = []
for v in NUM:
    H, p = stats.kruskal(*[F.loc[lab == c, v] for c in range(K)])
    tests.append(dict(var=v, test="Kruskal-Wallis", stat=H, p=p, effect=(H - K + 1) / (len(F) - K), effect_name="ε²"))
for v in BIN:
    chi2, p, dof, V, _ = cramers_v(pd.crosstab(lab, F[v]))
    tests.append(dict(var=v, test="Chi-square", stat=chi2, p=p, effect=V, effect_name="Cramér's V"))
R["feature_tests"] = pd.DataFrame(tests).round(4).to_dict("records")
pd.DataFrame(tests).to_csv(OUT / "t04_feature_tests.csv", index=False)

# ================================================================ 5. Chi-square: Cum x Target
ct = pd.crosstab(pd.Series(lab, name="cluster"), target).reindex(columns=["Dropout", "Enrolled", "Graduate"])
chi2, p, dof, V, exp = cramers_v(ct)
resid = (ct - exp) / np.sqrt(exp)
# phan du hieu chinh (adjusted) - chuan N(0,1) chinh xac hon
n = ct.values.sum(); rs = ct.sum(1).values[:, None] / n; cs = ct.sum(0).values[None, :] / n
adj = (ct - exp) / np.sqrt(exp * (1 - rs) * (1 - cs))
row_pct = ct.div(ct.sum(1), axis=0) * 100
# ty le Dropout + khoang tin cay Wilson 95%
def wilson(k_, n_, z=1.96):
    ph = k_ / n_; den = 1 + z * z / n_; c = (ph + z * z / (2 * n_)) / den; h = z * np.sqrt(ph * (1 - ph) / n_ + z * z / (4 * n_ * n_)) / den
    return c - h, c + h
drop = [dict(cluster=c, n=int(ct.loc[c].sum()), dropout=int(ct.loc[c, "Dropout"]), rate=float(ct.loc[c, "Dropout"] / ct.loc[c].sum()),
             ci=wilson(ct.loc[c, "Dropout"], ct.loc[c].sum())) for c in range(K)]
base = target.eq("Dropout").mean()
for d_ in drop: d_["risk_ratio"] = d_["rate"] / base
R["chi2"] = dict(chi2=float(chi2), p=float(p), dof=int(dof), cramers_V=V, min_expected=float(exp.min()),
                 observed=ct.values.tolist(), expected=np.round(exp, 1).tolist(), std_resid=resid.round(2).values.tolist(),
                 adj_resid=adj.round(2).values.tolist(), row_pct=row_pct.round(1).values.tolist(), dropout=drop, base_dropout=float(base))
ct.to_csv(OUT / "t05_cluster_x_target_observed.csv"); pd.DataFrame(exp, index=ct.index, columns=ct.columns).round(1).to_csv(OUT / "t06_expected.csv")
adj.round(2).to_csv(OUT / "t07_adjusted_residuals.csv")
print(f"\nChi-square: chi2({dof}) = {chi2:.2f}, p = {p:.3g}, V = {V:.3f}, min expected = {exp.min():.1f}")
print("Quan sat:\n", ct); print("Ky vong:\n", np.round(exp, 1)); print("% hang:\n", row_pct.round(1)); print("Phan du hieu chinh:\n", adj.round(2))
print("Dropout:", [(d_["cluster"], round(d_["rate"] * 100, 1), [round(x * 100, 1) for x in d_["ci"]], round(d_["risk_ratio"], 2)) for d_ in drop])

# Kiem dinh hoan vi (permutation) cho chi2 - khong phu thuoc gia dinh tiem can
rng = np.random.default_rng(SEED); tv = target.values; perm = []
for _ in range(2000):
    perm.append(stats.chi2_contingency(pd.crosstab(lab, rng.permutation(tv)))[0])
R["chi2"]["perm_max"] = float(np.max(perm)); R["chi2"]["perm_p"] = float((np.sum(np.array(perm) >= chi2) + 1) / (len(perm) + 1))
print("Permutation: max chi2 under H0 =", round(np.max(perm), 1), "p =", R["chi2"]["perm_p"])

# ================================================================ 6. Hau nghiem: HK2 (kiem chung du bao), nhan khau hoc
enr2 = raw["Curricular units 2nd sem (enrolled)"]
appr2 = np.where(enr2 > 0, raw["Curricular units 2nd sem (approved)"] / enr2.replace(0, np.nan), 0.0)
R["sem2_approval"] = [float(appr2[lab == c].mean()) for c in range(K)]
R["age_mean"] = [float(raw.loc[lab == c, "Age at enrollment"].mean()) for c in range(K)]
R["age_median"] = [float(raw.loc[lab == c, "Age at enrollment"].median()) for c in range(K)]
R["male_pct"] = [float(raw.loc[lab == c, "Gender"].mean() * 100) for c in range(K)]
R["evening_pct"] = [float((1 - raw.loc[lab == c, "Daytime/evening attendance"]).mean() * 100) for c in range(K)]
post = []
for v, s in [("Gender", raw["Gender"]), ("Age group", pd.cut(raw["Age at enrollment"], [0, 20, 25, 100], labels=["≤20", "21–25", ">25"])),
             ("International", raw["International"]), ("Daytime/evening", raw["Daytime/evening attendance"])]:
    c2, pp, df_, vv, ex = cramers_v(pd.crosstab(lab, s))
    post.append(dict(var=v, chi2=c2, dof=df_, p=pp, V=vv))
R["posthoc"] = pd.DataFrame(post).round(4).to_dict("records"); print("\nHau nghiem:\n", pd.DataFrame(post).round(4))
print("HK2 ty le dat:", np.round(R["sem2_approval"], 3), "Tuoi TB:", np.round(R["age_mean"], 1), "% nam:", np.round(R["male_pct"], 1))

# ================================================================ 7. Vi du sinh vien gia dinh
example = dict(admission_grade=118.0, prev_qual_grade=122.0, cu1_enrolled=6, cu1_credited=0, cu1_approval_rate=2 / 6, cu1_grade=10.5,
               cu1_evals_per_unit=9 / 6, cu1_without_eval=0, debtor=1, tuition_up_to_date=0, scholarship=0, displaced=1, parent_higher_ed=0)
ex_raw = {"Admission grade": 118.0, "Previous qualification (grade)": 122.0, "Curricular units 1st sem (enrolled)": 6,
          "Curricular units 1st sem (approved)": 2, "Curricular units 1st sem (evaluations)": 9, "Curricular units 1st sem (grade)": 10.5,
          "Curricular units 1st sem (without evaluations)": 0, "Curricular units 1st sem (credited)": 0, "Debtor": 1,
          "Tuition fees up to date": 0, "Scholarship holder": 0, "Displaced": 1, "Mother's qualification": 1, "Father's qualification": 19}
e = pd.DataFrame([example])
en = e[NUM].clip(lo, hi, axis=1).values.astype(np.float32); eb = e[BIN].values
Mn, Mb = An[medoids], Ab[medoids]
d_ex = gower_matrix(en, eb, Mn, Mb)[0]
contrib = []
for c in range(K):
    row = {}
    for j, v in enumerate(NUM): row[v] = float(W[v] * abs(en[0, j] - Mn[c, j]) / rng_[v])
    for j, v in enumerate(BIN): row[v] = float(W[v] * (eb[0, j] != Mb[c, j]))
    contrib.append(row)
R["example"] = dict(raw=ex_raw, features=example, distances=d_ex.tolist(), assigned=int(d_ex.argmin()), contrib=contrib)
print("\nVi du: khoang cach toi medoid =", np.round(d_ex, 4), "-> cum", int(d_ex.argmin()))

# ================================================================ 8. Hinh ve
COL = ["#d62828", "#f77f00", "#2a9d8f", "#2a6f97", "#6c757d", "#9b5de5", "#8d6e63", "#43aa8b"]
SH = [f"R{c+1}" for c in range(K)]
fig, ax = plt.subplots(figsize=(7, 1.2 + .5 * K)); left = np.zeros(K)
for col, colr in zip(["Dropout", "Enrolled", "Graduate"], ["#d62828", "#f4a261", "#2a9d8f"]):
    ax.barh(SH, row_pct[col], left=left, color=colr, label=col)
    for i, v in enumerate(row_pct[col]):
        if v > 6: ax.text(left[i] + v / 2, i, f"{v:.0f}%", ha="center", va="center", color="white", fontsize=8)
    left += row_pct[col].values
ax.axvline(base * 100, c="black", ls="--", lw=1); ax.text(base * 100, -0.7, f"Dropout chung {base*100:.0f}%", fontsize=7)
ax.invert_yaxis(); ax.set_xlabel("% sinh viên"); ax.legend(ncol=3, loc="lower center", bbox_to_anchor=(.5, 1.02), fontsize=8)
fig.tight_layout(); fig.savefig(OUT / "f02_cluster_vs_target.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.5, 1.1 + .45 * K))
im = ax.imshow(adj.values, cmap="RdBu_r", vmin=-15, vmax=15, aspect="auto")
ax.set_xticks(range(3), ["Dropout", "Enrolled", "Graduate"]); ax.set_yticks(range(K), SH)
for i in range(K):
    for j in range(3): ax.text(j, i, f"{adj.values[i, j]:+.1f}\n(n={ct.values[i, j]})", ha="center", va="center", fontsize=8)
fig.colorbar(im, label="Phần dư hiệu chỉnh"); ax.set_title("Phần dư hiệu chỉnh: |z| > 1.96 là lệch có ý nghĩa")
fig.tight_layout(); fig.savefig(OUT / "f03_adjusted_residuals.png"); plt.close(fig)

zprof = (prof[NUM + BIN] - F[NUM + BIN].mean()) / F[NUM + BIN].std()
fig, ax = plt.subplots(figsize=(9, 1.3 + .5 * K))
im = ax.imshow(zprof.values, cmap="RdBu_r", vmin=-1.5, vmax=1.5, aspect="auto")
ax.set_xticks(range(len(NUM + BIN)), [VI[v] for v in NUM + BIN], rotation=40, ha="right", fontsize=7.5); ax.set_yticks(range(K), SH)
for i in range(K):
    for j, v in enumerate(NUM + BIN):
        val = prof.loc[i, v]; txt = f"{val*100:.0f}%" if v in BIN or v == "cu1_approval_rate" else f"{val:.1f}"
        ax.text(j, i, txt, ha="center", va="center", fontsize=7)
fig.colorbar(im, label="độ lệch chuẩn so với TB chung"); ax.set_title("Hồ sơ các cụm (màu = z so với trung bình chung; số = giá trị TB)")
fig.tight_layout(); fig.savefig(OUT / "f04_profile_heatmap.png"); plt.close(fig)

# MDS 2D tren mau con de minh hoa
rs_ = np.random.default_rng(SEED); sub = np.sort(rs_.choice(len(D), 900, replace=False)); sub = np.union1d(sub, medoids)
emb = MDS(2, dissimilarity="precomputed", random_state=SEED, n_init=2, max_iter=200).fit_transform(D[np.ix_(sub, sub)].astype(np.float64))
fig, ax = plt.subplots(figsize=(6, 4.8))
for c in range(K):
    mk = lab[sub] == c; ax.scatter(emb[mk, 0], emb[mk, 1], s=10, alpha=.55, color=COL[c], label=SH[c])
mi = np.isin(sub, medoids); ax.scatter(emb[mi, 0], emb[mi, 1], marker="*", s=260, c="black", edgecolor="white", label="Medoid")
ax.set(title="Bản đồ MDS (khoảng cách Gower, mẫu 900 SV)"); ax.legend(fontsize=7); ax.grid(alpha=.3)
fig.tight_layout(); fig.savefig(OUT / "f05_mds_map.png"); plt.close(fig)

# ================================================================ 9. Xuat
pd.DataFrame({"row_id": raw.index, "risk_cluster": lab, "silhouette": sil.round(3), "Target": target}) \
    .to_csv(OUT / "uci_risk_assignments.csv", index=False)
json.dump({"algorithm": "K-Medoids on Gower distance", "k": K, "numeric": NUM, "binary": BIN, "clip_low": GOWER["lo"], "clip_high": GOWER["hi"],
           "medoid_rows": medoids.tolist(), "medoids": med_tab.to_dict("records"), "higher_ed_codes": sorted(HIGHER_ED),
           "assignment": "cluster = argmin Gower(x, medoid)", "seed": SEED},
          open(OUT / "rq2_model.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
json.dump(R, open(OUT / "results.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=float)
print("\nDa luu:", OUT)
