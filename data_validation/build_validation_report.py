"""Bao cao Tham dinh va Phan bien Du lieu (gui GVHD). So lieu lay tu buoc tham dinh (Buoc 1) va cac phan tich RQ1-RQ2.
Chay: python build_validation_report.py
"""
import re, sys
from pathlib import Path
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
FONT = "Times New Roman"; TEXT_W = 16.0
doc = Document(); sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.left_margin, sec.right_margin, sec.top_margin, sec.bottom_margin = Cm(3), Cm(2), Cm(2), Cm(2)


def set_font(obj, size=None, bold=None, italic=None, color=None):
    font = obj.font; font.name = FONT
    rpr = obj.element.get_or_add_rPr(); rf = rpr.find(qn("w:rFonts"))
    if rf is None: rf = OxmlElement("w:rFonts"); rpr.append(rf)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rf.get(qn(a)) is not None: del rf.attrib[qn(a)]
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"): rf.set(qn(a), FONT)
    if size: font.size = Pt(size)
    if bold is not None: font.bold = bold
    if italic is not None: font.italic = italic
    if color: font.color.rgb = RGBColor.from_string(color)


set_font(doc.styles["Normal"], 12)
doc.styles["Normal"].paragraph_format.space_after = Pt(6); doc.styles["Normal"].paragraph_format.line_spacing = 1.3
for name, size, color in [("Heading 1", 14, "1F4E79"), ("Heading 2", 12.5, "2E75B6")]:
    st = doc.styles[name]; set_font(st, size, True, False, color)
    st.paragraph_format.space_before = Pt(16 if name == "Heading 1" else 10); st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.keep_with_next = True
set_font(doc.styles["List Bullet"], 12)
tab_no = [0]


def add_runs(p, text, size=None, italic=False):
    for part in re.split(r"(\*\*[^*]+\*\*)", text):
        if part:
            b = part.startswith("**"); set_font(p.add_run(part[2:-2] if b else part), size, bold=b or None, italic=italic or None)
    return p


def para(text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=None, italic=False, after=None):
    p = doc.add_paragraph(); p.alignment = align
    if after is not None: p.paragraph_format.space_after = Pt(after)
    return add_runs(p, text, size, italic)


def bullet(text):
    p = doc.add_paragraph(style="List Bullet"); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; p.paragraph_format.space_after = Pt(3)
    return add_runs(p, text)


h1 = lambda t: doc.add_heading(t, 1)
h2 = lambda t: doc.add_heading(t, 2)


def note(t):
    p = para(t, size=10, italic=True, after=10); p.alignment = WD_ALIGN_PARAGRAPH.LEFT


def table_cap(t):
    tab_no[0] += 1; p = para(f"Bảng {tab_no[0]}. {t}", WD_ALIGN_PARAGRAPH.CENTER, size=11); p.runs[0].font.bold = True
    p.paragraph_format.keep_with_next = True; p.paragraph_format.space_before = Pt(6)


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr(); s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), fill); tcPr.append(s)


SEV = {"Nghiêm trọng": "F8D7DA", "Cao": "FDE2C8", "Trung bình": "FFF3CD", "Thấp": "E2EFDA"}


def table(headers, rows, widths, left_cols=(0,), sev_col=None):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    tot = sum(widths); ws = [Cm(TEXT_W * w / tot) for w in widths]
    for ri, row in enumerate([headers] + rows):
        tr = t.rows[ri]
        if ri == 0:
            trPr = tr._tr.get_or_add_trPr(); th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
        for ci, val in enumerate(row):
            cell = tr.cells[ci]; cell.width = ws[ci]
            p = cell.paragraphs[0]; p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.0
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if (ci in left_cols and ri > 0) else WD_ALIGN_PARAGRAPH.CENTER
            set_font(p.add_run(str(val)), 10, bold=(ri == 0) or None, color="FFFFFF" if ri == 0 else None)
            if ri == 0: shade(cell, "1F4E79")
            elif sev_col is not None and ci == sev_col and val in SEV: shade(cell, SEV[val])
            elif ri % 2 == 0: shade(cell, "F2F2F2")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def field(p, instr):
    r = p.add_run()
    for tag, extra in [("w:fldChar", {"w:fldCharType": "begin"}), ("w:instrText", None), ("w:fldChar", {"w:fldCharType": "separate"}),
                       ("w:t", None), ("w:fldChar", {"w:fldCharType": "end"})]:
        el = OxmlElement(tag)
        if extra:
            for k, v in extra.items(): el.set(qn(k), v)
        if tag == "w:instrText": el.set(qn("xml:space"), "preserve"); el.text = instr
        if tag == "w:t": el.text = "1"
        r._r.append(el)


