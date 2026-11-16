"""
Radar Cảnh báo Học tập – Streamlit demo cho kiến trúc Learning Analytics hai luồng (OULAD).

Ứng dụng KHÔNG dùng dữ liệu giả: mọi phép phân loại dùng đúng tham số của mô hình đã huấn luyện
trên 24.815 lượt đăng ký OULAD (mốc cảnh báo: ngày 35 của học phần).

  Luồng 1 – Behavior Persona (RQ1):
      đặc trưng = số click 5 tuần đầu theo 4 nhóm hoạt động + số ngày hoạt động + click trước khai giảng
      chuẩn hóa = log(1 + x) rồi z-score THEO TỪNG LỚP HỌC PHẦN (mean/std của lớp, ddof = 1) – giống hệt lúc train
      phân loại = centroid K-Means gần nhất (khoảng cách Euclid)
  Luồng 2 – Risk Profile (RQ2):
      đặc trưng = IMD, trình độ, số lần học lại, log(tín chỉ), ngày đăng ký trước khai giảng,
                  điểm và tỷ lệ nộp bài đánh giá có hạn ≤ ngày 35
      chuẩn hóa = z-score toàn mẫu (StandardScaler, ddof = 0) – giống hệt lúc train
      phân loại = centroid K-Means gần nhất
  Tầng hợp nhất (RQ3): ô Persona × Risk → tỷ lệ Withdrawn/Fail thực tế → mức ưu tiên → luật IF-THEN.

Chạy:  pip install -r requirements.txt   rồi   streamlit run app.py
"""
import math

import numpy as np
import plotly.graph_objects as go
import streamlit as st

# =============================================================================
# 1. THAM SỐ MÔ HÌNH (xuất từ quá trình huấn luyện trên OULAD; KHÔNG chỉnh tay)
# =============================================================================
PARAMS = __PARAMS__

BEHAVIOR_LABELS = {"content": "Click nội dung", "forum": "Click diễn đàn", "quiz": "Click quiz",
                   "homepage": "Click trang chủ", "active_days": "Số ngày hoạt động", "prestart_clicks": "Click trước khai giảng"}
LOG_FEATURES = {"content", "forum", "quiz", "homepage", "prestart_clicks"}   # các biến được log(1 + x) lúc train

PERSONAS = [
    {"code": "B1", "name": "Disengaged Learners", "vi": "Người học rút lui sớm",
     "desc": "Gần như vắng mặt trên LMS trong 5 tuần đầu: rất ít click, rất ít ngày hoạt động."},
    {"code": "B2", "name": "Intermittent Engagers", "vi": "Người học gắn kết ngắt quãng",
     "desc": "Tương tác ở mức vừa nhưng không đều; học theo đợt, chủ yếu đọc nội dung."},
    {"code": "B3", "name": "Highly Engaged Learners", "vi": "Người học gắn kết cao",
     "desc": "Tương tác cao và đều đặn, mạnh ở diễn đàn, bắt đầu từ trước khai giảng."},
]
RISKS = [
    {"code": "R1", "name": "Early-Assessment Non-submitters", "vi": "Bỏ lỡ đánh giá sớm", "desc": "Không nộp (hoặc gần như không nộp) bài đánh giá đầu tiên."},
    {"code": "R2", "name": "Course Repeaters", "vi": "Người học lại", "desc": "Đang học lại học phần, đăng ký nhiều tín chỉ."},
    {"code": "R3", "name": "Early Planners", "vi": "Đăng ký sớm, chủ động", "desc": "Đăng ký rất sớm trước khai giảng, nộp bài đầy đủ."},
    {"code": "R4", "name": "Socio-economically Disadvantaged", "vi": "Bất lợi kinh tế – xã hội", "desc": "Khu vực sống thiếu thốn, trình độ đầu vào thấp hơn."},
    {"code": "R5", "name": "Socio-economically Advantaged", "vi": "Thuận lợi kinh tế – xã hội", "desc": "Khu vực thuận lợi, trình độ đầu vào và điểm bài sớm cao."},
]
STYLES = [("Social Learner", "học qua thảo luận"), ("Self-tester", "tự kiểm tra bằng quiz"), ("Content Consumer", "chủ yếu đọc nội dung")]
PRIORITY = {1: ("Khẩn cấp", "Liên hệ trong 48 giờ"), 2: ("Cao", "Liên hệ trong 7 ngày"), 3: ("Theo dõi", "Rà soát sau 2 tuần"), 4: ("Duy trì", "Không cần cảnh báo")}

