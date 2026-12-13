"""Bao cao tong ket de tai NCKH sinh vien (Word). Doc ket qua tu oulad/outputs va cac thu muc rq1, rq2, rq3.
Chay: python build_final_report.py
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from docx_helpers import Doc, J, C, L, Cm

HERE = Path(__file__).resolve().parent; LA = HERE.parent; OU = LA / "oulad/outputs"
jl = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
R = jl(OU / "results.json"); S = jl(OU / "style_check.json")
X1 = jl(LA / "rq1/outputs/results.json"); X2 = jl(LA / "rq2/outputs_weighted/results.json"); X3 = jl(LA / "rq3/outputs/rq3_verification.json")
f = lambda x, d=2: f"{float(x):.{d}f}"
pct = lambda x, d=1: f"{float(x):.{d}f}%"
sgn = lambda x, d=2: ("+" if x >= 0 else "") + f(x, d)
th = lambda n: f"{n:,}".replace(",", ".")
N = R["n"]; K1, K2 = R["K1"], R["K2"]; Q1, Q2, Q3 = R["rq1"], R["rq2"], R["rq3"]; VI = R["labels"]
BF = ["content", "forum", "quiz", "homepage", "active_days", "prestart_clicks"]
RF = ["imd", "education", "prev_attempts", "credits_log", "reg_lead_days", "early_score", "early_submit_rate"]
FR = ["Distinction", "Pass", "Fail", "Withdrawn"]
BN = [("Disengaged Learners", "Người học rút lui sớm"), ("Intermittent Engagers", "Người học gắn kết ngắt quãng"), ("Highly Engaged Learners", "Người học gắn kết cao")]
RN = [("Early-Assessment Non-submitters", "Bỏ lỡ đánh giá sớm"), ("Course Repeaters", "Người học lại"), ("Early Planners", "Đăng ký sớm, chủ động"),
      ("Socio-economically Disadvantaged", "Bất lợi kinh tế – xã hội"), ("Socio-economically Advantaged", "Thuận lợi kinh tế – xã hội")]
mn = Q2["mean"]
assert mn[0][6] < .5 and mn[1][2] > .7 and mn[2][4] > 110 and mn[3][0] < 3 and mn[4][0] > 5.5   # ten khop du lieu
B = lambda i: f"B{i+1} {BN[i][0]}"; Rn = lambda c: f"R{c+1} {RN[c][0]}"
ar1 = Q1["at_risk"]; ar2 = [a["rate"] for a in Q2["at_risk"]]; cell = Q3["at_risk"]; celln = Q3["n"]
s3 = S["3"]; STY = {0: ("Social Learners", "học qua thảo luận"), 1: ("Self-testers", "tự kiểm tra"), 2: ("Content Consumers", "tiêu thụ nội dung")}
heat = lambda v: "F8D7DA" if v >= .6 else "FDE2C8" if v >= .45 else "FFF3CD" if v >= .3 else "D4EDDA"
TITLE = "PHÂN TÍCH HÀNH VI HỌC TẬP TRÊN HỆ THỐNG LMS BẰNG KỸ THUẬT PHÂN CỤM KẾT HỢP LEARNING ANALYTICS NHẰM ĐỀ XUẤT LỘ TRÌNH HỌC TẬP CÁ NHÂN HÓA"
D = Doc(13, 1.5, "Báo cáo tổng kết đề tài NCKH sinh viên")

# ====================================================================== BIA
for t, sz, b, it, bf in [("BỘ GIÁO DỤC VÀ ĐÀO TẠO", 13, True, False, 0), ("TRƯỜNG [TÊN TRƯỜNG]", 13, True, False, 0), ("KHOA [TÊN KHOA]", 13, True, False, 0),
                         ("BÁO CÁO TỔNG KẾT", 16, True, False, 90), ("ĐỀ TÀI NGHIÊN CỨU KHOA HỌC SINH VIÊN", 15, True, False, 4),
                         (TITLE, 16, True, False, 36),
                         ("Kiến trúc Learning Analytics hai luồng: Behavior Personas × Risk Profiles", 13, False, True, 12),
                         ("Lĩnh vực: Khoa học Giáo dục – Khoa học Dữ liệu", 13, False, False, 70),
                         ("Sinh viên thực hiện: [Họ và tên – MSSV – Lớp]", 13, False, False, 4), ("Giảng viên hướng dẫn: [Học hàm, học vị, họ và tên]", 13, False, False, 4),
                         ("[Thành phố], tháng 11 năm 2026", 13, False, True, 90)]:
    D.center(t, sz, b, it, bf)
D.page_break()

# ====================================================================== MUC LUC, DANH MUC
D.center("MỤC LỤC", 14, True); D.toc(r'TOC \o "1-3" \h \z \u'); D.page_break()
D.center("DANH MỤC BẢNG", 14, True); D.toc(r'TOC \h \z \t "BangCaption,1"')
D.center("DANH MỤC HÌNH", 14, True, before=18); D.toc(r'TOC \h \z \t "HinhCaption,1"'); D.page_break()
D.center("DANH MỤC TỪ VIẾT TẮT", 14, True)
D.table(["Viết tắt", "Tiếng Anh", "Tiếng Việt"], [
    ["LA", "Learning Analytics", "Phân tích học tập"], ["EDM", "Educational Data Mining", "Khai phá dữ liệu giáo dục"],
    ["LMS / VLE", "Learning Management System / Virtual Learning Environment", "Hệ thống quản lý học tập / Môi trường học tập ảo"],
    ["OULAD", "Open University Learning Analytics Dataset", "Bộ dữ liệu phân tích học tập của Open University"],
    ["IMD", "Index of Multiple Deprivation", "Chỉ số thiếu thốn đa chiều (theo khu vực sống)"],
    ["ARI", "Adjusted Rand Index", "Chỉ số Rand hiệu chỉnh"], ["AUC", "Area Under the ROC Curve", "Diện tích dưới đường cong ROC"],
    ["CV", "Cross-validation", "Kiểm định chéo"], ["GMM", "Gaussian Mixture Model", "Mô hình hỗn hợp Gauss"],
    ["HDBSCAN", "Hierarchical Density-Based Spatial Clustering", "Phân cụm mật độ phân cấp"], ["LR test", "Likelihood-ratio test", "Kiểm định tỷ số hợp lý"],
    ["KTC", "Confidence interval", "Khoảng tin cậy"], ["SV / GV / CVHT", "–", "Sinh viên / Giảng viên / Cố vấn học tập"]], [2.2, 6, 6], left=(0, 1, 2))
D.page_break()

# ====================================================================== THONG TIN KET QUA
D.center("THÔNG TIN KẾT QUẢ NGHIÊN CỨU CỦA ĐỀ TÀI", 14, True)
D.table(["Mục", "Nội dung"], [
    ["Tên đề tài", TITLE.capitalize()],
    ["Sinh viên thực hiện", "[Họ tên, MSSV, lớp, khoa]"], ["Giảng viên hướng dẫn", "[Họ tên GVHD]"],
    ["Mục tiêu", "Xây dựng và kiểm chứng một kiến trúc Learning Analytics hai luồng: (1) nhận diện Behavior Personas từ dữ liệu tương tác LMS; "
                 "(2) xác định Risk Profiles từ dữ liệu học thuật – kinh tế xã hội giai đoạn đầu; (3) chuyển hóa thành luật IF-THEN cho Dashboard cảnh báo sớm."],
    ["Tính mới và sáng tạo", "• Kiểm chứng thực nghiệm kiến trúc hai luồng trên cùng một sinh viên (AUC tăng từ " + f(Q3["auc_risk_only"]) + " lên " + f(Q3["auc_persona_plus_risk"]) + ").\n"
                             "• Quy trình kiểm tra tính hợp lý của cụm (mô hình null, HDBSCAN, độ ổn định), tách persona thành hai tầng cường độ – phong cách.\n"
                             "• Chuẩn hóa hành vi trong từng lớp học phần và mốc cảnh báo cố định (ngày 35) chống rò rỉ thông tin.\n"
                             "• Quy trình thẩm định dữ liệu trước khi mô hình hóa, dẫn tới quyết định đổi dữ liệu có căn cứ."],
    ["Kết quả", f"{K1} Behavior Personas và 3 phong cách học (OULAD, N = {th(N)}); {K2} Risk Profiles liên hệ với kết cục (χ², p < .001, Cramér's V = {f(Q2['chi2_binary']['V'])}); "
                f"ma trận 15 ô với tỷ lệ rủi ro {pct(min(min(r) for r in cell) * 100, 0)}–{pct(max(max(r) for r in cell) * 100, 0)}; 7 luật IF-THEN; Dashboard demo tương tác."],
    ["Đóng góp và khả năng ứng dụng", "Cung cấp quy trình và công cụ cảnh báo sớm có thể giải thích cho cố vấn học tập; mã nguồn tái lập toàn bộ; có thể triển khai trên LMS ghi log theo ngày."],
    ["Công bố liên quan", "[Nếu có]"]], [3.4, 11.2], left=(0, 1), size=11)
D.page_break()

# ====================================================================== MO DAU
D.h1("MỞ ĐẦU", chapter=False)
D.h2("1. Tính cấp thiết của đề tài")
D.p("Học tập trên hệ thống quản lý học tập (LMS) tạo ra một lượng lớn dấu vết hành vi của người học: lượt truy cập tài liệu, bài đăng thảo luận, kết quả quiz, thời điểm nộp bài. "
    "Learning Analytics (LA) được định nghĩa là việc đo lường, thu thập, phân tích và báo cáo dữ liệu về người học và bối cảnh của họ nhằm hiểu và tối ưu hóa việc học (Siemens & Long, 2011). "
    "Tuy vậy, khoảng cách giữa \"có dữ liệu\" và \"có hành động sư phạm\" vẫn còn lớn. Nhiều hệ thống chỉ dừng ở biểu đồ mô tả, hoặc ở mô hình dự báo dạng hộp đen mà giảng viên khó tin tưởng và khó hành động theo.")
D.p("Bỏ học và trượt học phần là vấn đề tốn kém đối với người học lẫn nhà trường. Trong dữ liệu được phân tích ở đề tài này, "
    f"**{pct(Q2['base_rate'] * 100)} số lượt đăng ký** còn theo học sau 5 tuần đầu vẫn kết thúc bằng rút khóa hoặc trượt. Cảnh báo càng sớm thì cơ hội can thiệp càng lớn, "
    "nhưng cảnh báo chỉ có giá trị khi trả lời được hai câu hỏi: **ai cần hỗ trợ gấp** và **nên hỗ trợ bằng cách nào**. Đề tài đề xuất một kiến trúc hai luồng để trả lời đồng thời hai câu hỏi đó.")
D.h2("2. Tổng quan tình hình nghiên cứu")
D.h3("2.1. Tình hình nghiên cứu ngoài nước")
D.p("Hướng phân cụm hành vi người học được phát triển mạnh từ các nghiên cứu MOOC. Kizilcec, Piech và Schneider (2013) nhận diện các nhóm người học theo quỹ đạo tham gia "
    "(hoàn thành, kiểm tra thử, rút lui, lấy mẫu). Hướng cảnh báo sớm có các hệ thống tiêu biểu như Course Signals tại Purdue (Arnold & Pistilli, 2012). "
    "Bộ dữ liệu OULAD (Kuzilek, Hlosta & Zdrahal, 2017) trở thành chuẩn tham chiếu cho bài toán dự báo rủi ro sớm; Hlosta, Zdrahal và Zendulka (2017) đề xuất nhận diện sinh viên rủi ro ngay trong "
    "lượt học hiện tại. Về dự báo bỏ học dựa trên dữ liệu học vụ, Realinho và cộng sự (2022) công bố bộ dữ liệu UCI 697 của một trường đại học Bồ Đào Nha.")
D.p("Tuy vậy, phần lớn nghiên cứu xử lý **hoặc** hành vi **hoặc** rủi ro. Việc kết hợp hai góc nhìn thường được thực hiện bằng cách gộp mọi biến vào một mô hình dự báo, "
    "nên mất khả năng giải thích. Ngoài ra, nhiều nghiên cứu dùng K-Means mà không kiểm tra cụm thu được là nhóm tự nhiên hay chỉ là cách cắt một phổ liên tục. "
    "Gašević, Dawson và Siemens (2015) cảnh báo rằng LA phải gắn với lý thuyết học tập mới tạo ra hành động sư phạm có ý nghĩa.")
D.h3("2.2. Tình hình nghiên cứu trong nước")
D.p("Tại Việt Nam, khai phá dữ liệu giáo dục chủ yếu được ứng dụng để **dự báo kết quả học tập và nguy cơ thôi học từ điểm số và thông tin học vụ**. "
    "Nguyễn Thị Uyên và Nguyễn Minh Tâm (2019) dùng điểm thi đầu vào và điểm ba học kỳ đầu của hơn 555 sinh viên ngành Công nghệ thông tin, Trường Đại học Vinh, "
    "với hồi quy logistic và Naive Bayes để dự đoán khả năng bị buộc ngừng học, phục vụ cảnh báo sớm. Mai Thu Giang (2020) chọn lọc thuộc tính và xây dựng cây quyết định trên WEKA "
    "để dự báo kết quả cuối khóa tại Trường Đại học Kinh tế, Đại học Huế; thuật toán J48 cho kết quả phù hợp nhất với các thuộc tính giới tính, số tín chỉ tích lũy chuyên ngành và điểm trung bình học kỳ. "
    "Lưu Hoài Sang và cộng sự (2020) áp dụng mạng nơ-ron đa tầng trên dữ liệu hệ thống quản lý sinh viên và cho kết quả dự báo khá chính xác. "
    "Nguyễn Thị Thu Thủy và Nguyễn Thị Liệu (2023) dùng cây quyết định để xác định các yếu tố chính và dự báo thành tích của sinh viên năm thứ nhất. "
    "Đặng Ngọc Hùng và cộng sự (2024) khai phá dữ liệu người học tại Trường Đại học Công nghiệp Hà Nội: mô hình dùng thông tin nhân khẩu học và kết quả 4 học kỳ dự báo tốt nghiệp đúng hạn "
    "với tỷ lệ 88% và xếp loại tốt nghiệp 89%; khi dùng kết quả 6 học kỳ, các tỷ lệ tăng lên 90% và 95%.")
D.p("Số nghiên cứu khai thác **dữ liệu hành vi trên LMS** còn ít. Thái Chương và cộng sự (2024) dùng luật kết hợp trên dữ liệu học tập trực tuyến thực tế và cho thấy hoạt động Thông báo "
    "và Hội thảo trực tuyến tác động mạnh đến việc nộp bài, trong khi bài giảng văn bản, thảo luận và bài tập tự đánh giá có thể không tác động mạnh. "
    "Phạm Đức Thọ (2022) là nghiên cứu gần nhất với đề tài: phân tích cụm tương tác với học liệu trực tuyến của sinh viên trong một học phần tại Trường Đại học Hùng Vương "
    "và xác định ba cụm gồm sinh viên ít gắn kết, gắn kết vừa phải và gắn kết cao, khác nhau về thời gian tương tác với từng loại tài nguyên. "
    "Ở hướng ứng dụng, Nguyễn Thị Loan (2025) thí điểm mô hình kết hợp phân tích học tập và trí tuệ nhân tạo tại Trường Đại học Đồng Nai, nhận diện sinh viên có nguy cơ "
    "với độ chính xác 86% ngay trong sáu tuần đầu học kỳ; nhóm sinh viên được can thiệp có mức gắn kết và kết quả học tập tốt hơn nhóm đối chứng.")
D.h3("2.3. Khoảng trống nghiên cứu")
D.p("Từ tổng quan trên, có thể rút ra ba khoảng trống. **Thứ nhất**, các nghiên cứu trong nước chủ yếu dự báo kết quả từ điểm số và thông tin nhân khẩu học bằng cây quyết định, "
    "hồi quy logistic hoặc mạng nơ-ron; dữ liệu hành vi trên LMS ít được khai thác, và mới có một nghiên cứu phân cụm hành vi (Phạm Đức Thọ, 2022) với ba mức gắn kết. "
    "**Thứ hai**, cả trong và ngoài nước, hành vi và rủi ro thường được xét riêng lẻ hoặc gộp vào một mô hình hộp đen, nên chưa trả lời được câu hỏi *nên hỗ trợ sinh viên bằng cách nào*. "
    "**Thứ ba**, kết quả phân cụm hiếm khi được kiểm tra xem có phải nhóm tự nhiên hay không. "
    "Đề tài này hướng tới lấp các khoảng trống đó: kết hợp cụm hành vi với hồ sơ rủi ro trên cùng một quần thể sinh viên, kiểm tra tính hợp lý của cụm bằng mô hình null, "
    "và chuyển kết quả thành luật can thiệp IF–THEN được kiểm chứng bằng tỷ lệ rủi ro thực tế.")
D.h2("3. Mục tiêu nghiên cứu")
D.b("**Mục tiêu tổng quát:** xây dựng và kiểm chứng một kiến trúc Learning Analytics hai luồng, chuyển hóa dữ liệu LMS và dữ liệu học vụ thành lộ trình can thiệp cá nhân hóa trên Dashboard.")
D.b("**Mục tiêu cụ thể:** (i) nhận diện Behavior Personas từ dữ liệu tương tác, loại trừ biến nhân khẩu học; (ii) xác định Risk Profiles từ dữ liệu học thuật – kinh tế xã hội giai đoạn đầu và đánh giá mức liên hệ với kết cục; "
    "(iii) xây dựng và kiểm chứng hệ thống luật IF-THEN; (iv) xây dựng Dashboard demo.")
D.h2("4. Câu hỏi nghiên cứu")
D.b("**RQ1:** Các đặc trưng tương tác trên LMS định hình những nhóm hành vi học tập (Behavior Personas) nào khi loại trừ hoàn toàn yếu tố nhân khẩu học?")
D.b("**RQ2:** Các cụm hồ sơ sinh viên phân loại từ dữ liệu giai đoạn đầu phản ánh mức độ rủi ro (Risk Profiles) như thế nào đối với kết quả tốt nghiệp hoặc bỏ học?")
D.b("**RQ3:** Làm thế nào để thiết lập các quy tắc can thiệp (rule-based heuristics) từ Behavior Personas và Risk Profiles nhằm tự động đề xuất lộ trình học tập cá nhân hóa trên Dashboard?")
D.h2("5. Đối tượng và phạm vi nghiên cứu")
D.b("**Đối tượng:** hành vi tương tác trên LMS, đặc điểm học thuật – kinh tế xã hội và kết cục học tập của người học bậc đại học.")
D.b(f"**Phạm vi dữ liệu:** dữ liệu chính là OULAD ({th(N)} lượt đăng ký, {R['n_presentations']} lớp học phần, 2013–2014). Nghiên cứu thăm dò ban đầu dùng xAPI-Edu-Data (480 học sinh) và UCI 697 (4.424 sinh viên).")
D.b(f"**Phạm vi thời gian của đặc trưng:** 5 tuần đầu của học phần (đến ngày {R['cutoff_day']}), tương ứng với một hệ thống cảnh báo sớm.")
D.h2("6. Phương pháp nghiên cứu")
D.b("Phương pháp nghiên cứu tài liệu: tổng hợp lý thuyết về LA, gắn kết hành vi, mô hình bỏ học và phân cụm.")
D.b("Phương pháp thẩm định dữ liệu: đánh giá độ phù hợp của dữ liệu với câu hỏi nghiên cứu trước khi mô hình hóa.")
D.b("Phương pháp học máy không giám sát: K-Means, K-Medoids, Gaussian Mixture, Hierarchical (Ward), HDBSCAN; khoảng cách Gower cho dữ liệu hỗn hợp.")
D.b("Phương pháp thống kê: Chi-square, Cramér's V, phần dư hiệu chỉnh, Kruskal-Wallis, kiểm định tỷ số hợp lý, AUC với kiểm định chéo, độ ổn định bootstrap.")
D.b("Phương pháp thiết kế hệ thống: chuyển ranh giới cụm thành luật IF-THEN qua cây quyết định; xây dựng Dashboard demo.")
D.h2("7. Đóng góp của đề tài")
D.b("*Về khoa học:* đề xuất và kiểm chứng kiến trúc hai luồng; đưa ra quy trình kiểm tra tính hợp lý của cụm; tách persona thành hai tầng cường độ – phong cách.")
D.b("*Về thực tiễn:* cung cấp bộ luật cảnh báo sớm có tỷ lệ rủi ro thực tế đi kèm, Dashboard demo và mã nguồn tái lập cho nhà trường, cố vấn học tập.")
D.h2("8. Bố cục của báo cáo")
D.p("Ngoài phần Mở đầu, Kết luận, Tài liệu tham khảo và Phụ lục, báo cáo gồm 4 chương: Chương 1 trình bày cơ sở lý thuyết; Chương 2 trình bày dữ liệu, quá trình thẩm định và phương pháp; "
    "Chương 3 trình bày kết quả RQ1, RQ2, RQ3 và Dashboard; Chương 4 thảo luận, so sánh và nêu hạn chế.")
D.page_break()

# ====================================================================== CHUONG 1
D.h1("CHƯƠNG 1. CƠ SỞ LÝ THUYẾT")
D.h2("1.1. Learning Analytics và khai phá dữ liệu giáo dục")
D.p("Learning Analytics (LA) và Educational Data Mining (EDM) là hai cộng đồng nghiên cứu gần nhau. EDM chú trọng phát triển phương pháp khai phá tự động; LA chú trọng việc đưa kết quả phân tích "
    "về tay người học, giảng viên và nhà quản lý để ra quyết định (Baker & Inventado, 2014; Romero & Ventura, 2020). Clow (2012) mô tả LA như một chu trình bốn bước: người học tạo dữ liệu, "
    "dữ liệu được biến thành chỉ số, chỉ số dẫn tới can thiệp, can thiệp tác động trở lại người học. Giá trị của LA chỉ xuất hiện khi **vòng lặp được khép kín**. Đề tài này đặt RQ1 và RQ2 ở bước \"chỉ số\", "
    "còn RQ3 ở bước \"can thiệp\".")
D.h2("1.2. Gắn kết hành vi và các khung lý thuyết diễn giải")
D.p("Fredricks, Blumenfeld và Paris (2004) phân biệt ba thành phần của gắn kết học tập: hành vi, cảm xúc và nhận thức. Dữ liệu log LMS là đại lượng gián tiếp của **gắn kết hành vi**. "
    "Để diễn giải log vượt ra ngoài mức \"nhiều hay ít\", đề tài sử dụng thêm hai khung:")
D.b("**ICAP** (Chi & Wylie, 2014): mức học tập tăng dần theo phương thức gắn kết Passive (tiếp nhận) → Active (thao tác) → Constructive (tạo sản phẩm) → Interactive (đồng kiến tạo). "
    "Đọc tài liệu tương ứng phương thức Passive/Active; làm quiz là Active; thảo luận là Interactive.")
D.b("**Community of Inquiry** (Garrison, Anderson & Archer, 2000): học tập trực tuyến hiệu quả cần hiện diện nhận thức, hiện diện xã hội và hiện diện giảng dạy.")
D.p("Với hành vi \"có mặt nhưng không đầu tư vào nội dung\", đề tài tham chiếu cách tiếp cận học sâu – học bề mặt (Biggs, Kember & Leung, 2001).")
D.h2("1.3. Lý thuyết về bỏ học và rủi ro học thuật")
D.p("Mô hình hội nhập của Tinto (1975) xem bỏ học là hệ quả của mức hội nhập học thuật và xã hội thấp; kết quả học tập năm đầu là chỉ báo trực tiếp của hội nhập học thuật. "
    "Bean và Metzner (1985) bổ sung mô hình cho sinh viên phi truyền thống (lớn tuổi, đi làm, học bán thời gian), trong đó các yếu tố **môi trường** như tài chính, công việc, gia đình có thể lấn át yếu tố xã hội. "
    "Bối cảnh đào tạo từ xa của OULAD rất gần với mô tả của Bean và Metzner. Hai mô hình này định hướng việc chọn biến cho luồng rủi ro: kết quả đánh giá sớm (hội nhập học thuật), "
    "học lại và tín chỉ đăng ký (gánh nặng học tập), chỉ số IMD (môi trường kinh tế – xã hội).")
D.h2("1.4. Phân cụm và đánh giá cụm")
D.p("**K-Means** (MacQueen, 1967) chia dữ liệu thành k cụm bằng cách tối thiểu tổng bình phương khoảng cách tới tâm cụm. **K-Medoids** (Kaufman & Rousseeuw, 1990) dùng medoid là một điểm dữ liệu thật, "
    "bền hơn với ngoại lai và dùng được với ma trận khoảng cách bất kỳ, trong đó có **khoảng cách Gower** cho dữ liệu hỗn hợp liên tục – nhị phân (Gower, 1971). **HDBSCAN** (Campello, Moulavi & Sander, 2013) "
    "tìm cụm như các vùng mật độ cao và gán điểm thưa là nhiễu.")
D.p("Một hạn chế ít được nhắc tới của K-Means là thuật toán **luôn trả về k cụm, kể cả khi dữ liệu không có cấu trúc cụm**. Vì vậy đề tài đánh giá cụm theo bốn lớp bằng chứng:")
D.b("*Chất lượng hình học:* Silhouette (Rousseeuw, 1987), Davies-Bouldin, Calinski-Harabasz.")
D.b("*Độ ổn định:* ARI (Hubert & Arabie, 1985) và Jaccard theo từng cụm (Hennig, 2007) qua các lần lấy mẫu lại.")
D.b("*So với mô hình null:* Silhouette của dữ liệu thật so với dữ liệu Gaussian cùng trung bình và hiệp phương sai, vốn không có cụm.")
D.b("*Giá trị ngoài:* liên hệ với kết cục học tập (Chi-square, Cramér's V, phần dư hiệu chỉnh; Agresti, 2013) và khả năng dự báo (AUC).")
D.h2("1.5. Hệ thống luật can thiệp")
D.p("Luật IF-THEN có ưu điểm minh bạch và kiểm soát được. Wise (2014) nhấn mạnh rằng can thiệp dựa trên LA phải được thiết kế cùng mô hình sư phạm, không chỉ hiển thị con số. "
    "Đề tài dùng cây quyết định CART (Breiman và cộng sự, 1984) để diễn đạt ranh giới cụm thành ngưỡng dễ hiểu, sau đó gắn mỗi tổ hợp Persona × Risk với hành động, kênh hiển thị và mức ưu tiên.")
D.h2("Tiểu kết Chương 1")
D.p("Chương 1 xác lập cơ sở cho thiết kế hai luồng: luồng hành vi dựa trên lý thuyết gắn kết (ICAP, CoI), luồng rủi ro dựa trên mô hình bỏ học (Tinto; Bean & Metzner), "
    "và tầng hợp nhất dựa trên chu trình LA cùng nguyên tắc thiết kế can thiệp sư phạm. Chương cũng xác định yêu cầu đánh giá cụm nghiêm ngặt để tránh các cụm nhân tạo.")
D.page_break()

# ====================================================================== CHUONG 2
D.h1("CHƯƠNG 2. DỮ LIỆU VÀ PHƯƠNG PHÁP NGHIÊN CỨU")
D.h2("2.1. Quy trình nghiên cứu tổng thể")
D.p("Đề tài được thực hiện theo quy trình **Thử nghiệm và Thích ứng** gồm năm bước:")
for s in ["**Bước 1 – Thăm dò:** chạy toàn luồng RQ1 → RQ3 trên hai bộ dữ liệu ban đầu (xAPI-Edu-Data cho RQ1, UCI 697 cho RQ2).",
          "**Bước 2 – Thẩm định dữ liệu:** đánh giá độ phù hợp, phát hiện các điểm nghẽn cấu trúc.",
          "**Bước 3 – Thích ứng:** bổ sung OULAD, bộ dữ liệu có hành vi và kết cục của cùng sinh viên, làm dữ liệu chính.",
          "**Bước 4 – Thực nghiệm chính:** RQ1, RQ2, RQ3 trên OULAD, kèm kiểm tra tính hợp lý của cụm.",
          "**Bước 5 – Ứng dụng:** chuyển kết quả thành luật IF-THEN và Dashboard demo."]:
    D.b(s)
D.h2("2.2. Nghiên cứu thăm dò và thẩm định dữ liệu ban đầu")
D.p("Ở giai đoạn đầu, đề tài sử dụng **xAPI-Edu-Data** (Amrieh, Hamtini & Aljarah, 2016) gồm 480 học sinh với 4 chỉ số tương tác, và **UCI 697** (Realinho và cộng sự, 2022) gồm 4.424 sinh viên với 36 biến học vụ – kinh tế xã hội. "
    "Kết quả thăm dò được tóm tắt ở Mục 3.1. Quá trình thẩm định chỉ ra ba điểm nghẽn:")
D.table_cap("Các điểm nghẽn của dữ liệu ban đầu")
D.table(["Điểm nghẽn", "Bằng chứng", "Hệ quả"], [
    ["Hai bộ dữ liệu không có sinh viên chung", "Hai quần thể khác quốc gia, cấp học; không có khóa liên kết", "Không kiểm chứng được tầng hợp nhất RQ3"],
    ["xAPI có độ sâu đo lường thấp, lệch quần thể", "Chỉ 4 biến tổng hợp, không có thời gian; 93% học sinh tiểu học – THCS; Hopkins = 0.66", "Persona khó khái quát sang đại học"],
    ["UCI không có dữ liệu hành vi, mốc sớm nhất là cuối HK1", "Biến học kỳ theo tổng kết; biến định danh mã hóa số; nhãn Enrolled bị kiểm duyệt", "Luồng rủi ro không có góc nhìn hành vi"]],
    [4, 5.6, 4.6], left=(0, 1, 2))
D.p("Từ đó, đề tài bổ sung **OULAD** làm dữ liệu chính, đồng thời giữ kết quả xAPI – UCI như một nghiên cứu thăm dò và để so sánh.")
D.h2("2.3. Bộ dữ liệu OULAD")
D.p(f"OULAD (Kuzilek, Hlosta & Zdrahal, 2017) gồm 7 bảng liên kết, mô tả {th(R['n_raw'])} lượt đăng ký của sinh viên Open University (Anh) trong 7 học phần, 22 lượt mở lớp, giai đoạn 2013–2014, giấy phép CC-BY 4.0. "
    "Dữ liệu được tải từ bản lưu trữ chính thức trên Figshare và kiểm tra mã MD5 trước khi sử dụng.")
D.table_cap("Các bảng của OULAD và cách sử dụng")
D.table(["Bảng", "Nội dung", "Sử dụng"], [
    ["studentInfo", "Nhân khẩu học, IMD band, trình độ, số lần học lại, tín chỉ, final_result", "RQ2, Target, kiểm toán công bằng"],
    ["studentRegistration", "Ngày đăng ký, ngày rút khóa", "RQ2; lọc quần thể"],
    ["studentVle, vle", "Số click theo ngày và loại hoạt động (10,6 triệu dòng)", "RQ1"],
    ["assessments, studentAssessment", "Hạn nộp, ngày nộp, điểm từng bài đánh giá", "RQ2"],
    ["courses", "Độ dài lượt mở lớp", "Mô tả"]], [3.6, 6.6, 4], left=(0, 1, 2))
D.h2("2.4. Thiết kế chống rò rỉ thông tin và tiền xử lý")
for s in [f"**Mốc cảnh báo cố định ở ngày {R['cutoff_day']}.** Mọi đặc trưng chỉ dùng dữ liệu có ngày ≤ {R['cutoff_day']}.",
          f"**Lọc quần thể:** loại {th(R['excluded_withdrawn_before_cutoff'])} lượt đăng ký đã rút trước mốc (không còn đối tượng cảnh báo) và {th(R['excluded_GGG'])} lượt của học phần GGG "
          f"(bài đánh giá đầu tiên ở ngày 61). Quần thể còn lại: **{th(N)} lượt đăng ký**, {th(R['n_students_unique'])} sinh viên, {R['n_presentations']} lớp học phần.",
          "**Chuẩn hóa hành vi trong từng lớp học phần:** số click được biến đổi log(1 + x) rồi chuẩn hóa z trong từng lớp, nhằm loại ảnh hưởng của thiết kế học phần (số tài nguyên, có hay không có quiz).",
          f"**Dữ liệu khuyết:** IMD khuyết {pct(R['imd_missing_pct'])} được thay bằng trung vị. Sinh viên không có hoạt động VLE ({pct(R['no_vle_activity_pct'])}) được giữ lại vì đây là tín hiệu rút lui.",
          "**Tách biệt hai luồng:** luồng rủi ro không dùng biến hành vi VLE; giới tính, tuổi, khuyết tật, vùng không tham gia mô hình nào."]:
    D.b(s)
D.h2("2.5. Biến số nghiên cứu")
D.table_cap("Biến số của hai luồng phân tích")
D.table(["Luồng", "Biến", "Định nghĩa (đến ngày 35)"], [
    ["RQ1 – Hành vi", VI["content"], "Tổng click vào oucontent, resource, subpage, page, url, dataplus, glossary…"],
    ["", VI["forum"], "Tổng click vào forumng, oucollaborate, ouelluminate, ouwiki"],
    ["", VI["quiz"], "Tổng click vào quiz, externalquiz, questionnaire, repeatactivity"],
    ["", VI["homepage"], "Tổng click vào trang chủ học phần (theo dõi, định hướng)"],
    ["", VI["active_days"], "Số ngày có ít nhất một click (độ đều đặn)"],
    ["", VI["prestart_clicks"], "Click trước ngày khai giảng (chuẩn bị sớm)"],
    ["RQ2 – Rủi ro", VI["imd"], "IMD band 0–9 (0 = 10% khu vực thiếu thốn nhất)"],
    ["", VI["education"], "Trình độ cao nhất trước khi học (0 = không bằng cấp … 4 = sau đại học)"],
    ["", VI["prev_attempts"], "Số lần đã học học phần (cắt ở 3)"], ["", VI["credits_log"], "Logarit số tín chỉ đăng ký trong kỳ"],
    ["", VI["reg_lead_days"], "Số ngày đăng ký trước khai giảng (0–200)"],
    ["", VI["early_score"], "Điểm trung bình các bài có hạn ≤ ngày 35 (bài không nộp = 0)"],
    ["", VI["early_submit_rate"], "Tỷ lệ bài có hạn ≤ ngày 35 được nộp trước mốc"],
    ["Target", "at-risk", "final_result ∈ {Withdrawn, Fail}; so sánh với {Pass, Distinction}"]], [2.6, 4.4, 7.2], left=(0, 1, 2), size=10.5)
D.h2("2.6. Phương pháp phân cụm và đánh giá")
D.b("**Thuật toán chính:** K-Means (n_init = 50) cho cả hai luồng, phù hợp với quy mô gần 25 nghìn lượt đăng ký.")
D.b("**Chọn k (k = 2…8):** quy tắc khai báo trước, trong các k > 2 có mọi cụm đạt Jaccard ổn định ≥ 0.75 (lấy mẫu con 50%, 10 lần), chọn k có Silhouette cao nhất. Tham chiếu thêm Davies-Bouldin, Calinski-Harabasz, BIC của GMM.")
D.b("**Kiểm tra tính hợp lý:** so Silhouette với mô hình null Gaussian (10 lần); chạy HDBSCAN trên mẫu 6.000 điểm; đánh giá độ ổn định 20 lần cho nghiệm cuối.")
D.b("**Tinh chỉnh đặc trưng cho RQ1:** phân cụm trên tỷ trọng click theo nhóm hoạt động để tách phong cách khỏi cường độ.")
D.h2("2.7. Phương pháp kiểm định và xây dựng luật")
D.b("Chi-square độc lập giữa nhãn cụm và kết cục, kèm Cramér's V, phần dư hiệu chỉnh, khoảng tin cậy Wilson cho tỷ lệ rủi ro.")
D.b("Hồi quy logistic với kiểm định chéo 5-fold để đo AUC; kiểm định tỷ số hợp lý để kiểm tra mỗi luồng có bổ sung thông tin cho luồng kia hay không.")
D.b("Cây quyết định độ sâu 3 (lá ≥ 200 quan sát) để diễn đạt ranh giới cụm thành ngưỡng; đánh giá bằng kiểm định chéo.")
D.b("Kiểm toán công bằng: Cramér's V giữa nhãn cụm và giới tính, nhóm tuổi, khuyết tật, vùng.")
D.h2("2.8. Công cụ")
D.p("Python 3.10 với pandas, scikit-learn 1.7, SciPy 1.15, matplotlib; python-docx để sinh báo cáo; HTML/JavaScript cho Dashboard demo. Toàn bộ mã nguồn dùng seed cố định (42) để tái lập kết quả (Phụ lục A).")
D.h2("Tiểu kết Chương 2")
D.p("Chương 2 trình bày quá trình từ dữ liệu ban đầu, qua thẩm định, tới thiết kế thực nghiệm trên OULAD với các biện pháp chống rò rỉ thông tin, chuẩn hóa trong lớp và bộ tiêu chí đánh giá cụm nhiều lớp.")
D.page_break()

# ====================================================================== CHUONG 3
D.h1("CHƯƠNG 3. KẾT QUẢ NGHIÊN CỨU")
D.h2("3.1. Kết quả nghiên cứu thăm dò trên xAPI-Edu-Data và UCI 697")
c1x = next(r for r in X1["posthoc"] if r["variable"] == "Class")
D.p(f"Trên xAPI-Edu-Data, K-Medoids với k = {X1['K']} cho ba persona \"Trầm mặc / Thụ động\", \"Tự học thầm lặng\", \"Chủ động toàn diện\" (Silhouette {f(X1['silhouette'], 3)}, ARI ổn định {f(X1['stability']['bootstrap_ARI'])}), "
    f"liên hệ với xếp loại học tập ở mức Cramér's V = {f(c1x['cramers_V'])}. Trên UCI 697, khoảng cách Gower có trọng số kết hợp K-Medoids cho {X2['K']} hồ sơ rủi ro, "
    f"liên hệ với kết cục ở mức χ²({X2['chi2']['dof']}) = {f(X2['chi2']['chi2'], 1)}, V = {f(X2['chi2']['cramers_V'])}, trong đó xuất hiện hai hồ sơ khó khăn tài chính. "
    f"Bộ máy luật RQ3 tái tạo {pct(X3['rq1_persona_agreement'] * 100, 0)} nhãn của cả hai luồng.")
D.p("Tuy vậy, vì hai bộ dữ liệu thuộc hai quần thể khác nhau, ma trận Persona × Risk ở giai đoạn này chỉ là **khung thiết kế chưa kiểm chứng**. Kết quả thăm dò khẳng định tính khả thi về phương pháp, "
    "đồng thời là lý do trực tiếp để chuyển sang OULAD. Chi tiết được trình bày ở Phụ lục C.")

# ---------------- RQ1
D.h2("3.2. Kết quả RQ1 – Behavior Personas")
D.h3("3.2.1. Lựa chọn số cụm")
sel1 = R["rq1_k_selection"]
D.table_cap("Chỉ số lựa chọn số cụm hành vi (K-Means)")
D.table(["k", "Silhouette ↑", "Davies-Bouldin ↓", "ARI ổn định ↑", "Jaccard nhỏ nhất ↑", "Cụm nhỏ nhất"],
        [[r["k"], f(r["silhouette"], 3), f(r["davies_bouldin"], 3), f(r["stab_ARI"], 3), f(r["min_jaccard"]), pct(r["min_cluster_pct"])] for r in sel1],
        [0.7, 1.4, 1.5, 1.5, 1.6, 1.4], hl=[K1 - 2], left=())
D.figure(OU / "f01_rq1_k_selection.png", "Các tiêu chí lựa chọn số cụm hành vi", 15.5)
D.p(f"Mọi nghiệm từ k = 2 đến k = 6 đều rất ổn định (Jaccard ≥ 0.95), nên Silhouette quyết định. k = 2 bị loại theo quy tắc vì chỉ tách \"có hay không tương tác\". "
    f"Nghiệm **k = {K1}** có ARI ổn định **{f(R['rq1_stability']['ARI'])}**, tức gần như không thay đổi khi lấy mẫu lại.")
D.h3("3.2.2. Đặc trưng các Behavior Personas")
z = Q1["z"]; med = Q1["median"]; sz = Q1["sizes"]
D.table_cap("Centroid các Behavior Personas: z-score trong lớp học phần (trung vị thô)")
D.table(["Persona", "n (%)"] + [VI[c] for c in BF],
        [[B(i), f"{th(sz[i])} ({pct(sz[i] / N * 100)})"] + [f"{sgn(z[i][j])}\n({f(med[i][j], 0)})" for j in range(6)] for i in range(K1)],
        [3, 1.6] + [1.1] * 6, size=10)
D.figure(OU / "f02_rq1_profiles.png", "Hồ sơ hành vi của các Behavior Personas", 15)
desc1 = [f"gần như vắng mặt trên VLE trong 5 tuần đầu: trung vị **{f(med[0][6], 0)} click** và **{f(med[0][4], 0)} ngày hoạt động**; không dùng diễn đàn và quiz. Đây là dấu hiệu rút lui từ rất sớm, dưới cả mức Passive của ICAP.",
         f"tương tác vừa phải nhưng không đều: trung vị {f(med[1][6], 0)} click trong {f(med[1][4], 0)} ngày, chủ yếu ở nội dung và trang chủ, rất ít quiz. Người học học theo đợt và dễ tụt nhịp.",
         f"tương tác cao và đều đặn: trung vị {f(med[2][6], 0)} click trong {f(med[2][4], 0)} ngày, mạnh ở diễn đàn ({f(med[2][1], 0)} click) và **bắt đầu từ trước khai giảng** ({f(med[2][5], 0)} click). Đây là hồ sơ của người học tự điều chỉnh tốt."]
for i in range(K1):
    D.p(f"**{B(i)}** – *{BN[i][1]}* ({pct(sz[i] / N * 100)}): {desc1[i]} Tỷ lệ Withdrawn/Fail: **{pct(ar1[i] * 100)}**; Distinction: {pct(Q1['outcome_pct'][i][0])}.")
c1 = Q1["chi2"]
D.p(f"Persona liên hệ có ý nghĩa với kết cục học tập: χ²({c1['dof']}) = {f(c1['chi2'], 1)}, p < .001, Cramér's V = **{f(c1['V'])}**.")
D.figure(OU / "f05_rq1_outcomes.png", "Phân bố kết cục học tập theo Behavior Persona", 13)
D.h3("3.2.3. Đánh giá tính hợp lý của cụm hành vi")
nl = R["rq1_null"]; hd = R["rq1_hdbscan"]
D.table_cap("Kiểm tra tính hợp lý của các cụm hành vi")
D.table(["Kiểm tra", "Kết quả", "Diễn giải"], [
    ["Silhouette thực so với null Gaussian", f"{f(nl['real'], 3)} so với {f(nl['null_mean'], 3)} (tối đa {f(nl['null_max'], 3)})", "Chỉ nhỉnh hơn dữ liệu không có cụm"],
    ["HDBSCAN (mẫu 6.000)", f"{hd['n_clusters']} cụm; {pct(hd['noise_pct'], 0)} nhiễu", "Không có vùng mật độ tách biệt"],
    ["Hình dạng hồ sơ", "Tăng đơn điệu trên cả 6 biến", "Các cụm là các mức trên một trục"],
    ["Độ ổn định", f"ARI {f(R['rq1_stability']['ARI'])}", "Phân tầng rất ổn định"],
    ["Giá trị ngoài", f"V = {f(c1['V'])}; rủi ro {pct(ar1[0] * 100, 0)} → {pct(ar1[2] * 100, 0)}", "Có ý nghĩa sư phạm rõ rệt"]], [4.2, 4.6, 5.4], left=(0, 1, 2))
D.p("Kết luận: ba persona là **các mức cường độ gắn kết trên một phổ liên tục**, không phải ba nhóm tự nhiên tách biệt. Phân tầng này vẫn hữu ích vì ổn định, dễ diễn giải và phân biệt rõ mức rủi ro, "
    "nhưng không nên trình bày như các \"kiểu\" người học.")
D.h3("3.2.4. Tầng phong cách học")
D.p(f"Để tách phong cách khỏi cường độ, đề tài phân cụm lại trên **tỷ trọng** click theo nhóm hoạt động (sinh viên có ≥ 30 click; n = {th(S['n'])}). Nghiệm k = 3 cho kết quả:")
order = sorted(range(3), key=lambda c: -s3["shares"][c][1])
D.table_cap("Ba phong cách học theo tỷ trọng hoạt động")
D.table(["Phong cách", "n", "% nội dung", "% diễn đàn", "% quiz", "% trang chủ", "% Withdrawn/Fail"],
        [[f"{STY[c][0]} ({STY[c][1]})", th(s3["sizes"][c])] + [pct(v * 100, 0) for v in s3["shares"][c]] + [pct(s3["atrisk"][c] * 100)] for c in order],
        [4, 1.2, 1.3, 1.3, 1.1, 1.3, 1.6], left=(0,))
D.p(f"Khác với tầng cường độ, cấu trúc phong cách là **cấu trúc thật**: Silhouette {f(s3['sil'], 3)} vượt hẳn null Gaussian (tối đa {f(s3['null_max'], 3)}). Phong cách gần như độc lập với cường độ "
    f"(ARI = {f(s3['ARI_vs_intensity'])}) và bổ sung thông tin về rủi ro (LR test: G = {f(S['LR_shares_beyond_intensity']['G'], 1)}, p < .001), nhưng hiệu ứng nhỏ (V = {f(s3['V_atrisk'])}). "
    "Đề tài vì vậy đề xuất **persona hai tầng**: cường độ quyết định *mức rủi ro*, phong cách gợi ý *hình thức can thiệp*. Nhóm Social Learners có rủi ro thấp nhất, phù hợp với dự đoán của khung ICAP về giá trị của phương thức Interactive.")

# ---------------- RQ2
D.h2("3.3. Kết quả RQ2 – Risk Profiles")
D.h3("3.3.1. Lựa chọn số cụm")
sel2 = R["rq2_k_selection"]
D.table_cap("Chỉ số lựa chọn số cụm rủi ro (K-Means)")
D.table(["k", "Silhouette ↑", "Davies-Bouldin ↓", "ARI ổn định ↑", "Jaccard nhỏ nhất ↑", "Cụm nhỏ nhất"],
        [[r["k"], f(r["silhouette"], 3), f(r["davies_bouldin"], 3), f(r["stab_ARI"], 3), f(r["min_jaccard"]), pct(r["min_cluster_pct"])] for r in sel2],
        [0.7, 1.4, 1.5, 1.5, 1.6, 1.4], hl=[K2 - 2], left=())
nl2 = R["rq2_null"]
D.p(f"Quy tắc chọn trả về **k = {K2}**, với ARI ổn định {f(R['rq2_stability']['ARI'])} và Jaccard từng cụm {f(min(R['rq2_stability']['jaccard']))}–{f(max(R['rq2_stability']['jaccard']))}. "
    f"Silhouette tuyệt đối thấp ({f(nl2['real'], 3)}) nhưng **vượt rõ mô hình null Gaussian** (tối đa {f(nl2['null_max'], 3)}). Nghĩa là luồng rủi ro có cấu trúc cụm thật, hình thành chủ yếu nhờ các biến rời rạc: nộp bài, học lại, IMD.")
D.figure(OU / "f03_rq2_k_selection.png", "Các tiêu chí lựa chọn số cụm rủi ro", 15.5)
D.h3("3.3.2. Đặc trưng các Risk Profiles")
sz2 = Q2["sizes"]
D.table_cap("Hồ sơ trung bình của các Risk Profiles")
D.table(["Hồ sơ", "n (%)"] + [VI[c] for c in RF],
        [[Rn(c), f"{th(sz2[c])} ({pct(sz2[c] / N * 100)})"] + [f(mn[c][j], 2 if RF[j] in ("early_submit_rate", "prev_attempts") else 1) for j in range(7)] for c in range(K2)],
        [3.4, 1.7] + [1] * 7, size=9.5)
D.figure(OU / "f04_rq2_profiles.png", "Hồ sơ các Risk Profiles (z; giá trị trung bình)", 15)
d2 = ["gần như **không nộp bài đánh giá đầu tiên** (tỷ lệ nộp {sr}, điểm TB {sc}). Đây là tín hiệu rủi ro mạnh nhất, tương ứng với thất bại hội nhập học thuật theo Tinto.",
      "đang **học lại** học phần (trung bình {pa} lần trước) và đăng ký nhiều tín chỉ hơn; vẫn nộp bài nhưng rủi ro cao hơn mặt bằng.",
      "**đăng ký rất sớm** (trung bình {rl} ngày trước khai giảng) và nộp bài đầy đủ, thể hiện sự chuẩn bị chủ động.",
      "sống ở **khu vực thiếu thốn** (IMD TB {im}), trình độ đầu vào thấp hơn, đăng ký muộn hơn. Đây là yếu tố môi trường theo Bean và Metzner.",
      "khu vực **thuận lợi** (IMD TB {im}), trình độ đầu vào cao nhất, điểm bài sớm cao nhất ({sc})."]
for c in range(K2):
    m = dict(zip(RF, mn[c])); ci = Q2["at_risk"][c]["ci"]
    D.p(f"**{Rn(c)}** – *{RN[c][1]}* ({pct(sz2[c] / N * 100)}): " + d2[c].format(sr=pct(m["early_submit_rate"] * 100, 0), sc=f(m["early_score"], 0), pa=f(m["prev_attempts"], 1),
        rl=f(m["reg_lead_days"], 0), im=f(m["imd"], 1)) + f" Withdrawn/Fail: **{pct(ar2[c] * 100)}** (KTC 95%: {pct(ci[0] * 100)}–{pct(ci[1] * 100)}).")
D.h3("3.3.3. Kiểm định Chi-square giữa Risk Profile và kết cục học tập")
obs, exp, adj = Q2["observed"], Q2["expected"], Q2["adj_resid"]
fills = {(c, j + 1): ("F8D7DA" if FR[j] in ("Fail", "Withdrawn") else "D4EDDA") for c in range(K2) for j in range(4) if adj[c][j] > 1.96}
D.table_cap("Bảng chéo tần số quan sát (kỳ vọng) và phần dư hiệu chỉnh")
D.table(["Hồ sơ"] + FR, [[Rn(c)] + [f"{th(obs[c][j])} ({f(exp[c][j], 0)})\nz = {sgn(adj[c][j], 1)}" for j in range(4)] for c in range(K2)],
        [3.6, 2.2, 2.2, 2.2, 2.2], fills=fills, size=10)
c2, cb = Q2["chi2"], Q2["chi2_binary"]
D.table_cap("Kết quả kiểm định Chi-square")
D.table(["Kiểm định", "χ²", "df", "p-value", "Cramér's V", "Kỳ vọng nhỏ nhất"], [
    ["Hồ sơ × final_result (4 mức)", f(c2["chi2"], 1), c2["dof"], "< 10⁻³⁰⁰", f(c2["V"], 3), f(c2["min_expected"], 0)],
    ["Hồ sơ × at-risk (2 mức)", f(cb["chi2"], 1), cb["dof"], "< 10⁻³⁰⁰", f(cb["V"], 3), f(cb["min_expected"], 0)]], [4.2, 1.6, 0.8, 1.8, 1.6, 2])
D.p(f"**Cách đọc kết quả.** Giả thuyết H₀ cho rằng hồ sơ rủi ro và kết cục độc lập; nếu đúng, mọi hồ sơ sẽ có cùng tỷ lệ rủi ro {pct(Q2['base_rate'] * 100)}. "
    f"Giá trị p nhỏ hơn giới hạn biểu diễn của máy tính, nên **bác bỏ H₀**. Với N lớn, p gần như luôn rất nhỏ, vì vậy độ mạnh liên hệ được đọc qua Cramér's V: "
    f"**{f(cb['V'])}** với kết cục nhị phân, mức trung bình – lớn. Phần dư hiệu chỉnh cho thấy {Rn(0)} có Fail và Withdrawn cao bất thường "
    f"(z = {sgn(adj[0][2], 1)} và {sgn(adj[0][3], 1)}), còn {Rn(4)} có Distinction cao bất thường (z = {sgn(adj[4][0], 1)}).")
D.figure(OU / "f06_rq2_outcomes.png", "Phân bố kết cục học tập theo Risk Profile", 13)
D.h3("3.3.4. Mức độ dự báo của Risk Profiles")
D.b(f"Chỉ dùng nhãn hồ sơ: AUC = **{f(Q2['auc_cluster'])}** (CV 5-fold); dùng toàn bộ 7 đặc trưng gốc: AUC = {f(Q2['auc_risk_features'])}. Việc nén 7 biến thành {K2} hồ sơ dễ hiểu giữ lại phần lớn khả năng phân biệt.")
D.b(f"Tỷ lệ rủi ro giữa các hồ sơ chênh nhau tới {f(max(ar2) * 100 - min(ar2) * 100, 1)} điểm phần trăm.")
D.b("AUC khoảng 0.68 là mức trung bình: hồ sơ phù hợp để phân tầng ưu tiên, chưa đủ để kết luận cho từng cá nhân. Điều này dẫn tới yêu cầu kết hợp thêm luồng hành vi ở RQ3.")

# ---------------- RQ3
D.h2("3.4. Kết quả RQ3 – Hệ thống luật can thiệp")
D.h3("3.4.1. Ma trận giao thoa Persona × Risk Profile")
D.table_cap("Số lượt đăng ký và tỷ lệ Withdrawn/Fail thực tế theo ô Persona × Risk")
D.table(["Persona \\ Risk"] + [f"R{c+1}\n{RN[c][1]}" for c in range(K2)],
        [[B(i)] + [f"{pct(cell[i][j] * 100, 0)}\n(n = {th(celln[i][j])})" for j in range(K2)] for i in range(K1)],
        [3.4] + [2.2] * K2, fills={(i, j + 1): heat(cell[i][j]) for i in range(K1) for j in range(K2)}, size=10)
D.note("Ghi chú: đỏ ≥ 60%, cam 45–60%, vàng 30–45%, xanh < 30% Withdrawn/Fail. Tỷ lệ chung: " + pct(Q2["base_rate"] * 100) + ".")
D.figure(OU / "f07_rq3_matrix.png", "Tỷ lệ rủi ro thực tế theo từng ô của ma trận Persona × Risk", 14.5)
lp, lr_, li = Q3["LR_persona_added_to_risk"], Q3["LR_risk_added_to_persona"], Q3["LR_interaction"]
D.table_cap("Giá trị gia tăng của việc kết hợp hai luồng")
D.table(["Mô hình dự báo at-risk", "AUC (CV 5-fold)"], [["Chỉ Behavior Persona (RQ1)", f(Q3["auc_persona_only"], 3)], ["Chỉ Risk Profile (RQ2)", f(Q3["auc_risk_only"], 3)],
        ["Persona + Risk Profile (RQ3)", f(Q3["auc_persona_plus_risk"], 3)], ["Tham chiếu: toàn bộ 13 đặc trưng gốc", f(Q3["auc_all_raw_features"], 3)]], [8, 4], hl=[2])
D.p(f"Mỗi luồng bổ sung thông tin độc lập cho luồng kia: thêm Persona vào Risk có G({lp['df']}) = {f(lp['G'], 0)}; thêm Risk vào Persona có G({lr_['df']}) = {f(lr_['G'], 0)}; cả hai p < .001. "
    f"Tương tác có ý nghĩa nhưng nhỏ (G({li['df']}) = {f(li['G'], 1)}), tức hai luồng chủ yếu **cộng dồn** rủi ro. Kết hợp hai luồng nâng AUC thêm "
    f"{f((Q3['auc_persona_plus_risk'] - Q3['auc_risk_only']) * 100, 1)} điểm, đạt gần mức của mô hình dùng toàn bộ đặc trưng nhưng dễ giải thích hơn nhiều. "
    "**Đây là bằng chứng thực nghiệm trung tâm cho kiến trúc hai luồng.**")
D.p("Ma trận còn chỉ ra hai nhóm mà một luồng đơn lẻ sẽ bỏ sót:")
D.b(f"*{B(0)} × {Rn(4)}:* hoàn cảnh thuận lợi nhưng rút lui sớm có rủi ro **{pct(cell[0][4] * 100, 0)}**, gần gấp đôi hồ sơ R5 nói chung ({pct(ar2[4] * 100, 0)}).")
D.b(f"*{B(2)} × {Rn(0)}:* tương tác cao nhưng không nộp bài sớm có rủi ro {pct(cell[2][0] * 100, 0)}, dù persona B3 nói chung chỉ {pct(ar1[2] * 100, 0)}.")
D.h3("3.4.2. Ranh giới cụm dưới dạng luật ngưỡng")
D.p(f"Cây quyết định độ sâu 3 tái tạo nhãn Persona với độ chính xác {pct(R['rq1_tree']['cv_accuracy'] * 100)} và nhãn Risk Profile với {pct(R['rq2_tree']['cv_accuracy'] * 100)} (CV 5-fold). Các ngưỡng chính:")
D.b("*B1 (rút lui):* số ngày hoạt động thuộc 60% thấp nhất lớp VÀ click trang chủ thuộc 14% thấp nhất lớp.")
D.b("*B3 (gắn kết cao):* số ngày hoạt động thuộc 40% cao nhất lớp VÀ có hoạt động trước khai giảng.")
D.b("*R1 (bỏ lỡ đánh giá sớm):* tỷ lệ nộp bài có hạn ≤ ngày 35 dưới 75%, hoặc điểm các bài này gần 0.")
D.b("*R2:* đã học học phần ít nhất một lần. *R3:* đăng ký trên 97 ngày trước khai giảng. *R4:* IMD ≤ 4 (40% khu vực thiếu thốn nhất).")
D.h3("3.4.3. Bộ luật IF-THEN cho Dashboard")
rules = [("Khẩn cấp", 0, 0, "Tutor/cố vấn gọi điện trong 48 giờ; xác minh lý do vắng mặt; gia hạn bài đánh giá có điều kiện; kế hoạch tái kết nối 2 tuần với micro-learning. Dashboard CVHT: thẻ ĐỎ."),
         ("Khẩn cấp", 1, 0, "Nhắc hạn kèm bài mẫu; phiên hỗ trợ kỹ năng làm bài; tutor liên hệ trong 7 ngày. Dashboard SV: lịch nộp bài trực quan."),
         ("Cao", 0, 4, "Rủi ro do hành vi dẫn dắt: nudge cá nhân hóa (mục tiêu tuần, tiến độ so với lớp); mời vào nhóm học; tự động nâng thẻ ĐỎ nếu không cải thiện sau 2 tuần."),
         ("Cao", 2, 0, "Chủ động nhưng hụt đánh giá: kiểm tra rào cản kỹ thuật, thời gian; hỗ trợ gia hạn và kỹ năng đánh giá thay vì nhắc học thêm. Dashboard GV: cờ \"lệch pha\"."),
         ("Trung bình", 1, 3, "Kết nối quỹ hỗ trợ, thiết bị, lịch học linh hoạt; lịch học tuần có cấu trúc; theo dõi hằng tuần. Dashboard CVHT: thẻ VÀNG kèm nhãn hoàn cảnh."),
         ("Trung bình", 1, 1, "Kế hoạch học lại: chẩn đoán phần kiến thức đã trượt; giới hạn tín chỉ; ghép mentor đã qua học phần."),
         ("Duy trì", 2, 4, "Lộ trình mở rộng: học liệu nâng cao, mời làm peer-mentor cho nhóm B1. Không gửi cảnh báo.")]
D.table_cap("Bảy luật IF-THEN và bằng chứng thực nghiệm đi kèm")
D.table(["Luật", "NẾU Persona", "VÀ Risk Profile", "Rủi ro thực tế (n)", "THÌ hành động"],
        [[f"R{k+1} – {lv}", B(p_), Rn(r_), f"{pct(cell[p_][r_] * 100, 0)} ({th(celln[p_][r_])})", a] for k, (lv, p_, r_, a) in enumerate(rules)],
        [1.7, 2.6, 2.8, 1.8, 6], left=(0, 1, 2, 4), size=9.5, fills={(k, 3): heat(cell[p_][r_]) for k, (lv, p_, r_, a) in enumerate(rules)})
D.p("**Luật điều chỉnh theo phong cách học** (chồng lên luật chính): Content Consumers được bổ sung quiz tự kiểm tra sau mỗi chủ đề; Self-testers được bổ sung câu hỏi thảo luận gắn với kết quả quiz; "
    "Social Learners được yêu cầu trích dẫn học liệu trong bài đăng diễn đàn.")
flag = [(i, j) for i in range(K1) for j in range(K2) if cell[i][j] >= .6]
fn_ = sum(celln[i][j] for i, j in flag); tp = sum(celln[i][j] * cell[i][j] for i, j in flag); tot = sum(celln[i][j] * cell[i][j] for i in range(K1) for j in range(K2))
D.p(f"**Hiệu năng tầng cảnh báo ĐỎ** (các ô có rủi ro ≥ 60%): gắn cờ {th(fn_)} lượt đăng ký ({pct(fn_ / N * 100)}) với độ chính xác **{pct(tp / fn_ * 100, 0)}**, bao phủ {pct(tp / tot * 100, 0)} tổng số ca Withdrawn/Fail. "
    "Phần còn lại được tầng CAM và VÀNG theo dõi. Đây là sự đánh đổi có chủ đích giữa độ chính xác và độ bao phủ, nhằm tập trung nguồn lực cố vấn vào nhóm có xác suất rủi ro rất cao.")
D.h2("3.5. Dashboard demo")
D.p("Kết quả RQ3 được hiện thực hóa thành **Dashboard demo \"Radar Cảnh báo Học tập\"** dạng trang web tương tác. Người dùng nhập dữ liệu 5 tuần đầu của một sinh viên "
    "(phân vị hành vi trong lớp; IMD, trình độ, học lại, tín chỉ, thời điểm đăng ký, kết quả bài đánh giá sớm). Hệ thống thực hiện:")
D.b("gán Behavior Persona và Risk Profile theo centroid gần nhất, với tham số học từ OULAD (tái tạo đúng 100% nhãn persona và 99,98% nhãn rủi ro);")
D.b("hiển thị độ tin cậy (margin) của từng phép gán, và nâng mức ưu tiên khi sinh viên nằm gần ranh giới một hồ sơ rủi ro cao hơn;")
D.b("làm nổi bật ô tương ứng trong ma trận kèm tỷ lệ rủi ro thực tế;")
D.b("hiển thị hành động gợi ý theo ba vai trò: Sinh viên, Giảng viên, Cố vấn học tập.")
D.p("Dashboard có sẵn bốn sinh viên mẫu minh họa các ô then chốt của ma trận. Đường dẫn và hướng dẫn sử dụng ở Phụ lục D.")
D.h2("Tiểu kết Chương 3")
D.p(f"RQ1 xác định {K1} persona theo cường độ (ổn định, có ý nghĩa sư phạm nhưng là phổ liên tục) và 3 phong cách học (cấu trúc thật). RQ2 xác định {K2} hồ sơ rủi ro có cấu trúc thật, "
    f"liên hệ với kết cục ở mức V = {f(cb['V'])}. RQ3 kiểm chứng trên cùng sinh viên rằng hai luồng bổ sung thông tin cho nhau, và xây dựng 7 luật IF-THEN cùng Dashboard demo.")
D.page_break()

# ====================================================================== CHUONG 4
D.h1("CHƯƠNG 4. THẢO LUẬN")
D.h2("4.1. Ý nghĩa của các phát hiện chính")
D.p("**Cường độ và phong cách là hai chiều khác nhau của hành vi.** Phân cụm trên lượng click luôn cho ra các tầng \"thấp – vừa – cao\", vì tổng mức tương tác chi phối mọi biến. "
    "Chỉ khi chuyển sang tỷ trọng, các phong cách khác nhau mới hiện ra. Hệ quả phương pháp luận: nghiên cứu persona dựa trên log cần tách hai chiều này, nếu không sẽ gọi các mức cường độ là \"loại\" người học.")
D.p("**Bỏ lỡ bài đánh giá đầu tiên là tín hiệu rủi ro mạnh nhất.** Hồ sơ R1 có tỷ lệ Withdrawn/Fail " + pct(ar2[0] * 100, 0) + ". Đây là chỉ báo hành động được, xuất hiện ngay tuần 3–5, "
    "và nhất quán với vai trò của hội nhập học thuật trong mô hình của Tinto.")
D.p("**Hai luồng cộng dồn rủi ro.** Tương tác giữa hai luồng rất nhỏ so với hiệu ứng chính. Về thực tiễn, mức rủi ro của một sinh viên có thể ước lượng gần đúng bằng cách cộng hai thành phần, "
    "giúp luật can thiệp đơn giản và dễ giải thích: rủi ro quyết định mức khẩn, hành vi quyết định hình thức.")
D.h2("4.2. So sánh giữa hai giai đoạn dữ liệu")
D.table_cap("So sánh kết quả giữa giai đoạn thăm dò và giai đoạn chính")
D.table(["Khía cạnh", "xAPI-Edu-Data + UCI 697", "OULAD"], [
    ["Quần thể", "Hai quần thể khác nhau (phổ thông; đại học)", "Cùng một quần thể đại học từ xa"],
    ["Persona hành vi", f"{X1['K']} persona; V với xếp loại = {f(c1x['cramers_V'])}", f"{K1} persona cường độ + 3 phong cách; V với kết cục = {f(c1['V'])}"],
    ["Hồ sơ rủi ro", f"{X2['K']} hồ sơ; V = {f(X2['chi2']['cramers_V'])}", f"{K2} hồ sơ; V = {f(cb['V'])} (nhị phân)"],
    ["Mốc cảnh báo", "Cuối học kỳ 1", f"Ngày {R['cutoff_day']} (tuần 5)"],
    ["Kiểm chứng RQ3", "Không thể (khung thiết kế)", f"Có: AUC {f(Q3['auc_risk_only'])} → {f(Q3['auc_persona_plus_risk'])}"]], [3.4, 5.4, 5.4], left=(0, 1, 2))
D.p("Hai giai đoạn cho kết quả **nhất quán về hướng**: nhóm tương tác thấp và nhóm thất bại đánh giá sớm luôn có rủi ro cao nhất, và khó khăn kinh tế – xã hội là trục rủi ro riêng. "
    "Giai đoạn OULAD bổ sung điều mà giai đoạn đầu không làm được: chứng minh giá trị của việc kết hợp hai luồng trên cùng người học.")
D.h2("4.3. Hàm ý thực tiễn")
for s in ["**Thời điểm can thiệp:** cảnh báo ở tuần 5, trước phần lớn các hạn rút khóa.",
          "**Ưu tiên nguồn lực:** tầng ĐỎ tập trung vào khoảng 18% lượt đăng ký với độ chính xác trên 80%.",
          "**Đúng loại can thiệp:** cùng mức rủi ro nhưng khác nguyên nhân (rút lui hành vi, hụt đánh giá, hoàn cảnh bất lợi, học lại) dẫn đến hành động khác nhau.",
          "**Minh bạch:** mỗi cảnh báo truy ngược về ngưỡng cụ thể, giảng viên kiểm tra lại được.",
          f"**Công bằng:** mô hình không dùng biến nhân khẩu học; liên hệ hậu nghiệm với giới tính, tuổi, khuyết tật, vùng đều rất nhỏ (V ≤ {f(max(max(R['fairness']['persona'].values()), max(R['fairness']['risk'].values())))})."]:
    D.b(s)
D.h2("4.4. Hạn chế của đề tài")
for s in ["Bối cảnh đào tạo từ xa tại Anh; cần kiểm chứng ở môi trường học trực tiếp hoặc kết hợp, đặc biệt ở Việt Nam.",
          "OULAD không có biến tài chính trực tiếp; IMD chỉ phản ánh khu vực sống.",
          "Các luật mới được kiểm chứng về khả năng phân tầng rủi ro, chưa được kiểm chứng về hiệu quả can thiệp.",
          "Tầng cường độ của persona là phổ liên tục; ranh giới giữa các tầng mang tính quy ước.",
          f"Hồ sơ rủi ro có AUC khoảng {f(Q2['auc_cluster'])}; không dùng để ra quyết định hành chính đối với cá nhân."]:
    D.b(s)
D.h2("4.5. Hướng phát triển")
for s in ["Thí điểm Dashboard trên LMS của trường với thiết kế có nhóm đối chứng để đo hiệu quả can thiệp.",
          "Mở rộng luồng hành vi sang chuỗi thời gian theo tuần (quỹ đạo thay vì ảnh chụp) để phát hiện sự chuyển dịch persona.",
          "Bổ sung biến tài chính trực tiếp khi triển khai với dữ liệu học vụ của trường.",
          "Hiệu chỉnh ngưỡng luật theo từng học phần và theo dõi trôi dạt mô hình qua các khóa."]:
    D.b(s)
D.page_break()

# ====================================================================== KET LUAN
D.h1("KẾT LUẬN VÀ KIẾN NGHỊ", chapter=False)
D.h2("1. Kết luận")
D.p("Đề tài đã xây dựng và kiểm chứng một kiến trúc Learning Analytics hai luồng, chuyển hóa dữ liệu LMS và dữ liệu học vụ thành lộ trình can thiệp cá nhân hóa. Các kết quả chính:")
D.b(f"**RQ1:** dữ liệu tương tác 5 tuần đầu tạo ra {K1} Behavior Personas theo cường độ (Disengaged, Intermittent, Highly Engaged), với tỷ lệ rủi ro từ {pct(ar1[0] * 100, 0)} xuống {pct(ar1[2] * 100, 0)}, "
    "và 3 phong cách học (Social Learners, Self-testers, Content Consumers). Kiểm tra mô hình null cho thấy cường độ là phổ liên tục, còn phong cách là cấu trúc thật.")
D.b(f"**RQ2:** {K2} Risk Profiles liên hệ có ý nghĩa với kết cục (χ²({cb['dof']}) = {f(cb['chi2'], 1)}, p < .001, Cramér's V = {f(cb['V'])}); bỏ lỡ bài đánh giá đầu tiên là chỉ báo mạnh nhất ({pct(ar2[0] * 100, 0)} rủi ro).")
D.b(f"**RQ3:** ma trận Persona × Risk được kiểm chứng trên cùng sinh viên, rủi ro từ {pct(min(min(r) for r in cell) * 100, 0)} đến {pct(max(max(r) for r in cell) * 100, 0)}; hai luồng bổ sung thông tin cho nhau "
    f"(AUC {f(Q3['auc_risk_only'])} → {f(Q3['auc_persona_plus_risk'])}). Bảy luật IF-THEN và Dashboard demo hiện thực hóa kết quả thành hành động sư phạm.")
D.p("Về phương pháp, đề tài cho thấy giá trị của việc **thẩm định dữ liệu trước khi mô hình hóa** và **kiểm tra tính hợp lý của cụm**, hai bước thường bị bỏ qua khi áp dụng K-Means trong giáo dục.")
D.h2("2. Kiến nghị")
D.b("**Đối với nhà trường:** chuẩn hóa việc ghi log LMS theo ngày và theo loại hoạt động; đặt mốc rà soát học vụ ở tuần 5 của mỗi học phần.")
D.b("**Đối với cố vấn học tập:** ưu tiên liên hệ sinh viên chưa nộp bài đánh giá đầu tiên và sinh viên gần như vắng mặt trên LMS; sử dụng hành động khác nhau theo nguyên nhân rủi ro.")
D.b("**Đối với giảng viên:** thiết kế bài đánh giá sớm có trọng số thấp như một \"điểm kiểm tra\" gắn kết; khuyến khích hoạt động thảo luận và tự kiểm tra.")
D.b("**Đối với nghiên cứu tiếp theo:** thí điểm có nhóm đối chứng để đo hiệu quả can thiệp; mở rộng sang dữ liệu của các trường đại học Việt Nam.")
D.page_break()

# ====================================================================== TAI LIEU THAM KHAO
D.h1("TÀI LIỆU THAM KHẢO", chapter=False)
D.p("**Tài liệu tiếng Việt**", indent=False)
D.refs([
    "Đặng Ngọc Hùng, Hoàng Anh, Mai Văn Thanh, Vũ Quý Trung, & Bùi Thanh Huyền (2024). Khai phá dữ liệu người học hỗ trợ công tác quản lí đào tạo và tư vấn: Nghiên cứu tại Trường Đại học Công nghiệp Hà Nội. *Tạp chí Giáo dục, 24*(16), 53–58.",
    "Lưu Hoài Sang, Nguyễn Thanh Hải, Trần Thanh Điện, & Nguyễn Thái Nghe (2020). Dự báo kết quả học tập bằng kỹ thuật học sâu với mạng nơ-ron đa tầng. *Tạp chí Khoa học Đại học Cần Thơ, 56*(3), 20–28. https://doi.org/10.22144/ctu.jvn.2020.049",
    "Mai Thu Giang (2020). Khai phá cơ sở dữ liệu trong hệ thống quản lý đào tạo của Trường Đại học Kinh tế, Đại học Huế. *Tạp chí Khoa học Đại học Huế: Kinh tế và Phát triển, 129*(5B). https://doi.org/10.26459/hueunijed.v129i5B.5743",
    "Nguyễn Thị Loan (2025). Ứng dụng phân tích học tập và trí tuệ nhân tạo để hỗ trợ sinh viên có nguy cơ gặp rủi ro: Mô hình thí điểm tại Trường Đại học Đồng Nai. *Tạp chí Khoa học Trường Đại học Mở Hà Nội*, Số đặc biệt 7A (10/2025).",
    "Nguyễn Thị Thu Thủy, & Nguyễn Thị Liệu (2023). Ứng dụng khai phá dữ liệu trong giáo dục: Nghiên cứu trường hợp về dự báo kết quả học tập của sinh viên đại học năm thứ nhất. *Tạp chí Khoa học và Công nghệ Đại học Công nghệ Đồng Nai*, Số 02-2023.",
    "Nguyễn Thị Uyên, & Nguyễn Minh Tâm (2019). Dự đoán kết quả học tập của sinh viên bằng kỹ thuật khai phá dữ liệu. *Tạp chí Khoa học Trường Đại học Vinh, 48*(3A), 68–73.",
    "Phạm Đức Thọ (2022). Exploring the behavior patterns of students accessing online learning material using cluster analysis. *Tạp chí Khoa học và Công nghệ – Trường Đại học Hùng Vương, 28*(3), 58–68.",
    "Thái Chương, Trương Hải Bằng, Nguyễn Thị Uyên, Nguyễn Công Thành, & Trần Xuân Sang (2024). Đánh giá mức độ tác động của các hoạt động học đến việc nộp bài tập trên hệ thống quản lý học tập trực tuyến LMS. *Tạp chí Khoa học Trường Đại học Vinh, 53*(3C), 60–71. https://doi.org/10.56824/vujs.2024c069c"])
D.p("**Tài liệu tiếng Anh**", indent=False)
D.refs(sorted([
    "Agresti, A. (2013). *Categorical data analysis* (3rd ed.). Wiley.",
    "Amrieh, E. A., Hamtini, T., & Aljarah, I. (2016). Mining educational data to predict student's academic performance using ensemble methods. *International Journal of Database Theory and Application, 9*(8), 119–136.",
    "Arnold, K. E., & Pistilli, M. D. (2012). Course Signals at Purdue: Using learning analytics to increase student success. In *Proceedings of the 2nd International Conference on Learning Analytics and Knowledge* (pp. 267–270). ACM.",
    "Baker, R. S., & Inventado, P. S. (2014). Educational data mining and learning analytics. In J. A. Larusson & B. White (Eds.), *Learning analytics: From research to practice* (pp. 61–75). Springer.",
    "Bean, J. P., & Metzner, B. S. (1985). A conceptual model of nontraditional undergraduate student attrition. *Review of Educational Research, 55*(4), 485–540.",
    "Biggs, J., Kember, D., & Leung, D. Y. P. (2001). The revised two-factor Study Process Questionnaire: R-SPQ-2F. *British Journal of Educational Psychology, 71*(1), 133–149.",
    "Breiman, L., Friedman, J. H., Olshen, R. A., & Stone, C. J. (1984). *Classification and regression trees*. Wadsworth.",
    "Campello, R. J. G. B., Moulavi, D., & Sander, J. (2013). Density-based clustering based on hierarchical density estimates. In *Advances in Knowledge Discovery and Data Mining* (pp. 160–172). Springer.",
    "Chi, M. T. H., & Wylie, R. (2014). The ICAP framework: Linking cognitive engagement to active learning outcomes. *Educational Psychologist, 49*(4), 219–243.",
    "Clow, D. (2012). The learning analytics cycle: Closing the loop effectively. In *Proceedings of the 2nd International Conference on Learning Analytics and Knowledge* (pp. 134–138). ACM.",
    "Fredricks, J. A., Blumenfeld, P. C., & Paris, A. H. (2004). School engagement: Potential of the concept, state of the evidence. *Review of Educational Research, 74*(1), 59–109.",
    "Garrison, D. R., Anderson, T., & Archer, W. (2000). Critical inquiry in a text-based environment: Computer conferencing in higher education. *The Internet and Higher Education, 2*(2–3), 87–105.",
    "Gašević, D., Dawson, S., & Siemens, G. (2015). Let's not forget: Learning analytics are about learning. *TechTrends, 59*(1), 64–71.",
    "Gower, J. C. (1971). A general coefficient of similarity and some of its properties. *Biometrics, 27*(4), 857–871.",
    "Hennig, C. (2007). Cluster-wise assessment of cluster stability. *Computational Statistics & Data Analysis, 52*(1), 258–271.",
    "Hlosta, M., Zdrahal, Z., & Zendulka, J. (2017). Ouroboros: Early identification of at-risk students without models based on legacy data. In *Proceedings of the 7th International Learning Analytics & Knowledge Conference* (pp. 6–15). ACM.",
    "Hubert, L., & Arabie, P. (1985). Comparing partitions. *Journal of Classification, 2*(1), 193–218.",
    "Kaufman, L., & Rousseeuw, P. J. (1990). *Finding groups in data: An introduction to cluster analysis*. Wiley.",
    "Kizilcec, R. F., Piech, C., & Schneider, E. (2013). Deconstructing disengagement: Analyzing learner subpopulations in massive open online courses. In *Proceedings of the 3rd International Conference on Learning Analytics and Knowledge* (pp. 170–179). ACM.",
    "Kuzilek, J., Hlosta, M., & Zdrahal, Z. (2017). Open University Learning Analytics dataset. *Scientific Data, 4*, 170171.",
    "MacQueen, J. (1967). Some methods for classification and analysis of multivariate observations. In *Proceedings of the 5th Berkeley Symposium on Mathematical Statistics and Probability* (Vol. 1, pp. 281–297).",
    "Realinho, V., Machado, J., Baptista, L., & Martins, M. V. (2022). Predicting student dropout and academic success. *Data, 7*(11), 146.",
    "Romero, C., & Ventura, S. (2020). Educational data mining and learning analytics: An updated survey. *WIREs Data Mining and Knowledge Discovery, 10*(3), e1355.",
    "Rousseeuw, P. J. (1987). Silhouettes: A graphical aid to the interpretation and validation of cluster analysis. *Journal of Computational and Applied Mathematics, 20*, 53–65.",
    "Siemens, G., & Long, P. (2011). Penetrating the fog: Analytics in learning and education. *EDUCAUSE Review, 46*(5), 30–40.",
    "Tinto, V. (1975). Dropout from higher education: A theoretical synthesis of recent research. *Review of Educational Research, 45*(1), 89–125.",
    "Wise, A. F. (2014). Designing pedagogical interventions to support student use of learning analytics. In *Proceedings of the 4th International Conference on Learning Analytics and Knowledge* (pp. 203–211). ACM."],
    key=lambda s: s.replace("Š", "S")))
D.page_break()

# ====================================================================== PHU LUC
D.h1("PHỤ LỤC", chapter=False)
D.chap = "A"
D.h2("Phụ lục A. Mã nguồn và tái lập kết quả")
D.table_cap("Danh mục mã nguồn")
D.table(["Tệp", "Chức năng"], [
    ["oulad/oulad_pipeline.py", "Toàn luồng RQ1 → RQ3 trên OULAD: tiền xử lý, chọn k, phân cụm, kiểm định, ma trận, luật"],
    ["oulad/style_check.py", "Phân cụm phong cách học theo tỷ trọng hoạt động; so sánh với null"],
    ["oulad/export_model.py", "Xuất centroid, thông số chuẩn hóa, bảng tra phân vị cho Dashboard"],
    ["demo/radar_canh_bao.html", "Dashboard demo (HTML/JavaScript, không cần máy chủ)"],
    ["rq1/, rq2/, rq3/", "Nghiên cứu thăm dò trên xAPI-Edu-Data và UCI 697"],
    ["data_validation/", "Báo cáo thẩm định và phản biện dữ liệu"],
    ["final/", "Sinh báo cáo tổng kết và bản tóm tắt"]], [4.6, 9.6], left=(0, 1))
D.p("Tái lập: tải OULAD từ figshare.com/articles/OULAD_Open_University_Learning_Analytics_Dataset/5081998 (MD5 7412686fd77cf0e0ee1e8c3e9b354308), giải nén, rồi chạy "
    "`python oulad_pipeline.py <thư mục OULAD>`, `python style_check.py <thư mục OULAD>`, `python export_model.py <thư mục OULAD>`.", indent=False)
D.chap = "B"
D.h2("Phụ lục B. Tiêu chí kiểm tra tính hợp lý của cụm")
D.table_cap("Tổng hợp kiểm tra tính hợp lý cho các phân cụm")
D.table(["Phân cụm", "Silhouette thực", "Null Gaussian (tối đa)", "Độ ổn định (ARI)", "Kết luận"], [
    ["RQ1 – cường độ (k = 3)", f(nl["real"], 3), f(nl["null_max"], 3), f(R["rq1_stability"]["ARI"]), "Phân tầng hữu ích trên phổ liên tục"],
    ["RQ1 – phong cách (k = 3)", f(s3["sil"], 3), f(s3["null_max"], 3), "–", "Cấu trúc thật"],
    ["RQ2 – rủi ro (k = 5)", f(nl2["real"], 3), f(nl2["null_max"], 3), f(R["rq2_stability"]["ARI"]), "Cấu trúc thật"]], [3.6, 2, 2.4, 2, 4.2], left=(0, 4))
D.chap = "C"
D.h2("Phụ lục C. Tóm tắt nghiên cứu thăm dò (xAPI-Edu-Data, UCI 697)")
D.table_cap("Kết quả chính của giai đoạn thăm dò")
D.table(["Nội dung", "Kết quả"], [
    ["RQ1 – xAPI (N = 480)", f"K-Medoids k = {X1['K']}: Trầm mặc / Thụ động, Tự học thầm lặng, Chủ động toàn diện; Silhouette {f(X1['silhouette'], 3)}; ARI ổn định {f(X1['stability']['bootstrap_ARI'])}; V với xếp loại {f(c1x['cramers_V'])}"],
    ["RQ2 – UCI (N = 4.424)", f"Gower có trọng số + K-Medoids k = {X2['K']}; χ²({X2['chi2']['dof']}) = {f(X2['chi2']['chi2'], 1)}, V = {f(X2['chi2']['cramers_V'])}; hai hồ sơ khó khăn tài chính có tỷ lệ bỏ học trên 80%"],
    ["RQ3 – khung luật", f"Ma trận 3 × 4 gồm 12 luật; bộ máy luật tái tạo {pct(X3['rq1_persona_agreement'] * 100, 0)} nhãn hai luồng; chưa kiểm chứng tổ hợp vì không có dữ liệu liên kết"],
    ["Thẩm định dữ liệu", "Ba điểm nghẽn cấu trúc (Bảng 2.1) dẫn tới quyết định bổ sung OULAD"]], [3.6, 10.6], left=(0, 1))
D.chap = "D"
D.h2("Phụ lục D. Hướng dẫn sử dụng Dashboard demo")
D.p("Đường dẫn: https://claude.ai/artifact/MrRvM4GVXy4ZufqLy2DX72 (cần được chủ sở hữu chia sẻ quyền xem). Tệp chạy cục bộ: demo/radar_canh_bao.html, mở bằng trình duyệt.", indent=False)
for s in ["Chọn một trong bốn sinh viên mẫu, hoặc tự điều chỉnh các thanh trượt và ô chọn.",
          "Thanh trượt hành vi nhận phân vị trong lớp (0–100): giá trị 30 nghĩa là cao hơn 30% sinh viên cùng lớp.",
          "Ô \"Mức ưu tiên\" hiển thị tỷ lệ Withdrawn/Fail thực tế của ô ma trận tương ứng; ô được viền đậm trong ma trận.",
          "Chuyển giữa các thẻ Sinh viên, Giảng viên, Cố vấn học tập để xem hành động gợi ý cho từng vai trò.",
          "Nhãn \"Gần ranh giới\" xuất hiện khi margin < 0.20; khi đó hệ thống thận trọng nâng mức ưu tiên hoặc yêu cầu giảng viên xác nhận."]:
    D.b(s)

out = HERE / "BaoCao_TongKet_DeTai_NCKH.docx"; D.save(out)
sys.stdout.reconfigure(encoding="utf-8"); print("Wrote", out, "| tables:", D.tab, "| figs:", D.fig)
