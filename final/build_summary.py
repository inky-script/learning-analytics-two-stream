"""Ban tom tat de tai 1-2 trang (Word). Chay: python build_summary.py"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from docx_helpers import Doc, J, C, L

HERE = Path(__file__).resolve().parent; OU = HERE.parent / "oulad/outputs"
R = json.loads((OU / "results.json").read_text(encoding="utf-8")); S = json.loads((OU / "style_check.json").read_text())
f = lambda x, d=2: f"{float(x):.{d}f}"; pct = lambda x, d=0: f"{float(x):.{d}f}%"; th = lambda n: f"{n:,}".replace(",", ".")
Q1, Q2, Q3 = R["rq1"], R["rq2"], R["rq3"]; cell = Q3["at_risk"]; ar2 = [a["rate"] for a in Q2["at_risk"]]
D = Doc(12, 1.15, "Tóm tắt đề tài NCKH sinh viên")
D.center("TÓM TẮT ĐỀ TÀI NGHIÊN CỨU KHOA HỌC SINH VIÊN", 14, True)
D.center("PHÂN TÍCH HÀNH VI HỌC TẬP TRÊN HỆ THỐNG LMS BẰNG KỸ THUẬT PHÂN CỤM KẾT HỢP LEARNING ANALYTICS NHẰM ĐỀ XUẤT LỘ TRÌNH HỌC TẬP CÁ NHÂN HÓA", 12.5, True, before=4)
D.center("Sinh viên thực hiện: [Họ tên – MSSV – Lớp] · Giảng viên hướng dẫn: [Họ tên GVHD]", 11, italic=True)
D.h2("1. Đặt vấn đề")
D.p(f"Dữ liệu LMS ngày càng phong phú nhưng hiếm khi được chuyển thành hành động sư phạm kịp thời. Trong dữ liệu nghiên cứu, {pct(Q2['base_rate'] * 100, 1)} lượt đăng ký còn theo học sau 5 tuần "
    "vẫn kết thúc bằng rút khóa hoặc trượt. Đề tài đề xuất kiến trúc Learning Analytics **hai luồng** trả lời đồng thời hai câu hỏi: *ai cần hỗ trợ gấp* (luồng rủi ro) và *nên hỗ trợ bằng cách nào* (luồng hành vi).")
D.h2("2. Mục tiêu và câu hỏi nghiên cứu")
D.b("**RQ1:** Dữ liệu tương tác LMS hình thành những Behavior Personas nào khi loại trừ biến nhân khẩu học?")
D.b("**RQ2:** Các Risk Profiles từ dữ liệu học thuật – kinh tế xã hội giai đoạn đầu phản ánh rủi ro bỏ học/trượt như thế nào?")
D.b("**RQ3:** Làm thế nào chuyển Personas và Risk Profiles thành luật IF-THEN cho Dashboard cảnh báo sớm?")
D.h2("3. Dữ liệu và phương pháp")
D.p(f"Thực hiện theo quy trình *Thử nghiệm và Thích ứng*: thăm dò trên xAPI-Edu-Data và UCI 697, thẩm định dữ liệu, rồi chuyển sang dữ liệu chính **OULAD** "
    f"({th(R['n'])} lượt đăng ký, {th(R['n_students_unique'])} sinh viên, {R['n_presentations']} lớp học phần), bộ dữ liệu có hành vi và kết cục của cùng sinh viên. "
    f"Mọi đặc trưng chỉ dùng dữ liệu đến **ngày {R['cutoff_day']}** để chống rò rỉ thông tin; hành vi được chuẩn hóa trong từng lớp học phần. Phân cụm K-Means có kiểm tra độ ổn định, "
    "so sánh với mô hình null Gaussian và HDBSCAN; kiểm định Chi-square, Cramér's V, AUC (CV 5-fold), kiểm định tỷ số hợp lý; cây quyết định để rút luật.")
D.h2("4. Kết quả chính")
D.b(f"**RQ1:** 3 Behavior Personas theo cường độ (Disengaged {pct(Q1['sizes'][0] / R['n'] * 100)}, Intermittent, Highly Engaged; rủi ro {pct(Q1['at_risk'][0] * 100)} → {pct(Q1['at_risk'][2] * 100)}; "
    f"V = {f(Q1['chi2']['V'])}) và 3 phong cách học (Social Learners, Self-testers, Content Consumers). Kiểm tra null cho thấy cường độ là phổ liên tục, còn phong cách là cấu trúc thật.")
D.b(f"**RQ2:** 5 Risk Profiles; nhóm *bỏ lỡ bài đánh giá đầu tiên* có rủi ro **{pct(ar2[0] * 100)}**. Liên hệ với kết cục: χ²({Q2['chi2_binary']['dof']}) = {f(Q2['chi2_binary']['chi2'], 1)}, "
    f"p < .001, **Cramér's V = {f(Q2['chi2_binary']['V'])}**.")
D.b(f"**RQ3:** ma trận 15 ô kiểm chứng trên cùng sinh viên, rủi ro từ {pct(min(min(r) for r in cell) * 100)} đến {pct(max(max(r) for r in cell) * 100)}. Hai luồng bổ sung thông tin cho nhau: "
    f"AUC tăng từ **{f(Q3['auc_risk_only'])} lên {f(Q3['auc_persona_plus_risk'])}** (LR test, p < .001). Bảy luật IF-THEN; tầng cảnh báo ĐỎ đạt độ chính xác khoảng 82%.")
D.b("**Sản phẩm:** Dashboard demo \"Radar Cảnh báo Học tập\" gán persona, hồ sơ rủi ro và gợi ý hành động cho sinh viên, giảng viên, cố vấn học tập.")
D.h2("5. Tính mới và đóng góp")
D.b("Kiểm chứng thực nghiệm giá trị gia tăng của kiến trúc hai luồng trên cùng người học.")
D.b("Quy trình kiểm tra tính hợp lý của cụm (null, HDBSCAN, độ ổn định), từ đó đề xuất persona hai tầng cường độ – phong cách.")
D.b("Luật can thiệp minh bạch kèm tỷ lệ rủi ro thực tế; không dùng biến nhân khẩu học, kiểm toán công bằng cho thấy liên hệ rất nhỏ với giới tính, tuổi, khuyết tật (V ≤ 0.12).")
D.h2("6. Khả năng ứng dụng")
D.p("Nhà trường có thể đặt mốc rà soát học vụ ở tuần 5, ưu tiên liên hệ sinh viên chưa nộp bài đánh giá đầu tiên hoặc gần như vắng mặt trên LMS, và chọn hình thức hỗ trợ theo nguyên nhân rủi ro. "
    "Mã nguồn tái lập toàn bộ và Dashboard chạy trên trình duyệt, không cần máy chủ.")
D.p("**Từ khóa:** Learning Analytics; phân cụm; cảnh báo sớm; Behavior Personas; Risk Profiles; OULAD; luật IF-THEN.", indent=False)
out = HERE / "TomTat_DeTai_NCKH.docx"; D.save(out, update_fields=False); print("Wrote", out)
