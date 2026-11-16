"""Sinh bao cao Word RQ3 tu outputs/ (rq3_rules.json, rq3_verification.json, rq3_examples.json) + ket qua RQ1, RQ2.
Chay sau rq3_rules_engine.py:  python build_report_docx.py
"""
import json, re, sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent; OUT = HERE / "outputs"; BASE = HERE.parent
J = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
RL = J(OUT / "rq3_rules.json"); VF = J(OUT / "rq3_verification.json"); EX = J(OUT / "rq3_examples.json")
R1 = J(BASE / "rq1/outputs/results.json"); M1 = J(BASE / "rq1/outputs/rq1_model.json")
R2 = J(BASE / "rq2/outputs_weighted/results.json"); RU2 = J(BASE / "rq2/outputs_weighted/rules.json")
RULES = RL["rules"]; MODS = RL["modifiers"]
FONT = "Times New Roman"; TEXT_W = 16.0
f = lambda x, d=2: f"{float(x):.{d}f}"
pct = lambda x, d=1: f"{float(x):.{d}f}%"
PERS = M1["persona_names"]
GROUPS = {"A": "Rất cao – Học thuật", "B": "Rất cao – Tài chính", "C": "Trung bình", "D": "Thấp"}
PFILL = {1: "F8D7DA", 2: "FDE2C8", 3: "FFF3CD", 4: "D4EDDA"}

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


def caption(t):
    p = para(t, WD_ALIGN_PARAGRAPH.CENTER, size=11); p.runs[0].font.bold = True
    p.paragraph_format.keep_with_next = True; p.paragraph_format.space_before = Pt(6)


def table_cap(t): tab_no[0] += 1; caption(f"Bảng {tab_no[0]}. {t}")


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr(); s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), fill); tcPr.append(s)


def table(headers, rows, widths, left_cols=(0,), fills=None, size=10):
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
            elif ri % 2 == 0: shade(cell, "F2F2F2")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def figure(file, title, width_cm=16):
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


rule = {r["rule_id"]: r for r in RULES}
rg = VF["risk_group_dropout"]; pc = VF["persona_class"]; wl = VF["workload_if_independent"]
n_khan = sum(1 for r in RULES if r["priority"] == 1)

# ================================================================ Bia + muc luc
for t, size, bold, italic, before in [
        ("BÁO CÁO PHÂN TÍCH NGHIÊN CỨU", 14, True, False, 150),
        ("RQ3 – CHUYỂN HÓA DỮ LIỆU THÀNH LỘ TRÌNH HỌC TẬP CÁ NHÂN HÓA", 17, True, False, 12),
        ("(Rule-based Heuristics cho Dashboard Learning Analytics)", 14, False, True, 6),
        ("Kiến trúc Learning Analytics hai luồng – Tầng hợp nhất và ra quyết định", 12, False, False, 60),
        ("Đầu vào: Behavior Personas (RQ1, xAPI-Edu-Data) × Risk Profiles (RQ2, UCI 697)", 12, False, False, 4),
        ("Không chạy lại thuật toán · Sử dụng ranh giới cụm và medoid đã xác định", 12, False, False, 4)]:
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(before)
    set_font(p.add_run(t), size, bold, italic, "1F4E79" if before == 150 else None)
page_break()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; set_font(p.add_run("MỤC LỤC"), 14, True)
field(doc.add_paragraph(), r'TOC \o "1-2" \h \z \u'); page_break()

# ================================================================ Tom tat
h1("Tóm tắt")
para(f"RQ3 chuyển kết quả của hai luồng phân tích độc lập thành một hệ thống quy tắc can thiệp IF-THEN cho Dashboard. "
     f"Hai luồng đó là ba Behavior Personas từ dữ liệu tương tác LMS (RQ1) và các hồ sơ rủi ro từ dữ liệu học thuật – kinh tế xã hội học kỳ 1 (RQ2). "
     f"RQ3 **không chạy lại thuật toán phân cụm** mà chỉ sử dụng medoid, ngưỡng và luật cây quyết định đã xác định. Nguyên tắc thiết kế là "
     f"**rủi ro quyết định mức khẩn và người nhận cảnh báo; hành vi quyết định hình thức lộ trình**.")
