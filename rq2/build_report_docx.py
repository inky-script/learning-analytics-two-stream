"""Sinh bao cao Word RQ2 tu outputs_weighted/ (phuong an chinh) va outputs_equal/ (do nhay).
Chay sau rq2_risk_profiles.py (ca hai phuong an) va rq2_rules.py:  python build_report_docx.py
"""
import json, re, sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs_weighted"
R = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
E = json.loads((HERE / "outputs_equal" / "results.json").read_text(encoding="utf-8"))
RU = json.loads((OUT / "rules.json").read_text(encoding="utf-8"))
FONT = "Times New Roman"; TEXT_W = 16.0
K = R["K"]; PR = R["profiles"]; CH = R["chi2"]; VI = R["features"]["labels"]
NUM, BIN = R["features"]["numeric"], R["features"]["binary"]
f = lambda x, d=2: f"{float(x):.{d}f}"
pct = lambda x, d=1: f"{float(x):.{d}f}%"
sgn = lambda x, d=1: ("+" if x >= 0 else "") + f(x, d)
mean = lambda c, v: PR[c]["mean"][v]


# ---------------------------------------------------------------- dat ten ho so theo quy tac (kiem tra lai bang du lieu)
def name_of(c):
    m = PR[c]["mean"]
    if m["cu1_approval_rate"] < .1: return "Thất bại học thuật sớm"
    if m["debtor"] > .8: return "Đang nợ + nợ môn"
    if m["tuition_up_to_date"] < .2: return "Chậm học phí + nợ môn"
    if m["scholarship"] > .8: return "Có học bổng"
    if m["displaced"] < .2: return "Học tại chỗ, ổn định"
    if m["displaced"] > .8: return "Trẻ, học xa nhà"
    return f"Cụm {c + 1}"


N = [name_of(c) for c in range(K)]
P = lambda c: f"R{c + 1}"
PN = lambda c: f"R{c + 1} {N[c]}"
drop = CH["dropout"]; TIER = RU["tiers"]; TN = TIER["names"]; tier_of = {int(k): v for k, v in TIER["map"].items()}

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
set_font(doc.styles["List Bullet"], 12); set_font(doc.styles["List Number"], 12)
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


def bullet(text, style="List Bullet"):
    p = doc.add_paragraph(style=style); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; p.paragraph_format.space_after = Pt(3)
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


def table(headers, rows, widths, highlight=(), left_cols=(0,), fills=None):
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


def fmt_val(v, x):
    if v in BIN: return "Có" if x >= .5 else "Không"
    if v == "cu1_approval_rate": return pct(x * 100, 0)
    return f(x, 1)


TIER_FILL = {0: "F8D7DA", 1: "FFF3CD", 2: "D4EDDA"}
order_risk = sorted(range(K), key=lambda c: -drop[c]["rate"])
hi = [c for c in range(K) if tier_of[c] == 0]; mid = [c for c in range(K) if tier_of[c] == 1]; lo_ = [c for c in range(K) if tier_of[c] == 2]

# ================================================================ Trang bia + muc luc
for t, size, bold, italic, before in [
        ("BÁO CÁO PHÂN TÍCH NGHIÊN CỨU", 14, True, False, 150),
        ("RQ2 – ĐÁNH GIÁ HỒ SƠ RỦI RO HỌC TẬP", 18, True, False, 12), ("(Risk Profiles)", 15, False, True, 6),
        ("Kiến trúc Learning Analytics hai luồng – Luồng 2: Cảnh báo sớm rủi ro học thuật", 12, False, False, 60),
        (f"Dữ liệu: UCI Predict Students' Dropout and Academic Success (N = {R['n']:,})".replace(",", "."), 12, False, False, 4),
        (f"Mô hình: Gower có trọng số theo nhóm biến + K-Medoids (k = {K}) · Đối chiếu: Chi-square", 12, False, False, 4)]:
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(before)
    set_font(p.add_run(t), size, bold, italic, "1F4E79" if before == 150 else None)
page_break()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; set_font(p.add_run("MỤC LỤC"), 14, True)
field(doc.add_paragraph(), r'TOC \o "1-2" \h \z \u'); page_break()

# ================================================================ Tom tat
tt = RU["tier_tree"]
h1("Tóm tắt")
para(f"Nghiên cứu phân cụm {R['n']:,} sinh viên của bộ dữ liệu UCI 697 (Realinho và cộng sự, 2022) dựa trên **13 đặc trưng học thuật và kinh tế – xã hội tính đến hết học kỳ 1**. ".replace(",", ".") +
     f"Biến kết cục (Dropout / Enrolled / Graduate) được tách riêng và chỉ dùng để đối chiếu. Vì dữ liệu hỗn hợp liên tục – nhị phân, nghiên cứu dùng khoảng cách Gower "
     f"có trọng số theo nhóm biến (học thuật 50%, tài chính 30%, hỗ trợ/bối cảnh 20%) kết hợp K-Medoids. Kết quả xác định **{K} hồ sơ rủi ro**, "
     f"với tỷ lệ bỏ học từ {pct(min(d['rate'] for d in drop) * 100)} đến {pct(max(d['rate'] for d in drop) * 100)}.")
para(f"Kiểm định Chi-square cho thấy hồ sơ rủi ro liên hệ chặt với kết cục học tập: **χ²({CH['dof']}) = {f(CH['chi2'], 1)}, p < .001, Cramér's V = {f(CH['cramers_V'])}** "
     f"(hiệu ứng lớn); kiểm định hoán vị 2.000 lần cũng cho p < .001. Ba hồ sơ rủi ro rất cao chiếm {pct(TIER['n'][0] / R['n'] * 100)} sinh viên nhưng có tỷ lệ bỏ học "
     f"{pct(TIER['dropout'][0] * 100)}: thất bại học thuật sớm, chậm học phí kèm nợ môn, và đang nợ kèm nợ môn. **Khó khăn tài chính** nổi lên như một trục rủi ro độc lập. "
     f"**Học bổng** gắn với nhóm rủi ro thấp nhất ({pct(TIER['dropout'][2] * 100)} bỏ học). Một cây quyết định độ sâu 3 tái tạo ba tầng cảnh báo với độ chính xác "
     f"{pct(tt['cv_accuracy'] * 100)} (κ = {f(tt['cv_kappa'])}), cung cấp luật IF-THEN cho hệ thống cảnh báo sớm ở RQ3.")

