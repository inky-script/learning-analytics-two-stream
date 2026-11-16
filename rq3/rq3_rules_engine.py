"""
RQ3 - Chuyen hoa Behavior Personas (RQ1) va Risk Profiles (RQ2) thanh luat can thiep IF-THEN.

KHONG chay lai thuat toan phan cum. Chi doc ranh gioi cum da luu:
  - RQ1: rq1/outputs/rq1_model.json            (scaler, medoid z, luat cay, luat persona phu)
  - RQ2: rq2/outputs_weighted/rq2_model.json   (medoid, nguong cat Gower) + results.json (trong so) + rules.json (tang)
Nguyen tac thiet ke ma tran:
  - Truc RUI RO (RQ2) quyet dinh MUC DO KHAN va AI nhan canh bao.
  - Truc HANH VI (RQ1) quyet dinh HINH THUC lo trinh (can thiep nhu the nao).
Chay: python rq3_rules_engine.py
"""
import sys, json, itertools
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.stdout.reconfigure(encoding="utf-8")
BASE = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "outputs"; OUT.mkdir(exist_ok=True)
M1 = json.loads((BASE / "rq1/outputs/rq1_model.json").read_text(encoding="utf-8"))
R1 = json.loads((BASE / "rq1/outputs/results.json").read_text(encoding="utf-8"))
M2 = json.loads((BASE / "rq2/outputs_weighted/rq2_model.json").read_text(encoding="utf-8"))
R2 = json.loads((BASE / "rq2/outputs_weighted/results.json").read_text(encoding="utf-8"))
RU2 = json.loads((BASE / "rq2/outputs_weighted/rules.json").read_text(encoding="utf-8"))

# ================================================================ 1. Ranh gioi cum -> ham gan
B_FEAT = M1["features"]; MU, SD = np.array(M1["scaler_mean"]), np.array(M1["scaler_scale"]); MED_Z = np.array(M1["medoids_z"])
PERSONA = M1["persona_names"]                                     # P1, P2, P3
SUB_DISC, SUB_RES = [float(x) for x in __import__("re").findall(r"[\d.]+", M1["sub_persona"]["rule"])]


def assign_persona(b):
    """b: dict 4 bien xAPI (thang 0-100). Tra ve persona (0..2), margin, co 'Hoc doi pho'."""
    z = (np.array([b[f] for f in B_FEAT], float) - MU) / SD
    d = np.linalg.norm(MED_Z - z, axis=1); o = np.argsort(d)
    return dict(persona=int(o[0]), margin=float(1 - d[o[0]] / d[o[1]]),
                doipho=bool(b["Discussion"] >= SUB_DISC and b["VisITedResources"] <= SUB_RES), dist=d.round(3).tolist())


NUM, BIN = M2["numeric"], M2["binary"]; W = R2["weights"]
LO, HI = M2["clip_low"], M2["clip_high"]; RNG = {v: (HI[v] - LO[v]) or 1 for v in NUM}
MEDS = M2["medoids"]; HIGHER_ED = set(M2["higher_ed_codes"])
TIER_OF = {int(k): v for k, v in RU2["tiers"]["map"].items()}


def risk_features(u):
    """u: dict cac truong goc kieu UCI 697 (den het HK1) -> 13 dac trung cua RQ2."""
    enr = u["cu1_enrolled"]
    return dict(admission_grade=u["admission_grade"], prev_qual_grade=u["prev_qual_grade"], cu1_enrolled=enr,
                cu1_credited=u.get("cu1_credited", 0), cu1_approval_rate=(u["cu1_approved"] / enr) if enr else 0.0,
                cu1_grade=u["cu1_grade"], cu1_evals_per_unit=(u["cu1_evaluations"] / enr) if enr else 0.0,
                cu1_without_eval=u.get("cu1_without_eval", 0), debtor=u["debtor"], tuition_up_to_date=u["tuition_up_to_date"],
                scholarship=u["scholarship"], displaced=u["displaced"],
                parent_higher_ed=int(u.get("mother_qual") in HIGHER_ED or u.get("father_qual") in HIGHER_ED))


def gower_to_medoids(x):
    d = np.zeros(len(MEDS))
    for k, m in enumerate(MEDS):
        for v in NUM:
            a = min(max(x[v], LO[v]), HI[v]); b = min(max(m[v], LO[v]), HI[v]); d[k] += W[v] * abs(a - b) / RNG[v]
        for v in BIN: d[k] += W[v] * (int(x[v]) != int(m[v]))
    return d