para(f"Kết quả là một **ma trận 3 × 4 gồm 12 luật can thiệp**, mỗi luật gắn với mức ưu tiên, thời hạn xử lý và hành động trên ba giao diện Dashboard "
     f"(sinh viên, giảng viên, cố vấn học tập), cùng 5 luật điều chỉnh xử lý độ bất định, leo thang và kiểm toán công bằng. Kiểm chứng cho thấy: "
     f"bộ luật bao phủ đủ {VF['coverage']['cells']}/{VF['coverage']['expected']} tổ hợp; bộ máy suy diễn tái tạo **{pct(VF['rq1_persona_agreement'] * 100, 0)}** nhãn persona của RQ1 và "
     f"**{pct(VF['rq2_cluster_agreement'] * 100, 0)}** nhãn hồ sơ rủi ro của RQ2; dạng luật ngưỡng thô đạt độ chính xác {pct(VF['rq1_tree_rule_cv_accuracy'] * 100)} (hành vi) "
     f"và {pct(VF['rq2_tier_rule_cv_accuracy'] * 100)} (rủi ro). Ba ví dụ minh họa cho thấy những sinh viên có cùng mức rủi ro nhưng khác persona nhận được ba lộ trình khác nhau. "
     f"Đây là giá trị gia tăng của kiến trúc hai luồng.")

# ================================================================ 1
h1("1. Câu hỏi nghiên cứu và cơ sở lý thuyết")
h2("1.1. Câu hỏi nghiên cứu")
para("**RQ3:** Làm thế nào để thiết lập các quy tắc can thiệp (Rule-based heuristics) từ đặc trưng của Behavior Personas và Risk Profiles nhằm tự động hóa việc đề xuất lộ trình học tập cá nhân hóa trên Dashboard?")
h2("1.2. Cơ sở lý thuyết")
bullet("**Chu trình Learning Analytics** (Clow, 2012): người học → dữ liệu → chỉ số → can thiệp. Giá trị của Learning Analytics chỉ xuất hiện khi \"đóng được vòng lặp\" bằng hành động. RQ1 và RQ2 dừng ở bước \"chỉ số\"; RQ3 là bước \"can thiệp\".")
bullet("**Hệ thống cảnh báo sớm** như Course Signals (Arnold & Pistilli, 2012) cho thấy cảnh báo theo mức (xanh – vàng – đỏ), kèm hành động cụ thể của giảng viên, có thể cải thiện tỷ lệ duy trì của sinh viên.")
bullet("**Thiết kế can thiệp sư phạm** (Wise, 2014; Gašević, Dawson & Siemens, 2015): chỉ số phân tích phải gắn với mô hình sư phạm. Cùng một mức rủi ro có thể đòi hỏi những cách hỗ trợ khác nhau tùy cách sinh viên học.")
para("Hai luận điểm cuối là cơ sở cho thiết kế **hai trục**: trục rủi ro cho biết **có cần can thiệp và gấp đến mức nào**, trục hành vi cho biết **nên can thiệp bằng cách nào**.")

# ================================================================ 2
h1("2. Phương pháp")
h2("2.1. Đầu vào từ RQ1 và RQ2")
table_cap("Các thành phần được chuyển giao từ RQ1 và RQ2")
table(["Nguồn", "Thành phần", "Nội dung", "Vai trò trong RQ3"], [
    ["RQ1", "rq1_model.json", f"Tham số chuẩn hóa; 3 medoid (z); luật cây quyết định; luật persona phụ \"{M1['sub_persona']['name']}\"", "Gán persona; trục hàng của ma trận"],
    ["RQ1", "Bằng chứng", f"P1: {pct(pc['P1']['L'], 0)} loại L; P2: {pct(pc['P2']['H'], 0)} loại H; P3: {pct(pc['P3']['L'], 0)} loại L", "Biện minh hình thức lộ trình"],
    ["RQ2", "rq2_model.json", "Trọng số Gower, ngưỡng cắt, 6 medoid", "Gán hồ sơ rủi ro; trục cột của ma trận"],
    ["RQ2", "rules.json", "3 tầng cảnh báo và luật cây quyết định", "Mức ưu tiên"],
    ["RQ2", "Bằng chứng", "Tỷ lệ bỏ học: " + "; ".join(f"{g} {pct(rg[g]['dropout'] * 100, 0)}" for g in GROUPS), "Biện minh mức khẩn"]],
    [1, 2.2, 4.3, 3], left_cols=(1, 2, 3))