# ================================================================ Tieu de
for t, size, bold, italic, before in [("BÁO CÁO THẨM ĐỊNH VÀ PHẢN BIỆN DỮ LIỆU", 16, True, False, 0),
                                      ("Đề tài: Kiến trúc Learning Analytics hai luồng – Phân tích hành vi học tập và Cảnh báo sớm rủi ro học thuật", 12, False, True, 4)]:
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(before)
    set_font(p.add_run(t), size, bold, italic, "1F4E79" if size == 16 else None)
table(["Thông tin", "Nội dung"], [
    ["Kính gửi", "Giảng viên hướng dẫn: [Họ tên GVHD]"],
    ["Người thực hiện", "[Họ tên sinh viên / nhóm nghiên cứu]"],
    ["Ngày", "16/11/2026"],
    ["Dữ liệu thẩm định", "xAPI-Edu-Data.csv (480 × 17) · data.csv – UCI 697 (4.424 × 37)"],
    ["Phạm vi", "Đối chiếu dữ liệu với RQ1, RQ2, RQ3; tập trung vào các điểm KHÔNG phù hợp. Chưa thực hiện phân tích mô hình chính thức."]],
    [3, 9], left_cols=(0, 1))

h1("Tóm tắt điều hành")
para("Kết quả thẩm định cho thấy hai bộ dữ liệu **đáp ứng được yêu cầu tối thiểu** về biến số của RQ1 và RQ2 khi xét riêng rẽ. Tuy nhiên chúng **chưa đạt mức phù hợp** để triển khai "
     "trọn vẹn đề tài, vì ba điểm nghẽn mang tính cấu trúc:")
bullet("**(1) Không có đơn vị quan sát chung giữa hai bộ dữ liệu.** Hai bộ dữ liệu thuộc hai quần thể khác nhau về quốc gia, cấp học và thời kỳ, không có khóa liên kết. "
       "Hệ quả là tầng hợp nhất của RQ3 **không thể được kiểm định thực nghiệm**.")
bullet("**(2) xAPI-Edu-Data có độ sâu đo lường thấp và lệch quần thể mục tiêu.** Dữ liệu chỉ gồm 4 chỉ số tần suất tổng hợp, không có chiều thời gian, thu thập ở cấp phổ thông; "
       "xu hướng phân cụm chỉ ở mức yếu (Hopkins = 0.66).")
bullet("**(3) UCI 697 không chứa dữ liệu hành vi và chỉ cho phép cảnh báo muộn nhất ở mốc cuối học kỳ 1.** Cấu trúc dữ liệu hỗn hợp, nhiều biến định danh mã hóa số, phân phối dồn tại 0 "
       "và nhãn mục tiêu mất cân bằng, có kiểm duyệt (nhóm \"Enrolled\").")
para("Nếu áp dụng thuật toán phân cụm mà không xử lý các điểm nghẽn này, nghiên cứu có nguy cơ tạo ra **cụm nhân tạo** (artifact), **rò rỉ thông tin**, **suy luận vòng tròn** và "
     "**tuyên bố quá mức** (overclaiming) về một kiến trúc chưa được kiểm chứng. Báo cáo kiến nghị giữ dữ liệu hiện tại cho RQ1 và RQ2 kèm các biện pháp khắc phục bắt buộc, "
     "đồng thời **bổ sung một bộ dữ liệu có liên kết hành vi – kết cục ở cấp cá nhân** (ưu tiên OULAD) để kiểm chứng RQ3.")
