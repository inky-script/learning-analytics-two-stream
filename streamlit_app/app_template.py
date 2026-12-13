"""
Radar Cảnh báo Học tập – Dashboard cho kiến trúc Learning Analytics hai luồng (OULAD).

Mọi phép phân loại dùng đúng tham số của mô hình đã huấn luyện trên 24.815 lượt đăng ký OULAD
(mốc cảnh báo: ngày 35 của học phần). Tệp này được sinh từ app_template.py bằng build_app.py.

  Luồng 1 – Behavior Persona (RQ1): log(1 + click) theo 4 nhóm hoạt động + số ngày hoạt động + click trước khai giảng,
            z-score THEO TỪNG LỚP HỌC PHẦN (ddof = 1) → centroid K-Means gần nhất.
  Luồng 2 – Risk Profile (RQ2): IMD, trình độ, số lần học lại, log(tín chỉ), ngày đăng ký sớm, điểm và tỷ lệ nộp
            bài đánh giá có hạn ≤ ngày 35, z-score toàn mẫu (ddof = 0) → centroid gần nhất.
  Tầng hợp nhất (RQ3): ô Persona × Risk → tỷ lệ rút khóa/trượt thực tế → mức ưu tiên → luật IF-THEN.

Trang: Tổng quan · Phân tích cá nhân · Danh sách cảnh báo cả lớp · Thư viện luật · Phương pháp và độ tin cậy.
Chạy:  pip install -r requirements.txt   rồi   streamlit run app.py
"""
import io
import math

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# =============================================================================
# 1. THAM SỐ MÔ HÌNH (xuất từ quá trình huấn luyện trên OULAD; KHÔNG chỉnh tay)
# =============================================================================
PARAMS = __PARAMS__

BF = PARAMS["behavior_features"]
BEHAVIOR_LABELS = {"content": "Click nội dung", "forum": "Click diễn đàn", "quiz": "Click quiz",
                   "homepage": "Click trang chủ", "active_days": "Số ngày hoạt động", "prestart_clicks": "Click trước khai giảng"}
LOG_FEATURES = {"content", "forum", "quiz", "homepage", "prestart_clicks"}

PERSONAS = [
    {"code": "B1", "name": "Disengaged Learners", "vi": "Rút lui sớm", "color": "#b42318",
     "desc": "Gần như vắng mặt trên LMS trong 5 tuần đầu: rất ít click, rất ít ngày hoạt động."},
    {"code": "B2", "name": "Intermittent Engagers", "vi": "Gắn kết ngắt quãng", "color": "#d97706",
     "desc": "Tương tác ở mức vừa nhưng không đều; học theo đợt, chủ yếu đọc nội dung."},
    {"code": "B3", "name": "Highly Engaged Learners", "vi": "Gắn kết cao", "color": "#2f855a",
     "desc": "Tương tác cao và đều đặn, mạnh ở diễn đàn, bắt đầu từ trước khai giảng."},
]
RISKS = [
    {"code": "R1", "name": "Early-Assessment Non-submitters", "vi": "Bỏ lỡ đánh giá sớm", "desc": "Không nộp (hoặc gần như không nộp) bài đánh giá đầu tiên."},
    {"code": "R2", "name": "Course Repeaters", "vi": "Học lại", "desc": "Đang học lại học phần, đăng ký nhiều tín chỉ."},
    {"code": "R3", "name": "Early Planners", "vi": "Đăng ký sớm, chủ động", "desc": "Đăng ký rất sớm trước khai giảng, nộp bài đầy đủ."},
    {"code": "R4", "name": "Socio-economically Disadvantaged", "vi": "Bất lợi KT–XH", "desc": "Khu vực sống thiếu thốn, trình độ đầu vào thấp hơn."},
    {"code": "R5", "name": "Socio-economically Advantaged", "vi": "Thuận lợi KT–XH", "desc": "Khu vực thuận lợi, trình độ đầu vào và điểm bài sớm cao."},
]
STYLES = [("Social Learner", "Học qua thảo luận"), ("Self-tester", "Tự kiểm tra bằng quiz"), ("Content Consumer", "Chủ yếu đọc nội dung")]
PRIORITY = {1: ("Khẩn cấp", "Liên hệ trong 48 giờ", "#b42318", "ĐỎ"), 2: ("Cao", "Liên hệ trong 7 ngày", "#dd6b20", "CAM"),
            3: ("Theo dõi", "Rà soát sau 2 tuần", "#c99a06", "VÀNG"), 4: ("Duy trì", "Không cần cảnh báo", "#2f855a", "XANH")}
OUTC_VI = {"Distinction": "Xuất sắc", "Pass": "Đạt", "Fail": "Trượt", "Withdrawn": "Rút khóa"}
OUTC_COLOR = {"Distinction": "#1f6f50", "Pass": "#7fb89a", "Fail": "#e8a33d", "Withdrawn": "#b42318"}
EDU = ["Không có bằng cấp", "Dưới A Level", "A Level hoặc tương đương", "Bằng đại học", "Sau đại học"]

SPECIFIC_RULES = {
    (0, 0): "Cố vấn/tutor gọi điện trong 48 giờ để xác minh lý do vắng mặt; gia hạn bài đánh giá đầu tiên có điều kiện; "
            "lập kế hoạch tái kết nối 2 tuần bằng các bài học ngắn 5–7 phút với mục tiêu nhỏ mỗi tuần.",
    (1, 0): "Gửi lịch nộp bài trực quan kèm bài mẫu; mời tham gia phiên hỗ trợ kỹ năng làm bài; tutor liên hệ trong 7 ngày.",
    (0, 4): "Rủi ro do HÀNH VI dẫn dắt, không do hoàn cảnh: gửi nhắc nhở cá nhân hóa (mục tiêu tuần, tiến độ so với lớp), "
            "mời vào nhóm học; tự động nâng thẻ đỏ nếu sau 2 tuần không cải thiện.",
    (2, 0): "Sinh viên chủ động nhưng hụt bài đánh giá: kiểm tra rào cản kỹ thuật, thời gian; hỗ trợ gia hạn và kỹ năng làm bài "
            "thay vì nhắc \"học thêm\".",
    (1, 3): "Kết nối quỹ hỗ trợ, mượn thiết bị và lịch học linh hoạt; xây dựng lịch học tuần có cấu trúc; theo dõi tương tác hằng tuần.",
    (1, 1): "Kế hoạch học lại: chẩn đoán phần kiến thức đã trượt lần trước; cân nhắc giảm tín chỉ; ghép mentor đã qua học phần.",
    (2, 4): "Lộ trình mở rộng: học liệu nâng cao, mời làm peer-mentor cho nhóm rút lui sớm.",
}
RISK_ACTIONS = [
    {"sv": "Xem lại hạn nộp và bài mẫu cho bài đánh giá tiếp theo.", "gv": "Danh sách SV chưa nộp bài đầu tiên, cần xác minh lý do.", "cv": "Gọi điện xác minh lý do không nộp; xem xét gia hạn có điều kiện."},
    {"sv": "Ôn lại phần kiến thức đã trượt ở lần học trước.", "gv": "Chẩn đoán lỗ hổng từ lần học trước.", "cv": "Ghép mentor đã qua học phần; rà soát số tín chỉ đăng ký."},
    {"sv": "Giữ nhịp với kế hoạch học đã lập.", "gv": "Không cần hành động riêng.", "cv": "Không cần hành động riêng."},
    {"sv": "Tham khảo quỹ hỗ trợ, mượn thiết bị và lịch học linh hoạt.", "gv": "Cho phép hạn nộp linh hoạt khi có lý do hoàn cảnh.", "cv": "Kết nối dịch vụ hỗ trợ sinh viên; gắn nhãn hoàn cảnh."},
    {"sv": "Không cần hỗ trợ hoàn cảnh.", "gv": "Không cần hành động riêng.", "cv": "Không cần hành động riêng."},
]
PERSONA_ACTIONS = [
    {"sv": "Lộ trình tái kết nối: bài học ngắn 5–7 phút, một mục tiêu nhỏ mỗi tuần, nhắc nhở cá nhân.", "gv": "Gửi tin nhắn cá nhân, mời vào nhóm học.", "cv": "Theo dõi số ngày hoạt động hằng tuần."},
    {"sv": "Ổn định nhịp học: lịch học tuần cố định, nhắc trước hạn 3 ngày.", "gv": "Giao nhiệm vụ nhỏ có hạn rõ ràng.", "cv": "Rà soát lại sau 2 tuần."},
    {"sv": "Lộ trình mở rộng: học liệu nâng cao, mời làm peer-mentor.", "gv": "Đề cử điều phối thảo luận.", "cv": "Không cần hành động riêng."},
]
STYLE_ACTIONS = ["Yêu cầu trích dẫn học liệu trong bài đăng diễn đàn để neo thảo luận vào nội dung.",
                 "Bổ sung câu hỏi thảo luận gắn với kết quả quiz để chuyển từ tự kiểm tra sang đồng kiến tạo.",
                 "Bổ sung quiz tự kiểm tra ngắn sau mỗi chủ đề để chuyển từ tiếp nhận sang tự kiểm tra."]