def risk_group(cluster):
    """Nhom cot cua ma tran: A = Rat cao-hoc thuat, B = Rat cao-tai chinh, C = Trung binh, D = Thap."""
    t = TIER_OF[cluster]
    if t == 0: return "A" if MEDS[cluster]["cu1_approval_rate"] < .1 else "B"
    return "C" if t == 1 else "D"


def assign_risk(x):
    d = gower_to_medoids(x); o = np.argsort(d); c = int(o[0])
    return dict(cluster=c, group=risk_group(c), margin=float(1 - d[o[0]] / d[o[1]]), dist=d.round(3).tolist())


# ================================================================ 2. Ma tran Hanh vi x Rui ro
GROUPS = {"A": "Rất cao – Học thuật", "B": "Rất cao – Tài chính", "C": "Trung bình", "D": "Thấp"}
CLUSTERS_OF = {g: [c for c in range(len(MEDS)) if risk_group(c) == g] for g in GROUPS}
PRIORITY = {1: "Khẩn cấp", 2: "Cao", 3: "Theo dõi", 4: "Duy trì"}
SLA = {1: "Liên hệ trong 7 ngày (tài chính: 48 giờ)", 2: "Trong 14 ngày", 3: "Rà soát sau 30 ngày", 4: "Định kỳ cuối kỳ"}


def priority(p, g):
    """Rui ro quyet dinh muc khan; persona Tram mac nang them mot bac o cot C, D."""
    base = {"A": 1, "B": 1, "C": 3, "D": 4}[g]
    return max(1, base - 1) if (p == 0 and g in "CD") else base


CELL = {  # (persona, nhom rui ro) -> (ten lo trinh, Dashboard SV, Dashboard GV, Dashboard Co van)
    (0, "A"): ("Phục hồi & tái kết nối",
               "Micro-video 5–7 phút; 1 nhiệm vụ nhỏ/tuần có phản hồi tức thì; nhắc nhở đẩy hằng ngày",
               "Danh sách SV vắng tương tác; gợi ý tin nhắn liên hệ cá nhân",
               "Thẻ ĐỎ: hẹn gặp; xem xét giảm tải đăng ký, đánh giá lại lựa chọn ngành"),
    (0, "B"): ("Tài chính trước – tái kết nối sau",
               "Thông tin quỹ hỗ trợ/gia hạn học phí; micro-video ngắn",
               "Danh sách SV vắng tương tác; tránh giao bài nặng trong 2 tuần",
               "Thẻ ĐỎ + nhãn TÀI CHÍNH: chuyển phòng CTSV trong 48 giờ"),
    (0, "C"): ("Cảnh báo hành vi đi trước rủi ro",
               "Micro-learning + nhắc nhở; mục tiêu tương tác tuần",
               "Theo dõi tương tác 2 tuần",
               "Thẻ VÀNG; tự động nâng ĐỎ nếu tương tác không tăng sau 2 tuần"),
    (0, "D"): ("Giữ điều kiện học bổng",
               "Nhắc điều kiện duy trì học bổng; micro-learning",
               "Theo dõi tương tác",
               "Thẻ VÀNG: nguy cơ mất học bổng"),
    (1, "A"): ("Đọc nhiều nhưng chưa đạt – sửa chiến lược học",
               "Quiz tự kiểm tra, ví dụ giải mẫu, nhóm học 3–4 người",
               "Chẩn đoán lỗ hổng kiến thức theo môn trượt; gợi ý phụ đạo",
               "Thẻ ĐỎ: phụ đạo môn, kỹ năng học đại học"),
    (1, "B"): ("Học linh hoạt + hỗ trợ tài chính",
               "Tài nguyên học bất đồng bộ, lịch nộp bài linh hoạt; thông tin hỗ trợ tài chính",
               "Cho phép hạn nộp linh hoạt",
               "Thẻ ĐỎ + nhãn TÀI CHÍNH: chuyển phòng CTSV trong 48 giờ"),
    (1, "C"): ("Kích hoạt tham gia",
               "Thảo luận có cấu trúc, peer-review, vai trò luân phiên",
               "Giao vai trò thảo luận; theo dõi tỷ lệ tham gia",
               "Không cảnh báo; xem báo cáo định kỳ"),
    (1, "D"): ("Từ tiếp thu đến đồng kiến tạo",
               "Peer-review, vai trò tóm tắt thảo luận",
               "Mời đóng góp thảo luận",
               "Không cảnh báo"),
    (2, "A"): ("Nỗ lực cao – kết quả thấp (lệch pha)",
               "Kỹ năng làm bài thi, bài tự đánh giá; tài nguyên quản lý áp lực",
               "Rà soát hình thức đánh giá; phản hồi chi tiết bài thi",
               "Thẻ ĐỎ: tư vấn sự phù hợp ngành; sàng lọc áp lực/sức khỏe tinh thần"),
    (2, "B"): ("Ưu tiên giữ chân – tài chính khẩn",
               "Thông tin hỗ trợ tài chính; cơ hội trợ giảng/peer-mentor có thù lao",
               "Đề cử vai trò peer-mentor",
               "Thẻ ĐỎ + nhãn TÀI CHÍNH: chuyển CTSV trong 48 giờ, ưu tiên việc làm trong trường"),
    (2, "C"): ("Mở rộng",
               "Học liệu nâng cao, dự án mở",
               "Đề cử điều phối thảo luận",
               "Không cảnh báo"),
    (2, "D"): ("Dẫn dắt",
               "Chương trình honors, vai trò peer-mentor",
               "Đề cử mentor cho nhóm Trầm mặc",
               "Không cảnh báo"),
}
MODIFIERS = [
    dict(id="M1", name="Học đối phó", cond=f"Discussion ≥ {SUB_DISC:.0f} VÀ VisITedResources ≤ {SUB_RES:.0f}",
         action="Bổ sung 'neo vào nội dung': mở chủ đề thảo luận sau khi hoàn thành học liệu; câu hỏi yêu cầu trích dẫn học liệu"),
    dict(id="M2", name="Persona chưa rõ", cond="margin persona < 0.20",
         action="Không tự động gán lộ trình hành vi; giảng viên xác nhận trong hàng chờ"),
    dict(id="M3", name="Rủi ro gần ranh giới", cond="margin rủi ro < 0.20 VÀ hồ sơ gần thứ hai thuộc tầng cao hơn",
         action="Nâng mức ưu tiên lên một bậc (nguyên tắc thận trọng)"),
    dict(id="M4", name="Leo thang", cond="Thẻ VÀNG không cải thiện sau 2 tuần",
         action="Tự động nâng lên thẻ ĐỎ và gửi cố vấn"),
    dict(id="M5", name="Kiểm toán công bằng", cond="Mỗi học kỳ",
         action="So sánh tỷ lệ kích hoạt từng luật theo giới tính, tuổi, quốc tịch; không dùng các biến này trong điều kiện luật"),
]

