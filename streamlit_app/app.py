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
PARAMS = {'behavior_features': ['content', 'forum', 'quiz', 'homepage', 'active_days', 'prestart_clicks'],
 'class_stats': {'AAA 2013J': {'n': 369,
                               'mean': [5.102385, 3.813444, 0.0, 4.113968, 17.159892, 4.024886],
                               'std': [0.892611, 1.654608, 0.0, 0.905538, 8.545525, 1.679214],
                               'median_raw': [189.0, 56.0, 0.0, 69.0, 17.0, 85.0]},
                 'AAA 2014J': {'n': 345,
                               'mean': [4.899944, 3.61163, 0.0, 3.925322, 16.156522, 4.244943],
                               'std': [1.146349, 1.826363, 0.0, 1.101972, 9.396552, 1.74325],
                               'median_raw': [175.0, 45.0, 0.0, 54.0, 15.0, 95.0]},
                 'BBB 2013B': {'n': 1519,
                               'mean': [2.961809, 4.025241, 1.041484, 3.374446, 12.237656, 2.328258],
                               'std': [1.300331, 1.727418, 1.182912, 1.292961, 8.637068, 1.858106],
                               'median_raw': [24.0, 80.0, 1.0, 36.0, 11.0, 14.0]},
                 'BBB 2013J': {'n': 1822,
                               'mean': [2.707028, 3.21294, 0.942405, 3.069875, 10.236004, 2.239007],
                               'std': [1.375235, 1.977836, 1.156205, 1.35636, 8.260135, 1.775058],
                               'median_raw': [19.0, 39.0, 1.0, 27.0, 8.0, 12.0]},
                 'BBB 2014B': {'n': 1275,
                               'mean': [2.683194, 3.009791, 1.337155, 2.993951, 9.882353, 2.087709],
                               'std': [1.450817, 2.054216, 1.33291, 1.3576, 8.010607, 1.762236],
                               'median_raw': [20.0, 29.0, 1.0, 24.0, 8.0, 9.0]},
                 'BBB 2014J': {'n': 1782,
                               'mean': [3.902219, 1.88584, 0.503351, 3.262728, 8.76936, 2.588551],
                               'std': [1.321201, 1.790057, 1.188343, 1.121029, 6.136946, 1.908467],
                               'median_raw': [66.0, 5.0, 0.0, 32.0, 8.0, 20.0]},
                 'CCC 2014B': {'n': 1448,
                               'mean': [3.717601, 2.622901, 4.369603, 3.651074, 13.419199, 2.696185],
                               'std': [1.149858, 1.821148, 1.460677, 1.055409, 7.954889, 1.741345],
                               'median_raw': [48.0, 14.0, 106.0, 42.0, 12.0, 16.0]},
                 'CCC 2014J': {'n': 1949,
                               'mean': [3.748573, 2.643578, 4.443672, 3.609375, 13.362237, 2.820024],
                               'std': [1.15172, 1.811458, 1.421448, 0.965276, 7.596615, 1.811733],
                               'median_raw': [45.0, 15.0, 111.0, 40.0, 12.0, 18.0]},
                 'DDD 2013B': {'n': 1134,
                               'mean': [4.452587, 3.795824, 1.348129, 3.92057, 16.54321, 3.460208],
                               'std': [1.209059, 1.799682, 0.761645, 1.202979, 9.361683, 1.757685],
                               'median_raw': [104.0, 76.0, 3.0, 60.0, 15.0, 45.0]},
                 'DDD 2013J': {'n': 1629,
                               'mean': [4.147258, 3.601232, 1.052163, 3.701244, 14.8717, 3.555678],
                               'std': [1.190507, 1.782817, 0.71298, 1.102275, 8.875891, 1.666101],
                               'median_raw': [78.0, 64.0, 2.0, 48.0, 14.0, 51.0]},
                 'DDD 2014B': {'n': 1014,
                               'mean': [4.199685, 3.655225, 0.900658, 3.728485, 15.435897, 3.420247],
                               'std': [1.223002, 1.719459, 0.709464, 1.148494, 9.190715, 1.690081],
                               'median_raw': [83.0, 61.0, 1.0, 47.0, 14.0, 43.0]},
                 'DDD 2014J': {'n': 1459,
                               'mean': [3.919171, 3.469432, 0.960004, 3.609539, 14.856066, 3.58091],
                               'std': [1.137859, 1.824893, 0.721921, 1.115859, 8.668003, 1.675815],
                               'median_raw': [60.0, 44.0, 2.0, 41.0, 14.0, 46.0]},
                 'EEE 2013J': {'n': 919,
                               'mean': [4.851098, 3.5048, 4.041268, 3.868334, 15.270947, 2.89365],
                               'std': [1.278452, 1.750648, 1.426032, 1.103365, 8.208313, 2.018305],
                               'median_raw': [171.0, 45.0, 95.0, 59.0, 15.0, 24.0]},
                 'EEE 2014B': {'n': 601,
                               'mean': [4.641497, 3.141519, 3.820622, 3.726087, 14.25624, 3.026639],
                               'std': [1.215687, 1.687772, 1.540013, 1.024502, 7.881681, 1.90756],
                               'median_raw': [143.0, 31.0, 89.0, 47.0, 14.0, 29.0]},
                 'EEE 2014J': {'n': 1007,
                               'mean': [4.71083, 3.310521, 3.808973, 3.822837, 14.939424, 2.8516],
                               'std': [1.267615, 1.698976, 1.557436, 1.062026, 7.832447, 1.967754],
                               'median_raw': [154.0, 39.0, 87.0, 56.0, 15.0, 19.0]},
                 'FFF 2013B': {'n': 1442,
                               'mean': [5.194783, 4.422725, 3.329808, 4.138811, 18.169209, 3.970405],
                               'std': [1.215955, 1.513897, 2.022966, 1.133457, 9.407157, 1.9023],
                               'median_raw': [229.5, 118.0, 62.0, 75.0, 18.0, 80.0]},
                 'FFF 2013J': {'n': 1964,
                               'mean': [5.027783, 4.339811, 3.286123, 4.098655, 17.594705, 3.655247],
                               'std': [1.244611, 1.597267, 2.053758, 1.111491, 9.259528, 1.822224],
                               'median_raw': [194.0, 107.0, 63.5, 71.0, 18.0, 60.0]},
                 'FFF 2014B': {'n': 1291,
                               'mean': [4.900783, 4.089273, 3.333857, 3.952528, 16.462432, 3.267508],
                               'std': [1.399517, 1.620985, 2.018352, 1.167381, 9.612852, 1.965922],
                               'median_raw': [183.0, 86.0, 64.0, 61.0, 16.0, 45.0]},
                 'FFF 2014J': {'n': 1846,
                               'mean': [5.050845, 4.261875, 3.38818, 4.071538, 17.79415, 3.519394],
                               'std': [1.351024, 1.576958, 2.014451, 1.143908, 9.432567, 1.853193],
                               'median_raw': [222.0, 101.0, 66.0, 70.0, 18.0, 49.0]}},
 'behavior_centroids_z': [[-1.7549, -1.5416, -1.2187, -1.7891, -1.3173, -1.0201],
                          [-0.0267, -0.2045, -0.1621, -0.1376, -0.4133, -0.2948],
                          [0.6543, 0.7862, 0.622, 0.7959, 0.9503, 0.7064]],
 'risk_features': ['imd', 'education', 'prev_attempts', 'credits_log', 'reg_lead_days', 'early_score', 'early_submit_rate'],
 'risk_mean': [4.3234, 1.7979, 0.1705, 4.2986, 67.6859, 65.5751, 0.8808],
 'risk_std': [2.7594, 0.7552, 0.4726, 0.4079, 46.4857, 30.0165, 0.3041],
 'risk_centroids_z': [[-0.1932, -0.1986, 0.0021, -0.0959, -0.0222, -2.0087, -2.5335],
                      [-0.1445, -0.1733, 2.3746, 0.5612, -0.0214, 0.1581, 0.3216],
                      [0.0586, -0.1453, -0.2987, 0.0364, 1.4715, 0.2261, 0.3237],
                      [-0.7108, -0.399, -0.3598, 0.0553, -0.4524, 0.2173, 0.3714],
                      [0.7915, 0.6279, -0.337, -0.2463, -0.4734, 0.3961, 0.3345]],
 'cell_at_risk': [[0.9567, 0.7446, 0.6237, 0.6398, 0.5221], [0.8276, 0.5697, 0.458, 0.5056, 0.3489], [0.6028, 0.4015, 0.2504, 0.3001, 0.1814]],
 'cell_n': [[1641, 603, 287, 533, 429], [1102, 1299, 2024, 3592, 3468], [214, 807, 2336, 3056, 3424]],
 'persona_at_risk': [0.791010592613799, 0.48802786242925555, 0.2618684558300295],
 'risk_at_risk': [0.8829895164017585, 0.5585086747877446, 0.36389068216053366, 0.4280740843893608, 0.28069935801120066],
 'base_rate': 0.44102357445093693,
 'style_shares': [[0.27, 0.44, 0.08, 0.21], [0.31, 0.15, 0.37, 0.17], [0.54, 0.15, 0.09, 0.23]],
 'style_at_risk': [0.345, 0.418, 0.457],
 'n_train': 24815}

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