def th(n):
    """Dấu chấm phân cách hàng nghìn (kiểu Việt Nam), chỉ áp cho con số."""
    return f"{int(n):,}".replace(",", ".")


def vn(x, k=2):
    return f"{x:.{k}f}".replace(".", ",")


def pct(x, k=1):
    return f"{x * 100:.{k}f}%".replace(".", ",")


# =============================================================================
# 2. BACKEND: CHUẨN HÓA, PHÂN LOẠI, LUẬT (giống hệt quá trình train)
# =============================================================================
def standardize_behavior(raw: dict, class_code: str) -> np.ndarray:
    stats = PARAMS["class_stats"][class_code]
    z = []
    for j, f in enumerate(BF):
        x = math.log1p(raw[f]) if f in LOG_FEATURES else float(raw[f])
        sd = stats["std"][j]
        z.append(0.0 if sd == 0 else (x - stats["mean"][j]) / sd)
    return np.array(z)


def standardize_risk(raw: dict) -> np.ndarray:
    x = np.array([raw[f] for f in PARAMS["risk_features"]], dtype=float)
    return (x - np.array(PARAMS["risk_mean"])) / np.array(PARAMS["risk_std"])


def nearest_centroid(z: np.ndarray, centroids) -> dict:
    d = np.linalg.norm(np.array(centroids) - z, axis=1)
    order = np.argsort(d)
    return {"index": int(order[0]), "second": int(order[1]), "distances": d, "margin": float(1 - d[order[0]] / d[order[1]])}


def level_of(rate: float) -> int:
    return 1 if rate >= .6 else 2 if rate >= .45 else 3 if rate >= .3 else 4


def style_of(raw: dict):
    total = sum(raw[f] for f in ("content", "forum", "quiz", "homepage"))
    if total < 30:
        return None
    share = np.array([raw["content"], raw["forum"], raw["quiz"], raw["homepage"]]) / total
    return int(np.argmin(np.linalg.norm(np.array(PARAMS["style_shares"]) - share, axis=1)))


def phi(z):
    return 50 * (1 + math.erf(z / math.sqrt(2)))


def risk_vector(imd, edu_idx, prev, credits, reg, sub_rate, score):
    return {"imd": imd, "education": edu_idx, "prev_attempts": min(prev, 3), "credits_log": math.log(max(credits, 1)),
            "reg_lead_days": min(max(reg, 0), 200), "early_score": score, "early_submit_rate": sub_rate}


def classify(behavior_raw: dict, risk_raw: dict, class_code: str) -> dict:
    zb, zr = standardize_behavior(behavior_raw, class_code), standardize_risk(risk_raw)
    p, r = nearest_centroid(zb, PARAMS["behavior_centroids_z"]), nearest_centroid(zr, PARAMS["risk_centroids_z"])
    rate = PARAMS["cell_at_risk"][p["index"]][r["index"]]
    lv = level_of(rate)
    # Nguyên tắc thận trọng: hồ sơ rủi ro sát ranh giới với ô nguy cơ cao hơn -> nâng một bậc
    escalated = r["margin"] < .2 and level_of(PARAMS["cell_at_risk"][p["index"]][r["second"]]) < lv
    if escalated:
        lv -= 1
    return {"zb": zb, "zr": zr, "persona": p, "risk": r, "rate": rate, "n": PARAMS["cell_n"][p["index"]][r["index"]],
            "level": lv, "escalated": escalated, "style": style_of(behavior_raw)}


def rule_then(pi, ri):
    return SPECIFIC_RULES.get((pi, ri), f"{PERSONA_ACTIONS[pi]['sv']} {RISK_ACTIONS[ri]['cv']}")


def role_actions(pi, ri, level, role):
    items = [PERSONA_ACTIONS[pi][role], RISK_ACTIONS[ri][role]]
    if role == "cv" and level <= 3:
        items.insert(0, {1: "Thẻ ĐỎ: liên hệ trong 48 giờ.", 2: "Thẻ CAM: liên hệ trong 7 ngày.",
                         3: "Thẻ VÀNG: rà soát sau 2 tuần, tự nâng ĐỎ nếu không cải thiện."}[level])
    return [t for t in items if not t.startswith("Không cần")] or ["Không cần hành động riêng."]


def badge(level):
    name, sla, color, card = PRIORITY[level]
    return (f"<span style='background:{color};color:white;padding:3px 10px;border-radius:12px;font-weight:600;"
            f"font-size:0.9rem'>Thẻ {card} · {name}</span>")


# =============================================================================
# 3. GIAO DIỆN CHUNG
# =============================================================================
st.set_page_config(page_title="Radar Cảnh báo Học tập", page_icon="📡", layout="wide")
st.markdown("""<style>
div[data-testid="stMetricValue"] {font-size: 1.6rem;}
.small-note {color: #5b6474; font-size: 0.85rem;}
</style>""", unsafe_allow_html=True)

CLASSES = sorted(PARAMS["class_stats"])
OV = PARAMS["overview"]; M = PARAMS["methods"]
PAGES = ["Tổng quan", "Phân tích cá nhân", "Danh sách cảnh báo cả lớp", "Thư viện luật", "Phương pháp và độ tin cậy"]
with st.sidebar:
    st.title("📡 Radar Cảnh báo")
    page = st.radio("Trang", PAGES, label_visibility="collapsed")
    st.divider()
    st.caption(f"Mô hình huấn luyện trên **{th(PARAMS['n_train'])}** lượt đăng ký OULAD ({M['n_pres']} lớp học phần). "
               "Dữ liệu đầu vào là 5 tuần đầu của học phần (đến ngày 35).")
    st.caption("Tỷ lệ trong Dashboard là tần suất quan sát trong dữ liệu huấn luyện, dùng để **phân tầng ưu tiên**, "
               "không phải chẩn đoán cá nhân. Mô hình không dùng giới tính, tuổi, khuyết tật hay vùng.")


def cell_heatmap(cell_n, cell_bad, highlight=None, title="", height=380):
    n = np.array(cell_n, float); bad = np.array(cell_bad, float)
    rate = np.divide(bad, n, out=np.full_like(n, np.nan), where=n > 0) * 100
    text = [[(f"{rate[i][j]:.0f}%<br>n={th(n[i][j])}" if n[i][j] > 0 else "–") for j in range(5)] for i in range(3)]
    fig = go.Figure(go.Heatmap(z=rate, x=[f"{r['code']}<br>{r['vi']}" for r in RISKS], y=[f"{p['code']} {p['vi']}" for p in PERSONAS],
                               text=text, texttemplate="%{text}", colorscale="Reds", zmin=0, zmax=100,
                               colorbar=dict(title="% rút/trượt", thickness=12), hovertemplate="%{y} × %{x}<br>%{text}<extra></extra>"))
    if highlight:
        pi, ri = highlight
        fig.add_shape(type="rect", x0=ri - .5, x1=ri + .5, y0=pi - .5, y1=pi + .5, line=dict(color="#172235", width=4))
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=40 if title else 10, b=10), yaxis=dict(autorange="reversed"), xaxis=dict(tickangle=0, tickfont=dict(size=10)), title=title)
    return fig


def outcome_bars(rows, labels, title):
    rows = np.array(rows, float); tot = rows.sum(1, keepdims=True); share = np.divide(rows, tot, out=np.zeros_like(rows), where=tot > 0) * 100
    fig = go.Figure()
    for k, o in enumerate(OV["outcome_names"]):
        fig.add_trace(go.Bar(y=labels, x=share[:, k], name=OUTC_VI[o], orientation="h", marker_color=OUTC_COLOR[o],
                             text=[f"{v:.0f}%" if v >= 6 else "" for v in share[:, k]], textposition="inside",
                             hovertemplate="%{y}: %{x:.1f}%<extra>" + OUTC_VI[o] + "</extra>"))
    fig.update_layout(barmode="stack", height=60 + 52 * len(labels), title=title, xaxis=dict(range=[0, 100], ticksuffix="%"),
                      yaxis=dict(autorange="reversed"), margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.15))
    return fig