h2("2.2. Xác định hai trục của ma trận")
para("**Trục hàng – Behavior Persona (RQ1):** sinh viên được gán vào persona có medoid gần nhất trong không gian z-score của 4 chỉ số xAPI. "
     "Độ tin cậy được đo bằng margin = 1 − d₁/d₂. Dạng luật ngưỡng thô tương đương (cây quyết định RQ1):")
for p_, r_ in RL["persona_rule"].items():
    bullet(f"**P{int(p_) + 1} {PERS[int(p_)]}:** {r_}")
para("**Trục cột – Nhóm rủi ro (RQ2):** sinh viên được gán vào hồ sơ có medoid gần nhất theo khoảng cách Gower có trọng số. Sáu hồ sơ được gộp thành bốn nhóm cột. "
     "Tầng \"Rất cao\" được tách thành hai nhánh **học thuật** và **tài chính**, vì hai nhánh này đòi hỏi người xử lý khác nhau (cố vấn học tập và phòng công tác sinh viên):")
for g, r_ in RL["risk_rule"].items():
    bullet(f"**{g} – {GROUPS[g]}:** {r_} (tỷ lệ bỏ học {pct(rg[g]['dropout'] * 100)}; n = {rg[g]['n']})")
h2("2.3. Nguyên tắc gán mức ưu tiên")
para("Mức ưu tiên của mỗi ô được xác định bằng một quy tắc tường minh, không phải phán đoán từng trường hợp:")
bullet("Nhóm rủi ro A hoặc B → **Khẩn cấp**; nhóm C → **Theo dõi**; nhóm D → **Duy trì**.")
bullet("Riêng persona P1 Trầm mặc được **nâng một bậc** ở nhóm C và D, vì trong RQ1 persona này có tới " + pct(pc['P1']['L'], 0) +
       " sinh viên đạt kết quả thấp. Hành vi rút lui là tín hiệu rủi ro có thể **xuất hiện trước** kết quả học tập.")
table_cap("Mức ưu tiên và thời hạn xử lý")
SLA = {1: "Liên hệ trong 7 ngày (tài chính: 48 giờ)", 2: "Trong 14 ngày", 3: "Rà soát sau 30 ngày", 4: "Định kỳ cuối kỳ"}
table(["Mức", "Tên", "Màu thẻ", "Thời hạn xử lý (SLA)"], [[k, v, c_, SLA[k]] for k, v, c_ in
      [(1, "Khẩn cấp", "Đỏ"), (2, "Cao", "Cam"), (3, "Theo dõi", "Vàng"), (4, "Duy trì", "Xanh")]], [0.8, 1.6, 1.4, 4],
      fills={(i, 1): PFILL[i + 1] for i in range(4)}, left_cols=(3,))
h2("2.4. Kiểm chứng bộ luật")
bullet("**Tính đầy đủ và loại trừ:** mọi tổ hợp (persona, nhóm rủi ro) có đúng một luật chính.")
bullet("**Tính trung thành:** bộ máy suy diễn được áp lại lên toàn bộ hai bộ dữ liệu gốc. Nhãn mà nó gán phải trùng với nhãn của RQ1 và RQ2, tức luật không làm sai lệch ranh giới cụm.")
bullet("**Tính diễn giải được:** độ chính xác của dạng luật ngưỡng thô so với nhãn cụm (kiểm định chéo 10-fold, lấy từ RQ1 và RQ2).")
bullet("**Tính khả thi về nguồn lực:** ước lượng tỷ lệ sinh viên ở mỗi mức ưu tiên, với giả định hai trục độc lập (vì không có dữ liệu liên kết).")