# Luật IF-THEN đặc thù cho các ô then chốt của ma trận (RQ3). Khóa = (chỉ số persona, chỉ số risk).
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
# Hành động theo từng trục, dùng để ghép luật cho các ô còn lại và cho 3 giao diện Dashboard.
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


# =============================================================================
# 2. BACKEND: CHUẨN HÓA VÀ PHÂN LOẠI (giống hệt quá trình train)
# =============================================================================
def standardize_behavior(raw: dict, class_code: str) -> np.ndarray:
    """log(1 + x) cho các biến đếm, rồi z-score bằng mean/std CỦA LỚP HỌC PHẦN đã chọn."""
    stats = PARAMS["class_stats"][class_code]
    z = []
    for j, f in enumerate(PARAMS["behavior_features"]):
        x = math.log1p(raw[f]) if f in LOG_FEATURES else float(raw[f])
        sd = stats["std"][j]
        z.append(0.0 if sd == 0 else (x - stats["mean"][j]) / sd)   # lớp không có hoạt động loại này -> z = 0 (như lúc train)
    return np.array(z)


def standardize_risk(raw: dict) -> np.ndarray:
    """z-score toàn mẫu với mean/std (ddof = 0) của StandardScaler lúc train."""
    x = np.array([raw[f] for f in PARAMS["risk_features"]], dtype=float)
    return (x - np.array(PARAMS["risk_mean"])) / np.array(PARAMS["risk_std"])


def nearest_centroid(z: np.ndarray, centroids) -> dict:
    """Khoảng cách Euclid tới từng centroid; margin = 1 - d1/d2 (< 0.20 nghĩa là gần ranh giới hai cụm)."""
    d = np.linalg.norm(np.array(centroids) - z, axis=1)
    order = np.argsort(d)
    return {"index": int(order[0]), "second": int(order[1]), "distances": d, "margin": float(1 - d[order[0]] / d[order[1]])}


def level_of(rate: float) -> int:
    """Mức ưu tiên theo tỷ lệ Withdrawn/Fail thực tế của ô ma trận."""
    return 1 if rate >= .6 else 2 if rate >= .45 else 3 if rate >= .3 else 4


def style_of(raw: dict):
    """Phong cách học theo tỷ trọng click (ước lượng gần đúng bằng hồ sơ tỷ trọng trung bình của 3 phong cách)."""
    total = sum(raw[f] for f in ("content", "forum", "quiz", "homepage"))
    if total < 30:                       # lúc train chỉ xác định phong cách cho SV có ≥ 30 click
        return None
    share = np.array([raw["content"], raw["forum"], raw["quiz"], raw["homepage"]]) / total
    return int(np.argmin(np.linalg.norm(np.array(PARAMS["style_shares"]) - share, axis=1)))


def phi(z):
    """Hàm phân phối chuẩn tắc: quy z về thang 0–100 (xấp xỉ phân vị trong lớp) để vẽ radar."""
    return 50 * (1 + math.erf(z / math.sqrt(2)))


def classify(behavior_raw: dict, risk_raw: dict, class_code: str) -> dict:
    """Toàn bộ suy diễn của hai luồng + tầng hợp nhất."""
    zb, zr = standardize_behavior(behavior_raw, class_code), standardize_risk(risk_raw)
    p, r = nearest_centroid(zb, PARAMS["behavior_centroids_z"]), nearest_centroid(zr, PARAMS["risk_centroids_z"])
    rate = PARAMS["cell_at_risk"][p["index"]][r["index"]]
    lv = level_of(rate)
    # Luật điều chỉnh M3: gần ranh giới với hồ sơ rủi ro cao hơn -> nâng một bậc (nguyên tắc thận trọng)
    escalated = r["margin"] < .2 and level_of(PARAMS["cell_at_risk"][p["index"]][r["second"]]) < lv
    if escalated:
        lv -= 1
    return {"zb": zb, "zr": zr, "persona": p, "risk": r, "rate": rate, "n": PARAMS["cell_n"][p["index"]][r["index"]],
            "level": lv, "escalated": escalated, "style": style_of(behavior_raw)}