# ================================================================ 1
h1("1. Câu hỏi nghiên cứu và cơ sở lý thuyết")
h2("1.1. Câu hỏi nghiên cứu")
para("**RQ2:** Các cụm hồ sơ sinh viên được phân loại từ dữ liệu học tập giai đoạn đầu phản ánh mức độ rủi ro (Risk Profiles) như thế nào đối với kết quả tốt nghiệp hoặc bỏ học?")
para("RQ2 là luồng 2 (cảnh báo sớm) của kiến trúc Learning Analytics hai luồng. Luồng 1 (RQ1) trả lời sinh viên học **như thế nào**; luồng 2 trả lời sinh viên **có nguy cơ không hoàn thành** khóa học hay không. Hai luồng được kết hợp thành quy tắc can thiệp ở RQ3.")
h2("1.2. Cơ sở lý thuyết")
bullet("**Mô hình hội nhập của Tinto (1975):** bỏ học là kết quả của mức độ hội nhập học thuật và xã hội. Kết quả học tập năm đầu là chỉ báo trực tiếp của hội nhập học thuật.")
bullet("**Mô hình bỏ học của sinh viên phi truyền thống (Bean & Metzner, 1985):** với sinh viên lớn tuổi, đi làm hoặc học bán thời gian, các yếu tố **môi trường** (tài chính, công việc, gia đình) có thể lấn át yếu tố hội nhập xã hội.")
para("Hai khung này dẫn tới thiết kế ba nhóm biến: **học thuật** (hội nhập học thuật), **tài chính** (yếu tố môi trường) và **hỗ trợ/bối cảnh** (học bổng, học xa nhà, vốn văn hóa gia đình).")

# ================================================================ 2
h1("2. Dữ liệu và phương pháp")
h2("2.1. Dữ liệu")
tc = R["target_counts"]
para(f"Bộ dữ liệu \"Predict Students' Dropout and Academic Success\" (UCI, id 697) gồm {R['n']:,} sinh viên đại học tại Bồ Đào Nha với 36 biến đầu vào. ".replace(",", ".") +
     f"Kết cục: Dropout {tc[0]:,} ({pct(tc[0] / R['n'] * 100)}), Enrolled {tc[1]} ({pct(tc[1] / R['n'] * 100)}), Graduate {tc[2]:,} ({pct(tc[2] / R['n'] * 100)}). ".replace(",", ".") +
     "Dữ liệu không có giá trị khuyết và không có dòng trùng lặp.")
h2("2.2. Lựa chọn biến")
table_cap("Biến đưa vào phân cụm (theo nhóm và trọng số)")
W = R["weights"]; G = R["groups"]; GW = R["group_weights"]
rows = []
for g, vs in G.items():
    for i, v in enumerate(vs):
        rows.append([g if i == 0 else "", f"{pct(GW[g] * 100, 0)}" if i == 0 else "", VI[v], "Nhị phân" if v in BIN else "Liên tục", f(W[v], 3)])
table(["Nhóm", "Trọng số nhóm", "Biến", "Kiểu", "Trọng số biến"], rows, [2.2, 1.3, 3.6, 1.3, 1.3], left_cols=(0, 2))
note("Ghi chú: tỷ lệ môn đạt = số môn đạt / số môn đăng ký; số lần đánh giá / môn = số lần đánh giá / số môn đăng ký (bằng 0 nếu không đăng ký môn nào). "
     "\"Cha/mẹ có bằng ĐH\" = mẹ hoặc cha có trình độ từ cao đẳng/đại học trở lên theo từ điển mã của UCI.")
table_cap("Biến bị loại khỏi phân cụm và lý do")
table(["Lý do", "Biến"], [[k, ", ".join(v) if len(v) < 7 else f"{len(v)} biến: " + ", ".join(x.replace('Curricular units 2nd sem ', 'HK2 ') for x in v)]
                          for k, v in R["excluded"].items()], [3, 6], left_cols=(0, 1))
para("Biến học kỳ 2 bị loại để mô hình chỉ dùng thông tin **có sẵn tại thời điểm cảnh báo** (cuối học kỳ 1). Đây là điều kiện để hệ thống thực sự là cảnh báo sớm. "
     "Giới tính, tuổi và quốc tịch bị loại khỏi đầu vào, nhất quán với RQ1, để quy tắc cảnh báo không dựa trên đặc điểm nhân khẩu học. Các biến này chỉ được dùng để kiểm định thiên kiến ở bước sau.")

h2("2.3. Khoảng cách Gower có trọng số và K-Medoids")
para("Khoảng cách Gower (Gower, 1971) giữa hai sinh viên i và j là trung bình có trọng số của độ khác biệt trên từng biến:")
para("d(i, j) = Σₖ wₖ · δₖ(i, j),   với Σₖ wₖ = 1", WD_ALIGN_PARAGRAPH.CENTER, italic=True)
bullet("Biến liên tục: δ = |xᵢ − xⱼ| / khoảng biến thiên (giá trị được cắt tại phân vị 1% và 99% để hạn chế ảnh hưởng của ngoại lai).")
bullet("Biến nhị phân: δ = 0 nếu giống nhau, 1 nếu khác nhau.")
para(f"**Vì sao cần trọng số theo nhóm?** Với Gower chuẩn (mỗi biến trọng số bằng nhau), một biến nhị phân khác nhau luôn đóng góp δ = 1, trong khi biến liên tục thường chỉ đóng góp 0.1–0.3. "
     f"Hệ quả là các biến nhị phân lấn át việc chia cụm. Trong phương án trọng số bằng nhau, \"học xa nhà\" và \"có học bổng\" quyết định cụm (Cramér's V với nhãn cụm lần lượt "
     f"{f(next(t['effect'] for t in E['feature_tests'] if t['var'] == 'displaced'))} và {f(next(t['effect'] for t in E['feature_tests'] if t['var'] == 'scholarship'))}). "
     f"Trọng số theo nhóm 50/30/20 đặt **kết quả học thuật** làm trục chính, đúng với mô hình của Tinto, và tách riêng **tài chính** thành một nhóm có trọng lượng đáng kể "
     f"theo Bean & Metzner. Phương án trọng số bằng nhau được giữ lại làm phân tích độ nhạy (Mục 3.6).")
para("Phân cụm dùng **K-Medoids** (Kaufman & Rousseeuw, 1990), nhất quán với RQ1. Thuật toán chạy trực tiếp trên ma trận Gower, và medoid là một sinh viên có thật, dễ giải thích với cố vấn học tập.")
h2("2.4. Chọn số cụm và đánh giá độ ổn định")
para("Thử k = 2…8. Mỗi k được đánh giá bằng Silhouette và độ ổn định khi lấy mẫu con 80% không hoàn lại (15 lần): ARI (Hubert & Arabie, 1985) và Jaccard nhỏ nhất theo cụm (Hennig, 2007). "
     "Quy tắc chọn được khai báo trước: trong các k > 2 có mọi cụm đạt Jaccard ≥ 0.75, chọn k có Silhouette cao nhất; nếu không có k nào đạt, chọn k > 2 có Silhouette cao nhất. "
     "Biến Target **không** tham gia bất kỳ bước nào của việc chọn k hay đánh số cụm (cụm được đánh số theo tỷ lệ môn đạt HK1 tăng dần).")