# Bang chung cu cho tung truc
p_L = [r[0] for r in R1["class_pct"]]; p_H = [r[2] for r in R1["class_pct"]]
risk_rate = {g: (sum(R2["chi2"]["dropout"][c]["dropout"] for c in cs) / sum(R2["chi2"]["dropout"][c]["n"] for c in cs)) for g, cs in CLUSTERS_OF.items()}
risk_n = {g: sum(R2["chi2"]["dropout"][c]["n"] for c in cs) for g, cs in CLUSTERS_OF.items()}
p_share = [p["pct"] / 100 for p in R1["personas"]]; r_share = {g: risk_n[g] / R2["n"] for g in GROUPS}

# Luat nguong goc (tu cay quyet dinh) de dien dat IF-THEN hoan toan bang du lieu tho
P_RULE = {0: "VisITedResources ≤ 35.5 VÀ raisedhands ≤ 41",
          2: "VisITedResources > 35.5 VÀ Discussion > 50.5 VÀ AnnouncementsView > 29.5",
          1: "các trường hợp còn lại"}
G_RULE = {"A": "điểm TB HK1 ≤ 5 (không đạt môn nào)", "B": "không học bổng VÀ chậm học phí/đang nợ VÀ có đạt môn",
          "C": "không học bổng, có đạt môn, đóng học phí đúng hạn", "D": "có học bổng VÀ có đạt môn"}

rows = []
for p, g in itertools.product(range(3), GROUPS):
    pr = priority(p, g); name, sv, gv, cv = CELL[(p, g)]
    rows.append(dict(rule_id=f"R-P{p+1}{g}", persona=f"P{p+1} {PERSONA[p]}", risk=f"{g}: {GROUPS[g]}",
                     risk_profiles=", ".join(f"R{c+1}" for c in CLUSTERS_OF[g]),
                     IF=f"Persona = P{p+1} [{P_RULE[p]}] VÀ Rủi ro = {GROUPS[g]} [{G_RULE[g]}]",
                     priority=pr, priority_name=PRIORITY[pr], SLA=SLA[pr], pathway=name,
                     student_view=sv, teacher_view=gv, advisor_view=cv,
                     evidence=f"RQ1: P{p+1} có {p_L[p]:.0f}% loại L / {p_H[p]:.0f}% loại H; RQ2: nhóm {g} bỏ học {risk_rate[g]*100:.1f}%",
                     expected_share_if_independent=p_share[p] * r_share[g]))