table_cap("Tổng hợp các điểm nghẽn và mức độ nghiêm trọng")
table(["#", "Điểm nghẽn", "Ảnh hưởng tới", "Mức độ"], [
    ["1", "Hai bộ dữ liệu không có đơn vị quan sát chung", "RQ3", "Nghiêm trọng"],
    ["2", "xAPI thuộc cấp phổ thông (K-12), không phải đại học", "RQ1, RQ3", "Cao"],
    ["3", "xAPI chỉ có 4 chỉ số tần suất tổng hợp, không có thời gian, không chuẩn hóa theo mức phơi nhiễm", "RQ1", "Cao"],
    ["4", "Xu hướng phân cụm của xAPI yếu (Hopkins 0.66; silhouette ≤ 0.40)", "RQ1", "Trung bình"],
    ["5", "UCI không có dữ liệu hành vi; mốc cảnh báo sớm nhất là cuối HK1", "RQ2, RQ3", "Cao"],
    ["6", "UCI: 8 biến định danh mã hóa số (17–46 mức); phân phối dồn tại 0; biến vĩ mô cấp khóa tuyển", "RQ2", "Trung bình"],
    ["7", "UCI: nhãn mục tiêu mất cân bằng và có kiểm duyệt (Enrolled)", "RQ2", "Trung bình"],
    ["8", "Nguy cơ rò rỉ thông tin nếu dùng biến học kỳ 2", "RQ2", "Cao"]], [0.6, 7.5, 1.8, 1.8], left_cols=(1,), sev_col=3)

# ================================================================ 1
h1("1. Tóm tắt bối cảnh nghiên cứu")
para("Đề tài xây dựng một kiến trúc Learning Analytics hai luồng, chuyển hóa kết quả phân tích thành lộ trình cá nhân hóa trên Dashboard:")
bullet("**RQ1 – Behavior Personas (xAPI-Edu-Data):** phân cụm **thuần túy trên cường độ tương tác LMS** (raisedhands, VisITedResources, AnnouncementsView, Discussion), "
       "loại trừ hoàn toàn biến nhân khẩu học, nhằm nhận diện các nguyên mẫu hành vi làm căn cứ cho can thiệp phương pháp học.")
bullet("**RQ2 – Risk Profiles (UCI 697):** phân cụm trên **đặc trưng kinh tế – xã hội và học thuật tại học kỳ 1**. Biến Target (Dropout / Enrolled / Graduate) được giữ ngoài thuật toán "
       "và đối chiếu bằng kiểm định Chi-square (Cluster × Target), nhằm hình thành hệ thống cảnh báo sớm.")
bullet("**RQ3 – Lộ trình cá nhân hóa:** chuyển ranh giới cụm và centroid của RQ1, RQ2 thành luật IF-THEN cho Dashboard.")
para("Tiêu chí thẩm định gồm: (i) **tính đầy đủ của biến** so với cấu trúc khái niệm (construct coverage); (ii) **độ tin cậy và tính khách quan của phép đo**; "
     "(iii) **xu hướng phân cụm** (clustering tendency); (iv) **cân bằng và đại diện của mẫu**; (v) **khả năng liên kết** giữa hai luồng.")

# ================================================================ 2
h1("2. Điểm nghẽn của xAPI-Edu-Data đối với RQ1")
h2("2.1. Mô tả dữ liệu")
para("Bộ dữ liệu gồm 480 bản ghi × 17 thuộc tính (4 biến số nguyên, 13 biến phân loại), không có giá trị khuyết, có 2 bản ghi trùng lặp toàn phần. Bốn biến tương tác yêu cầu "
     "đều hiện diện, có miền giá trị 0–100 (raisedhands đạt trần 100), độ lệch thấp (|skew| ≤ 0.40) và rất ít giá trị 0 (≤ 2.1%).")