h2("2.5. Đối chiếu với kết cục học tập")
bullet("**Kiểm định Chi-square độc lập** giữa nhãn cụm và Target. Kèm theo đó là Cramér's V (độ mạnh liên hệ; Cohen, 1988) và **phần dư hiệu chỉnh** (adjusted residuals; Agresti, 2013) để xác định ô nào lệch có ý nghĩa.")
bullet("**Kiểm định hoán vị** (2.000 lần xáo trộn Target) để kiểm tra lại p-value mà không dựa vào giả định tiệm cận.")
bullet("**Tỷ lệ bỏ học theo cụm** kèm khoảng tin cậy Wilson 95% (Wilson, 1927) và tỷ số rủi ro so với tỷ lệ chung.")
bullet("**Kiểm chứng độc lập:** so sánh tỷ lệ môn đạt học kỳ 2, một biến không dùng trong phân cụm, giữa các hồ sơ.")
bullet("**Luật IF-THEN:** cây quyết định CART (Breiman và cộng sự, 1984) tái tạo nhãn hồ sơ và tầng cảnh báo, đánh giá bằng kiểm định chéo 10-fold.")

# ================================================================ 3
h1("3. Kết quả")
h2("3.1. Lựa chọn số cụm")
table_cap("Chỉ số đánh giá theo số cụm k (phương án trọng số theo nhóm)")
table(["k", "Tổng khoảng cách", "Silhouette ↑", "ARI mẫu con ↑", "Jaccard nhỏ nhất ↑", "Cụm nhỏ nhất"],
      [[r["k"], f(r["cost"], 1), f(r["silhouette"], 3), f(r["stab_ARI"], 3), f(r["min_jaccard"]), r["min_cluster_n"]] for r in R["k_selection"]],
      [0.6, 1.4, 1.2, 1.3, 1.4, 1.2], highlight=[K - 2], left_cols=())
figure("f01_k_selection.png", "Các tiêu chí lựa chọn số cụm k (đường đứt = k được chọn)", 16)
st = R["stability"]
para(f"Không có k > 2 nào đạt Jaccard nhỏ nhất ≥ 0.75, nên áp dụng nhánh dự phòng của quy tắc: chọn **k = {K}**, nơi Silhouette cao nhất ({f(R['silhouette'], 3)}). "
     f"Đánh giá lại với 30 lần lấy mẫu con, nghiệm k = {K} có ARI = {f(st['ARI'])}, Jaccard theo cụm từ {f(min(st['jaccard']))} đến {f(max(st['jaccard']))}. "
     f"Mức ổn định này là trung bình – khá. Hồ sơ kém ổn định nhất là {PN(int(min(range(K), key=lambda c: st['jaccard'][c])))} "
     f"(Jaccard {f(min(st['jaccard']))}), thường đổi chỗ với hồ sơ tài chính còn lại. Điểm này được xử lý ở Mục 7 bằng cách gộp các hồ sơ thành tầng cảnh báo.")

h2("3.2. Đặc trưng các hồ sơ rủi ro")
show = ["cu1_approval_rate", "cu1_grade", "cu1_enrolled", "debtor", "tuition_up_to_date", "scholarship", "displaced", "admission_grade"]
table_cap("Hồ sơ trung bình của từng cụm (biến nhị phân: % sinh viên)")
table(["Hồ sơ", "n (%)"] + [VI[v].replace(" HK1", "\nHK1") for v in show],
      [[PN(c), f"{PR[c]['n']} ({f(PR[c]['pct'], 1)}%)"] + [pct(mean(c, v) * 100, 0) if v in BIN or v == "cu1_approval_rate" else f(mean(c, v), 1) for v in show]
       for c in range(K)] + [["Toàn mẫu", f"{R['n']}"] + [pct(R['overall_mean'][v] * 100, 0) if v in BIN or v == "cu1_approval_rate" else f(R['overall_mean'][v], 1) for v in show]],
      [2.6, 1.3] + [1] * len(show), highlight=[K])
figure("f04_profile_heatmap.png", "Hồ sơ các cụm trên 13 biến (màu = độ lệch so với trung bình chung)", 16)
ft = {t["var"]: t for t in R["feature_tests"]}
strong = sorted(ft.values(), key=lambda t: -t["effect"])
para("Kiểm định từng biến (Kruskal-Wallis cho biến liên tục, Chi-square cho biến nhị phân; mọi p < .001 trừ khi ghi chú) cho thấy các biến phân tách cụm mạnh nhất là: " +
     "; ".join(f"{VI[t['var']]} ({t['effect_name']} = {f(t['effect'])})" for t in strong[:6]) +
     f". Điểm xét tuyển và điểm bằng cấp trước gần như **không** phân biệt các cụm (ε² ≤ {f(max(ft['admission_grade']['effect'], ft['prev_qual_grade']['effect'], 3), 3)}). "
     f"Rủi ro trong dữ liệu này hình thành **sau khi nhập học**, không phải do đầu vào yếu.")
figure("f05_mds_map.png", "Bản đồ MDS hai chiều của khoảng cách Gower (mẫu 900 sinh viên; ★ = medoid)", 11.5)
table_cap("Sinh viên đại diện (medoid) của từng hồ sơ")
table(["Hồ sơ", "Dòng #"] + [VI[v].replace(" HK1", "\nHK1") for v in show],
      [[PN(c), PR[c]["medoid_row"]] + [fmt_val(v, PR[c]["medoid"][v]) for v in show] for c in range(K)], [2.6, 0.9] + [1] * len(show))

h2("3.3. Kiểm định Chi-square: Hồ sơ rủi ro × Kết cục học tập")
obs, exp, adj = CH["observed"], CH["expected"], CH["adj_resid"]
table_cap("Bảng chéo tần số quan sát (tần số kỳ vọng nếu độc lập) và phần dư hiệu chỉnh")
fills = {}
for c in range(K):
    for j in range(3):
        if adj[c][j] > 1.96: fills[(c, j + 1)] = "F8D7DA" if j == 0 else "D4EDDA" if j == 2 else "FFF3CD"
table(["Hồ sơ", "Dropout", "Enrolled", "Graduate", "Tổng"],
      [[PN(c)] + [f"{obs[c][j]} ({f(exp[c][j], 1)})\nz = {sgn(adj[c][j])}" for j in range(3)] + [sum(obs[c])] for c in range(K)] +
      [["Tổng"] + [sum(obs[c][j] for c in range(K)) for j in range(3)] + [R["n"]]], [2.8, 1.6, 1.6, 1.6, 0.9], fills=fills)
note("Ghi chú: ô tô màu có phần dư hiệu chỉnh z > +1.96, tức nhiều hơn kỳ vọng một cách có ý nghĩa (α = .05). z < −1.96 là ít hơn kỳ vọng. "
     f"Tần số kỳ vọng nhỏ nhất = {f(CH['min_expected'], 1)} > 5, nên điều kiện áp dụng Chi-square được thỏa mãn.")
