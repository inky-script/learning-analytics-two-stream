"""Bao cao Ket qua Nghien cuu (OULAD) - sinh tu outputs/results.json, style_check.json va hinh.
Chay sau oulad_pipeline.py va style_check.py:  python build_report_docx.py
"""
import json, re, sys
from pathlib import Path
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent; OUT = HERE / "outputs"
R = json.loads((OUT / "results.json").read_text(encoding="utf-8")); S = json.loads((OUT / "style_check.json").read_text(encoding="utf-8"))
FONT = "Times New Roman"; TEXT_W = 16.0; VI = R["labels"]
f = lambda x, d=2: f"{float(x):.{d}f}"
pct = lambda x, d=1: f"{float(x):.{d}f}%"
sgn = lambda x, d=2: ("+" if x >= 0 else "") + f(x, d)
N = R["n"]; K1, K2 = R["K1"], R["K2"]; Q1, Q2, Q3 = R["rq1"], R["rq2"], R["rq3"]
BF = ["content", "forum", "quiz", "homepage", "active_days", "prestart_clicks"]
RF = ["imd", "education", "prev_attempts", "credits_log", "reg_lead_days", "early_score", "early_submit_rate"]
FR = ["Distinction", "Pass", "Fail", "Withdrawn"]

# ---- dat ten theo quy tac (kiem tra lai bang du lieu)
B_NAME = {0: ("Disengaged Learners", "Người học rút lui sớm"), 1: ("Intermittent Engagers", "Người học gắn kết ngắt quãng"),
          2: ("Highly Engaged Learners", "Người học gắn kết cao, đều đặn")}
assert Q1["z"][0][0] < Q1["z"][1][0] < Q1["z"][2][0]
def r_name(c):
    m = dict(zip(RF, Q2["mean"][c]))
    if m["early_submit_rate"] < .5: return ("Early-Assessment Non-submitters", "Bỏ lỡ đánh giá sớm")
    if m["prev_attempts"] > .7: return ("Course Repeaters", "Người học lại học phần")
    if m["reg_lead_days"] > 110: return ("Early Planners", "Đăng ký sớm, chuẩn bị chủ động")
    if m["imd"] < 3: return ("Socio-economically Disadvantaged", "Bất lợi kinh tế – xã hội")
    if m["imd"] > 5.5: return ("Socio-economically Advantaged", "Thuận lợi kinh tế – xã hội")
    return (f"Profile {c+1}", f"Hồ sơ {c+1}")
RN = [r_name(c) for c in range(K2)]
BN = lambda i: f"B{i+1} {B_NAME[i][0]}"; RNm = lambda c: f"R{c+1} {RN[c][0]}"
ar2 = [a["rate"] for a in Q2["at_risk"]]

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
for name, size, color in [("Heading 1", 15, "1F4E79"), ("Heading 2", 13, "2E75B6")]:
    st = doc.styles[name]; set_font(st, size, True, False, color)
    st.paragraph_format.space_before = Pt(18 if name == "Heading 1" else 12); st.paragraph_format.space_after = Pt(8 if name == "Heading 1" else 6)
    st.paragraph_format.keep_with_next = True
set_font(doc.styles["List Bullet"], 12)
tab_no = [0]; fig_no = [0]


def add_runs(p, text, size=None, italic=False):
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not part: continue
        if part.startswith("**"): set_font(p.add_run(part[2:-2]), size, bold=True, italic=italic or None)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2: set_font(p.add_run(part[1:-1]), size, italic=True)
        else: set_font(p.add_run(part), size, italic=italic or None)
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


def caption(t):
    p = para(t, WD_ALIGN_PARAGRAPH.CENTER, size=11); p.runs[0].font.bold = True
    p.paragraph_format.keep_with_next = True; p.paragraph_format.space_before = Pt(6)


def table_cap(t): tab_no[0] += 1; caption(f"Bảng {tab_no[0]}. {t}")


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr(); s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), fill); tcPr.append(s)


def table(headers, rows, widths, left_cols=(0,), fills=None, size=10, highlight=()):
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
            set_font(p.add_run(str(val)), size, bold=(ri == 0) or None, color="FFFFFF" if ri == 0 else None)
            if ri == 0: shade(cell, "1F4E79")
            elif fills and fills.get((ri - 1, ci)): shade(cell, fills[(ri - 1, ci)])
            elif (ri - 1) in highlight: shade(cell, "E2EFDA")
            elif ri % 2 == 0: shade(cell, "F2F2F2")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def figure(file, title, width_cm=15.5):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(OUT / file), width=Cm(width_cm)); fig_no[0] += 1
    c = para(f"Hình {fig_no[0]}. {title}", WD_ALIGN_PARAGRAPH.CENTER, size=11, after=12); c.runs[0].font.bold = True


def page_break(): doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def field(p, instr):
    r = p.add_run()
    for tag, extra in [("w:fldChar", {"w:fldCharType": "begin"}), ("w:instrText", None), ("w:fldChar", {"w:fldCharType": "separate"}),
                       ("w:t", None), ("w:fldChar", {"w:fldCharType": "end"})]:
        el = OxmlElement(tag)
        if extra:
            for k, v in extra.items(): el.set(qn(k), v)
        if tag == "w:instrText": el.set(qn("xml:space"), "preserve"); el.text = instr
        if tag == "w:t": el.text = "Nhấn chuột phải → Update Field để cập nhật mục lục." if "TOC" in instr else "1"
        r._r.append(el)


heat = lambda v: "F8D7DA" if v >= .6 else "FDE2C8" if v >= .45 else "FFF3CD" if v >= .3 else "D4EDDA"
cellr = Q3["at_risk"]; celln = Q3["n"]
fr = R["final_result"]