h2("2.2. Dữ liệu có đủ chiều sâu để phân ra Behavior Personas không?")
para("**Đánh giá: đủ cho một phân loại thô (2–3 nguyên mẫu), không đủ cho một hệ persona giàu sắc thái.** Căn cứ:")
table_cap("Bằng chứng về độ sâu cấu trúc của không gian hành vi xAPI")
table(["Chỉ số", "Giá trị", "Diễn giải"], [
    ["Hopkins statistic (4 biến chuẩn hóa)", "0.66 ± 0.02", "0.5 = ngẫu nhiên, > 0.75 = có cụm rõ. Xu hướng phân cụm ở mức yếu – trung bình."],
    ["Hệ số đa đỉnh (Sarle's bimodality)", "0.58 – 0.73", "Vượt ngưỡng 0.555: phân phối có dấu hiệu đa đỉnh, tức có cấu trúc nhóm."],
    ["Số chiều tiềm ẩn (PCA)", "PC1 = 62.7%; PC2 = 20.4%", "Thực chất chỉ có 2 chiều: mức tương tác tổng thể và trục Thảo luận ↔ Tiêu thụ nội dung."],
    ["Tương quan Spearman", "0.57–0.66 (3 biến); 0.21–0.40 (Discussion)", "Ba biến gần như đo cùng một cấu trúc, chỉ Discussion mang thông tin độc lập."],
    ["Silhouette tốt nhất", "0.40 (k = 2); 0.35 (k = 3)", "Theo Kaufman & Rousseeuw: \"cấu trúc yếu\". k = 2 chỉ là tách cao/thấp."]], [3.6, 3, 5.4], left_cols=(0, 2))
para("Với 4 biến mà ba biến đa cộng tuyến, không gian đặc trưng có **số chiều hiệu dụng xấp xỉ 2**. Do đó số persona phân biệt được một cách ổn định bị giới hạn ở khoảng 3. "
     "Các persona tinh hơn (ví dụ tách \"học đối phó\") có xu hướng **phụ thuộc thuật toán** và không tái lập được qua các phương pháp phân cụm khác nhau. "
     "Nói cách khác, dữ liệu gần với một **phổ liên tục** hơn là các nhóm tách biệt, và persona cần được trình bày như nguyên mẫu (prototype), không phải phân loại cứng.")
h2("2.3. Biến nhiễu và thiếu sót trong đo lường hành vi")
table_cap("Kiểm toán biến số đo lường hành vi trong xAPI-Edu-Data")
table(["Vấn đề", "Mô tả", "Hệ quả đối với RQ1", "Mức độ"], [
    ["Thiếu chuẩn hóa theo mức phơi nhiễm (exposure)", "Số đếm tuyệt đối, không chia theo thời lượng khóa học, số tài nguyên hay số thông báo được đăng; không rõ cửa sổ quan sát",
     "Hai học sinh cùng mức chủ động nhưng ở hai môn khác nhau có điểm khác nhau. Persona bị nhiễu bởi thiết kế môn học", "Cao"],
    ["AnnouncementsView bị chi phối bởi giáo viên", "Số lượt xem phụ thuộc vào số thông báo giáo viên đăng", "Không thuần túy đo hành vi học sinh, vi phạm tính khách quan", "Trung bình"],
    ["raisedhands có nghĩa cấu trúc mơ hồ", "Hành vi \"giơ tay\" trong lớp/LMS không được định nghĩa thao tác rõ ràng", "Khó diễn giải và khó chuyển sang LMS đại học", "Trung bình"],
    ["Dấu hiệu chặn trần / chuẩn hóa", "Mọi biến nằm trong 0–100, raisedhands đạt đúng 100", "Có thể đã bị cắt hoặc quy đổi thang; mất thông tin ở hai đuôi", "Thấp"],
    ["Không có chiều thời gian", "Không có dấu thời gian, phiên học hay chuỗi hành động", "Không đo được tính đều đặn, trì hoãn hay quỹ đạo thay đổi, vốn là các chỉ báo hành vi then chốt", "Cao"],
    ["Thiếu biến hành vi cốt lõi", "Không có thời lượng học (time-on-task), nộp bài, kết quả quiz, số phiên đăng nhập", "Persona chỉ phản ánh tần suất, không phản ánh chất lượng hay chiến lược học", "Cao"],
    ["Lệch quần thể", "41.5% tiểu học, 51.7% THCS, chỉ 6.9% THPT; 73.1% đến từ Kuwait và Jordan", "Persona không đại diện cho sinh viên đại học, ảnh hưởng tính khái quát", "Cao"],
    ["Cỡ mẫu nhỏ, phân mảnh", "N = 480 trải trên 12 môn, 10 khối lớp (có khối chỉ 3–5 học sinh)", "Phân tích theo bối cảnh môn học kém ổn định", "Trung bình"]],
    [2.8, 4, 4, 1.4], left_cols=(0, 1, 2), sev_col=3)