# =============================================================================
# 4. TRANG: TỔNG QUAN
# =============================================================================
def page_overview():
    st.header("Tổng quan toàn trường")
    st.caption("Phân bố persona, hồ sơ rủi ro và kết cục học tập thực tế của dữ liệu huấn luyện. Chọn phạm vi để xem theo học phần hoặc lớp.")
    c1, c2 = st.columns([1, 2])
    scope = c1.selectbox("Phạm vi", ["Toàn bộ", "Theo học phần", "Theo lớp học phần"])
    if scope == "Theo học phần":
        key = c2.selectbox("Học phần", sorted(OV["module"])); S = OV["module"][key]; label = f"học phần {key}"
    elif scope == "Theo lớp học phần":
        key = c2.selectbox("Lớp học phần", sorted(OV["pres"])); S = OV["pres"][key]; label = f"lớp {key}"
    else:
        S = OV["all"]; label = "toàn bộ dữ liệu"
    n = np.array(S["cell_n"]); bad = np.array(S["cell_bad"]); glob = np.array(PARAMS["cell_at_risk"])
    red = glob >= .6; orange = (glob >= .45) & ~red
    fl_n, fl_bad = int(n[red].sum()), int(bad[red].sum())
    k = st.columns(4)
    k[0].metric("Lượt đăng ký", th(S["n"]))
    k[1].metric("Rút khóa hoặc trượt", pct(S["at_risk"] / S["n"]), help="Kết cục cuối học phần: Withdrawn hoặc Fail.")
    k[2].metric("Thẻ ĐỎ (ô rủi ro ≥ 60%)", f"{th(fl_n)} ({pct(fl_n / S['n'])})", help="Số lượt rơi vào các ô có tỷ lệ rút/trượt toàn trường ≥ 60%.")
    k[3].metric("Độ chính xác của thẻ ĐỎ", pct(fl_bad / fl_n) if fl_n else "–",
                help="Trong các lượt bị gắn thẻ ĐỎ, tỷ lệ thực sự rút khóa hoặc trượt.")
    st.caption(f"Thẻ ĐỎ bao phủ {pct(fl_bad / max(S['at_risk'], 1))} tổng số ca rút/trượt của {label}; "
               f"thẻ CAM (45–60%) thêm {th(n[orange].sum())} lượt.")

    left, right = st.columns([3, 2])
    with left:
        st.plotly_chart(cell_heatmap(n, bad, title=f"Ma trận Persona × Hồ sơ rủi ro – {label}", height=400), width="stretch")
    with right:
        tot = np.array(S["outcomes"])
        fig = go.Figure(go.Pie(labels=[OUTC_VI[o] for o in OV["outcome_names"]], values=tot, hole=.55, sort=False,
                               marker=dict(colors=[OUTC_COLOR[o] for o in OV["outcome_names"]]), textinfo="percent"))
        fig.update_layout(height=400, title="Kết cục cuối học phần", margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.05))
        st.plotly_chart(fig, width="stretch")
    a, b = st.columns(2)
    a.plotly_chart(outcome_bars(S["persona_outcomes"], [f"{p['code']} {p['vi']}" for p in PERSONAS], "Kết cục theo persona hành vi"), width="stretch")
    b.plotly_chart(outcome_bars(S["risk_outcomes"], [f"{r['code']} {r['vi']}" for r in RISKS], "Kết cục theo hồ sơ rủi ro"), width="stretch")

    if scope == "Toàn bộ":
        st.subheader("So sánh các lớp học phần")
        rows = []
        for p, s in sorted(OV["pres"].items()):
            nn = np.array(s["cell_n"]); bb = np.array(s["cell_bad"])
            rows.append({"Lớp học phần": p, "Lượt đăng ký": s["n"], "% rút/trượt": s["at_risk"] / s["n"] * 100,
                         "% B1 Rút lui sớm": nn[0].sum() / s["n"] * 100, "% R1 Bỏ lỡ đánh giá": nn[:, 0].sum() / s["n"] * 100,
                         "% thẻ ĐỎ": nn[red].sum() / s["n"] * 100})
        df = pd.DataFrame(rows)
        st.dataframe(df, hide_index=True, width="stretch", column_config={
            "% rút/trượt": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=100),
            "% B1 Rút lui sớm": st.column_config.NumberColumn(format="%.1f%%"), "% R1 Bỏ lỡ đánh giá": st.column_config.NumberColumn(format="%.1f%%"),
            "% thẻ ĐỎ": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=100)})
        st.caption("Lớp có tỷ lệ B1 hoặc R1 cao là tín hiệu về thiết kế học phần (nhịp giao bài, học liệu), không chỉ về từng cá nhân.")


# =============================================================================
# 5. TRANG: PHÂN TÍCH CÁ NHÂN
# =============================================================================
PRESETS = {
    "Tự nhập": None,
    "An – rút lui, bỏ bài sớm": {"mult": .05, "days": 2, "pre": 0, "imd": 2, "edu": 1, "prev": 0, "cred": 60, "reg": 30, "sub": 0, "score": 0},
    "Bình – thuận lợi nhưng vắng mặt": {"mult": .1, "days": 2, "pre": 0, "imd": 8, "edu": 3, "prev": 0, "cred": 60, "reg": 40, "sub": 100, "score": 80},
    "Chi – chăm nhưng hụt bài": {"mult": 2.2, "days": 26, "pre": 2.5, "imd": 5, "edu": 2, "prev": 0, "cred": 60, "reg": 120, "sub": 0, "score": 0},
    "Dũng – ổn định": {"mult": 1.6, "days": 22, "pre": 1.5, "imd": 6, "edu": 2, "prev": 0, "cred": 60, "reg": 60, "sub": 100, "score": 78},
    "Em – học lại, khó khăn": {"mult": .7, "days": 9, "pre": .3, "imd": 1, "edu": 1, "prev": 1, "cred": 120, "reg": 20, "sub": 50, "score": 40},
}
DEFAULTS = {"cls": "BBB 2014J" if "BBB 2014J" in CLASSES else CLASSES[0], "preset": "Tự nhập", "content": 80, "forum": 50, "quiz": 5,
            "homepage": 45, "active_days": 13, "prestart_clicks": 30, "imd": 4, "edu": EDU[2], "prev": 0, "cred": 60, "reg": 54, "sub": 100, "score": 75}
# Gán lại mỗi lần chạy để Streamlit không xóa trạng thái widget khi người dùng chuyển sang trang khác
for _k, _v in DEFAULTS.items():
    st.session_state[_k] = st.session_state.get(_k, _v)


def apply_preset():
    pr = PRESETS[st.session_state.preset]
    if pr is None:
        return
    med = dict(zip(BF, PARAMS["class_stats"][st.session_state.cls]["median_raw"]))
    for f in ("content", "forum", "quiz", "homepage"):
        st.session_state[f] = int(min(1500, round(med[f] * pr["mult"])))
    st.session_state.active_days = pr["days"]
    st.session_state.prestart_clicks = int(min(800, round(med["prestart_clicks"] * pr["pre"])))
    for k, v in (("imd", pr["imd"]), ("edu", EDU[pr["edu"]]), ("prev", pr["prev"]), ("cred", pr["cred"]), ("reg", pr["reg"]), ("sub", pr["sub"]), ("score", pr["score"])):
        st.session_state[k] = v


def what_if(behavior, rv, cls, base_res):
    """Các kịch bản cải thiện: thay đổi một nhóm hành vi → ô ma trận mới và mức ưu tiên mới."""
    med = dict(zip(BF, PARAMS["class_stats"][cls]["median_raw"]))
    out = []
    if rv["early_submit_rate"] < 1:
        r2 = dict(rv, early_submit_rate=1.0, early_score=max(rv["early_score"], 65.0))
        out.append(("Nộp đủ các bài đánh giá sớm (điểm TB ≥ 65)", behavior, r2))
    if behavior["active_days"] < med["active_days"] or sum(behavior[f] for f in ("content", "forum", "quiz", "homepage")) < sum(med[f] for f in ("content", "forum", "quiz", "homepage")):
        b2 = {f: max(behavior[f], med[f]) for f in BF}
        out.append(("Học đều như trung vị lớp (số ngày hoạt động, số click)", b2, rv))
        r3 = dict(rv, early_submit_rate=1.0, early_score=max(rv["early_score"], 65.0))
        if rv["early_submit_rate"] < 1:
            out.append(("Kết hợp cả hai thay đổi trên", b2, r3))
    rows = []
    for name, b, r in out:
        x = classify(b, r, cls)
        rows.append({"Kịch bản": name, "Ô mới": f"{PERSONAS[x['persona']['index']]['code']} × {RISKS[x['risk']['index']]['code']}",
                     "Rủi ro quan sát": x["rate"] * 100, "Thay đổi": (x["rate"] - base_res["rate"]) * 100, "Mức ưu tiên": PRIORITY[x["level"]][0]})
    return pd.DataFrame(rows)