para(f"**Kết quả:** χ²({CH['dof']}) = {f(CH['chi2'], 2)}, p < .001 (giá trị chính xác ≈ 0 ở độ chính xác máy tính). Cramér's V = {f(CH['cramers_V'], 3)}. "
     f"Kiểm định hoán vị: trong 2.000 lần xáo trộn ngẫu nhiên Target, χ² lớn nhất chỉ là {f(CH['perm_max'], 1)}, chưa bằng {pct(CH['perm_max'] / CH['chi2'] * 100)} giá trị quan sát "
     f"(p hoán vị < .001). Có thể kết luận chắc chắn rằng **hồ sơ rủi ro và kết cục học tập không độc lập**, và mức liên hệ là lớn "
     f"(với bảng có min(r, c) − 1 = 2, ngưỡng \"lớn\" của V khoảng 0.35; Cohen, 1988).")
figure("f03_adjusted_residuals.png", "Phần dư hiệu chỉnh của bảng chéo Hồ sơ × Kết cục", 12)
table_cap("Tỷ lệ bỏ học theo hồ sơ rủi ro")
table(["Hồ sơ", "n", "Số bỏ học", "Tỷ lệ bỏ học", "KTC 95% (Wilson)", "Tỷ số rủi ro", "Tầng cảnh báo"],
      [[PN(c), drop[c]["n"], drop[c]["dropout"], pct(drop[c]["rate"] * 100), f"{pct(drop[c]['ci'][0] * 100)} – {pct(drop[c]['ci'][1] * 100)}",
        f"× {f(drop[c]['risk_ratio'])}", TN[tier_of[c]]] for c in order_risk],
      [2.8, 0.8, 1, 1.1, 1.8, 1.1, 1.3], fills={(i, 6): TIER_FILL[tier_of[c]] for i, c in enumerate(order_risk)})
note(f"Ghi chú: tỷ số rủi ro = tỷ lệ bỏ học của hồ sơ / tỷ lệ bỏ học chung ({pct(CH['base_dropout'] * 100)}). Bảng xếp theo tỷ lệ bỏ học giảm dần. "
     "Tầng cảnh báo được xác định sau khi phân cụm: ≥ 50% là Rất cao, < 12% là Thấp, còn lại là Trung bình.")
figure("f02_cluster_vs_target.png", "Phân bố kết cục học tập theo hồ sơ rủi ro (đường đứt = tỷ lệ bỏ học chung)", 13)

h2("3.4. Kiểm chứng độc lập bằng kết quả học kỳ 2")
s2 = R["sem2_approval"]
para("Nếu các hồ sơ phản ánh rủi ro thật, chúng phải dự báo được kết quả **sau** thời điểm phân cụm. Tỷ lệ môn đạt ở học kỳ 2, một biến không tham gia phân cụm, sắp xếp đúng theo mức rủi ro: " +
     "; ".join(f"{P(c)} {pct(s2[c] * 100, 0)}" for c in order_risk) +
     f". Ba hồ sơ rủi ro rất cao gần như không cải thiện ở học kỳ 2 ({pct(min(s2[c] for c in hi) * 100, 0)}–{pct(max(s2[c] for c in hi) * 100, 0)} môn đạt). "
     "Như vậy cuối học kỳ 1 là **thời điểm can thiệp then chốt**: nếu chờ đến hết học kỳ 2, phần lớn sinh viên đã ở trạng thái khó phục hồi.")

h2("3.5. Kiểm định thiên kiến nhân khẩu học")
vn = {"Gender": "Giới tính", "Age group": "Nhóm tuổi (≤ 20 / 21–25 / > 25)", "International": "Sinh viên quốc tế", "Daytime/evening": "Học ban ngày / buổi tối"}
table_cap("Chi-square: Hồ sơ rủi ro × biến nhân khẩu học (không tham gia phân cụm)")
table(["Biến", "χ²", "df", "p", "Cramér's V"], [[vn[r["var"]], f(r["chi2"], 1), r["dof"], "< .001" if r["p"] < .001 else f(r["p"], 3), f(r["V"], 3)] for r in R["posthoc"]],
      [3.4, 1, 0.7, 1, 1.1])
table_cap("Đặc điểm nhân khẩu học theo hồ sơ")
table(["Hồ sơ", "Tuổi TB", "Tuổi trung vị", "% nam", "% học buổi tối"],
      [[PN(c), f(R["age_mean"][c], 1), f(R["age_median"][c], 0), pct(R["male_pct"][c]), pct(R["evening_pct"][c])] for c in range(K)], [2.8, 1, 1.1, 1, 1.2])
para(f"Các hồ sơ có liên hệ mức nhỏ–trung bình với tuổi (V = {f(R['posthoc'][1]['V'])}), giới tính (V = {f(R['posthoc'][0]['V'])}) và hình thức học buổi tối "
     f"(V = {f(R['posthoc'][3]['V'])}). Sinh viên lớn tuổi và nam giới tập trung nhiều hơn ở các hồ sơ rủi ro cao, phù hợp với mô hình sinh viên phi truyền thống "
     f"của Bean & Metzner (1985). Vì giới tính và tuổi không nằm trong đầu vào, liên hệ này phản ánh phân bố thực của hoàn cảnh học tập, không phải do mô hình tạo ra. "
     f"Tuy vậy, Dashboard ở RQ3 cần **kiểm toán định kỳ tỷ lệ cảnh báo theo giới tính và tuổi**, để bảo đảm can thiệp không vô tình gắn nhãn tiêu cực cho một nhóm nhân khẩu học.")

h2("3.6. Độ nhạy: phương án trọng số bằng nhau")
ec = E["chi2"]; ed = ec["dropout"]
table_cap("So sánh hai phương án trọng số")
table(["Tiêu chí", "Trọng số bằng nhau", "Trọng số theo nhóm (chính)"], [
    ["Số cụm k", E["K"], K],
    ["Silhouette", f(E["silhouette"], 3), f(R["silhouette"], 3)],
    ["ARI ổn định (mẫu con 80%)", f(E["stability"]["ARI"]), f(R["stability"]["ARI"])],
    ["Jaccard theo cụm", f"{f(min(E['stability']['jaccard']))} – {f(max(E['stability']['jaccard']))}", f"{f(min(st['jaccard']))} – {f(max(st['jaccard']))}"],
    ["χ² (df)", f"{f(ec['chi2'], 1)} ({ec['dof']})", f"{f(CH['chi2'], 1)} ({CH['dof']})"],
    ["Cramér's V với Target", f(ec["cramers_V"], 3), f(CH["cramers_V"], 3)],
    ["Khoảng tỷ lệ bỏ học giữa các cụm", f"{pct(min(d['rate'] for d in ed) * 100)} – {pct(max(d['rate'] for d in ed) * 100)}", f"{pct(min(d['rate'] for d in drop) * 100)} – {pct(max(d['rate'] for d in drop) * 100)}"],
    ["Hồ sơ tài chính riêng", "Không", "Có (2 hồ sơ)"],
    ["Biến chi phối việc chia cụm", "Học xa nhà, học bổng", "Học phí, học bổng, học xa nhà, nợ, tỷ lệ môn đạt"]], [3.2, 2.4, 2.6])