# ================================================================ Bia
for t, size, bold, italic, before in [
        ("BÁO CÁO KẾT QUẢ NGHIÊN CỨU", 14, True, False, 140),
        ("KIẾN TRÚC LEARNING ANALYTICS HAI LUỒNG:", 16, True, False, 12),
        ("TỪ BEHAVIOR PERSONAS VÀ RISK PROFILES ĐẾN LỘ TRÌNH CAN THIỆP CÁ NHÂN HÓA", 15, True, False, 2),
        ("Thực nghiệm trên Open University Learning Analytics Dataset (OULAD)", 13, False, True, 14),
        (f"N = {N:,} lượt đăng ký · {R['n_students_unique']:,} sinh viên · {R['n_presentations']} lớp học phần · Mốc cảnh báo: ngày {R['cutoff_day']}".replace(",", "."), 12, False, False, 50)]:
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(before)
    set_font(p.add_run(t), size, bold, italic, "1F4E79" if before == 140 else None)
page_break()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; set_font(p.add_run("MỤC LỤC"), 14, True)
field(doc.add_paragraph(), r'TOC \o "1-2" \h \z \u'); page_break()

# ================================================================ Tom tat
s3 = S["3"]
h1("Tóm tắt")
para(f"Nghiên cứu triển khai kiến trúc Learning Analytics hai luồng trên **OULAD** (Kuzilek, Hlosta & Zdrahal, 2017) với **{N:,} lượt đăng ký học phần**. ".replace(",", ".") +
     f"Mọi đặc trưng chỉ dùng dữ liệu đến **ngày {R['cutoff_day']}** của khóa học để bảo đảm tính *cảnh báo sớm*. "
     f"**Luồng 1 (RQ1)** phân cụm K-Means trên 6 chỉ số hành vi VLE đã chuẩn hóa trong từng lớp học phần, thu được **{K1} Behavior Personas** "
     f"theo cường độ gắn kết (ARI ổn định = {f(R['rq1_stability']['ARI'])}). Phân tích bổ sung xác định thêm **3 phong cách học** theo tỷ trọng hoạt động. "
     f"**Luồng 2 (RQ2)** phân cụm 7 đặc trưng học thuật – kinh tế xã hội, thu được **{K2} Risk Profiles**, liên hệ có ý nghĩa với kết cục học tập: "
     f"*χ²*({Q2['chi2']['dof']}) = {f(Q2['chi2']['chi2'], 1)}, *p* < .001, Cramér's *V* = {f(Q2['chi2']['V'])}. Tỷ lệ Withdrawn/Fail dao động từ "
     f"{pct(min(ar2) * 100)} đến {pct(max(ar2) * 100)}.")
para(f"Điểm khác biệt quan trọng so với thiết kế dùng hai bộ dữ liệu tách rời: **RQ3 được kiểm chứng thực nghiệm trên cùng một sinh viên**. Ma trận Persona × Risk "
     f"cho tỷ lệ rủi ro từ {pct(min(min(r) for r in cellr) * 100)} đến {pct(max(max(r) for r in cellr) * 100)}. Mỗi luồng bổ sung thông tin có ý nghĩa cho luồng kia "
     f"(LR test, *p* < .001), và kết hợp hai luồng nâng AUC từ {f(Q3['auc_risk_only'])} lên **{f(Q3['auc_persona_plus_risk'])}**. "
     "Đây là bằng chứng định lượng cho giá trị gia tăng của kiến trúc hai luồng.")

# ================================================================ 1
h1("1. Giới thiệu dữ liệu và khởi tạo thực nghiệm")
h2("1.1. Bộ dữ liệu OULAD")
para(f"OULAD gồm 7 bảng liên kết qua mã sinh viên và mã lớp học phần, mô tả {R['n_raw']:,} lượt đăng ký của sinh viên đại học từ xa tại Open University (Anh), ".replace(",", ".") +
     "giai đoạn 2013–2014, giấy phép CC-BY 4.0. Khác với cặp dữ liệu xAPI và UCI, OULAD chứa **hành vi, hoàn cảnh và kết cục của cùng một người học**, kèm dấu thời gian theo ngày.")
table_cap("Biến số OULAD phục vụ từng câu hỏi nghiên cứu")
table(["Luồng", "Bảng nguồn", "Biến sử dụng (đến ngày " + str(R["cutoff_day"]) + ")", "Vai trò"], [
    ["RQ1 – Hành vi", "studentVle, vle", "Click theo 4 nhóm hoạt động: *nội dung* (oucontent, resource, page, url…), *diễn đàn* (forumng, oucollaborate, ouwiki…), *quiz* (quiz, questionnaire…), *trang chủ*; số ngày hoạt động; click trước khai giảng", "Đầu vào phân cụm Persona"],
    ["RQ2 – Rủi ro", "studentInfo, studentRegistration, assessments, studentAssessment", "IMD band (thiếu thốn khu vực), trình độ học vấn, số lần học lại, tín chỉ đăng ký, số ngày đăng ký trước khai giảng, điểm và tỷ lệ nộp bài đánh giá có hạn ≤ ngày " + str(R["cutoff_day"]), "Đầu vào phân cụm Risk Profile"],
    ["Target", "studentInfo", "final_result: Distinction / Pass / Fail / Withdrawn → *at-risk* = Withdrawn hoặc Fail", "Biến phụ thuộc, chỉ dùng đối chiếu"],
    ["Hậu nghiệm", "studentInfo", "Giới tính, nhóm tuổi, khuyết tật, vùng", "Kiểm toán công bằng; không vào mô hình"]], [1.8, 2.6, 5.6, 2.2], left_cols=(0, 1, 2, 3))