# ---------- Lộ trình 4 tuần (tuần 6–9 của học phần, ngay sau mốc cảnh báo ngày 35)
# Chủ đề và nhiệm vụ theo persona (luồng hành vi quyết định HÌNH THỨC hỗ trợ)
ROADMAP_PERSONA = [
    [("Kết nối lại", ["Gặp cố vấn học tập 15 phút (trực tiếp hoặc trực tuyến) để tìm lý do vắng mặt và đặt một mục tiêu nhỏ.",
                      "Học 3 buổi ngắn 20 phút; mỗi buổi xem lại một bài giảng của tuần 1–5."]),
     ("Lấy lại nhịp", ["Đặt lịch học cố định cùng giờ trong ngày; bật nhắc nhở trên điện thoại.",
                       "Hoàn thành học liệu của tuần hiện tại trước khi quay lại phần còn thiếu."]),
     ("Bắt kịp nội dung", ["Tham gia một nhóm học hoặc buổi hỏi đáp của lớp.", "Làm một bài tự kiểm tra ngắn sau mỗi chủ đề để biết mình hổng ở đâu."]),
     ("Củng cố và đánh giá lại", ["Tự đánh giá tiến độ so với mục tiêu tuần 1.", "Cố vấn chạy lại phân loại trên Dashboard với dữ liệu mới."])],
    [("Lập lịch học cố định", ["Chia việc học thành 4–5 buổi trong tuần thay vì dồn một lúc.", "Ghi hạn nộp của 4 tuần tới vào lịch, đặt nhắc trước 3 ngày."]),
     ("Giữ nhịp đều", ["Không để quá 2 ngày liên tiếp không vào LMS.", "Mỗi buổi kết thúc bằng 3 câu tóm tắt điều đã học."]),
     ("Học chủ động", ["Đăng ít nhất một câu hỏi hoặc câu trả lời trên diễn đàn.", "Làm quiz của chủ đề ngay sau khi học xong nội dung."]),
     ("Tự đánh giá", ["So số ngày hoạt động thực tế với mục tiêu; điều chỉnh lịch cho phần còn lại của học phần.",
                      "Giảng viên rà soát; nếu không cải thiện thì chuyển cố vấn."])],
    [("Mở rộng", ["Đọc thêm một học liệu nâng cao cho mỗi chủ đề.", "Duy trì nhịp học hiện tại."]),
     ("Đào sâu", ["Trả lời câu hỏi của bạn khác trên diễn đàn, có dẫn học liệu.", "Tự đặt câu hỏi vận dụng cho chủ đề đang học."]),
     ("Hỗ trợ bạn học", ["Nhận vai trò peer-mentor cho một nhóm nhỏ (nếu đồng ý).", "Chia sẻ ghi chú hoặc sơ đồ tóm tắt với lớp."]),
     ("Tổng kết", ["Tự đánh giá mục tiêu học phần; đề xuất chủ đề tìm hiểu thêm.", "Tiếp tục theo dõi định kỳ trên Dashboard."])],
]
# Bổ sung theo hồ sơ rủi ro (luồng rủi ro quyết định MỨC KHẨN và các việc bắt buộc)
ROADMAP_RISK = [
    {0: "Hoàn thành bài đánh giá còn thiếu (xin gia hạn có điều kiện nếu cần); xem bài mẫu và tiêu chí chấm.",
     1: "Nộp bài đánh giá tiếp theo sớm ít nhất 2 ngày so với hạn.", 2: "Tham gia một buổi hỗ trợ kỹ năng làm bài."},
    {0: "Cùng giảng viên xác định phần kiến thức đã trượt ở lần học trước.", 1: "Gặp mentor đã qua học phần.",
     2: "Ôn lại chủ đề yếu bằng bài tập có lời giải."},
    {},
    {0: "Liên hệ phòng công tác sinh viên về quỹ hỗ trợ, mượn thiết bị và lịch học linh hoạt.",
     2: "Cố vấn hỏi lại tình hình hoàn cảnh và mức độ phù hợp của lịch học."},
    {},
]


def roadmap(behavior, rv, cls, res):
    """Lộ trình 4 tuần: mục tiêu số ngày hoạt động và số click mỗi tuần tăng dần từ nhịp hiện tại tới trung vị lớp,
    nhiệm vụ theo persona + hồ sơ rủi ro + phong cách học, điểm kiểm tra và quy tắc leo thang."""
    med = dict(zip(BF, PARAMS["class_stats"][cls]["median_raw"]))
    pi, ri = res["persona"]["index"], res["risk"]["index"]
    grp = ("content", "forum", "quiz", "homepage")
    cur_d, med_d = behavior["active_days"] / 5, med["active_days"] / 5          # dữ liệu gốc là 5 tuần (ngày 0–35)
    cur_c, med_c = sum(behavior[g] for g in grp) / 5, sum(med[g] for g in grp) / 5
    goal_d, goal_c = max(cur_d, med_d), max(cur_c, med_c)
    weeks = []
    for w in range(4):
        frac = (w + 1) / 4
        theme, tasks = ROADMAP_PERSONA[pi][w]
        tasks = list(tasks)
        if pi == 2 and res["level"] <= 2:   # chăm nhưng đang rủi ro cao: ưu tiên xử lý rủi ro, chưa giao vai trò hỗ trợ bạn khác
            theme = ["Xử lý bài còn thiếu", "Giữ nhịp nộp bài", "Vững vàng", "Tổng kết"][w]
            tasks = [t for t in tasks if not any(k in t for k in ("peer-mentor", "Chia sẻ ghi chú", "nâng cao"))]
            if w == 2:
                tasks.append("Lập kế hoạch cho các bài đánh giá còn lại của học phần.")
        if w in ROADMAP_RISK[ri]:
            tasks.insert(0, ROADMAP_RISK[ri][w])
        if w == 2 and res["style"] is not None:
            tasks.append(STYLE_ACTIONS[res["style"]])
        days = min(7, math.ceil(cur_d + (goal_d - cur_d) * frac))
        clicks = int(round(cur_c + (goal_c - cur_c) * frac, -1))
        if w == 1:
            check = (f"Cuối tuần 7: nếu chưa đạt {days} ngày hoạt động/tuần" + (" hoặc chưa nộp bài còn thiếu" if ri == 0 else "")
                     + (" → nâng lên thẻ ĐỎ, cố vấn gọi điện trong 48 giờ." if res["level"] > 1 else " → cố vấn gọi lại và cùng sinh viên điều chỉnh mục tiêu."))
        elif w == 3:
            check = "Cuối tuần 9: chạy lại phân loại trên Dashboard; nếu vẫn ở mức Khẩn cấp hoặc Cao thì chuyển hồ sơ cho phòng công tác sinh viên."
        else:
            check = {1: "Cố vấn liên hệ trong 48 giờ.", 2: "Giảng viên hoặc cố vấn nhắn tin trong 7 ngày.",
                     3: "Giảng viên xem nhanh số ngày hoạt động.", 4: "Không cần kiểm tra riêng."}[res["level"]] if w == 0 else "Sinh viên tự kiểm tra trên LMS."
        weeks.append({"week": 6 + w, "theme": theme, "days": days, "clicks": clicks, "tasks": tasks, "check": check})
    # Nếu hoàn thành lộ trình: hành vi đạt trung vị lớp, nộp đủ bài -> rơi vào ô nào
    b_goal = {f: max(behavior[f], med[f]) for f in BF}
    r_goal = dict(rv, early_submit_rate=1.0, early_score=max(rv["early_score"], 65.0)) if rv["early_submit_rate"] < 1 else rv
    after = classify(b_goal, r_goal, cls)
    return {"weeks": weeks, "cur_d": cur_d, "med_d": med_d, "cur_c": cur_c, "med_c": med_c, "after": after}


ICON = [("gia hạn", "📝"), ("bài đánh giá", "📝"), ("nộp", "📝"), ("cố vấn", "🤝"), ("mentor", "🤝"), ("nhóm học", "👥"), ("peer", "👥"),
        ("diễn đàn", "💬"), ("thảo luận", "💬"), ("quiz", "✅"), ("tự kiểm tra", "✅"), ("quỹ", "🏠"), ("thiết bị", "🏠"), ("lịch", "📅"),
        ("nhắc", "📅"), ("đánh giá lại", "📊"), ("tự đánh giá", "📊"), ("phân loại", "📊")]