# =============================================================================
# 3. GIAO DIỆN
# =============================================================================
st.set_page_config(page_title="Radar Cảnh báo Học tập", layout="wide")
st.title("Radar Cảnh báo Học tập")
st.caption(f"Kiến trúc Learning Analytics hai luồng · mô hình huấn luyện trên {PARAMS['n_train']:,} lượt đăng ký OULAD · "
           "dữ liệu nhập là 5 tuần đầu của học phần (đến ngày 35)".replace(",", "."))

CLASSES = sorted(PARAMS["class_stats"])
# Hồ sơ mẫu: hành vi = hệ số × trung vị của lớp; hồ sơ rủi ro cụ thể
PRESETS = {
    "Tự nhập": None,
    "An – rút lui, bỏ bài sớm": {"mult": .05, "days": 2, "pre": 0, "imd": 2, "edu": 1, "prev": 0, "cred": 60, "reg": 30, "sub": 0, "score": 0},
    "Bình – thuận lợi nhưng vắng mặt": {"mult": .1, "days": 2, "pre": 0, "imd": 8, "edu": 3, "prev": 0, "cred": 60, "reg": 40, "sub": 100, "score": 80},
    "Chi – chăm nhưng hụt bài": {"mult": 2.2, "days": 26, "pre": 2.5, "imd": 5, "edu": 2, "prev": 0, "cred": 60, "reg": 120, "sub": 0, "score": 0},
    "Dũng – ổn định": {"mult": 1.6, "days": 22, "pre": 1.5, "imd": 6, "edu": 2, "prev": 0, "cred": 60, "reg": 60, "sub": 100, "score": 78},
}
EDU = ["Không có bằng cấp", "Dưới A Level", "A Level hoặc tương đương", "Bằng đại học", "Sau đại học"]


def apply_preset():
    """Ghi giá trị hồ sơ mẫu vào session_state để các widget nhận giá trị mới."""
    pr = PRESETS[st.session_state.preset]
    if pr is None:
        return
    med = dict(zip(PARAMS["behavior_features"], PARAMS["class_stats"][st.session_state.cls]["median_raw"]))
    for f in ("content", "forum", "quiz", "homepage"):
        st.session_state[f] = int(min(1500, round(med[f] * pr["mult"])))
    st.session_state.active_days = pr["days"]
    st.session_state.prestart_clicks = int(min(800, round(med["prestart_clicks"] * pr["pre"])))
    for k, v in (("imd", pr["imd"]), ("edu", EDU[pr["edu"]]), ("prev", pr["prev"]), ("cred", pr["cred"]), ("reg", pr["reg"]), ("sub", pr["sub"]), ("score", pr["score"])):
        st.session_state[k] = v


with st.sidebar:
    st.header("Dữ liệu sinh viên")
    st.selectbox("Lớp học phần (để chuẩn hóa hành vi)", CLASSES, key="cls", index=CLASSES.index("BBB 2014J") if "BBB 2014J" in CLASSES else 0, on_change=apply_preset)
    st.selectbox("Hồ sơ mẫu", list(PRESETS), key="preset", on_change=apply_preset)

    st.subheader("Luồng 1 · Hành vi trên LMS (ngày 0–35)")
    behavior = {
        "content": st.slider("Click vào nội dung, tài liệu", 0, 1500, 80, key="content"),
        "forum": st.slider("Click vào diễn đàn, thảo luận", 0, 1500, 50, key="forum"),
        "quiz": st.slider("Click vào quiz, bài tự kiểm tra", 0, 800, 5, key="quiz"),
        "homepage": st.slider("Click vào trang chủ học phần", 0, 600, 45, key="homepage"),
        "active_days": st.slider("Số ngày có hoạt động (0–36)", 0, 36, 13, key="active_days"),
        "prestart_clicks": st.slider("Click trước ngày khai giảng", 0, 800, 30, key="prestart_clicks"),
    }
    st.subheader("Luồng 2 · Học thuật và hoàn cảnh")
    imd = st.slider("Chỉ số IMD khu vực sống (0 = 10% thiếu thốn nhất, 9 = thuận lợi nhất)", 0, 9, 4, key="imd")
    edu = st.select_slider("Trình độ học vấn trước đó", EDU, value=EDU[2], key="edu")
    prev = st.slider("Số lần đã học học phần này", 0, 3, 0, key="prev")
    cred = st.select_slider("Tín chỉ đăng ký trong kỳ", [30, 60, 90, 120, 150, 180, 240], value=60, key="cred")
    reg = st.slider("Đăng ký trước khai giảng (ngày)", 0, 200, 54, key="reg")
    sub = st.slider("Tỷ lệ nộp các bài đánh giá có hạn ≤ ngày 35 (%)", 0, 100, 100, step=5, key="sub")
    score = st.slider("Điểm trung bình các bài đó (bài không nộp tính 0)", 0, 100, 75, key="score")