h2("1.2. Tiền xử lý khắc phục các điểm nghẽn đã thẩm định")
for s in [f"**Chống rò rỉ thông tin:** mốc cảnh báo cố định ở ngày {R['cutoff_day']}; loại {R['excluded_withdrawn_before_cutoff']:,} lượt đăng ký đã rút trước mốc này (không còn đối tượng cảnh báo).".replace(",", "."),
          f"**Loại học phần GGG** ({R['excluded_GGG']:,} lượt) vì bài đánh giá đầu tiên ở ngày 61, sau mốc cảnh báo.".replace(",", "."),
          "**Chuẩn hóa theo mức phơi nhiễm:** số click được biến đổi log(1+x) rồi chuẩn hóa z **trong từng lớp học phần**, loại bỏ ảnh hưởng của thiết kế học phần (số tài nguyên, có hay không có quiz).",
          f"**Dữ liệu khuyết:** IMD band khuyết {pct(R['imd_missing_pct'])} được thay bằng trung vị; sinh viên không có hoạt động VLE ({pct(R['no_vle_activity_pct'])}) được giữ lại vì đây chính là tín hiệu rút lui.",
          "**Tách biệt hai luồng:** RQ2 không dùng bất kỳ biến hành vi VLE nào; giới tính, tuổi, khuyết tật và vùng không tham gia mô hình nào.",
          "**Chọn k theo quy tắc khai báo trước:** trong các k > 2 có mọi cụm đạt Jaccard ổn định ≥ 0.75 (lấy mẫu con 50%), chọn k có Silhouette cao nhất. Bổ sung so sánh với **mô hình null Gaussian** và thuật toán mật độ **HDBSCAN** để đánh giá cụm có thật hay chỉ là phân tách toán học."]:
    bullet(s)
para(f"Quần thể phân tích cuối cùng: **{N:,} lượt đăng ký** ({R['n_students_unique']:,} sinh viên, {R['n_presentations']} lớp học phần), với kết cục Distinction {fr[0]:,}, Pass {fr[1]:,}, "
     f"Fail {fr[2]:,}, Withdrawn {fr[3]:,}. Tỷ lệ at-risk chung là {pct(Q2['base_rate'] * 100)}.".replace(",", "."))

# ================================================================ 2. RQ1
h1("2. Kết quả RQ1 – Nhận diện Behavior Personas")
h2("2.1. Số cụm tối ưu")
sel1 = {r["k"]: r for r in R["rq1_k_selection"]}
table_cap("Chỉ số chọn k cho luồng hành vi (K-Means)")
table(["k", "Silhouette ↑", "Davies-Bouldin ↓", "BIC-GMM ↓", "ARI ổn định ↑", "Jaccard nhỏ nhất ↑", "Cụm nhỏ nhất"],
      [[k, f(r["silhouette"], 3), f(r["davies_bouldin"], 3), f(r["gmm_BIC"], 0), f(r["stab_ARI"], 3), f(r["min_jaccard"]), pct(r["min_cluster_pct"])] for k, r in sel1.items()],
      [0.6, 1.2, 1.3, 1.2, 1.3, 1.4, 1.2], highlight=[K1 - 2], left_cols=())
figure("f01_rq1_k_selection.png", "Tiêu chí lựa chọn số cụm hành vi (đường đứt = k được chọn)", 16)
nl1 = R["rq1_null"]
para(f"Quy tắc chọn trả về **k = {K1}**. Mọi k từ 2 đến 6 đều rất ổn định (Jaccard ≥ 0.95), nên Silhouette quyết định; k = 2 bị loại vì chỉ tách \"có/không tương tác\". "
     f"Nghiệm k = {K1} có ARI ổn định **{f(R['rq1_stability']['ARI'])}** (Jaccard {f(min(R['rq1_stability']['jaccard']))}–{f(max(R['rq1_stability']['jaccard']))}), "
     f"tức gần như không đổi khi lấy mẫu lại.")
h2("2.2. Hồ sơ trung tâm cụm (centroids)")
med = Q1["median"]; z = Q1["z"]; sz = Q1["sizes"]
table_cap("Centroid các Behavior Personas: z-score trong lớp học phần (trung vị thô)")
table(["Persona", "n (%)"] + [VI[c] for c in BF],
      [[BN(i), f"{sz[i]:,} ({pct(sz[i] / N * 100)})".replace(",", ".")] + [f"{sgn(z[i][j])}\n({f(med[i][j], 0)})" for j in range(6)] for i in range(K1)],
      [2.8, 1.5] + [1.1] * 6)
figure("f02_rq1_profiles.png", "Hồ sơ hành vi của các persona (z trong lớp học phần; trung vị thô)", 15)
h2("2.3. Đặt tên và mô tả Personas")
desc1 = [
    f"Gần như vắng mặt trên VLE trong 5 tuần đầu: trung vị **{f(med[0][6], 0)} click** và **{f(med[0][4], 0)} ngày hoạt động**; không dùng diễn đàn và quiz (trung vị 0). *Đây là dấu hiệu rút lui từ rất sớm.*",
    f"Tương tác ở mức trung bình nhưng **không đều**: trung vị {f(med[1][6], 0)} click trong {f(med[1][4], 0)} ngày; dùng nội dung và trang chủ, ít quiz (trung vị {f(med[1][2], 0)}). *Học theo đợt, dễ tụt nhịp khi gặp áp lực.*",
    f"Tương tác cao và **đều đặn**: trung vị {f(med[2][6], 0)} click trong {f(med[2][4], 0)} ngày; hoạt động mạnh ở diễn đàn ({f(med[2][1], 0)}) và **bắt đầu từ trước khai giảng** ({f(med[2][5], 0)} click). *Hồ sơ của người học tự điều chỉnh tốt.*"]