def icon_of(task):
    t = task.lower()
    return next((ic for k, ic in ICON if k in t), "📚")


def show_roadmap(rm, res):
    a = rm["after"]
    cur_c, aft_c = PRIORITY[res["level"]][2], PRIORITY[a["level"]][2]
    pc = lambda r: f"{PERSONAS[r['persona']['index']]['code']} × {RISKS[r['risk']['index']]['code']}"
    # ---- Dải hành trình: hiện tại -> 4 tuần -> mục tiêu
    node = ("<div style='flex:1;min-width:0;border-radius:10px;padding:10px 8px;text-align:center;"
            "background:{bg};border:2px solid {bd};color:{fg}'>{body}</div>")
    arrow = "<div style='align-self:center;font-size:1.3rem;opacity:.6;padding:0 2px'>➜</div>"
    parts = [node.format(bg=cur_c, bd=cur_c, fg="white", body=f"<div style='font-size:.75rem;opacity:.9'>HIỆN TẠI · tuần 1–5</div>"
                         f"<div style='font-size:1.5rem;font-weight:700'>{pct(res['rate'], 0)}</div><div style='font-size:.8rem'>{pc(res)} · {PRIORITY[res['level']][0]}</div>")]
    for k, w in enumerate(rm["weeks"]):
        fill = int(w["days"] / 7 * 100)
        parts.append(node.format(bg="rgba(128,128,128,0.10)", bd="rgba(128,128,128,0.35)", fg="inherit",
                                 body=f"<div style='font-size:.75rem;opacity:.7'>TUẦN {w['week']}</div><div style='font-weight:600;font-size:.9rem;min-height:2.4em'>{w['theme']}</div>"
                                      f"<div style='height:6px;background:rgba(128,128,128,.25);border-radius:3px;margin:6px 4px'>"
                                      f"<div style='height:6px;width:{fill}%;background:#2f5d8a;border-radius:3px'></div></div>"
                                      f"<div style='font-size:.8rem'>🎯 {w['days']}/7 ngày học</div>"))
    parts.append(node.format(bg=aft_c, bd=aft_c, fg="white", body=f"<div style='font-size:.75rem;opacity:.9'>MỤC TIÊU · sau tuần 9</div>"
                             f"<div style='font-size:1.5rem;font-weight:700'>{pct(a['rate'], 0)}</div><div style='font-size:.8rem'>{pc(a)} · {PRIORITY[a['level']][0]}</div>"))
    st.markdown("<div style='display:flex;gap:4px;align-items:stretch;margin:4px 0 12px 0'>" + arrow.join(parts) + "</div>", unsafe_allow_html=True)
    drop = (res["rate"] - a["rate"]) * 100
    if drop >= 1:
        st.success(f"Nếu hoàn thành lộ trình, sinh viên chuyển sang nhóm có rủi ro quan sát **{pct(a['rate'], 0)}**, thấp hơn **{drop:.0f} điểm** so với hiện tại.")
    else:
        st.info("Hành vi học tập của sinh viên đã ở mức của lớp; rủi ro chủ yếu đến từ hồ sơ học thuật – hoàn cảnh, "
                "nên lộ trình tập trung vào các việc hỗ trợ đi kèm thay vì tăng thời gian học.")
    # ---- Chi tiết từng tuần
    grid = st.columns(2) + st.columns(2)   # lưới 2×2 cho dễ đọc
    for col, w in zip(grid, rm["weeks"]):
        with col.container(border=True):
            st.markdown(f"##### Tuần {w['week']} · {w['theme']}")
            st.progress(min(w["days"] / 7, 1.0), text=f"{w['days']} ngày học/tuần · ~{th(w['clicks'])} lượt truy cập")
            st.markdown("\n".join(f"{icon_of(t)} {t}  " for t in w["tasks"]))
            st.caption(f"🔎 **Kiểm tra:** {w['check']}")
    # ---- Biểu đồ mục tiêu
    fig = go.Figure()
    wk = ["Tuần 1–5<br>(hiện tại)"] + [f"Tuần {w['week']}" for w in rm["weeks"]]
    fig.add_trace(go.Bar(x=wk, y=[round(rm["cur_d"], 1)] + [w["days"] for w in rm["weeks"]], name="Ngày học/tuần",
                         marker_color=["#c2620f"] + ["#2f5d8a"] * 4, text=[vn(rm["cur_d"], 1)] + [str(w["days"]) for w in rm["weeks"]], textposition="outside"))
    fig.add_hline(y=rm["med_d"], line_dash="dash", line_color="#8a94a6", annotation_text=f"Trung vị lớp: {vn(rm['med_d'], 1)} ngày/tuần", annotation_position="top left")
    fig.update_layout(height=290, margin=dict(l=10, r=10, t=40, b=10), yaxis=dict(title="Ngày học/tuần", range=[0, 7.8]), showlegend=False,
                      title="Nhịp học: hiện tại và mục tiêu từng tuần")
    st.plotly_chart(fig, width="stretch")
    st.caption("🎯 mục tiêu tăng dần từ nhịp hiện tại tới trung vị của lớp · 📝 bài đánh giá · 🤝 gặp cố vấn/mentor · 👥 học nhóm · 💬 diễn đàn · "
               "✅ tự kiểm tra · 🏠 hỗ trợ hoàn cảnh · 📅 lịch học · 📊 đánh giá lại. Tỷ lệ \"mục tiêu\" là tỷ lệ quan sát của nhóm sinh viên có hành vi tương ứng, "
               "dùng để tạo động lực, không phải cam kết nhân quả.")


def roadmap_text(rm):
    lines = ["Lộ trình 4 tuần (tuần 6–9):"]
    for w in rm["weeks"]:
        lines.append(f"  Tuần {w['week']} – {w['theme']} (mục tiêu {w['days']} ngày học/tuần, ~{w['clicks']} lượt truy cập)")
        lines += [f"    - {t}" for t in w["tasks"]] + [f"    Kiểm tra: {w['check']}"]
    a = rm["after"]
    lines.append(f"  Nếu hoàn thành: rủi ro quan sát còn {a['rate'] * 100:.0f}% ({PRIORITY[a['level']][0]}).")
    return lines