MAT = pd.DataFrame(rows)
MAT.to_csv(OUT / "rq3_rule_matrix.csv", index=False, encoding="utf-8-sig")
json.dump(dict(principle="Rủi ro (RQ2) quyết định mức khẩn & người nhận cảnh báo; Hành vi (RQ1) quyết định hình thức lộ trình",
               rules=rows, modifiers=MODIFIERS, persona_rule=P_RULE, risk_rule=G_RULE),
          open(OUT / "rq3_rules.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)


# ================================================================ 3. Bo may suy dien
def decide(student):
    ps = assign_persona(student["behavior"]); x = risk_features(student["risk"]); rk = assign_risk(x)
    p, g = ps["persona"], rk["group"]; pr = priority(p, g); fired = [f"R-P{p+1}{g}"]
    second = int(np.argsort(rk["dist"])[1]); sg = risk_group(second)
    if ps["doipho"]: fired.append("M1")
    if ps["margin"] < .2: fired.append("M2")
    if rk["margin"] < .2 and priority(p, sg) < pr: pr = priority(p, sg); fired.append("M3")
    return dict(persona=p, persona_margin=round(ps["margin"], 3), doipho=ps["doipho"], persona_dist=ps["dist"],
                risk_cluster=rk["cluster"], risk_group=g, risk_margin=round(rk["margin"], 3), risk_dist=rk["dist"],
                rules=fired, priority=pr, priority_name=PRIORITY[pr], cell=CELL[(p, g)], features=x)


# ================================================================ 4. Kiem chung
V = {}
# (a) Tinh day du & loai tru: moi cap (persona, nhom) co dung 1 luat
V["coverage"] = dict(cells=len(CELL), expected=3 * len(GROUPS), complete=len(CELL) == 3 * len(GROUPS))
# (b) Bo may tai tao dung nhan RQ1 tren toan bo xAPI
xa = pd.read_csv(BASE.parent.parent / "xAPI-Edu-Data.csv") if (BASE.parent.parent / "xAPI-Edu-Data.csv").exists() else pd.read_csv("F:/xAPI-Edu-Data.csv")
a1 = pd.read_csv(BASE / "rq1/outputs/xapi_persona_assignments.csv")
eng_p = np.array([assign_persona(r)["persona"] for r in xa[B_FEAT].to_dict("records")])
eng_s = np.array([assign_persona(r)["doipho"] for r in xa[B_FEAT].to_dict("records")])
V["rq1_persona_agreement"] = float((eng_p == a1["persona_id"].values).mean())
V["rq1_subpersona_agreement"] = float((eng_s == a1["sub_doipho"].values).mean())
V["rq1_tree_rule_cv_accuracy"] = R1["tree"]["cv_accuracy"]
# (c) Bo may tai tao dung nhan RQ2 tren toan bo UCI
F2 = pd.read_csv(BASE / "rq2/outputs_weighted/rq2_features.csv"); a2 = pd.read_csv(BASE / "rq2/outputs_weighted/uci_risk_assignments.csv")
eng_r = np.array([int(np.argmin(gower_to_medoids(r))) for r in F2.to_dict("records")])
V["rq2_cluster_agreement"] = float((eng_r == a2["risk_cluster"].values).mean())
V["rq2_tier_rule_cv_accuracy"] = RU2["tier_tree"]["cv_accuracy"]
# (d) Kiem chung tung truc voi ket cuc cua chinh no
grp = np.array([risk_group(c) for c in eng_r]); drop = (a2["Target"] == "Dropout").values
V["risk_group_dropout"] = {g: dict(n=int((grp == g).sum()), dropout=float(drop[grp == g].mean())) for g in GROUPS}
V["persona_class"] = {f"P{p+1}": dict(L=p_L[p], H=p_H[p]) for p in range(3)}
# (e) Khoi luong cong viec (gia dinh doc lap giua hai truc - chi de uoc luong)
wl = MAT.groupby("priority_name")["expected_share_if_independent"].sum()
V["workload_if_independent"] = {k: float(v) for k, v in wl.items()}
V["persona_margin_low_share"] = float((a1["margin"] < .2).mean())
print(json.dumps(V, indent=1, ensure_ascii=False))
json.dump(V, open(OUT / "rq3_verification.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)

# ================================================================ 5. Ba vi du sinh vien gia dinh
EX = {
    "SV-A (Minh)": dict(behavior=dict(raisedhands=8, VisITedResources=10, AnnouncementsView=12, Discussion=25),
                        risk=dict(admission_grade=121, prev_qual_grade=125, cu1_enrolled=6, cu1_approved=2, cu1_evaluations=8, cu1_grade=10.8,
                                  debtor=1, tuition_up_to_date=0, scholarship=0, displaced=0, mother_qual=1, father_qual=19)),
    "SV-B (Lan)": dict(behavior=dict(raisedhands=65, VisITedResources=85, AnnouncementsView=40, Discussion=22),
                       risk=dict(admission_grade=132, prev_qual_grade=138, cu1_enrolled=6, cu1_approved=0, cu1_evaluations=7, cu1_grade=0.0,
                                 debtor=0, tuition_up_to_date=1, scholarship=0, displaced=1, mother_qual=1, father_qual=1)),
    "SV-C (Huy)": dict(behavior=dict(raisedhands=80, VisITedResources=84, AnnouncementsView=72, Discussion=81),
                       risk=dict(admission_grade=135, prev_qual_grade=140, cu1_enrolled=6, cu1_approved=4, cu1_evaluations=8, cu1_grade=12.5,
                                 debtor=0, tuition_up_to_date=0, scholarship=0, displaced=1, mother_qual=19, father_qual=37)),
}
res = {}
for k, s in EX.items():
    d = decide(s); res[k] = dict(input=s, **{kk: vv for kk, vv in d.items() if kk != "features"})
    print(f"\n{k}: persona P{d['persona']+1} (margin {d['persona_margin']}), rủi ro R{d['risk_cluster']+1}/{d['risk_group']} "
          f"(margin {d['risk_margin']}), luật {d['rules']}, ưu tiên {d['priority_name']}\n  -> {d['cell'][0]}")
json.dump(res, open(OUT / "rq3_examples.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=float)

# ================================================================ 6. Hinh: ma tran
COLP = {1: "#d62828", 2: "#f77f00", 3: "#f4d35e", 4: "#2a9d8f"}
fig, ax = plt.subplots(figsize=(13, 5.6)); G = list(GROUPS)
for i in range(3):
    for j, g in enumerate(G):
        r = MAT[(MAT.rule_id == f"R-P{i+1}{g}")].iloc[0]
        ax.add_patch(plt.Rectangle((j, 2 - i), 1, 1, color=COLP[r.priority], alpha=.85, ec="white", lw=3))
        ax.text(j + .5, 2 - i + .70, r.rule_id, ha="center", fontsize=9, fontweight="bold", color="white" if r.priority in (1, 2) else "black")
        ax.text(j + .5, 2 - i + .47, r.pathway, ha="center", va="center", fontsize=8.2, wrap=True, color="white" if r.priority in (1, 2) else "black")
        ax.text(j + .5, 2 - i + .18, f"{r.priority_name} · ~{r.expected_share_if_independent*100:.1f}% SV*", ha="center", fontsize=7.5,
                color="white" if r.priority in (1, 2) else "black")
ax.set_xlim(0, 4); ax.set_ylim(0, 3)
ax.set_xticks([j + .5 for j in range(4)], [f"{GROUPS[g]}\n(RQ2: {', '.join('R'+str(c+1) for c in CLUSTERS_OF[g])}; bỏ học {risk_rate[g]*100:.0f}%)" for g in G], fontsize=8.5)
ax.set_yticks([2 - i + .5 for i in range(3)], [f"P{i+1} {PERSONA[i]}\n(RQ1: {p_L[i]:.0f}% L, {p_H[i]:.0f}% H)" for i in range(3)], fontsize=8.5)
ax.xaxis.tick_top(); ax.tick_params(length=0)
for s in ax.spines.values(): s.set_visible(False)
ax.set_title("Ma trận can thiệp Hành vi (RQ1) × Rủi ro (RQ2)", pad=40, fontsize=12, fontweight="bold")
fig.text(.01, .01, "* Tỷ lệ SV ước tính nếu hai trục độc lập (chỉ để ước lượng khối lượng công việc). Màu: đỏ = Khẩn cấp, cam = Cao, vàng = Theo dõi, xanh = Duy trì.", fontsize=7.5)
fig.tight_layout(); fig.savefig(OUT / "f01_rule_matrix.png", dpi=150); plt.close(fig)
print("\nDa luu:", OUT)