for i in range(K1):
    para(f"**{BN(i)}** – *{B_NAME[i][1]}* ({pct(sz[i] / N * 100)}). {desc1[i]} Kết cục: **{pct(Q1['at_risk'][i] * 100)} Withdrawn/Fail**, "
         f"{pct(Q1['outcome_pct'][i][0])} Distinction.")
c1 = Q1["chi2"]
para(f"Persona liên hệ có ý nghĩa với kết cục: *χ²*({c1['dof']}) = {f(c1['chi2'], 1)}, *p* < .001, Cramér's *V* = **{f(c1['V'])}**.")
figure("f05_rq1_outcomes.png", "Phân bố kết cục học tập theo persona hành vi", 12.5)
h2("2.4. Đánh giá tính hợp lý: cụm có thật hay chỉ là phân tách toán học?")
hd = R["rq1_hdbscan"]
para("Đây là phần đánh giá chuyên môn quan trọng nhất của RQ1:")
bullet(f"**So với mô hình null:** Silhouette thực = {f(nl1['real'], 3)}, chỉ cao hơn một chút so với dữ liệu Gaussian **không có cụm** cùng trung bình và hiệp phương sai "
       f"(trung bình {f(nl1['null_mean'], 3)}, tối đa {f(nl1['null_max'], 3)}).")
bullet(f"**Thuật toán mật độ HDBSCAN** không tìm thấy cụm nào ({pct(hd['noise_pct'], 0)} điểm là nhiễu), tức dữ liệu không có các vùng mật độ tách biệt.")
bullet("**Các persona tăng đơn điệu trên cả 6 biến** (thấp → vừa → cao).")
para("**Kết luận:** ba persona là các **mức cường độ gắn kết trên một phổ liên tục**, không phải ba \"loại\" người học tách biệt. Về mặt sư phạm, phân tầng này vẫn **có ý nghĩa và hữu ích**: "
     f"tỷ lệ rủi ro giảm từ {pct(Q1['at_risk'][0] * 100)} xuống {pct(Q1['at_risk'][2] * 100)}, phân tầng rất ổn định, và dễ diễn giải. Nhưng không nên trình bày chúng như các kiểu hành vi tự nhiên.")
para("**Tinh chỉnh đặc trưng – phong cách học:** để tách *phong cách* khỏi *cường độ*, nghiên cứu phân cụm lại trên **tỷ trọng** click theo nhóm hoạt động "
     f"(chỉ với sinh viên có ≥ 30 click; n = {S['n']:,}). Kết quả k = 3:".replace(",", "."))
sh = s3["shares"]; STY = sorted(range(3), key=lambda c: -sh[c][1])
sty_name = {}
for c in range(3):
    top = max(range(4), key=lambda j: sh[c][j]); sty_name[c] = {0: ("Content Consumers", "Người tiêu thụ nội dung"), 1: ("Social Learners", "Người học qua thảo luận"),
                                                                2: ("Self-testers", "Người tự kiểm tra"), 3: ("Navigators", "Người điều hướng")}[top]
table_cap("Ba phong cách học theo tỷ trọng hoạt động (sinh viên có ≥ 30 click)")
table(["Phong cách", "n", "% Nội dung", "% Diễn đàn", "% Quiz", "% Trang chủ", "% Withdrawn/Fail"],
      [[f"{sty_name[c][0]} – {sty_name[c][1]}", f"{s3['sizes'][c]:,}".replace(",", ".")] + [pct(v * 100, 0) for v in sh[c]] + [pct(s3['atrisk'][c] * 100)] for c in STY],
      [3.6, 1.1, 1.1, 1.1, 1, 1.1, 1.4])
para(f"Cấu trúc phong cách là **có thật**: Silhouette {f(s3['sil'], 3)} vượt hẳn null Gaussian (tối đa {f(s3['null_max'], 3)}), và gần như **độc lập với cường độ** "
     f"(ARI = {f(s3['ARI_vs_intensity'])}). Phong cách bổ sung thông tin về rủi ro ngoài cường độ (LR test: *G* = {f(S['LR_shares_beyond_intensity']['G'], 1)}, *p* < .001), "
     f"nhưng hiệu ứng nhỏ (*V* = {f(s3['V_atrisk'])}). Hàm ý: **cường độ quyết định mức rủi ro, phong cách gợi ý hình thức hỗ trợ**. Phong cách được dùng làm luật điều chỉnh ở RQ3.")

# ================================================================ 3. RQ2
h1("3. Kết quả RQ2 – Đánh giá Risk Profiles")
h2("3.1. Phân cụm đặc trưng học thuật và kinh tế – xã hội")
sel2 = {r["k"]: r for r in R["rq2_k_selection"]}
table_cap("Chỉ số chọn k cho luồng rủi ro (K-Means)")
table(["k", "Silhouette ↑", "Davies-Bouldin ↓", "ARI ổn định ↑", "Jaccard nhỏ nhất ↑", "Cụm nhỏ nhất"],
      [[k, f(r["silhouette"], 3), f(r["davies_bouldin"], 3), f(r["stab_ARI"], 3), f(r["min_jaccard"]), pct(r["min_cluster_pct"])] for k, r in sel2.items()],
      [0.6, 1.2, 1.3, 1.3, 1.4, 1.2], highlight=[K2 - 2], left_cols=())