note("Ghi chú: phân tích sơ bộ cho thấy phân bố persona liên hệ khá mạnh với môn học (Cramér's V ≈ 0.38). Đây là bằng chứng cho thấy một phần biến thiên hành vi do thiết kế học phần tạo ra, "
     "không hoàn toàn do bản thân người học.")
para("Về thiên lệch nhãn đối chiếu: biến Class tương đối cân bằng (M 44.0%, H 29.6%, L 26.5%), không phải điểm nghẽn.")

# ================================================================ 3
h1("3. Điểm nghẽn của dữ liệu UCI 697 đối với RQ2")
h2("3.1. Mô tả dữ liệu")
para("Bộ dữ liệu gồm 4.424 sinh viên × 37 thuộc tính, phân tách bằng dấu chấm phẩy, không có giá trị khuyết, không trùng lặp. Lưu ý kỹ thuật: tệp có ký tự BOM và tên cột "
     "\"Daytime/evening attendance\" chứa ký tự tab, cần chuẩn hóa trước khi xử lý.")
h2("3.2. Dữ liệu có đủ biến học thuật đầu vào và biến Target không?")
table_cap("Đối chiếu biến số UCI 697 với yêu cầu của RQ2")
table(["Yêu cầu", "Có trong dữ liệu", "Nhận xét"], [
    ["Học thuật đầu vào", "Admission grade, Previous qualification (grade) – thang 95–190", "Đủ. Lưu ý: khác biệt giữa các nhóm rủi ro rất nhỏ (ε² < 0.01)"],
    ["Học thuật học kỳ 1", "6 biến Curricular units 1st sem", "Đủ, nhưng dồn tại 0 nặng và mang nghĩa đặc biệt (xem 3.3)"],
    ["Kinh tế – xã hội", "Debtor, Tuition fees up to date, Scholarship, Displaced, học vấn và nghề nghiệp cha mẹ, 3 chỉ số vĩ mô", "Đủ về số lượng; có vấn đề về mã hóa (xem 3.3)"],
    ["Biến Target", "Dropout / Enrolled / Graduate", "Có, nhưng mất cân bằng và có kiểm duyệt (xem 3.4)"],
    ["Dữ liệu hành vi", "Không có", "Không thể bổ sung góc nhìn hành vi cho luồng rủi ro"],
    ["Dữ liệu theo thời gian trong kỳ", "Không có (chỉ có tổng kết HK1, HK2)", "Cảnh báo sớm nhất ở cuối HK1"]], [2.6, 4.4, 5], left_cols=(0, 1, 2))
para("**Đánh giá: UCI 697 phù hợp tốt nhất trong hai bộ dữ liệu.** Đây là bộ dữ liệu được xây dựng chuyên cho bài toán dự báo bỏ học (Realinho và cộng sự, 2022). "
     "Các điểm nghẽn dưới đây là về **cấu trúc và cách xử lý**, không phải thiếu biến cốt lõi.")