note("Ghi chú: ở phương án trọng số theo nhóm, \"học xa nhà\" vẫn tách hai hồ sơ rủi ro trung bình (R4, R5). Tuy vậy, hai hồ sơ này có tỷ lệ bỏ học gần như nhau, "
     "nên biến này không còn quyết định mức rủi ro như ở phương án trọng số bằng nhau.")
para(f"Hai phương án đồng thuận cao (ARI = {f(RU['equal_vs_weighted']['ARI'])}). Phương án trọng số theo nhóm làm hai việc. Thứ nhất, nó tách sinh viên có khó khăn tài chính "
     f"ra khỏi các cụm \"học tại chỗ\" và \"học xa nhà\", nơi họ bị che lấp. Thứ hai, nó tách nhóm thất bại học thuật sớm thành nhóm có và không có vấn đề tài chính. "
     f"Đổi lại, độ ổn định giảm (ARI {f(E['stability']['ARI'])} → {f(R['stability']['ARI'])}). Mô hình chính được chọn vì liên hệ với kết cục mạnh hơn "
     f"(V {f(ec['cramers_V'])} → {f(CH['cramers_V'])}) và vì hồ sơ tài chính có ý nghĩa hành động rõ ràng cho hệ thống hỗ trợ sinh viên. Trọng số 50/30/20 là lựa chọn "
     f"dựa trên lý thuyết của nhà nghiên cứu, không suy ra từ dữ liệu. Báo cáo cả hai phương án giúp người đọc đánh giá mức ảnh hưởng của lựa chọn này.")

h2("3.7. Luật IF-THEN và tầng cảnh báo")
para(f"Cây quyết định độ sâu 4 tái tạo {K} hồ sơ với độ chính xác {pct(RU['tree']['cv_accuracy'] * 100)} (κ = {f(RU['tree']['cv_kappa'])}). Để vận hành đơn giản, "
     f"các hồ sơ được gộp thành **3 tầng cảnh báo** theo tỷ lệ bỏ học. Một cây độ sâu 3 tái tạo các tầng này với độ chính xác **{pct(tt['cv_accuracy'] * 100)}** "
     f"(CV 10-fold; κ = {f(tt['cv_kappa'])}).")
table_cap("Ba tầng cảnh báo sớm")
table(["Tầng", "Hồ sơ thành phần", "Số SV (%)", "Tỷ lệ bỏ học"],
      [[TN[t_], ", ".join(PN(c) for c in range(K) if tier_of[c] == t_), f"{TIER['n'][t_]} ({pct(TIER['n'][t_] / R['n'] * 100)})", pct(TIER['dropout'][t_] * 100)] for t_ in range(3)],
      [1.4, 4.6, 1.6, 1.3], left_cols=(1,), fills={(t_, 0): TIER_FILL[t_] for t_ in range(3)})
VIr = {**VI, "cu1_grade": "Điểm TB HK1", "cu1_evals_per_unit": "Số lần đánh giá/môn"}
def vi_rule(r):
    s = r
    for k_ in sorted(VI, key=len, reverse=True):
        s = s.replace(k_ + " = 1", f"{VIr[k_]}: Có").replace(k_ + " = 0", f"{VIr[k_]}: Không").replace(k_, VIr[k_])
    return s
table_cap("Luật IF-THEN xác định tầng cảnh báo (cây quyết định độ sâu 3)")
table(["Điều kiện (IF)", "Tầng (THEN)", "Số SV", "Độ thuần", "Tỷ lệ bỏ học thực tế"],
      [[vi_rule(l["rule"]), TN[l["tier"]], l["n"], pct(l["purity"] * 100, 0), pct(l["dropout"] * 100)] for l in tt["leaves"]],
      [5, 1.3, 0.9, 1, 1.4], left_cols=(0,), fills={(i, 1): TIER_FILL[l["tier"]] for i, l in enumerate(tt["leaves"])})
para("Có thể đọc bộ luật như sau:")
bullet("**Rất cao:** điểm TB HK1 ≤ 5 (thực chất là không đạt môn nào, vì điểm TB chỉ tính trên các môn đạt), HOẶC không học bổng và chậm học phí.")
bullet("**Trung bình:** không học bổng, có đạt môn, đóng học phí đúng hạn.")
bullet("**Thấp:** có học bổng và có đạt môn.")
para("Ba câu hỏi \"có đạt môn nào không, có đóng học phí đúng hạn không, có học bổng không\" đủ để cố vấn học tập phân loại phần lớn sinh viên mà không cần chạy lại thuật toán.")
figure("f06_decision_tree.png", f"Cây quyết định (độ sâu 4) tái tạo {K} hồ sơ rủi ro", 16)