# ================================================================ 3
h1("3. Kết quả")
h2("3.1. Ma trận can thiệp Hành vi × Rủi ro")
figure("f01_rule_matrix.png", "Ma trận 12 luật can thiệp Hành vi (RQ1) × Rủi ro (RQ2)", 16)
table_cap("Mười hai luật can thiệp chính")
table(["Mã luật", "IF: Persona", "VÀ: Nhóm rủi ro", "THEN: Lộ trình", "Ưu tiên"],
      [[r["rule_id"], r["persona"], r["risk"].split(": ")[1] + f" ({r['risk_profiles']})", r["pathway"], r["priority_name"]] for r in RULES],
      [1.3, 2.6, 2.8, 3.6, 1.3], left_cols=(1, 2, 3), fills={(i, 4): PFILL[r["priority"]] for i, r in enumerate(RULES)})
para("Mỗi luật có thể viết đầy đủ bằng ngưỡng dữ liệu thô. Ví dụ, luật R-P1A:")
r0 = rule["R-P1A"]
para(f"NẾU {RL['persona_rule']['0']} VÀ {RL['risk_rule']['A']} THÌ kích hoạt lộ trình \"{r0['pathway']}\", mức {r0['priority_name']}.", WD_ALIGN_PARAGRAPH.CENTER, italic=True)

h2("3.2. Hành động trên ba giao diện Dashboard")
table_cap("Hành động tự động theo từng luật trên ba giao diện")
table(["Luật", "Giao diện Sinh viên", "Giao diện Giảng viên", "Giao diện Cố vấn học tập"],
      [[r["rule_id"], r["student_view"], r["teacher_view"], r["advisor_view"]] for r in RULES], [1.2, 3.6, 3, 3.4], left_cols=(1, 2, 3), size=9,
      fills={(i, 0): PFILL[r["priority"]] for i, r in enumerate(RULES)})
para("Cách phân vai này bảo đảm mỗi cảnh báo có **một người chịu trách nhiệm** cụ thể. Sinh viên nhận lộ trình học, giảng viên điều chỉnh hoạt động lớp học, "
     "và cố vấn học tập (cùng phòng công tác sinh viên) xử lý các trường hợp khẩn cấp.")

h2("3.3. Luật điều chỉnh")
table_cap("Năm luật điều chỉnh áp dụng chồng lên luật chính")
table(["Mã", "Tên", "Điều kiện", "Hành động"], [[m["id"], m["name"], m["cond"], m["action"]] for m in MODS], [0.8, 2, 3.4, 5], left_cols=(1, 2, 3))
para(f"Luật M2 có ý nghĩa thực tiễn quan trọng: trong RQ1, {pct(VF['persona_margin_low_share'] * 100)} sinh viên nằm gần ranh giới hai persona. "
     "Với những sinh viên này, hệ thống không tự động gán lộ trình hành vi mà chuyển cho giảng viên xác nhận. Đây là cơ chế \"con người trong vòng lặp\" (human-in-the-loop), "
     "giảm rủi ro gán nhãn sai.")

h2("3.4. Kết quả kiểm chứng")
table_cap("Kết quả kiểm chứng bộ luật")
table(["Tiêu chí", "Phương pháp", "Kết quả"], [
    ["Tính đầy đủ", "Liệt kê mọi tổ hợp persona × nhóm rủi ro", f"{VF['coverage']['cells']}/{VF['coverage']['expected']} tổ hợp có đúng 1 luật"],
    ["Trung thành với RQ1", "Áp bộ máy lên 480 SV xAPI", f"{pct(VF['rq1_persona_agreement'] * 100, 0)} trùng persona; {pct(VF['rq1_subpersona_agreement'] * 100, 0)} trùng cờ Học đối phó"],
    ["Trung thành với RQ2", "Áp bộ máy lên 4.424 SV UCI", f"{pct(VF['rq2_cluster_agreement'] * 100, 0)} trùng hồ sơ rủi ro"],
    ["Diễn giải – trục hành vi", "Luật ngưỡng thô (CV 10-fold)", pct(VF["rq1_tree_rule_cv_accuracy"] * 100)],
    ["Diễn giải – trục rủi ro", "Luật tầng cảnh báo (CV 10-fold)", pct(VF["rq2_tier_rule_cv_accuracy"] * 100)],
    ["Giá trị tiêu chí – trục rủi ro", "Tỷ lệ bỏ học theo nhóm cột", " / ".join(f"{g}: {pct(rg[g]['dropout'] * 100, 0)}" for g in GROUPS)],
    ["Giá trị tiêu chí – trục hành vi", "% loại L theo persona", " / ".join(f"P{i + 1}: {pct(pc[f'P{i + 1}']['L'], 0)}" for i in range(3))]], [3, 3.6, 4], left_cols=(0, 1, 2))