nl2 = R["rq2_null"]
para(f"Quy tắc chọn trả về **k = {K2}** (k = 4 cũng ổn định nhưng Silhouette thấp hơn). Nghiệm có ARI ổn định **{f(R['rq2_stability']['ARI'])}**, "
     f"Jaccard từng cụm {f(min(R['rq2_stability']['jaccard']))}–{f(max(R['rq2_stability']['jaccard']))}. Silhouette tuyệt đối thấp ({f(nl2['real'], 3)}) "
     f"nhưng **cao hơn rõ rệt mô hình null Gaussian** (tối đa {f(nl2['null_max'], 3)}). Cấu trúc hình thành chủ yếu nhờ các biến rời rạc: số lần học lại, nộp bài, IMD.")
figure("f03_rq2_k_selection.png", "Tiêu chí lựa chọn số cụm rủi ro", 16)
mn = Q2["mean"]; sz2 = Q2["sizes"]
table_cap("Hồ sơ trung bình của các Risk Profiles")
table(["Hồ sơ", "n (%)"] + [VI[c] for c in RF],
      [[RNm(c), f"{sz2[c]:,} ({pct(sz2[c] / N * 100)})".replace(",", ".")] + [f(mn[c][j], 2 if RF[j] in ("early_submit_rate", "prev_attempts") else 1) for j in range(7)] for c in range(K2)],
      [3, 1.5] + [1] * 7, size=9)
figure("f04_rq2_profiles.png", "Hồ sơ rủi ro (z; giá trị trung bình)", 15.5)
h2("3.2. Kiểm định Chi-square: Risk Profile × Kết cục học tập")
obs, exp, adj, rp = Q2["observed"], Q2["expected"], Q2["adj_resid"], Q2["outcome_pct"]
fills = {(c, j + 1): ("F8D7DA" if FR[j] in ("Fail", "Withdrawn") else "D4EDDA") for c in range(K2) for j in range(4) if adj[c][j] > 1.96}
table_cap("Bảng chéo quan sát (kỳ vọng) và phần dư hiệu chỉnh z")
table(["Hồ sơ"] + FR, [[RNm(c)] + [f"{obs[c][j]:,} ({f(exp[c][j], 0)})\nz = {sgn(adj[c][j], 1)}".replace(",", ".") for j in range(4)] for c in range(K2)],
      [3.2, 1.6, 1.6, 1.6, 1.6], fills=fills)
c2, cb = Q2["chi2"], Q2["chi2_binary"]
table_cap("Kết quả kiểm định")
table(["Kiểm định", "χ²", "df", "p-value", "Cramér's V", "Tần số kỳ vọng nhỏ nhất"], [
    ["Hồ sơ × final_result (4 mức)", f(c2["chi2"], 1), c2["dof"], "< 10⁻³⁰⁰", f(c2["V"], 3), f(c2["min_expected"], 0)],
    ["Hồ sơ × at-risk (Withdrawn/Fail)", f(cb["chi2"], 1), cb["dof"], "< 10⁻³⁰⁰", f(cb["V"], 3), f(cb["min_expected"], 0)]], [3.6, 1.2, 0.6, 1.3, 1.2, 1.6])
para(f"*p-value* nhỏ hơn giới hạn biểu diễn của máy tính, nên **bác bỏ giả thuyết độc lập**: hồ sơ rủi ro và kết cục học tập có liên hệ. Vì N lớn, mức liên hệ được đánh giá bằng Cramér's *V*: "
     f"**{f(cb['V'])}** với kết cục nhị phân (hiệu ứng *trung bình – lớn*) và {f(c2['V'])} với 4 mức kết cục. Phần dư hiệu chỉnh cho thấy {RNm(0)} lệch mạnh về Fail và Withdrawn, "
     f"còn {RNm(K2 - 1)} lệch về Distinction.")
figure("f06_rq2_outcomes.png", "Phân bố kết cục học tập theo hồ sơ rủi ro", 12.5)
h2("3.3. Mô tả các hồ sơ và mức độ dự báo")
d2 = {"Early-Assessment Non-submitters": "Gần như **không nộp bài đánh giá đầu tiên** (tỷ lệ nộp {sr}, điểm TB {sc}). Đây là tín hiệu rủi ro mạnh nhất trong toàn bộ dữ liệu.",
      "Course Repeaters": "Đang **học lại** học phần (trung bình {pa} lần trước đó) và đăng ký nhiều tín chỉ hơn; vẫn nộp bài sớm nhưng rủi ro cao hơn mặt bằng chung.",
      "Early Planners": "**Đăng ký rất sớm** (trung bình {rl} ngày trước khai giảng), nộp bài đầy đủ. Đây là hồ sơ chuẩn bị chủ động.",
      "Socio-economically Disadvantaged": "Sống ở **khu vực thiếu thốn** (IMD TB {im}), trình độ đầu vào thấp hơn, đăng ký muộn hơn, dù vẫn nộp bài sớm.",
      "Socio-economically Advantaged": "Khu vực **thuận lợi** (IMD TB {im}), trình độ đầu vào cao nhất, điểm bài sớm cao nhất ({sc})."}
for c in sorted(range(K2), key=lambda c: -ar2[c]):
    m = dict(zip(RF, mn[c])); ci = Q2["at_risk"][c]["ci"]
    para(f"**{RNm(c)}** – *{RN[c][1]}* ({pct(sz2[c] / N * 100)}): " + d2.get(RN[c][0], "").format(sr=pct(m['early_submit_rate'] * 100, 0), sc=f(m['early_score'], 0),
         pa=f(m['prev_attempts'], 1), rl=f(m['reg_lead_days'], 0), im=f(m['imd'], 1)) +
         f" Tỷ lệ Withdrawn/Fail **{pct(ar2[c] * 100)}** (KTC 95%: {pct(ci[0] * 100)}–{pct(ci[1] * 100)}); gấp {f(ar2[c] / Q2['base_rate'])} lần mức chung.")