def page_individual():
    st.header("Phân tích cá nhân")
    st.caption("Nhập dữ liệu 5 tuần đầu của một sinh viên, hoặc chọn hồ sơ mẫu. Kết quả cập nhật ngay khi kéo thanh trượt.")
    inp, outp = st.columns([1, 2.2], gap="large")
    with inp:
        st.selectbox("Lớp học phần (để chuẩn hóa hành vi)", CLASSES, key="cls", on_change=apply_preset)
        st.selectbox("Hồ sơ mẫu", list(PRESETS), key="preset", on_change=apply_preset)
        with st.expander("Luồng 1 · Hành vi trên LMS (ngày 0–35)", expanded=True):
            behavior = {
                "content": st.slider("Click vào nội dung, tài liệu", 0, 1500, key="content"),
                "forum": st.slider("Click vào diễn đàn, thảo luận", 0, 1500, key="forum"),
                "quiz": st.slider("Click vào quiz, bài tự kiểm tra", 0, 800, key="quiz"),
                "homepage": st.slider("Click vào trang chủ học phần", 0, 600, key="homepage"),
                "active_days": st.slider("Số ngày có hoạt động (0–36)", 0, 36, key="active_days"),
                "prestart_clicks": st.slider("Click trước ngày khai giảng", 0, 800, key="prestart_clicks"),
            }
        with st.expander("Luồng 2 · Học thuật và hoàn cảnh", expanded=True):
            imd = st.slider("Chỉ số IMD khu vực sống (0 = thiếu thốn nhất, 9 = thuận lợi nhất)", 0, 9, key="imd")
            edu = st.select_slider("Trình độ học vấn trước đó", EDU, key="edu")
            prev = st.slider("Số lần đã học học phần này", 0, 3, key="prev")
            cred = st.select_slider("Tín chỉ đăng ký trong kỳ", [30, 60, 90, 120, 150, 180, 240], key="cred")
            reg = st.slider("Đăng ký trước khai giảng (ngày)", 0, 200, key="reg")
            sub = st.slider("Tỷ lệ nộp các bài đánh giá có hạn ≤ ngày 35 (%)", 0, 100, step=5, key="sub")
            score = st.slider("Điểm trung bình các bài đó (bài không nộp tính 0)", 0, 100, key="score")
    cls = st.session_state.cls
    rv = risk_vector(imd, EDU.index(edu), prev, cred, reg, sub / 100, score)
    res = classify(behavior, rv, cls)
    pi, ri = res["persona"]["index"], res["risk"]["index"]
    P, Rk = PERSONAS[pi], RISKS[ri]
    lv_name, lv_sla, lv_color, _ = PRIORITY[res["level"]]

    with outp:
        c1, c2, c3 = st.columns(3)
        for col, title, item in ((c1, "Persona hành vi (RQ1)", P), (c2, "Hồ sơ rủi ro (RQ2)", Rk)):
            with col.container(border=True):
                st.caption(title)
                st.markdown(f"#### {item['code']} · {item['vi']}")
                st.caption(item["name"])
        with c3.container(border=True):
            st.caption("Mức ưu tiên (RQ3)")
            st.markdown(f"#### <span style='color:{lv_color}'>{lv_name}</span> · {pct(res['rate'], 0)}", unsafe_allow_html=True)
            st.caption(f"{lv_sla} · mức chung {pct(PARAMS['base_rate'], 0)}")
        st.caption(f"{P['desc']} {Rk['desc']} Tỷ lệ rút khóa/trượt thực tế của ô {P['code']} × {Rk['code']}: "
                   f"**{pct(res['rate'])}** trên n = {th(res['n'])} sinh viên.")
        if res["persona"]["margin"] < .2:
            st.warning(f"Persona gần ranh giới (độ tin cậy m = {res['persona']['margin']:.2f} < 0,20): giảng viên nên xác nhận trước khi giao lộ trình.")
        if res["escalated"]:
            st.warning("Hồ sơ rủi ro sát ranh giới với một hồ sơ nguy cơ cao hơn: mức ưu tiên đã được nâng một bậc.")

        rule_text = (f"**NẾU** sinh viên là *{P['code']} {P['vi']}* **VÀ** thuộc *{Rk['code']} {Rk['vi']}* **THÌ** {rule_then(pi, ri)}  \n"
                     f"_Mức ưu tiên: {lv_name} – {lv_sla}._")
        {1: st.error, 2: st.warning, 3: st.info, 4: st.success}[res["level"]](rule_text)
        if res["style"] is not None:
            s_name, s_vi = STYLES[res["style"]]
            st.info(f"**Luật điều chỉnh theo phong cách học** – {s_vi} ({s_name}): {STYLE_ACTIONS[res['style']]}")

        tabs = st.tabs(["Lộ trình 4 tuần", "Sinh viên", "Giảng viên", "Cố vấn học tập", "Kịch bản cải thiện", "Phiếu tư vấn"])
        rm = roadmap(behavior, rv, cls, res)
        with tabs[0]:
            show_roadmap(rm, res)
        for tab, role in zip(tabs[1:4], ("sv", "gv", "cv")):
            with tab:
                st.markdown("\n".join(f"{i + 1}. {t}" for i, t in enumerate(role_actions(pi, ri, res["level"], role))))
        with tabs[4]:
            wi = what_if(behavior, rv, cls, res)
            if wi.empty:
                st.success("Sinh viên đã nộp đủ bài sớm và học đều ít nhất như trung vị lớp; không có kịch bản cải thiện nào cần gợi ý.")
            else:
                st.caption("Nếu sinh viên thay đổi hành vi, sinh viên sẽ rơi vào ô nào của ma trận? (rủi ro quan sát của ô đó)")
                st.dataframe(wi, hide_index=True, width="stretch", column_config={
                    "Rủi ro quan sát": st.column_config.NumberColumn(format="%.0f%%"), "Thay đổi": st.column_config.NumberColumn(format="%+.0f điểm")})
                st.caption("Đây là tỷ lệ quan sát của nhóm sinh viên có đặc điểm tương ứng, dùng để tư vấn và tạo động lực, không phải cam kết nhân quả.")
        with tabs[5]:
            lines = [f"PHIẾU TƯ VẤN HỌC TẬP – Lớp {cls}", "",
                     f"Persona hành vi: {P['code']} {P['vi']} ({P['name']})", f"Hồ sơ rủi ro: {Rk['code']} {Rk['vi']} ({Rk['name']})",
                     f"Mức ưu tiên: {lv_name} – {lv_sla} (rủi ro quan sát {pct(res['rate'])}, n = {th(res['n'])})", "",
                     "Luật can thiệp:", f"  {rule_then(pi, ri)}", ""]
            for role, nm in (("sv", "Gợi ý cho sinh viên"), ("gv", "Gợi ý cho giảng viên"), ("cv", "Gợi ý cho cố vấn học tập")):
                lines.append(nm + ":"); lines += [f"  - {t}" for t in role_actions(pi, ri, res["level"], role)]
            lines += [""] + roadmap_text(rm)
            if not wi.empty:
                lines += ["", "Kịch bản cải thiện:"] + [f"  - {r['Kịch bản']}: rủi ro còn {r['Rủi ro quan sát']:.0f}% ({r['Mức ưu tiên']})" for _, r in wi.iterrows()]
            txt = "\n".join(lines)
            st.code(txt, language=None)
            st.download_button("Tải phiếu tư vấn (.txt)", txt.encode("utf-8"), file_name="phieu_tu_van.txt", mime="text/plain")

        g1, g2 = st.columns([3, 2])
        with g1:
            labels = [BEHAVIOR_LABELS[f] for f in BF]
            student = [phi(v) for v in res["zb"]]; centroid = [phi(v) for v in PARAMS["behavior_centroids_z"][pi]]
            fig = go.Figure()
            fig.add_trace(go.Scatterpolar(r=[50] * 7, theta=labels + labels[:1], name="Trung bình lớp", line=dict(color="#8a94a6", dash="dash")))
            fig.add_trace(go.Scatterpolar(r=centroid + centroid[:1], theta=labels + labels[:1], name=f"Tâm persona {P['code']}", line=dict(color="#2f5d8a")))
            fig.add_trace(go.Scatterpolar(r=student + student[:1], theta=labels + labels[:1], name="Sinh viên này", fill="toself",
                                          line=dict(color="#c2620f"), fillcolor="rgba(194,98,15,0.25)"))
            fig.update_layout(polar=dict(radialaxis=dict(range=[0, 100], tickvals=[25, 50, 75])), height=420, title="Hành vi so với lớp (0–100)",
                              margin=dict(l=40, r=40, t=50, b=30), legend=dict(orientation="h", y=-0.12))
            st.plotly_chart(fig, width="stretch")
        with g2:
            st.plotly_chart(cell_heatmap(PARAMS["cell_n"], (np.array(PARAMS["cell_at_risk"]) * np.array(PARAMS["cell_n"])).round(),
                                         highlight=(pi, ri), title="Vị trí trên ma trận (ô viền)", height=420), width="stretch")
        with st.expander("Chi tiết kỹ thuật"):
            st.write("Khoảng cách tới centroid hành vi:", {PERSONAS[i]["code"]: round(float(d), 3) for i, d in enumerate(res["persona"]["distances"])})
            st.write("Khoảng cách tới centroid rủi ro:", {RISKS[i]["code"]: round(float(d), 3) for i, d in enumerate(res["risk"]["distances"])})
            st.write("z-score hành vi (theo lớp):", dict(zip(BF, np.round(res["zb"], 3).tolist())))
            st.write("z-score rủi ro:", dict(zip(PARAMS["risk_features"], np.round(res["zr"], 3).tolist())))


# =============================================================================
# 6. TRANG: DANH SÁCH CẢNH BÁO CẢ LỚP
# =============================================================================
INPUT_COLS = ["ma_sv", "content", "forum", "quiz", "homepage", "active_days", "prestart_clicks",
              "imd", "education", "prev_attempts", "studied_credits", "reg_lead_days", "early_submit_rate", "early_score"]
COL_HELP = {"ma_sv": "Mã sinh viên", "content": "Click nội dung (ngày 0–35)", "forum": "Click diễn đàn", "quiz": "Click quiz",
            "homepage": "Click trang chủ", "active_days": "Số ngày có hoạt động", "prestart_clicks": "Click trước khai giảng",
            "imd": "IMD 0–9", "education": "Trình độ 0–4", "prev_attempts": "Số lần đã học", "studied_credits": "Tín chỉ đăng ký",
            "reg_lead_days": "Số ngày đăng ký trước khai giảng", "early_submit_rate": "Tỷ lệ nộp bài sớm (0–1)", "early_score": "Điểm TB bài sớm (0–100)"}