h2("3.5. Ước lượng khối lượng công việc")
order = ["Khẩn cấp", "Cao", "Theo dõi", "Duy trì"]
table_cap("Tỷ lệ sinh viên dự kiến theo mức ưu tiên (giả định hai trục độc lập)")
table(["Mức ưu tiên", "Số luật", "% sinh viên dự kiến", "Quy đổi cho 1.000 SV"],
      [[o, sum(1 for r in RULES if r["priority_name"] == o), pct(wl.get(o, 0) * 100), f"≈ {wl.get(o, 0) * 1000:.0f} SV"] for o in order], [2, 1.2, 2, 2],
      fills={(i, 0): PFILL[i + 1] for i in range(4)})
para(f"Khoảng {pct(wl['Khẩn cấp'] * 100, 0)} sinh viên cần xử lý khẩn cấp. Với 1.000 sinh viên, con số này tương đương khoảng {wl['Khẩn cấp'] * 1000:.0f} ca; "
     f"nếu mỗi cố vấn phụ trách 40 ca mỗi học kỳ, cần khoảng {wl['Khẩn cấp'] * 1000 / 40:.0f} cố vấn. Ước lượng này dựa trên giả định hai trục độc lập. "
     "Thực tế, persona Trầm mặc nhiều khả năng tập trung ở nhóm rủi ro cao, nên tỷ lệ khẩn cấp thật có thể cao hơn. Đây là thông số cần hiệu chỉnh khi thí điểm.")

# ================================================================ 4
h1("4. Ví dụ minh họa: ba sinh viên qua bộ máy luật")
para("Ba sinh viên giả định được đưa qua bộ máy suy diễn. Cả ba đều ở mức rủi ro **Khẩn cấp**, nhưng nhận ba lộ trình khác nhau.")
BV = ["raisedhands", "VisITedResources", "AnnouncementsView", "Discussion"]
names = list(EX)
table_cap("Dữ liệu đầu vào của ba sinh viên")
rows = [["Giơ tay / Tài nguyên / Thông báo / Thảo luận"] + [" / ".join(str(EX[n]["input"]["behavior"][v]) for v in BV) for n in names],
        ["Môn đăng ký / đạt HK1"] + [f"{EX[n]['input']['risk']['cu1_enrolled']} / {EX[n]['input']['risk']['cu1_approved']}" for n in names],
        ["Điểm TB HK1"] + [f(EX[n]["input"]["risk"]["cu1_grade"], 1) for n in names],
        ["Đang nợ / Đóng học phí đúng hạn"] + [f"{'Có' if EX[n]['input']['risk']['debtor'] else 'Không'} / {'Có' if EX[n]['input']['risk']['tuition_up_to_date'] else 'Không'}" for n in names],
        ["Học bổng / Học xa nhà"] + [f"{'Có' if EX[n]['input']['risk']['scholarship'] else 'Không'} / {'Có' if EX[n]['input']['risk']['displaced'] else 'Không'}" for n in names]]
table(["Thông tin"] + names, rows, [3.6, 2.2, 2.2, 2.2])
table_cap("Kết quả suy diễn của bộ máy luật")
table(["Bước", *names], [
    ["Persona (margin)"] + [f"P{EX[n]['persona'] + 1} {PERS[EX[n]['persona']]} ({f(EX[n]['persona_margin'])})" for n in names],
    ["Hồ sơ rủi ro (margin)"] + [f"R{EX[n]['risk_cluster'] + 1} → nhóm {EX[n]['risk_group']} ({f(EX[n]['risk_margin'])})" for n in names],
    ["Luật kích hoạt"] + [", ".join(EX[n]["rules"]) for n in names],
    ["Mức ưu tiên"] + [EX[n]["priority_name"] for n in names],
    ["Lộ trình"] + [EX[n]["cell"][0] for n in names]], [2.6, 2.6, 2.6, 2.6], left_cols=(0, 1, 2, 3))