para("**Hồ sơ rủi ro dự báo chính xác đến mức nào?**")
bullet(f"Chỉ dùng nhãn hồ sơ: AUC = **{f(Q2['auc_cluster'])}** (kiểm định chéo 5-fold). Dùng toàn bộ 7 đặc trưng gốc: AUC = {f(Q2['auc_risk_features'])}. "
       f"Việc nén 7 biến thành {K2} hồ sơ dễ hiểu giữ lại phần lớn khả năng phân biệt.")
bullet(f"Khoảng cách tỷ lệ rủi ro giữa hồ sơ cao nhất và thấp nhất là {f(max(ar2) * 100 - min(ar2) * 100, 1)} điểm phần trăm.")
bullet("*Diễn giải thận trọng:* AUC khoảng 0.68 là mức **trung bình**. Hồ sơ rủi ro phù hợp để **phân tầng ưu tiên**, không đủ để kết luận chắc chắn cho từng cá nhân. Đây là lý do cần kết hợp thêm luồng hành vi (Mục 4).")

# ================================================================ 4. RQ3
h1("4. Kết quả RQ3 – Hệ thống quy tắc can thiệp")
h2("4.1. Ma trận giao thoa Persona × Risk Profile")
table_cap("Số lượt đăng ký và tỷ lệ Withdrawn/Fail thực tế theo ô Persona × Risk Profile")
fl = {(i, j + 1): heat(cellr[i][j]) for i in range(K1) for j in range(K2)}
table(["Persona \\ Risk"] + [f"R{c+1}\n{RN[c][1]}" for c in range(K2)],
      [[BN(i)] + [f"{pct(cellr[i][j] * 100, 0)}\n(n = {celln[i][j]:,})".replace(",", ".") for j in range(K2)] for i in range(K1)],
      [3.2] + [1.6] * K2, fills=fl, size=9)
note("Ghi chú: màu đỏ ≥ 60%, cam 45–60%, vàng 30–45%, xanh < 30% Withdrawn/Fail. Tỷ lệ chung là " + pct(Q2["base_rate"] * 100) + ".")
figure("f07_rq3_matrix.png", "Tỷ lệ rủi ro thực tế theo từng ô của ma trận Persona × Risk", 15)
lp, lr_, li = Q3["LR_persona_added_to_risk"], Q3["LR_risk_added_to_persona"], Q3["LR_interaction"]
table_cap("Giá trị gia tăng của việc kết hợp hai luồng")
table(["Mô hình dự báo at-risk", "AUC (CV 5-fold)"], [
    ["Chỉ Persona hành vi (RQ1)", f(Q3["auc_persona_only"], 3)], ["Chỉ Risk Profile (RQ2)", f(Q3["auc_risk_only"], 3)],
    ["Persona + Risk Profile (RQ3)", f(Q3["auc_persona_plus_risk"], 3)], ["Tham chiếu: toàn bộ 13 đặc trưng gốc", f(Q3["auc_all_raw_features"], 3)]], [6, 3], highlight=[2])
para(f"Kiểm định tỷ số hợp lý cho thấy **mỗi luồng bổ sung thông tin độc lập** cho luồng kia: thêm Persona vào Risk có *G*({lp['df']}) = {f(lp['G'], 0)}; "
     f"thêm Risk vào Persona có *G*({lr_['df']}) = {f(lr_['G'], 0)}, cả hai *p* < .001. Hiệu ứng tương tác có ý nghĩa nhưng nhỏ (*G*({li['df']}) = {f(li['G'], 1)}): "
     f"hai luồng chủ yếu **cộng dồn** rủi ro. Kết hợp hai luồng nâng AUC thêm khoảng {f((Q3['auc_persona_plus_risk'] - Q3['auc_risk_only']) * 100, 1)} điểm, "
     f"đạt gần mức của mô hình dùng toàn bộ đặc trưng gốc nhưng **dễ diễn giải hơn nhiều**.")
para("**Hai phát hiện mà một luồng đơn lẻ sẽ bỏ sót:**")
bullet(f"*{BN(0)} × {RNm(K2 - 1)}:* hoàn cảnh thuận lợi nhưng rút lui sớm có tỷ lệ rủi ro **{pct(cellr[0][K2 - 1] * 100, 0)}**, gần gấp đôi mức của hồ sơ R{K2} nói chung "
       f"({pct(ar2[K2 - 1] * 100, 0)}). Nếu chỉ dùng RQ2, nhóm này bị xếp \"an toàn\".")
bullet(f"*{BN(2)} × {RNm(0)}:* tương tác cao nhưng không nộp bài sớm có tỷ lệ rủi ro {pct(cellr[2][0] * 100, 0)}. Nếu chỉ dùng RQ1, nhóm này bị xếp \"chủ động\".")
h2("4.2. Ranh giới cụm dưới dạng luật ngưỡng")
para(f"Cây quyết định độ sâu 3 tái tạo nhãn Persona với độ chính xác {pct(R['rq1_tree']['cv_accuracy'] * 100)}, và nhãn Risk Profile với {pct(R['rq2_tree']['cv_accuracy'] * 100)} (CV 5-fold). "
     "Các ngưỡng chính dùng trong luật IF-THEN:")