# ================================================================ 4
h1("4. Phác họa các hồ sơ rủi ro")
desc = {
    "Thất bại học thuật sớm": ("Không đạt môn nào ở HK1 (tỷ lệ đạt {ar}, điểm TB {gr}), đăng ký ít môn hơn ({en} môn) và ít tham gia đánh giá ({ev} lần/môn), tức nhiều môn bỏ thi. "
                               "Tài chính phần lớn ổn định ({tu} đóng học phí đúng hạn).",
                               "Thất bại hội nhập học thuật (Tinto): sinh viên rút lui ngay từ học kỳ đầu. Nguyên nhân không nằm ở tài chính mà ở khả năng thích nghi với yêu cầu học tập đại học, hoặc ở việc chọn sai ngành.",
                               "Cố vấn gặp trực tiếp ngay đầu HK2; đánh giá lại việc chọn ngành; giảm tải số môn đăng ký; lớp phụ đạo và kỹ năng học đại học."),
    "Chậm học phí + nợ môn": ("Toàn bộ chậm đóng học phí (đóng đúng hạn {tu}), nhưng không ghi nhận là con nợ. Chỉ đạt {ar} số môn (điểm TB {gr}). Tuổi TB {age}.",
                              "Yếu tố môi trường – tài chính (Bean & Metzner) đi kèm sa sút học thuật. Khó khăn tài chính có thể buộc sinh viên đi làm, giảm thời gian học.",
                              "Kết nối ngay với phòng công tác sinh viên: gia hạn/trả góp học phí, học bổng hỗ trợ khó khăn; kết hợp phụ đạo các môn chưa đạt."),
    "Đang nợ + nợ môn": ("Toàn bộ là con nợ (debtor), {tu} đóng học phí đúng hạn, đạt {ar} số môn (điểm TB {gr}). Tuổi TB {age}.",
                         "Khó khăn tài chính đã chuyển thành nợ, là dạng nặng hơn của hồ sơ trên. Áp lực tài chính và học thuật cộng dồn.",
                         "Tư vấn tài chính cá nhân, ưu tiên xét hỗ trợ khẩn cấp; kế hoạch học tập giảm tải; theo dõi hằng tháng."),
    "Học tại chỗ, ổn định": ("Đạt {ar} số môn (điểm TB {gr}), tài chính ổn định, không học xa nhà, được công nhận nhiều môn nhất ({cr} môn). Tuổi TB {age}, {eve} học buổi tối.",
                             "Phần lớn là sinh viên phi truyền thống (lớn tuổi, có quá trình học trước) với kết quả HK1 ổn định. Rủi ro còn lại đến từ cạnh tranh thời gian với công việc, gia đình.",
                             "Theo dõi định kỳ; lịch học/đánh giá linh hoạt; tài nguyên học trực tuyến; cảnh báo khi tỷ lệ đạt giảm."),
    "Trẻ, học xa nhà": ("Đạt {ar} số môn (điểm TB {gr}), tài chính ổn định, 100% học xa nhà, không có học bổng. Tuổi TB {age}.",
                        "Sinh viên truyền thống, mới chuyển đến môi trường mới. Rủi ro gắn với hội nhập xã hội (Tinto) hơn là học thuật.",
                        "Chương trình hòa nhập, mentor/peer-buddy năm nhất, kết nối ký túc xá và câu lạc bộ; theo dõi nhẹ."),
    "Có học bổng": ("100% có học bổng, đạt {ar} số môn (điểm TB {gr}), {tu} đóng học phí đúng hạn. Chỉ {ph} có cha/mẹ học đại học.",
                    "Học bổng vừa giảm áp lực tài chính vừa là tín hiệu năng lực. Tỷ lệ thấp sinh viên có cha/mẹ học đại học gợi ý đây phần lớn là học bổng hỗ trợ, nhưng kết quả này không chứng minh học bổng **gây ra** việc giảm bỏ học.",
                    "Duy trì; theo dõi điều kiện duy trì học bổng (nguy cơ mất học bổng là một yếu tố rủi ro mới)."),
}
for c in order_risk:
    m = PR[c]["mean"]; d0, d1, d2 = desc.get(N[c], ("", "", ""))
    kw = dict(ar=pct(m["cu1_approval_rate"] * 100, 0), gr=f(m["cu1_grade"], 1), en=f(m["cu1_enrolled"], 1), ev=f(m["cu1_evals_per_unit"], 1),
              tu=pct(m["tuition_up_to_date"] * 100, 0), cr=f(m["cu1_credited"], 1), ph=pct(m["parent_higher_ed"] * 100, 0),
              age=f(R["age_mean"][c], 1), eve=pct(R["evening_pct"][c], 0))
    h2(f"{PN(c)} — {TN[tier_of[c]]} (n = {PR[c]['n']}; bỏ học {pct(drop[c]['rate'] * 100)})")
    para(f"**Đặc điểm:** {d0.format(**kw)}")
    para(f"**Đối chiếu kết cục:** {pct(CH['row_pct'][c][0])} bỏ học, {pct(CH['row_pct'][c][1])} còn đang học, {pct(CH['row_pct'][c][2])} tốt nghiệp; "
         f"tỷ số rủi ro × {f(drop[c]['risk_ratio'])}; tỷ lệ môn đạt HK2 {pct(s2[c] * 100, 0)}.")
    para(f"**Diễn giải:** {d1}")
    para(f"**Hàm ý can thiệp:** {d2}")

# ================================================================ 5
h1("5. Hướng dẫn đọc kiểm định Chi-square")
para("Mục này giải thích từng bước ý nghĩa của kiểm định Chi-square trong RQ2, dùng chính số liệu của nghiên cứu.")
c0 = order_risk[0]; tot_drop = sum(obs[c][0] for c in range(K))
steps = [
    ("Câu hỏi kiểm định", f"Việc một sinh viên thuộc hồ sơ nào có liên quan đến kết cục (bỏ học / đang học / tốt nghiệp) hay không? Giả thuyết không H₀: \"hồ sơ và kết cục độc lập\". Nếu H₀ đúng, mọi hồ sơ sẽ có cùng tỷ lệ bỏ học như toàn mẫu ({pct(CH['base_dropout'] * 100)})."),
    ("Tính tần số kỳ vọng", f"Kỳ vọng của một ô = (tổng hàng × tổng cột) / tổng mẫu. Ví dụ, ô {P(c0)}–Dropout: {sum(obs[c0])} × {tot_drop} / {R['n']} ≈ **{f(exp[c0][0], 1)}** sinh viên."),
    ("So sánh với quan sát", f"Thực tế {P(c0)} có **{obs[c0][0]}** sinh viên bỏ học, gấp khoảng {f(obs[c0][0] / exp[c0][0], 1)} lần kỳ vọng."),
    ("Cộng dồn độ lệch", f"Mỗi ô đóng góp (Quan sát − Kỳ vọng)² / Kỳ vọng. Ô {P(c0)}–Dropout đóng góp ({obs[c0][0]} − {f(exp[c0][0], 1)})² / {f(exp[c0][0], 1)} ≈ "
                         f"{f((obs[c0][0] - exp[c0][0]) ** 2 / exp[c0][0], 0)}. Cộng tất cả {K * 3} ô được χ² = {f(CH['chi2'], 1)}, với bậc tự do df = ({K} − 1) × (3 − 1) = {CH['dof']}."),
    ("Đọc p-value", f"p-value là xác suất thu được χ² lớn như vậy **nếu H₀ đúng**. Với df = {CH['dof']}, ngưỡng tới hạn ở α = .05 chỉ là khoảng 18.3, trong khi χ² quan sát là {f(CH['chi2'], 0)}. "
                    f"Vì vậy p gần bằng 0 (p < .001), và ta **bác bỏ H₀**. Kiểm định hoán vị cho kết luận tương tự: xáo trộn Target 2.000 lần, χ² lớn nhất chỉ đạt {f(CH['perm_max'], 1)}."),
    ("Đọc độ mạnh (Cramér's V)", f"p rất nhỏ một phần vì mẫu lớn (N = {R['n']}); với mẫu lớn, ngay cả liên hệ yếu cũng cho p nhỏ. Vì vậy phải đọc thêm Cramér's V = {f(CH['cramers_V'])}. "
                                 f"Với bảng {K}×3, ngưỡng tham khảo là 0.07 (nhỏ), 0.21 (vừa), 0.35 (lớn). Liên hệ ở đây là **lớn**."),
    ("Đọc phần dư hiệu chỉnh", f"Chi-square chỉ cho biết \"có liên hệ\". Để biết **ô nào** tạo ra liên hệ, xem phần dư hiệu chỉnh z: |z| > 1.96 là lệch có ý nghĩa. "
                               f"Ví dụ, {P(c0)}–Dropout có z = {sgn(adj[c0][0])} (bỏ học nhiều bất thường); {P(order_risk[-1])}–Graduate có z = {sgn(adj[order_risk[-1]][2])} (tốt nghiệp nhiều bất thường)."),
    ("Giới hạn diễn giải", "Chi-square chứng minh **liên hệ**, không chứng minh **nhân quả**. Một phần liên hệ đến từ chính kết quả học kỳ 1 có trong mô hình. Điều kiện áp dụng (mọi tần số kỳ vọng ≥ 5) được thỏa mãn."),
]
for i, (t_, s_) in enumerate(steps):
    para(f"**Bước {i + 1} – {t_}.** {s_}")