h2("3.3. Vấn đề cấu trúc dữ liệu")
table_cap("Các vấn đề cấu trúc của UCI 697")
table(["Vấn đề", "Bằng chứng", "Rủi ro khi phân cụm", "Mức độ"], [
    ["Biến định danh mã hóa số", "8 biến (Course, Application mode, Nacionality, học vấn và nghề nghiệp cha mẹ) có 17–46 mức, lưu dạng số nguyên",
     "Nếu đưa vào K-Means như biến liên tục, khoảng cách Euclid giữa \"mã nghề 3\" và \"mã nghề 46\" là vô nghĩa và tạo cụm giả", "Trung bình"],
    ["Phân phối dồn tại 0, số 0 có nghĩa đặc biệt", "Điểm TB HK1 = 0 ở 16.2% (thực chất là \"không đạt môn nào\"); môn được công nhận = 0 ở 87.0%; môn không dự thi = 0 ở 93.4%",
     "Phá vỡ giả định phân phối của K-Means; chuẩn hóa z-score khuếch đại ngoại lai", "Trung bình"],
    ["Dữ liệu hỗn hợp liên tục – nhị phân", "8 biến nhị phân cùng các biến liên tục",
     "Với khoảng cách Gower trọng số bằng nhau, biến nhị phân chi phối việc chia cụm (học xa nhà, học bổng có Cramér's V ≈ 0.83–0.90 với nhãn cụm)", "Cao"],
    ["Biến vĩ mô cấp khóa tuyển", "Unemployment, Inflation, GDP chỉ có 10 tổ hợp", "Cụm bị chia theo năm nhập học thay vì theo hoàn cảnh cá nhân", "Trung bình"],
    ["Hopkins cao giả tạo", "Hopkins = 0.92", "Do biến nhị phân và điểm dồn tại 0 tạo ra, không phải cụm tự nhiên; không được dùng làm bằng chứng cấu trúc", "Thấp"],
    ["Rò rỉ thông tin tương lai", "Dữ liệu có sẵn 6 biến HK2",
     "Dùng HK2 làm đầu vào làm sai mục tiêu cảnh báo sớm và thổi phồng liên hệ (thử nghiệm: Cramér's V giảm từ 0.40 xuống 0.34 khi loại HK2)", "Cao"]],
    [2.6, 4, 4.2, 1.4], left_cols=(0, 1, 2), sev_col=3)
h2("3.4. Cấu trúc dữ liệu có bị thiên lệch (imbalanced) không?")
table_cap("Phân bố biến Target và các biến phân loại quan trọng")
table(["Biến", "Phân bố", "Đánh giá"], [
    ["Target (3 lớp)", "Graduate 2.209 (49.9%) · Dropout 1.421 (32.1%) · Enrolled 794 (17.9%)", "Mất cân bằng vừa phải (tỷ lệ lớp lớn/nhỏ = 2.8 : 1)"],
    ["Target nhị phân (Dropout / không)", "32.1% / 67.9%", "Chấp nhận được; cần báo cáo recall của nhóm Dropout, không chỉ accuracy"],
    ["Enrolled", "17.9%", "Kiểm duyệt phải (right-censored): kết cục chưa xác định, có thể chuyển thành Dropout"],
    ["International / Educational special needs", "2.5% / 1.2%", "Lớp hiếm, không đủ cho phân tích nhóm con"],
    ["Age at enrollment", "Trung vị 20, tối đa 70; skew = 2.05", "Lệch phải mạnh, nhóm sinh viên phi truyền thống là thiểu số"],
    ["Course", "17 ngành với tỷ lệ bỏ học nền khác nhau", "Nguy cơ gộp nhiễu nếu không kiểm soát ngành"]], [3, 5.2, 3.8], left_cols=(0, 1, 2))
para("Mất cân bằng nhãn **không cản trở** việc phân cụm (học không giám sát), nhưng ảnh hưởng tới **cách diễn giải**: (i) với N = 4.424, kiểm định Chi-square gần như luôn cho p < .001, "
     "nên kết luận phải dựa vào **độ lớn hiệu ứng** (Cramér's V) và **phần dư hiệu chỉnh**, không dựa vào p-value; (ii) một cụm \"rủi ro thấp\" chiếm đa số có thể vẫn chứa "
     "một tỷ lệ lớn tổng số ca bỏ học, nên cần báo cáo **độ nhạy (recall)** của hệ thống cảnh báo.")

# ================================================================ 4
h1("4. Kết luận và kiến nghị")
h2("4.1. Trả lời trực tiếp")
para("**Hai bộ dữ liệu không hoàn hảo để giải quyết trọn vẹn đề tài.** Chúng đủ để trả lời RQ1 và RQ2 như hai nghiên cứu mô tả độc lập, với các hạn chế nêu trên. "
     "Chúng **không đủ để chứng minh** rằng kiến trúc hai luồng (RQ3) hoạt động trên cùng một người học.")
