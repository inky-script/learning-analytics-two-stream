"""
Bo sung cho RQ2: (1) cay quyet dinh tai tao ho so rui ro -> luat IF-THEN cho RQ3;
(2) so sanh phuong an trong so theo nhom vs trong so bang nhau.
Chay sau rq2_risk_profiles.py (ca hai phuong an):  python rq2_rules.py
"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.tree import DecisionTreeClassifier, plot_tree
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import accuracy_score, f1_score, cohen_kappa_score, adjusted_rand_score

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent; W_ = HERE / "outputs_weighted"; E_ = HERE / "outputs_equal"
SEED = 42
F = pd.read_csv(W_ / "rq2_features.csv")
aw = pd.read_csv(W_ / "uci_risk_assignments.csv"); ae = pd.read_csv(E_ / "uci_risk_assignments.csv")
Rw = json.loads((W_ / "results.json").read_text(encoding="utf-8"))
lab = aw["risk_cluster"].values; K = Rw["K"]; VI = Rw["features"]["labels"]
out = {}

# ---- (1) Cay quyet dinh
tree = DecisionTreeClassifier(max_depth=4, min_samples_leaf=30, random_state=SEED)
cv = StratifiedKFold(10, shuffle=True, random_state=SEED)
pred = cross_val_predict(tree, F, lab, cv=cv); tree.fit(F, lab)
out["tree"] = dict(cv_accuracy=accuracy_score(lab, pred), cv_macro_f1=f1_score(lab, pred, average="macro"),
                   cv_kappa=cohen_kappa_score(lab, pred), train_accuracy=accuracy_score(lab, tree.predict(F)),
                   importances={c: float(v) for c, v in zip(F.columns, tree.feature_importances_) if v > 0.005})
t = tree.tree_; leaves = []
def walk(node, conds):
    if t.children_left[node] == -1:
        v = t.value[node][0]; v = v / v.sum(); c = int(v.argmax())
        leaves.append(dict(conds=conds, cluster=c, n=int(t.n_node_samples[node]), purity=float(v[c]))); return
    f = F.columns[t.feature[node]]; th = float(t.threshold[node])
    walk(t.children_left[node], conds + [(f, "<=", th)]); walk(t.children_right[node], conds + [(f, ">", th)])
walk(0, [])
BIN = Rw["features"]["binary"]
def fmt(conds):
    o = {}
    for f, op, th in conds:
        lo, hi = o.get(f, (None, None))
        if op == ">": lo = th if lo is None else max(lo, th)
        else: hi = th if hi is None else min(hi, th)
        o[f] = (lo, hi)
    parts = []
    for f, (lo, hi) in o.items():
        if f in BIN: parts.append(f"{f} = {1 if lo is not None else 0}")
        elif f == "cu1_approval_rate":
            parts.append((f"{lo*100:.0f}% < " if lo is not None else "") + f"{f}" + (f" ≤ {hi*100:.0f}%" if hi is not None else "") if lo is not None and hi is not None
                         else (f"{f} > {lo*100:.0f}%" if lo is not None else f"{f} ≤ {hi*100:.0f}%"))
        else:
            parts.append(f"{lo:.1f} < {f} ≤ {hi:.1f}" if lo is not None and hi is not None else (f"{f} > {lo:.1f}" if lo is not None else f"{f} ≤ {hi:.1f}"))
    return " VÀ ".join(parts)
out["leaves"] = [dict(rule=fmt(l["conds"]), cluster=l["cluster"], n=l["n"], purity=l["purity"]) for l in leaves]
for l in out["leaves"]: print(l)
print({k: v for k, v in out["tree"].items()})

fig, ax = plt.subplots(figsize=(16, 6.5))
plot_tree(tree, feature_names=[VI[c] for c in F.columns], class_names=[f"R{c+1}" for c in range(K)], impurity=False,
          rounded=True, fontsize=7, ax=ax, proportion=False)
ax.set_title(f"Cây quyết định (độ sâu 4) tái tạo hồ sơ rủi ro – độ chính xác CV 10-fold = {out['tree']['cv_accuracy']*100:.1f}%")
fig.tight_layout(); fig.savefig(W_ / "f06_decision_tree.png"); plt.close(fig)

# ---- (1b) Tang canh bao: gop cum theo ty le Dropout (xac dinh SAU phan cum), cay nong de co luat ngan
rates = [d["rate"] for d in Rw["chi2"]["dropout"]]
tier_of = {c: (0 if r >= .5 else 2 if r < .12 else 1) for c, r in enumerate(rates)}     # 0 = Rat cao, 1 = Trung binh, 2 = Thap
tier = np.array([tier_of[c] for c in lab]); TN = ["Rất cao", "Trung bình", "Thấp"]
drop = (aw["Target"] == "Dropout").values
out["tiers"] = dict(map={str(c): t_ for c, t_ in tier_of.items()}, names=TN,
                    n=[int((tier == t_).sum()) for t_ in range(3)], dropout=[float(drop[tier == t_].mean()) for t_ in range(3)])
tt = DecisionTreeClassifier(max_depth=3, min_samples_leaf=40, random_state=SEED)
pt = cross_val_predict(tt, F, tier, cv=cv); tt.fit(F, tier)
t = tt.tree_; leaves = []; walk(0, [])
out["tier_tree"] = dict(cv_accuracy=accuracy_score(tier, pt), cv_kappa=cohen_kappa_score(tier, pt),
                        leaves=[dict(rule=fmt(l["conds"]), tier=l["cluster"], n=l["n"], purity=l["purity"],
                                     dropout=float(drop[tt.apply(F) == leaf_id].mean()))
                                for l, leaf_id in zip(leaves, [i for i in range(t.node_count) if t.children_left[i] == -1])])
print("\nTang:", out["tiers"]); print({k: v for k, v in out["tier_tree"].items() if k != "leaves"})
for l in out["tier_tree"]["leaves"]: print(l)

# ---- (2) So sanh voi phuong an trong so bang nhau
ct = pd.crosstab(pd.Series(ae["risk_cluster"], name="equal"), pd.Series(lab, name="weighted"))
out["equal_vs_weighted"] = dict(ARI=adjusted_rand_score(ae["risk_cluster"], lab), crosstab=ct.values.tolist())
print("ARI equal vs weighted:", round(out["equal_vs_weighted"]["ARI"], 3)); print(ct)
json.dump(out, open(W_ / "rules.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=float)