para(f"**Kết luận:** p < .001 kết hợp với V = {f(CH['cramers_V'])} và các phần dư lớn ở đúng các ô kỳ vọng cho phép khẳng định rằng mô hình phân cụm có liên hệ chặt chẽ với việc "
     f"sinh viên bỏ học hay tốt nghiệp. Mô hình vì thế đủ căn cứ để làm hệ thống cảnh báo sớm.")

# ================================================================ 6
h1("6. Ví dụ minh họa: gán một sinh viên mới vào hồ sơ rủi ro")
ex = R["example"]; exf = ex["features"]; dist = ex["distances"]; a_ = ex["assigned"]; contrib = ex["contrib"]
para("Xét một sinh viên giả định ở cuối học kỳ 1 với các thông tin sau:")
table_cap("Hồ sơ sinh viên giả định")
table(["Biến", "Giá trị gốc", "Đặc trưng dùng trong mô hình"], [
    ["Điểm xét tuyển / điểm bằng cấp trước", "118 / 122", f"{f(exf['admission_grade'], 0)} / {f(exf['prev_qual_grade'], 0)}"],
    ["Môn đăng ký / môn đạt / lần đánh giá HK1", "6 / 2 / 9", f"tỷ lệ đạt {pct(exf['cu1_approval_rate'] * 100, 0)}; {f(exf['cu1_evals_per_unit'], 1)} lần/môn"],
    ["Điểm TB HK1", "10.5", f(exf["cu1_grade"], 1)],
    ["Đang nợ / đóng học phí đúng hạn", "Có / Không", "debtor = 1; tuition_up_to_date = 0"],
    ["Học bổng / học xa nhà", "Không / Có", "scholarship = 0; displaced = 1"],
    ["Học vấn mẹ / cha (mã UCI)", "1 (THPT) / 19 (THCS)", "parent_higher_ed = 0"]], [4, 2.2, 3.4], left_cols=(0, 2))
para("**Bước 1. Tính khoảng cách Gower** từ sinh viên này đến medoid của từng hồ sơ (cùng trọng số với lúc huấn luyện):")
table_cap("Khoảng cách Gower đến medoid của từng hồ sơ")
table(["Hồ sơ"] + [P(c) for c in range(K)], [["Khoảng cách"] + [f(dist[c], 3) for c in range(K)]], [1.6] + [1] * K,
      fills={(0, a_ + 1): "F8D7DA"})
srt = sorted(range(K), key=lambda c: dist[c]); b2 = srt[1]
para(f"**Bước 2. Gán vào hồ sơ có khoảng cách nhỏ nhất:** sinh viên thuộc **{PN(a_)}** (d = {f(dist[a_], 3)}), tầng cảnh báo **{TN[tier_of[a_]]}**. "
     f"Hồ sơ gần thứ hai là {PN(b2)} (d = {f(dist[b2], 3)}).")
top = sorted(contrib[a_].items(), key=lambda kv: -kv[1])[:3]; top2 = sorted(contrib[b2].items(), key=lambda kv: -kv[1])[:3]
para(f"**Bước 3. Giải thích vì sao.** Medoid của {P(a_)} giống sinh viên này ở các biến có trọng số lớn: đang nợ, chậm học phí, tỷ lệ đạt thấp. "
     f"Các khác biệt còn lại với {P(a_)} chủ yếu nằm ở: " + ", ".join(f"{VI[k_]} ({f(v_, 3)})" for k_, v_ in top) +
     f". Với {P(b2)}, khác biệt lớn nhất là: " + ", ".join(f"{VI[k_]} ({f(v_, 3)})" for k_, v_ in top2) + ".")
para(f"**Bước 4. Kiểm tra bằng luật IF-THEN:** sinh viên không có học bổng, điểm TB > 5 và chậm học phí, nên khớp luật \"Rất cao\" ở Mục 3.7. Hai cách gán cho cùng kết luận. "
     f"Hồ sơ {P(a_)} có tỷ lệ bỏ học lịch sử {pct(drop[a_]['rate'] * 100)}, nên sinh viên này cần được **ưu tiên can thiệp tài chính kèm phụ đạo học thuật** ngay đầu học kỳ 2.")
para(f"**So sánh với phương án trọng số bằng nhau:** sinh viên này bị xếp vào cụm \"trẻ, học xa nhà\" (tỷ lệ bỏ học khoảng 25%), chỉ vì trùng biến học xa nhà và không học bổng. "
     f"Ví dụ cho thấy cụ thể vì sao trọng số theo nhóm cần thiết cho mục tiêu cảnh báo sớm.")

# ================================================================ 7
h1("7. Hàm ý cho RQ3 – quy tắc cảnh báo sớm")
table_cap("Quy tắc cảnh báo sớm sơ bộ theo tầng và hồ sơ")
rules = [
    ["Rất cao – học thuật", "Điểm TB HK1 ≤ 5 (không đạt môn nào)", ", ".join(P(c) for c in range(K) if N[c] == "Thất bại học thuật sớm"),
     "Cố vấn gặp trực tiếp trong 2 tuần đầu HK2; đánh giá lại ngành học; giảm tải; phụ đạo", "Cố vấn: cảnh báo đỏ"],
    ["Rất cao – tài chính", "Không học bổng VÀ chậm học phí (hoặc đang nợ)", ", ".join(P(c) for c in range(K) if "nợ môn" in N[c]),
     "Chuyển phòng công tác SV: gia hạn/trả góp, học bổng khó khăn; kết hợp phụ đạo", "Cố vấn + phòng CTSV: cảnh báo đỏ, nhãn tài chính"],
    ["Trung bình", "Không học bổng, có đạt môn, đóng học phí đúng hạn", ", ".join(P(c) for c in mid),
     "Theo dõi định kỳ; hỗ trợ hòa nhập (SV học xa nhà) hoặc lịch học linh hoạt (SV lớn tuổi)", "Cố vấn: cảnh báo vàng khi tỷ lệ đạt giảm"],
    ["Thấp", "Có học bổng và có đạt môn", ", ".join(P(c) for c in lo_), "Duy trì; theo dõi điều kiện duy trì học bổng", "SV: phản hồi tích cực"],
    ["Kiểm toán công bằng", "Mỗi học kỳ", "Tất cả", "So sánh tỷ lệ cảnh báo theo giới tính và nhóm tuổi", "Quản trị"]]