h2("4.2. Rủi ro nếu áp dụng thuật toán mà không xử lý")
table_cap("Các rủi ro phương pháp luận khi \"nhắm mắt chạy thuật toán\"")
table(["Rủi ro", "Cơ chế", "Biểu hiện trong kết quả"], [
    ["Cụm nhân tạo (clustering artifact)", "K-Means luôn trả về k cụm kể cả khi dữ liệu không có cụm; mã định danh, biến nhị phân và số 0 chi phối khoảng cách",
     "Cụm đẹp về mặt hình thức nhưng không tái lập được, không có ý nghĩa sư phạm"],
    ["Rò rỉ thông tin (data leakage)", "Đưa biến HK2 vào mô hình \"cảnh báo sớm\"", "Liên hệ với Target bị thổi phồng; hệ thống không triển khai được ngoài thực tế"],
    ["Suy luận vòng tròn (circularity)", "Phân cụm trên kết quả học tập HK1 rồi \"phát hiện\" cụm liên quan đến kết cục học tập", "Chi-square có ý nghĩa gần như tất yếu; cần kiểm chứng bằng biến không tham gia phân cụm"],
    ["Ảo tưởng ý nghĩa thống kê", "N lớn khiến mọi Chi-square đều có p < .001", "Tuyên bố \"liên hệ chặt chẽ\" dựa trên p-value thay vì độ lớn hiệu ứng"],
    ["Ngụy biện sinh thái (ecological fallacy)", "Dùng tỷ lệ cấp cụm (ví dụ \"nợ 15–25%\") làm ngưỡng cho cá nhân", "Luật cảnh báo không áp dụng được cho từng sinh viên"],
    ["Tuyên bố quá mức về RQ3", "Ghép hai quần thể không liên kết thành một \"sinh viên\"", "Ma trận Hành vi × Rủi ro chưa được kiểm chứng nhưng được trình bày như đã kiểm chứng"],
    ["Suy rộng sai quần thể", "Áp ngưỡng hành vi của học sinh phổ thông cho sinh viên đại học", "Luật kích hoạt sai đối tượng"],
    ["Thiên kiến thuật toán", "Cụm liên hệ gián tiếp với giới tính, tuổi, quốc tịch", "Can thiệp vô tình gắn nhãn tiêu cực cho nhóm nhân khẩu học"]], [3.2, 4.6, 4.4], left_cols=(0, 1, 2))
h2("4.3. Biện pháp khắc phục bắt buộc nếu giữ dữ liệu hiện tại")
for s in ["Chỉ dùng biến **tính đến hết HK1** cho RQ2; ghi rõ mốc cảnh báo là cuối HK1.",
          "Loại hoặc mã hóa lại biến định danh nhiều mức; loại biến vĩ mô cấp khóa tuyển; diễn giải số 0 theo đúng nghĩa (tạo biến tỷ lệ môn đạt).",
          "Với dữ liệu hỗn hợp: dùng khoảng cách Gower (có trọng số theo nhóm biến, có phân tích độ nhạy) hoặc K-Prototypes, thay vì K-Means trên z-score.",
          "Chọn k bằng nhiều tiêu chí, có **kiểm định độ ổn định** (bootstrap, Jaccard theo cụm) và so sánh với **mô hình null** (dữ liệu hoán vị, Gaussian) để chứng minh cụm không phải sản phẩm thuật toán.",
          "Báo cáo Cramér's V, phần dư hiệu chỉnh, recall của nhóm bỏ học; kiểm chứng bằng biến không tham gia phân cụm (ví dụ kết quả HK2).",
          "Trình bày RQ3 như **khung thiết kế (design framework)** và nêu rõ chưa kiểm chứng thực nghiệm ở cấp cá nhân."]:
    bullet(s)