story = {
    names[0]: ("Sinh viên rút lui khỏi LMS, đồng thời đang nợ và chậm học phí.",
               "Hệ thống ưu tiên **gỡ rào cản tài chính trước**: cố vấn nhận thẻ đỏ có nhãn tài chính và hồ sơ được chuyển phòng công tác sinh viên trong 48 giờ. "
               "Song song, sinh viên nhận các micro-video ngắn để duy trì kết nối tối thiểu, và giảng viên được gợi ý không giao bài nặng trong 2 tuần."),
    names[1]: ("Sinh viên đọc học liệu rất nhiều nhưng không đạt môn nào ở học kỳ 1.",
               "Vấn đề không phải thiếu nỗ lực mà là **chiến lược học chưa hiệu quả**. Hệ thống vì thế không gửi lời nhắc \"hãy học nhiều hơn\" mà đề xuất quiz tự kiểm tra, "
               "ví dụ giải mẫu và nhóm học 3–4 người. Giảng viên nhận chẩn đoán lỗ hổng kiến thức theo từng môn trượt."),
    names[2]: ("Sinh viên tương tác tích cực ở cả bốn chiều nhưng chậm đóng học phí.",
               "Đây là sinh viên **dễ giữ chân nhất**: động lực cao, rủi ro đến từ hoàn cảnh bên ngoài. Hệ thống ưu tiên cơ hội làm trợ giảng/peer-mentor có thù lao, "
               "vừa giải quyết tài chính vừa tận dụng thế mạnh tương tác của sinh viên."),
}
for n in names:
    para(f"**{n}.** {story[n][0]} {story[n][1]}")
para("Nếu chỉ dùng luồng rủi ro (RQ2), cả ba sinh viên nhận cùng một thẻ đỏ. Nếu chỉ dùng luồng hành vi (RQ1), sinh viên thứ ba có thể bị đánh giá là \"an toàn\" vì tương tác tốt. "
     "**Chỉ khi kết hợp hai trục**, hệ thống mới vừa nhận ra mức khẩn, vừa chọn đúng hình thức hỗ trợ.")

# ================================================================ 5
h1("5. Thảo luận")
h2("5.1. Vì sao chạy hai mô hình độc lập thay vì gộp dữ liệu")
for s in [
    "**Không có khóa liên kết hợp lệ.** Hai bộ dữ liệu đến từ hai quần thể khác nhau (học sinh phổ thông trên LMS Kalboard 360 và sinh viên đại học tại Bồ Đào Nha) và không có mã định danh chung. "
    "Gộp dữ liệu buộc phải ghép cặp ngẫu nhiên hoặc tổng hợp nhân tạo các \"sinh viên\" không tồn tại. Mọi liên hệ rút ra từ dữ liệu ghép như vậy đều không có giá trị.",
    "**Bảo toàn tính hợp lệ nội tại.** Mỗi mô hình được kiểm chứng bằng kết cục của chính quần thể của nó: persona với kết quả học tập (Cramér's V = "
    f"{f(next(r['cramers_V'] for r in R1['posthoc'] if r['variable'] == 'Class'))}), hồ sơ rủi ro với bỏ học (V = {f(R2['chi2']['cramers_V'])}). "
    "Gộp dữ liệu sẽ phá vỡ khả năng kiểm chứng này.",
    "**Chuyển giao tri thức thay vì chuyển giao dữ liệu.** Thứ được mang sang RQ3 là ranh giới cụm, medoid và luật. Đó là tri thức có thể áp dụng cho bất kỳ sinh viên nào có đủ hai loại dữ liệu. "
    "Một cơ sở đào tạo thật thu thập cả log LMS và hồ sơ học vụ cho cùng một sinh viên có thể dùng ngay bộ luật này.",
    "**Kiến trúc mô-đun.** Mỗi luồng có thể được huấn luyện lại, hiệu chỉnh hoặc thay thế độc lập (ví dụ cập nhật mô hình rủi ro mỗi khóa tuyển) mà không ảnh hưởng luồng còn lại.",
    "**Truy vết và giải thích được.** Mỗi cảnh báo truy ngược được về đúng luồng sinh ra nó: rủi ro do \"không đạt môn nào\" hay do \"chậm học phí\", và hình thức hỗ trợ do persona nào. "
    "Đây là điều kiện để giảng viên tin tưởng và hành động theo hệ thống."]:
    bullet(s)