table(["Tầng", "Điều kiện kích hoạt", "Hồ sơ", "Hành động", "Kênh Dashboard"], rules, [1.8, 2.8, 1.1, 3.6, 2.2], left_cols=(0, 1, 3, 4),
      fills={(0, 0): TIER_FILL[0], (1, 0): TIER_FILL[0], (2, 0): TIER_FILL[1], (3, 0): TIER_FILL[2]})
para("Ở RQ3, tầng cảnh báo của luồng 2 sẽ được kết hợp với Behavior Persona của luồng 1. Ví dụ: sinh viên ở tầng \"Rất cao – học thuật\" và đồng thời thuộc persona \"Trầm mặc / Thụ động\" "
     "cần lộ trình tái kết nối khác với sinh viên cùng tầng nhưng thuộc persona \"Tự học thầm lặng\".")

# ================================================================ 8, 9, 10
h1("8. Thảo luận")
h2("8.1. Hai con đường dẫn tới bỏ học")
para(f"Kết quả cho thấy hai con đường rủi ro tách biệt. (i) **Con đường học thuật:** sinh viên không đạt môn nào ở HK1, dù tài chính ổn định. (ii) **Con đường tài chính – học thuật:** "
     f"khó khăn tài chính đi kèm sa sút học tập. Cả hai đều dẫn tới tỷ lệ bỏ học trên 70%. Điều này khớp với việc kết hợp mô hình Tinto (hội nhập học thuật) và Bean & Metzner (yếu tố môi trường). "
     f"Hàm ý: một hệ thống cảnh báo chỉ dựa trên điểm số sẽ bỏ sót nhóm thứ hai. Ngược lại, chỉ dựa trên tài chính sẽ bỏ sót nhóm thứ nhất.")
h2("8.2. Rủi ro hình thành sau khi nhập học")
para("Điểm xét tuyển gần như không khác nhau giữa các hồ sơ. Rủi ro bỏ học vì thế không định sẵn từ đầu vào mà hình thành trong học kỳ đầu tiên. "
     "Đây là lập luận mạnh cho việc đặt điểm cảnh báo ở **cuối học kỳ 1**: đủ sớm để can thiệp, và đủ dữ liệu để phân biệt.")
h2("8.3. Học bổng: yếu tố bảo vệ hay chỉ báo chọn lọc?")
para("Hồ sơ có học bổng có tỷ lệ bỏ học thấp nhất. Tuy nhiên dữ liệu không cho biết loại học bổng (theo nhu cầu hay theo thành tích), và học bổng thường có điều kiện duy trì. "
     "Vì vậy không thể kết luận học bổng **gây ra** việc giảm bỏ học. Nó có thể vừa là hỗ trợ, vừa là chỉ báo của sự chọn lọc.")
h1("9. Hạn chế")
for s in [f"Độ ổn định của nghiệm k = {K} ở mức trung bình – khá (ARI = {f(st['ARI'])}); ranh giới giữa hai hồ sơ tài chính kém ổn định nhất. Tầng cảnh báo (gộp hồ sơ) ổn định hơn nhãn hồ sơ chi tiết.",
          "Trọng số nhóm 50/30/20 là lựa chọn lý thuyết của nhà nghiên cứu. Kết quả với trọng số bằng nhau được báo cáo làm độ nhạy (ARI giữa hai phương án = " + f(RU['equal_vs_weighted']['ARI']) + ").",
          "Biến \"Enrolled\" (còn đang học) là trạng thái chưa kết thúc. Một phần sinh viên này có thể bỏ học sau thời điểm thu thập dữ liệu.",
          "Dữ liệu từ một trường đại học tại Bồ Đào Nha; cấu trúc học phí và học bổng có thể khác ở bối cảnh khác.",
          "Chi-square xác lập liên hệ, không xác lập nhân quả."]:
    bullet(s)
h1("10. Đầu ra chuyển giao cho RQ3")
table_cap("Các tệp đầu ra chuyển giao cho RQ3")
table(["Tệp", "Nội dung", "Cách dùng trong RQ3"], [
    ["rq2_model.json", "Trọng số, ngưỡng cắt, medoid của từng hồ sơ", "Gán sinh viên mới theo khoảng cách Gower nhỏ nhất"],
    ["rules.json", "Luật cây quyết định (hồ sơ và tầng cảnh báo)", "Quy tắc IF-THEN kích hoạt cảnh báo"],
    ["uci_risk_assignments.csv", "Hồ sơ, silhouette, Target của từng sinh viên", "Kiểm thử quy tắc; xác định SV gần ranh giới"],
    ["t05–t07 (CSV)", "Bảng chéo, tần số kỳ vọng, phần dư", "Trích dẫn trong bài báo"]], [2.6, 3.4, 3], left_cols=(0, 1, 2))

h1("Tài liệu tham khảo")
for s in [
    "Agresti, A. (2013). Categorical data analysis (3rd ed.). Wiley.",
    "Bean, J. P., & Metzner, B. S. (1985). A conceptual model of nontraditional undergraduate student attrition. Review of Educational Research, 55(4), 485–540.",
    "Breiman, L., Friedman, J. H., Olshen, R. A., & Stone, C. J. (1984). Classification and regression trees. Wadsworth.",
    "Cohen, J. (1988). Statistical power analysis for the behavioral sciences (2nd ed.). Lawrence Erlbaum.",
    "Gower, J. C. (1971). A general coefficient of similarity and some of its properties. Biometrics, 27(4), 857–871.",
    "Hennig, C. (2007). Cluster-wise assessment of cluster stability. Computational Statistics & Data Analysis, 52(1), 258–271.",
    "Hubert, L., & Arabie, P. (1985). Comparing partitions. Journal of Classification, 2(1), 193–218.",
    "Kaufman, L., & Rousseeuw, P. J. (1990). Finding groups in data: An introduction to cluster analysis. Wiley.",
    "Realinho, V., Machado, J., Baptista, L., & Martins, M. V. (2022). Predicting student dropout and academic success. Data, 7(11), 146.",
    "Tinto, V. (1975). Dropout from higher education: A theoretical synthesis of recent research. Review of Educational Research, 45(1), 89–125.",
    "Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. Journal of the American Statistical Association, 22(158), 209–212."]:
    p = para(s, WD_ALIGN_PARAGRAPH.LEFT, size=11); p.paragraph_format.left_indent = Cm(1); p.paragraph_format.first_line_indent = Cm(-1)

hp = sec.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
set_font(hp.add_run("RQ2 – Risk Profiles · UCI 697"), 9, italic=True, color="7F7F7F")
fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER; field(fp, "PAGE")
s_ = OxmlElement("w:updateFields"); s_.set(qn("w:val"), "true"); doc.settings.element.append(s_)
out = HERE / "RQ2_RiskProfiles_BaoCao.docx"; doc.save(out)
sys.stdout.reconfigure(encoding="utf-8")
print("Wrote", out, "| tables:", tab_no[0], "| figures:", fig_no[0], "| names:", N)