h2("4.4. Đề xuất bộ dữ liệu nguồn mở thay thế hoặc bổ sung")
table_cap("Các bộ dữ liệu đề xuất")
table(["Bộ dữ liệu", "Nội dung chính", "Ưu điểm đối với đề tài", "Hạn chế", "Nguồn tải"], [
    ["OULAD – Open University Learning Analytics Dataset (Kuzilek và cộng sự, 2017) – ƯU TIÊN",
     "≈ 32.600 sinh viên đại học; log VLE theo ngày, theo loại hoạt động; điểm từng bài đánh giá kèm ngày; nhân khẩu học, chỉ số thiếu thốn IMD; kết cục Pass/Fail/Withdrawn/Distinction",
     "Hành vi + rủi ro + kết cục cho CÙNG sinh viên; có thời gian nên cảnh báo được theo tuần; kiểm chứng được RQ3", "Đào tạo từ xa; thông tin tài chính chỉ gián tiếp (IMD)",
     "analyse.kmi.open.ac.uk/open_dataset · bản sao: figshare.com/articles/OULAD_Open_University_Learning_Analytics_Dataset/5081998"],
    ["HarvardX – MITx Person-Course (năm học 2013)",
     "Hàng trăm nghìn người học MOOC: số sự kiện, ngày hoạt động, video, bài đăng diễn đàn, điểm, chứng chỉ, trình độ học vấn",
     "Hành vi và kết cục cùng người học; quy mô lớn", "MOOC, không có chiều thời gian, gần như không có biến kinh tế – xã hội",
     "doi.org/10.7910/DVN/26147 (Harvard Dataverse; tự tải, không được phân phối lại)"],
    ["KDD Cup 2015 – XuetangX MOOC dropout",
     "Log sự kiện theo thời gian (video, bài tập, thảo luận, điều hướng…) và nhãn bỏ học",
     "Chuỗi hành vi chi tiết theo thời gian; nhãn bỏ học rõ ràng", "MOOC; không có biến học thuật đầu vào và kinh tế – xã hội",
     "zenodo.org/record/5914059 (bản lưu trữ; trang gốc biendata.xyz đã ngừng)"]],
    [2.6, 3.6, 3, 2.4, 2.6], left_cols=(0, 1, 2, 3, 4))
h2("4.5. Phương án được kiến nghị")
para("Kiến nghị **giữ xAPI-Edu-Data và UCI 697 làm dữ liệu chính cho RQ1 và RQ2** (để bám sát câu hỏi nghiên cứu đã đăng ký), áp dụng các biện pháp khắc phục ở Mục 4.3, "
     "đồng thời **bổ sung OULAD làm bộ dữ liệu kiểm chứng**: (i) tái lập persona và hồ sơ rủi ro ở bậc đại học; (ii) kiểm chứng thực nghiệm ma trận luật RQ3 bằng tỷ lệ "
     "Withdrawn/Fail theo từng ô Hành vi × Rủi ro trên cùng một sinh viên. Phương án này xử lý cả ba điểm nghẽn cấu trúc mà không phải thay đổi câu hỏi nghiên cứu.")
para("Kính mong Thầy/Cô cho ý kiến về phương án dữ liệu trước khi nhóm chuyển sang giai đoạn thử nghiệm toàn luồng.", italic=True)

h1("Tài liệu tham khảo")
for s in ["Amrieh, E. A., Hamtini, T., & Aljarah, I. (2016). Mining educational data to predict student's academic performance using ensemble methods. International Journal of Database Theory and Application, 9(8), 119–136.",
          "Gower, J. C. (1971). A general coefficient of similarity and some of its properties. Biometrics, 27(4), 857–871.",
          "Hennig, C. (2007). Cluster-wise assessment of cluster stability. Computational Statistics & Data Analysis, 52(1), 258–271.",
          "Hopkins, B., & Skellam, J. G. (1954). A new method for determining the type of distribution of plant individuals. Annals of Botany, 18(2), 213–227.",
          "Kaufman, L., & Rousseeuw, P. J. (1990). Finding groups in data: An introduction to cluster analysis. Wiley.",
          "Kuzilek, J., Hlosta, M., & Zdrahal, Z. (2017). Open University Learning Analytics dataset. Scientific Data, 4, 170171.",
          "Realinho, V., Machado, J., Baptista, L., & Martins, M. V. (2022). Predicting student dropout and academic success. Data, 7(11), 146."]:
    p = para(s, WD_ALIGN_PARAGRAPH.LEFT, size=11); p.paragraph_format.left_indent = Cm(1); p.paragraph_format.first_line_indent = Cm(-1)

hp = sec.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
set_font(hp.add_run("Báo cáo Thẩm định và Phản biện Dữ liệu"), 9, italic=True, color="7F7F7F")
fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER; field(fp, "PAGE")
out = HERE / "BaoCao_ThamDinh_PhanBien_DuLieu.docx"; doc.save(out)
sys.stdout.reconfigure(encoding="utf-8"); print("Wrote", out, "| tables:", tab_no[0])