bullet("*Persona B1 (rút lui):* số ngày hoạt động thuộc 60% thấp nhất lớp **VÀ** click trang chủ thuộc 14% thấp nhất lớp.")
bullet("*Persona B3 (gắn kết cao):* số ngày hoạt động thuộc 40% cao nhất lớp **VÀ** có hoạt động trước khai giảng.")
bullet("*Risk R1 (bỏ lỡ đánh giá sớm):* tỷ lệ nộp bài có hạn ≤ ngày 35 **< 75%**, hoặc điểm bài sớm ≈ 0.")
bullet("*Risk R2 (học lại):* số lần học lại ≥ 1. *Risk R4 (bất lợi):* IMD ≤ 4 (40% khu vực thiếu thốn nhất). *Risk R3 (đăng ký sớm):* đăng ký > 97 ngày trước khai giảng.")
h2("4.3. Quy tắc IF-THEN cho Dashboard cảnh báo sớm")
rules = [
    ("RULE 1 – Khẩn cấp", BN(0), RNm(0), cellr[0][0], celln[0][0],
     "Gọi điện trong **48 giờ** (tutor/cố vấn); xác minh lý do vắng mặt; gia hạn bài đánh giá đầu tiên có điều kiện; tạo kế hoạch tái kết nối 2 tuần với micro-learning. Dashboard cố vấn: **thẻ ĐỎ**."),
    ("RULE 2 – Khẩn cấp", BN(1), RNm(0), cellr[1][0], celln[1][0],
     "Gửi nhắc hạn nộp bài kèm hướng dẫn bài mẫu; mở **phiên hỗ trợ kỹ năng làm bài**; tutor liên hệ trong 7 ngày. Dashboard sinh viên: lịch nộp bài trực quan."),
    ("RULE 3 – Cao", BN(0), RNm(K2 - 1), cellr[0][K2 - 1], celln[0][K2 - 1],
     "*Rủi ro do hành vi dẫn dắt*, không do hoàn cảnh: gửi **nudge cá nhân hóa** (mục tiêu tuần, tiến độ so với lớp); mời tham gia nhóm học. Nếu sau 2 tuần không cải thiện, nâng lên thẻ ĐỎ."),
    ("RULE 4 – Cao", BN(2), RNm(0), cellr[2][0], celln[2][0],
     "Người học *chủ động nhưng hụt đánh giá*: kiểm tra rào cản kỹ thuật/thời gian; hỗ trợ **gia hạn và kỹ năng đánh giá** thay vì nhắc học thêm. Dashboard tutor: cờ \"lệch pha\"."),
    ("RULE 5 – Trung bình", BN(1), RNm(3), cellr[1][3], celln[1][3],
     "Kết nối **quỹ hỗ trợ / thiết bị / thời gian biểu linh hoạt**; lịch học có cấu trúc hằng tuần; theo dõi tương tác mỗi tuần. Dashboard cố vấn: thẻ VÀNG kèm nhãn hoàn cảnh."),
    ("RULE 6 – Trung bình", BN(1), RNm(1), cellr[1][1], celln[1][1],
     "Kế hoạch **học lại**: chẩn đoán phần kiến thức đã trượt lần trước; giới hạn tín chỉ đăng ký; ghép mentor đã qua học phần."),
    ("RULE 7 – Duy trì", BN(2), RNm(K2 - 1), cellr[2][K2 - 1], celln[2][K2 - 1],
     "Lộ trình **mở rộng**: học liệu nâng cao, mời làm peer-mentor cho nhóm B1. Không gửi cảnh báo."),
]
for t_, p_, r_, v_, n_, act in rules:
    para(f"**{t_}.** **NẾU** sinh viên là *[{p_}]* **VÀ** thuộc *[{r_}]* (tỷ lệ Withdrawn/Fail thực tế **{pct(v_ * 100, 0)}**, n = {n_:,}) **THÌ** {act}".replace(",", "."))
para("**Luật điều chỉnh theo phong cách học** (áp dụng chồng lên các luật trên):")
bullet("*Content Consumers:* bổ sung **quiz tự kiểm tra** sau mỗi chủ đề (chuyển từ tiếp nhận sang tự kiểm tra).")
bullet("*Self-testers:* bổ sung **câu hỏi thảo luận** gắn với kết quả quiz.")
bullet("*Social Learners:* yêu cầu **trích dẫn học liệu** trong bài đăng diễn đàn (neo thảo luận vào nội dung).")
flag = [(i, j) for i in range(K1) for j in range(K2) if cellr[i][j] >= .6]
fn_ = sum(celln[i][j] for i, j in flag); tp = sum(celln[i][j] * cellr[i][j] for i, j in flag)
tot_risk = sum(celln[i][j] * cellr[i][j] for i in range(K1) for j in range(K2))
para(f"*Hiệu năng của tầng cảnh báo ĐỎ* (các ô có tỷ lệ rủi ro ≥ 60%): hệ thống gắn cờ {fn_:,} lượt đăng ký ({pct(fn_ / N * 100)}), với **độ chính xác {pct(tp / fn_ * 100, 0)}**, ".replace(",", ".") +
     f"và bao phủ **{pct(tp / tot_risk * 100, 0)}** tổng số ca Withdrawn/Fail. Các ca còn lại được tầng VÀNG theo dõi. Đây là sự đánh đổi có chủ đích: "
     "ưu tiên nguồn lực cố vấn cho nhóm có xác suất rủi ro rất cao.")

# ================================================================ 5
h1("5. Kết luận và đóng góp của đề tài")
h2("5.1. Trả lời các câu hỏi nghiên cứu")
bullet(f"**RQ1:** dữ liệu tương tác VLE 5 tuần đầu tạo ra {K1} persona theo cường độ gắn kết (ổn định cao, *V* = {f(c1['V'])} với kết cục) và 3 phong cách học theo tỷ trọng hoạt động. "
       "Thực nghiệm cho thấy cường độ là một **phổ liên tục**, còn phong cách là **cấu trúc tách biệt thật**.")