# Đóng gói đặc trưng rủi ro đúng thứ tự & phép biến đổi lúc train
risk = {"imd": imd, "education": EDU.index(edu), "prev_attempts": prev, "credits_log": math.log(cred),
        "reg_lead_days": reg, "early_score": score, "early_submit_rate": sub / 100}
res = classify(behavior, risk, st.session_state.cls)
P, Rk = PERSONAS[res["persona"]["index"]], RISKS[res["risk"]["index"]]
lv_name, lv_sla = PRIORITY[res["level"]]

# ---------- Hàng 1: kết quả phân loại
c1, c2, c3 = st.columns(3)
# Tên persona/hồ sơ dài nên dùng thẻ có viền (st.metric sẽ cắt chữ); mức ưu tiên ngắn nên dùng st.metric
for col, title, item in ((c1, "Behavior Persona (RQ1)", P), (c2, "Risk Profile (RQ2)", Rk)):
    with col.container(border=True):
        st.caption(title)
        st.markdown(f"#### {item['code']} · {item['name']}")
        st.caption(item["vi"])
c3.metric("Mức ưu tiên (RQ3)", f"{lv_name} · {res['rate'] * 100:.0f}%",
          f"{(res['rate'] - PARAMS['base_rate']) * 100:+.0f} điểm so với mức chung {PARAMS['base_rate'] * 100:.0f}%", delta_color="inverse")
n_txt = f"{res['n']:,}".replace(",", ".")   # chỉ đổi dấu phân cách hàng nghìn của con số, không đụng vào câu chữ
st.caption(f"{P['desc']} · {Rk['desc']} · Tỷ lệ rút khóa/trượt thực tế của ô {P['code']} × {Rk['code']}: "
           f"{res['rate'] * 100:.1f}% (n = {n_txt}).")
if res["persona"]["margin"] < .2:
    st.caption(f"⚠ Persona gần ranh giới (margin {res['persona']['margin']:.2f}): giảng viên nên xác nhận trước khi giao lộ trình.")
if res["escalated"]:
    st.caption("⚠ Hồ sơ rủi ro gần ranh giới với một hồ sơ nguy cơ cao hơn: mức ưu tiên đã được nâng một bậc.")

# ---------- Hàng 2: luật IF-THEN và hành động sư phạm
st.subheader("Luật can thiệp được kích hoạt")
key = (res["persona"]["index"], res["risk"]["index"])
then = SPECIFIC_RULES.get(key, f"{PERSONA_ACTIONS[key[0]]['sv']} {RISK_ACTIONS[key[1]]['cv']}")
rule_text = f"**NẾU** sinh viên là *{P['code']} {P['name']}* **VÀ** thuộc *{Rk['code']} {Rk['name']}* **THÌ** {then}  \n_Mức ưu tiên: {lv_name} – {lv_sla}._"
{1: st.error, 2: st.warning, 3: st.info, 4: st.success}[res["level"]](rule_text)
if res["style"] is not None:
    s_name, s_vi = STYLES[res["style"]]
    st.info(f"**Luật điều chỉnh theo phong cách học** – {s_name} ({s_vi}): {STYLE_ACTIONS[res['style']]}")