def classify_frame(df, cls):
    out = []
    for _, r in df.iterrows():
        b = {f: float(r[f]) for f in BF}
        sr = float(r["early_submit_rate"]); sr = sr / 100 if sr > 1 else sr
        rv = risk_vector(float(r["imd"]), float(r["education"]), float(r["prev_attempts"]), float(r["studied_credits"]),
                         float(r["reg_lead_days"]), sr, float(r["early_score"]))
        x = classify(b, rv, cls); pi, ri = x["persona"]["index"], x["risk"]["index"]
        out.append({"Mã SV": r["ma_sv"], "Mức": x["level"], "Mức ưu tiên": f"{PRIORITY[x['level']][3]} · {PRIORITY[x['level']][0]}",
                    "Persona": f"{PERSONAS[pi]['code']} {PERSONAS[pi]['vi']}", "Hồ sơ rủi ro": f"{RISKS[ri]['code']} {RISKS[ri]['vi']}",
                    "Rủi ro quan sát": x["rate"] * 100, "Độ tin cậy persona": x["persona"]["margin"],
                    "Phong cách": STYLES[x["style"]][1] if x["style"] is not None else "–",
                    "Hành động cho cố vấn": "; ".join(role_actions(pi, ri, x["level"], "cv")), "_pi": pi, "_ri": ri})
    return pd.DataFrame(out)


def page_class():
    st.header("Danh sách cảnh báo cả lớp")
    st.caption("Phân loại hàng loạt sinh viên của một lớp học phần và sắp xếp theo mức ưu tiên, để cố vấn biết cần liên hệ ai trước.")
    demo = PARAMS["demo_class"]
    src = st.radio("Nguồn dữ liệu", [f"Lớp mẫu thật {demo['pres']} ({len(demo['rows'])} sinh viên OULAD)", "Tải lên tệp CSV của lớp"], horizontal=True)
    truth = None
    if src.startswith("Lớp mẫu"):
        full = pd.DataFrame(demo["rows"], columns=demo["columns"]); df = full[INPUT_COLS]; cls = demo["pres"]; truth = full
    else:
        c1, c2 = st.columns([2, 1])
        cls = c2.selectbox("Lớp học phần để chuẩn hóa hành vi", CLASSES)
        tmpl = pd.DataFrame(demo["rows"][:3], columns=demo["columns"])[INPUT_COLS]
        c2.download_button("Tải tệp mẫu CSV", tmpl.to_csv(index=False).encode("utf-8"), "mau_danh_sach_lop.csv", "text/csv")
        up = c1.file_uploader("Tệp CSV (một dòng một sinh viên)", type=["csv"])
        with st.expander("Định dạng cột yêu cầu"):
            st.dataframe(pd.DataFrame({"Cột": list(COL_HELP), "Ý nghĩa": list(COL_HELP.values())}), hide_index=True, width="stretch")
        if up is None:
            st.info("Chưa có tệp. Tải tệp mẫu ở bên phải để xem định dạng, hoặc chọn lớp mẫu thật ở trên.")
            return
        df = pd.read_csv(io.BytesIO(up.getvalue()))
        miss = [c for c in INPUT_COLS if c not in df.columns]
        if miss:
            st.error("Tệp thiếu cột: " + ", ".join(miss)); return
        df = df[INPUT_COLS].copy()
        bad = df.drop(columns="ma_sv").apply(pd.to_numeric, errors="coerce").isna().any(axis=1)
        if bad.any():
            st.warning(f"Bỏ qua {int(bad.sum())} dòng có giá trị không phải số."); df = df[~bad]
    res = classify_frame(df, cls)
    cnt = res["Mức"].value_counts()
    k = st.columns(5)
    k[0].metric("Sinh viên", th(len(res)))
    for i, lv in enumerate((1, 2, 3, 4)):
        k[i + 1].metric(f"Thẻ {PRIORITY[lv][3]} · {PRIORITY[lv][0]}", th(cnt.get(lv, 0)), help=PRIORITY[lv][1])

    f1, f2 = st.columns([2, 1])
    sel = f1.multiselect("Lọc theo mức ưu tiên", [PRIORITY[l][0] for l in (1, 2, 3, 4)], default=[PRIORITY[l][0] for l in (1, 2)])
    q = f2.text_input("Tìm mã sinh viên")
    view = res[res["Mức"].map(lambda l: PRIORITY[l][0]).isin(sel)]
    if q:
        view = view[view["Mã SV"].astype(str).str.contains(q, case=False)]
    view = view.sort_values(["Mức", "Rủi ro quan sát"], ascending=[True, False])
    cols = ["Mã SV", "Mức ưu tiên", "Persona", "Hồ sơ rủi ro", "Rủi ro quan sát", "Độ tin cậy persona", "Phong cách", "Hành động cho cố vấn"]
    st.dataframe(view[cols], hide_index=True, width="stretch", height=420, column_config={
        "Rủi ro quan sát": st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=100),
        "Độ tin cậy persona": st.column_config.NumberColumn(format="%.2f", help="m = 1 − d₁/d₂; dưới 0,20 là sát ranh giới, nên xác nhận."),
        "Hành động cho cố vấn": st.column_config.TextColumn(width="large")})
    st.download_button("Tải danh sách cảnh báo (.csv)", res[cols].sort_values("Mức ưu tiên").to_csv(index=False).encode("utf-8-sig"),
                       f"danh_sach_canh_bao_{cls.replace(' ', '_')}.csv", "text/csv")

    a, b = st.columns(2)
    nn = np.zeros((3, 5)); bb = np.zeros((3, 5))
    for _, r in res.iterrows():
        nn[r["_pi"], r["_ri"]] += 1; bb[r["_pi"], r["_ri"]] += r["Rủi ro quan sát"] / 100
    a.plotly_chart(cell_heatmap(nn, bb, title="Phân bố lớp trên ma trận (màu = rủi ro quan sát)", height=380), width="stretch")
    sty = res["Phong cách"].value_counts()
    fig = go.Figure(go.Bar(x=sty.index, y=sty.values, marker_color="#2f5d8a", text=sty.values, textposition="outside"))
    fig.update_layout(height=380, title="Phong cách học trong lớp", margin=dict(l=10, r=10, t=40, b=10), yaxis=dict(title="Số sinh viên"))
    b.plotly_chart(fig, width="stretch")

    if truth is not None:
        st.subheader("Đối chiếu với kết cục thực tế của lớp mẫu")
        t = truth.set_index("ma_sv"); res2 = res.set_index("Mã SV")
        same = ((res2["_pi"] == t["persona"]) & (res2["_ri"] == t["risk"])).mean()
        bad_true = t["final_result"].isin(["Fail", "Withdrawn"])
        rows = []
        for lv in (1, 2, 3, 4):
            m = res2["Mức"] == lv
            if m.sum():
                rows.append({"Mức ưu tiên": f"Thẻ {PRIORITY[lv][3]} · {PRIORITY[lv][0]}", "Số SV": int(m.sum()),
                             "Thực tế rút/trượt": int(bad_true[m].sum()), "Tỷ lệ thực tế": bad_true[m].mean() * 100})
        c1, c2 = st.columns([1, 2])
        c1.metric("Tái tạo đúng nhãn của mô hình gốc", pct(same))
        c1.metric("Rút/trượt thực tế của lớp mẫu", pct(bad_true.mean()))
        c2.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                     column_config={"Tỷ lệ thực tế": st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=100)})
        st.caption("Kết cục thực tế chỉ có ở lớp mẫu, dùng để minh họa rằng mức ưu tiên càng cao thì tỷ lệ rút/trượt thực tế càng cao. "
                   "Mã sinh viên đã được thay bằng SV001…; dữ liệu gốc: OULAD (CC-BY 4.0).")