bullet(f"**RQ2:** {K2} hồ sơ rủi ro học thuật – kinh tế xã hội liên hệ có ý nghĩa với kết cục (*p* < .001, *V* = {f(cb['V'])}). Bỏ lỡ bài đánh giá đầu tiên là chỉ báo rủi ro mạnh nhất.")
bullet(f"**RQ3:** ma trận Persona × Risk được **kiểm chứng trên cùng sinh viên**. Hai luồng bổ sung thông tin cho nhau (AUC {f(Q3['auc_risk_only'])} → {f(Q3['auc_persona_plus_risk'])}), "
       "và cho phép xây dựng 7 luật IF-THEN có tỷ lệ rủi ro thực tế đi kèm.")
h2("5.2. Giá trị thực tiễn đối với nhà trường và cố vấn học tập")
for s in ["**Cảnh báo ở tuần 5**, đủ sớm để can thiệp trước hạn rút khóa, thay vì chờ kết quả cuối kỳ.",
          "**Ưu tiên nguồn lực có căn cứ:** tầng ĐỎ tập trung vào nhóm nhỏ có xác suất rủi ro rất cao, giúp cố vấn biết *gọi ai trước*.",
          "**Can thiệp đúng loại:** cùng mức rủi ro nhưng khác nguyên nhân (rút lui hành vi, hụt đánh giá, hoàn cảnh bất lợi, học lại) dẫn đến hành động khác nhau.",
          "**Minh bạch và giải thích được:** mỗi cảnh báo truy ngược về ngưỡng cụ thể (ví dụ \"nộp < 75% bài có hạn trước ngày 35\"), giúp giảng viên tin tưởng và hành động.",
          f"**Công bằng:** mô hình không dùng biến nhân khẩu học; kiểm toán hậu nghiệm cho thấy persona và hồ sơ rủi ro chỉ liên hệ rất nhỏ với giới tính, tuổi, khuyết tật, vùng (*V* ≤ {f(max(max(R['fairness']['persona'].values()), max(R['fairness']['risk'].values())))})."]:
    bullet(s)
h2("5.3. Đóng góp học thuật")
bullet("Đề xuất và kiểm chứng thực nghiệm **kiến trúc hai luồng** (hành vi × rủi ro) với bằng chứng định lượng về giá trị gia tăng của việc kết hợp.")
bullet("Đưa ra quy trình **kiểm tra tính hợp lý của cụm** (mô hình null, HDBSCAN, độ ổn định), phân biệt *phân tầng hữu ích* với *nhóm tự nhiên*. Đây là điểm thường bị bỏ qua trong các nghiên cứu Learning Analytics dùng K-Means.")
bullet("Tách **cường độ** và **phong cách** hành vi thành hai tầng persona, gắn với hai chức năng: xác định mức rủi ro và lựa chọn hình thức can thiệp.")
h2("5.4. Hạn chế")
for s in ["Bối cảnh đào tạo từ xa tại Anh; cần kiểm chứng ở môi trường học trực tiếp hoặc kết hợp.",
          "OULAD không có biến tài chính trực tiếp; IMD chỉ phản ánh khu vực sống.",
          "Các luật can thiệp mới được kiểm chứng về **khả năng phân tầng rủi ro**, chưa được kiểm chứng về **hiệu quả can thiệp** (cần thử nghiệm có nhóm đối chứng).",
          f"Hồ sơ rủi ro có AUC khoảng {f(Q2['auc_cluster'])}, chỉ phù hợp phân tầng ưu tiên, không dùng để ra quyết định hành chính cho từng cá nhân."]:
    bullet(s)

h1("Tài liệu tham khảo")
for s in ["Campello, R. J. G. B., Moulavi, D., & Sander, J. (2013). Density-based clustering based on hierarchical density estimates. In Advances in Knowledge Discovery and Data Mining (pp. 160–172). Springer.",
          "Hennig, C. (2007). Cluster-wise assessment of cluster stability. Computational Statistics & Data Analysis, 52(1), 258–271.",
          "Hubert, L., & Arabie, P. (1985). Comparing partitions. Journal of Classification, 2(1), 193–218.",
          "Kuzilek, J., Hlosta, M., & Zdrahal, Z. (2017). Open University Learning Analytics dataset. Scientific Data, 4, 170171.",
          "Rousseeuw, P. J. (1987). Silhouettes: A graphical aid to the interpretation and validation of cluster analysis. Journal of Computational and Applied Mathematics, 20, 53–65."]:
    p = para(s, WD_ALIGN_PARAGRAPH.LEFT, size=11); p.paragraph_format.left_indent = Cm(1); p.paragraph_format.first_line_indent = Cm(-1)

hp = sec.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
set_font(hp.add_run("Báo cáo Kết quả Nghiên cứu · OULAD"), 9, italic=True, color="7F7F7F")
fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER; field(fp, "PAGE")
s_ = OxmlElement("w:updateFields"); s_.set(qn("w:val"), "true"); doc.settings.element.append(s_)
out = HERE / "BaoCao_KetQua_NghienCuu_OULAD.docx"; doc.save(out)
sys.stdout.reconfigure(encoding="utf-8")
print("Wrote", out, "| tables:", tab_no[0], "| figures:", fig_no[0], "| R names:", [r[0] for r in RN], "| styles:", sty_name)
print("RED tier:", fn_, round(tp / fn_, 3), round(tp / tot_risk, 3))