h2("5.2. Từ dữ liệu tĩnh đến hành động sư phạm")
para("Để lập luận rằng RQ3 chuyển hóa được dữ liệu thành hành động, báo cáo dùng năm tiêu chí của một insight hành động được và gắn mỗi tiêu chí với bằng chứng cụ thể:")
table_cap("Năm tiêu chí của Actionable Insight và bằng chứng trong nghiên cứu")
table(["Tiêu chí", "Câu hỏi kiểm tra", "Bằng chứng"], [
    ["1. Truy vết được", "Hành động có bắt nguồn từ dữ liệu theo một chuỗi minh bạch?",
     f"Dữ liệu → cụm → medoid/ngưỡng → luật → hành động. Bộ máy luật tái tạo {pct(VF['rq1_persona_agreement'] * 100, 0)} nhãn RQ1 và {pct(VF['rq2_cluster_agreement'] * 100, 0)} nhãn RQ2."],
    ["2. Cụ thể, có người chịu trách nhiệm", "Ai làm gì, trên giao diện nào?", "Mỗi luật chỉ định hành động riêng cho sinh viên, giảng viên, cố vấn và phòng công tác sinh viên (Bảng 4)."],
    ["3. Kịp thời", "Hành động diễn ra khi còn có thể thay đổi kết quả?",
     "Dữ liệu được chốt ở cuối HK1; RQ2 cho thấy nhóm rủi ro cao gần như không phục hồi ở HK2. Mỗi mức ưu tiên có thời hạn xử lý (Bảng 2)."],
    ["4. Khả thi", "Nguồn lực có đáp ứng được không?", f"Khoảng {pct(wl['Khẩn cấp'] * 100, 0)} SV ở mức khẩn cấp; luật M2 chuyển trường hợp không chắc chắn cho con người."],
    ["5. Diễn giải và đo lường được", "Người dùng hiểu được và có thể đánh giá hiệu quả?",
     "Luật dùng ngưỡng thô (ví dụ \"Truy cập tài nguyên ≤ 35.5\"); có kế hoạch đo hiệu quả (Mục 7)."]], [2.6, 3.4, 5], left_cols=(0, 1, 2))
para("Lập luận then chốt: kết quả của RQ1 và RQ2 là **mô tả** (nhóm nào tồn tại, nhóm nào rủi ro). RQ3 biến mô tả thành **quyết định** bằng cách trả lời ba câu hỏi mà "
     "một nhãn cụm tự nó không trả lời được: **ai** hành động, **làm gì**, và **khi nào**. Một nhãn \"Cụm 2\" là dữ liệu tĩnh. Thẻ đỏ \"chuyển phòng công tác sinh viên trong 48 giờ, "
     "kèm micro-video tái kết nối\" là hành động sư phạm.")
h2("5.3. Đạo đức và công bằng")
para("Điều kiện của mọi luật chỉ chứa biến hành vi và học thuật – tài chính, không chứa giới tính, tuổi hay quốc tịch. Tuy nhiên RQ1 và RQ2 đều ghi nhận liên hệ giữa nhóm và nhân khẩu học "
     "(ví dụ persona Trầm mặc có tỷ lệ nam cao hơn; nhóm rủi ro cao có tuổi trung bình cao hơn). Luật M5 vì thế yêu cầu kiểm toán định kỳ tỷ lệ kích hoạt từng luật theo nhóm nhân khẩu học. "
     "Ngoài ra, giao diện sinh viên được thiết kế theo hướng **hỗ trợ**: hiển thị lộ trình và nguồn lực, không hiển thị nhãn \"rủi ro cao\", để tránh hiệu ứng gắn nhãn tiêu cực.")