# =============================================================================
# 7. TRANG: THƯ VIỆN LUẬT
# =============================================================================
def page_rules():
    st.header("Thư viện luật can thiệp")
    st.caption("Toàn bộ 15 ô Persona × Hồ sơ rủi ro. Luồng rủi ro quyết định mức khẩn, luồng hành vi quyết định hình thức hỗ trợ.")
    t = st.columns(4)
    for i, (lv, rng) in enumerate(zip((1, 2, 3, 4), ("≥ 60%", "45–60%", "30–45%", "< 30%"))):
        with t[i].container(border=True):
            st.markdown(badge(lv), unsafe_allow_html=True)
            st.caption(f"Rủi ro quan sát {rng} · {PRIORITY[lv][1]}")
    rows = []
    for pi in range(3):
        for ri in range(5):
            rate = PARAMS["cell_at_risk"][pi][ri]; lv = level_of(rate)
            rows.append({"NẾU persona": f"{PERSONAS[pi]['code']} {PERSONAS[pi]['vi']}", "VÀ hồ sơ": f"{RISKS[ri]['code']} {RISKS[ri]['vi']}",
                         "n": PARAMS["cell_n"][pi][ri], "Rủi ro quan sát": rate * 100, "Mức ưu tiên": f"{PRIORITY[lv][3]} · {PRIORITY[lv][0]}",
                         "THÌ": rule_then(pi, ri), "Luật riêng": "✓" if (pi, ri) in SPECIFIC_RULES else ""})
    df = pd.DataFrame(rows)
    fp = st.multiselect("Lọc persona", [f"{p['code']} {p['vi']}" for p in PERSONAS])
    if fp:
        df = df[df["NẾU persona"].isin(fp)]
    st.dataframe(df, hide_index=True, width="stretch", height=560, column_config={
        "Rủi ro quan sát": st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=100),
        "THÌ": st.column_config.TextColumn(width="large"),
        "Luật riêng": st.column_config.TextColumn(help="✓: luật viết riêng cho ô then chốt; còn lại ghép từ hành động của hai trục.")})
    st.subheader("Luật điều chỉnh")
    st.markdown("\n".join([f"- **{STYLES[i][1]}** ({STYLES[i][0]}, rủi ro {pct(PARAMS['style_at_risk'][i])}): {STYLE_ACTIONS[i]}" for i in range(3)] + [
        "- **Nguyên tắc thận trọng:** nếu hồ sơ rủi ro sát ranh giới (m < 0,20) với một ô có mức ưu tiên cao hơn, nâng một bậc.",
        "- **Xác nhận của con người:** nếu persona sát ranh giới (m < 0,20), giảng viên xác nhận trước khi giao lộ trình.",
        "- **Tự động leo thang:** thẻ VÀNG không cải thiện sau 2 tuần được nâng thành thẻ ĐỎ."]))


# =============================================================================
# 8. TRANG: PHƯƠNG PHÁP VÀ ĐỘ TIN CẬY
# =============================================================================
def page_methods():
    st.header("Phương pháp và độ tin cậy")
    st.markdown(f"""
**Dữ liệu.** OULAD gồm {th(M['n_raw'])} lượt đăng ký. Loại {th(M['excl_wd'])} lượt đã rút trước ngày 35 và {th(M['excl_ggg'])} lượt của học phần GGG
(bài đánh giá đầu tiên ở ngày 61). Còn **{th(PARAMS['n_train'])} lượt** của {th(M['n_students'])} sinh viên trong {M['n_pres']} lớp; {pct(PARAMS['base_rate'])} rút khóa hoặc trượt.

**Hai luồng.** Luồng hành vi dùng 6 đặc trưng VLE (log(1 + x), z-score trong từng lớp); luồng rủi ro dùng 7 chỉ số học thuật – kinh tế xã hội,
không dùng biến VLE. Cả hai phân cụm bằng K-Means; k được chọn theo quy tắc khai báo trước (mọi cụm có Jaccard ≥ 0,75, Silhouette cao nhất).
""")
    a, b = st.columns(2)
    for col, key, title, kk in ((a, "k1", "Chọn k – luồng hành vi", 3), (b, "k2", "Chọn k – luồng rủi ro", 5)):
        d = pd.DataFrame(M[key])
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=d["k"], y=d["silhouette"], name="Silhouette", mode="lines+markers", line=dict(color="#2f5d8a")))
        fig.add_trace(go.Scatter(x=d["k"], y=d["min_jaccard"], name="Jaccard nhỏ nhất", mode="lines+markers", yaxis="y2", line=dict(color="#c2620f")))
        fig.add_vline(x=kk, line_dash="dash", line_color="#5b6474", annotation_text=f"k = {kk}")
        fig.update_layout(height=320, title=title, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.2),
                          yaxis=dict(title="Silhouette"), yaxis2=dict(title="Jaccard", overlaying="y", side="right", range=[0, 1.05]))
        col.plotly_chart(fig, width="stretch")
    st.subheader("Cụm có phải là nhóm tự nhiên?")
    # Cấu trúc thật khi Silhouette thực vượt mức lớn nhất của null hơn 15% (cường độ hành vi chỉ hơn ~9% và HDBSCAN không thấy cụm)
    nd = pd.DataFrame([{"Phân cụm": k, "Silhouette thực": v[0], "Null – trung bình": np.nan if v[1] is None else v[1], "Null – lớn nhất": v[2],
                        "Kết luận": "Cấu trúc thật" if (v[0] - v[2]) / v[2] > .15 else "Phổ liên tục (phân tầng hữu ích)"} for k, v in M["null"].items()])
    st.dataframe(nd, hide_index=True, width="stretch", column_config={c: st.column_config.NumberColumn(format="%.3f") for c in ("Silhouette thực", "Null – trung bình", "Null – lớn nhất")})
    st.caption("Mô hình null: dữ liệu Gauss cùng trung bình và hiệp phương sai nhưng không có cụm. Cường độ hành vi chỉ nhỉnh hơn null và HDBSCAN không tìm thấy cụm, "
               "nên các persona B1–B3 là các tầng trên một phổ gắn kết liên tục; phong cách học và hồ sơ rủi ro vượt rõ null.")
    c, d = st.columns(2)
    au = M["auc"]
    fig = go.Figure(go.Bar(x=list(au.values()), y=list(au.keys()), orientation="h", marker_color=["#8a94a6", "#8a94a6", "#2f5d8a", "#cfd6e0"],
                           text=[f"{v:.3f}".replace(".", ",") for v in au.values()], textposition="outside"))
    fig.update_layout(height=300, title="Giá trị dự báo (AUC, 5-fold)", xaxis=dict(range=[.5, .82]), yaxis=dict(autorange="reversed"), margin=dict(l=10, r=10, t=40, b=10))
    c.plotly_chart(fig, width="stretch")
    lr = M["lr"]; ch = M["chi2"]
    d.markdown(f"""
**Kiểm định**
- Persona ↔ kết cục: χ²({ch['persona']['dof']}) = {vn(ch['persona']['chi2'], 1)}, V = {vn(ch['persona']['V'])}
- Hồ sơ rủi ro ↔ kết cục: χ²({ch['risk']['dof']}) = {vn(ch['risk']['chi2'], 1)}, V = {vn(ch['risk']['V'])}
- Thêm persona vào hồ sơ rủi ro: G({lr['persona_added_to_risk']['df']}) = {vn(lr['persona_added_to_risk']['G'], 1)}, p < 0,001
- Thêm hồ sơ rủi ro vào persona: G({lr['risk_added_to_persona']['df']}) = {vn(lr['risk_added_to_persona']['G'], 1)}, p < 0,001
- Tương tác: G({lr['interaction']['df']}) = {vn(lr['interaction']['G'], 1)} (nhỏ → hai luồng chủ yếu cộng dồn)
- Độ ổn định: ARI persona {vn(M['stability']['persona_ARI'], 3)}, ARI hồ sơ rủi ro {vn(M['stability']['risk_ARI'], 3)}
- Cây quyết định tái tạo nhãn: {pct(M['tree_acc'][0])} (persona), {pct(M['tree_acc'][1])} (hồ sơ rủi ro)
- Dashboard tái tạo nhãn persona của mô hình gốc: {pct(PARAMS['check_persona'], 3)}
""")
    st.subheader("Kiểm toán công bằng (Cramér's V, càng nhỏ càng tốt)")
    fz = M["fairness"]; names = {"gender": "Giới tính", "age_band": "Nhóm tuổi", "disability": "Khuyết tật", "region": "Vùng"}
    st.dataframe(pd.DataFrame([{"Biến nhạy cảm": names[k], "Persona": fz["persona"][k], "Hồ sơ rủi ro": fz["risk"][k]} for k in names]),
                 hide_index=True, width="stretch", column_config={c: st.column_config.NumberColumn(format="%.3f") for c in ("Persona", "Hồ sơ rủi ro")})
    st.info("**Hạn chế.** Bối cảnh là đào tạo từ xa tại Anh; luật mới được kiểm chứng về khả năng phân tầng rủi ro, chưa kiểm chứng hiệu quả can thiệp "
            "(cần thử nghiệm có nhóm đối chứng). AUC khoảng 0,7 phù hợp để ưu tiên nguồn lực, không đủ để ra quyết định cho từng cá nhân.")
    st.caption("Dữ liệu: Open University Learning Analytics Dataset (Kuzilek, Hlosta & Zdrahal, 2017), giấy phép CC-BY 4.0.")


{"Tổng quan": page_overview, "Phân tích cá nhân": page_individual, "Danh sách cảnh báo cả lớp": page_class,
 "Thư viện luật": page_rules, "Phương pháp và độ tin cậy": page_methods}[page]()