tab_sv, tab_gv, tab_cv = st.tabs(["Giao diện Sinh viên", "Giao diện Giảng viên", "Giao diện Cố vấn học tập"])
for tab, role in ((tab_sv, "sv"), (tab_gv, "gv"), (tab_cv, "cv")):
    with tab:
        items = [PERSONA_ACTIONS[key[0]][role], RISK_ACTIONS[key[1]][role]]
        if role == "cv" and res["level"] <= 3:
            items.insert(0, {1: "Thẻ ĐỎ: liên hệ trong 48 giờ.", 2: "Thẻ CAM: liên hệ trong 7 ngày.", 3: "Thẻ VÀNG: rà soát sau 2 tuần, tự nâng ĐỎ nếu không cải thiện."}[res["level"]])
        items = [t for t in items if not t.startswith("Không cần")] or ["Không cần hành động riêng."]
        st.markdown("\n".join(f"{i + 1}. {t}" for i, t in enumerate(items)))

# ---------- Hàng 3: trực quan hóa
st.subheader("So sánh hành vi với lớp học phần")
left, right = st.columns([3, 2])
with left:
    labels = [BEHAVIOR_LABELS[f] for f in PARAMS["behavior_features"]]
    student = [phi(v) for v in res["zb"]]
    centroid = [phi(v) for v in PARAMS["behavior_centroids_z"][res["persona"]["index"]]]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=[50] * 6 + [50], theta=labels + labels[:1], name="Trung bình lớp", line=dict(color="#8a94a6", dash="dash")))
    fig.add_trace(go.Scatterpolar(r=centroid + centroid[:1], theta=labels + labels[:1], name=f"Tâm persona {P['code']}", line=dict(color="#2f5d8a")))
    fig.add_trace(go.Scatterpolar(r=student + student[:1], theta=labels + labels[:1], name="Sinh viên này", fill="toself",
                                  line=dict(color="#c2620f"), fillcolor="rgba(194,98,15,0.25)"))
    fig.update_layout(polar=dict(radialaxis=dict(range=[0, 100], tickvals=[25, 50, 75], ticksuffix="")), height=460,
                      margin=dict(l=40, r=40, t=30, b=30), legend=dict(orientation="h", y=-0.12))
    st.plotly_chart(fig, width="stretch")
    st.caption("Trục 0–100 là vị trí so với lớp học phần, tính từ z-score qua phân phối chuẩn (50 = trung bình lớp).")
with right:
    z = np.array(PARAMS["cell_at_risk"]) * 100
    text = [[f"{z[i][j]:.0f}%<br>n={PARAMS['cell_n'][i][j]:,}".replace(",", ".") for j in range(5)] for i in range(3)]
    hm = go.Figure(go.Heatmap(z=z, x=[r["code"] for r in RISKS], y=[p["code"] for p in PERSONAS], text=text, texttemplate="%{text}",
                              colorscale="Reds", zmin=0, zmax=100, colorbar=dict(title="% rút/trượt")))
    hm.add_shape(type="rect", x0=res["risk"]["index"] - .5, x1=res["risk"]["index"] + .5, y0=res["persona"]["index"] - .5, y1=res["persona"]["index"] + .5,
                 line=dict(color="#172235", width=4))
    hm.update_layout(height=460, margin=dict(l=20, r=20, t=30, b=30), yaxis=dict(autorange="reversed"), title="Ma trận Persona × Risk (ô viền = sinh viên này)")
    st.plotly_chart(hm, width="stretch")

with st.expander("Chi tiết kỹ thuật"):
    st.write("Khoảng cách Euclid tới các centroid hành vi:", {PERSONAS[i]["code"]: round(float(d), 3) for i, d in enumerate(res["persona"]["distances"])})
    st.write("Khoảng cách Euclid tới các centroid rủi ro:", {RISKS[i]["code"]: round(float(d), 3) for i, d in enumerate(res["risk"]["distances"])})
    st.write("z-score hành vi (theo lớp):", dict(zip(PARAMS["behavior_features"], np.round(res["zb"], 3).tolist())))
    st.write("z-score rủi ro:", dict(zip(PARAMS["risk_features"], np.round(res["zr"], 3).tolist())))
st.caption("Dữ liệu huấn luyện: Open University Learning Analytics Dataset (Kuzilek, Hlosta & Zdrahal, 2017; CC-BY 4.0). "
           "Tỷ lệ trong ma trận là tần suất quan sát, dùng để phân tầng ưu tiên, không phải chẩn đoán cá nhân. "
           "Mô hình không dùng giới tính, tuổi, khuyết tật hay vùng.")