# ================================================================ 6, 7
h1("6. Hạn chế")
for s in ["Các ô **kết hợp** của ma trận được suy ra từ lý thuyết và bằng chứng của từng trục, chưa được kiểm chứng trên dữ liệu liên kết (cùng một sinh viên có cả hai loại dữ liệu).",
          "Ngưỡng hành vi xuất phát từ dữ liệu LMS cấp phổ thông. Khi áp dụng cho bậc đại học, nên hiệu chỉnh bằng phân vị trong từng lớp/môn thay vì số đếm tuyệt đối.",
          "Ước lượng khối lượng công việc giả định hai trục độc lập.",
          "Hiệu quả của các hành động can thiệp chưa được đánh giá. RQ3 thiết kế và kiểm chứng logic của hệ thống, chưa đo tác động lên kết quả học tập.",
          f"Độ ổn định của hồ sơ rủi ro chi tiết ở RQ2 ở mức trung bình – khá (ARI = {f(R2['stability']['ARI'])}). Ma trận vì vậy dùng nhóm rủi ro đã gộp, ổn định hơn."]:
    bullet(s)
h1("7. Kế hoạch đánh giá đề xuất")
table_cap("Thiết kế thí điểm đánh giá hệ thống")
table(["Thành phần", "Đề xuất"], [
    ["Thiết kế", "Thí điểm có nhóm đối chứng (A/B theo lớp) hoặc triển khai bậc thang (stepped-wedge) trong 2 học kỳ"],
    ["Dữ liệu", "Liên kết log LMS và hồ sơ học vụ của cùng sinh viên (có đồng ý tham gia)"],
    ["Chỉ số quy trình", "Tỷ lệ cảnh báo được xử lý đúng hạn; thời gian từ cảnh báo đến liên hệ; tỷ lệ sinh viên mở lộ trình"],
    ["Chỉ số kết quả", "Tỷ lệ môn đạt HK2; tỷ lệ bỏ học sau 1 năm; mức chuyển dịch persona (ví dụ P1 → P2)"],
    ["Kiểm định ma trận", "Tỷ lệ bỏ học thực tế theo từng ô 3 × 4; hiệu chỉnh mức ưu tiên nếu một ô lệch nhiều so với dự kiến"],
    ["Công bằng", "Tỷ lệ kích hoạt và hiệu quả can thiệp theo giới tính, tuổi"]], [2.6, 8], left_cols=(0, 1))

h1("Tài liệu tham khảo")
for s in [
    "Arnold, K. E., & Pistilli, M. D. (2012). Course Signals at Purdue: Using learning analytics to increase student success. In Proceedings of the 2nd International Conference on Learning Analytics and Knowledge (pp. 267–270). ACM.",
    "Clow, D. (2012). The learning analytics cycle: Closing the loop effectively. In Proceedings of the 2nd International Conference on Learning Analytics and Knowledge (pp. 134–138). ACM.",
    "Gašević, D., Dawson, S., & Siemens, G. (2015). Let's not forget: Learning analytics are about learning. TechTrends, 59(1), 64–71.",
    "Wise, A. F. (2014). Designing pedagogical interventions to support student use of learning analytics. In Proceedings of the 4th International Conference on Learning Analytics and Knowledge (pp. 203–211). ACM.",
    "Các tài liệu về phương pháp phân cụm, kiểm định và khung lý thuyết hành vi – rủi ro: xem danh mục tham khảo của báo cáo RQ1 và RQ2."]:
    p = para(s, WD_ALIGN_PARAGRAPH.LEFT, size=11); p.paragraph_format.left_indent = Cm(1); p.paragraph_format.first_line_indent = Cm(-1)

hp = sec.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
set_font(hp.add_run("RQ3 – Rule-based Personalized Pathways"), 9, italic=True, color="7F7F7F")
fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER; field(fp, "PAGE")
s_ = OxmlElement("w:updateFields"); s_.set(qn("w:val"), "true"); doc.settings.element.append(s_)
out = HERE / "RQ3_LoTrinhCaNhanHoa_BaoCao.docx"; doc.save(out)
sys.stdout.reconfigure(encoding="utf-8")
print("Wrote", out, "| tables:", tab_no[0], "| figures:", fig_no[0])
