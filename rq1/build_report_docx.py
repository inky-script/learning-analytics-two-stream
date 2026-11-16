"""Sinh bao cao Word RQ1 tu outputs/results.json + hinh outputs/f*.png.
Chay: python build_report_docx.py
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
OUT = HERE / "outputs"
R = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
FONT = "Times New Roman"
K = R["K"]; N = R["persona_names"]; PS = R["personas"]
FE = ["raisedhands", "VisITedResources", "AnnouncementsView", "Discussion"]
FV = ["Giơ tay", "Truy cập tài nguyên", "Xem thông báo", "Thảo luận"]
FVS = dict(zip(FE, FV))
sel = {r["k"]: r for r in R["k_selection"]}
ph = {r["variable"]: r for r in R["posthoc"]}
alg = {a["algorithm"]: a for a in R["algorithms"]}
repl = R["replication"]; S = R["sub"]; T = R["tree"]; ST = R["stability"]
P = lambda i: f"P{i + 1}"
PN = lambda i: f"{P(i)} {N[i]}"
f = lambda x, d=2: f"{float(x):.{d}f}"
pct = lambda x, d=1: f"{float(x):.{d}f}%"
sgn = lambda x, d=2: ("+" if x >= 0 else "") + f(x, d)
pv = lambda p: "< .001" if p < .001 else f(p, 3)
TEXT_W = 16.0  # cm (A4, le trai 3, phai 2)

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.left_margin, sec.right_margin, sec.top_margin, sec.bottom_margin = Cm(3), Cm(2), Cm(2), Cm(2)


def set_font(obj, size=None, bold=None, italic=None, color=None):
    font = obj.font; font.name = FONT
    rpr = obj.element.get_or_add_rPr(); rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts"); rpr.append(rfonts)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):  # font theme se de len font chi dinh
        if rfonts.get(qn(a)) is not None: del rfonts.attrib[qn(a)]
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(a), FONT)
    if size: font.size = Pt(size)
    if bold is not None: font.bold = bold
    if italic is not None: font.italic = italic
    if color: font.color.rgb = RGBColor.from_string(color)


set_font(doc.styles["Normal"], 12)
doc.styles["Normal"].paragraph_format.space_after = Pt(6)
doc.styles["Normal"].paragraph_format.line_spacing = 1.3
for name, size, color, italic in [("Heading 1", 15, "1F4E79", False), ("Heading 2", 13, "2E75B6", False), ("Heading 3", 12, "000000", True)]:
    st = doc.styles[name]; set_font(st, size, True, italic, color)
    st.paragraph_format.space_before = Pt(18 if name == "Heading 1" else 12)
    st.paragraph_format.space_after = Pt(8 if name == "Heading 1" else 6)
    st.paragraph_format.keep_with_next = True
set_font(doc.styles["List Bullet"], 12)
tab_no = [0]; fig_no = [0]


def add_runs(p, text, size=None, italic=False):
    for part in re.split(r"(\*\*[^*]+\*\*)", text):
        if not part: continue
        bold = part.startswith("**")
        set_font(p.add_run(part[2:-2] if bold else part), size, bold=bold or None, italic=italic or None)
    return p


def para(text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=None, italic=False, after=None):
    p = doc.add_paragraph(); p.alignment = align
    if after is not None: p.paragraph_format.space_after = Pt(after)
    return add_runs(p, text, size, italic)


def bullet(text):
    p = doc.add_paragraph(style="List Bullet"); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(3); return add_runs(p, text)


h1 = lambda t: doc.add_heading(t, 1)
h2 = lambda t: doc.add_heading(t, 2)


def note(t):
    p = para(t, size=10, italic=True, after=10); p.alignment = WD_ALIGN_PARAGRAPH.LEFT


def caption(t):
    p = para(t, WD_ALIGN_PARAGRAPH.CENTER, size=11); p.runs[0].font.bold = True
    p.paragraph_format.keep_with_next = True; p.paragraph_format.space_before = Pt(6)


def table_cap(t):
    tab_no[0] += 1; caption(f"Bảng {tab_no[0]}. {t}")


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr(); s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), fill); tcPr.append(s)


def table(headers, rows, widths, highlight=(), center_first=False, left_cols=(0,)):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers)); t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    tot = sum(widths); ws = [Cm(TEXT_W * w / tot) for w in widths]
    for ri, row in enumerate([headers] + rows):
        tr = t.rows[ri]
        if ri == 0:
            trPr = tr._tr.get_or_add_trPr(); th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
        for ci, val in enumerate(row):
            cell = tr.cells[ci]; cell.width = ws[ci]
            p = cell.paragraphs[0]; p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.0
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if (ci in left_cols and not center_first and ri > 0) else WD_ALIGN_PARAGRAPH.CENTER
            set_font(p.add_run(str(val)), 10, bold=(ri == 0) or None, color="FFFFFF" if ri == 0 else None)
            if ri == 0: shade(cell, "1F4E79")
            elif (ri - 1) in highlight: shade(cell, "E2EFDA")
            elif ri % 2 == 0: shade(cell, "F2F2F2")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def figure(file, title, width_cm=15.5):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(OUT / file), width=Cm(width_cm))
    fig_no[0] += 1
    c = para(f"Hình {fig_no[0]}. {title}", WD_ALIGN_PARAGRAPH.CENTER, size=11, after=12); c.runs[0].font.bold = True


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def field(p, instr):
    r = p.add_run()
    for tag, extra in [("w:fldChar", {"w:fldCharType": "begin"}), ("w:instrText", None),
                       ("w:fldChar", {"w:fldCharType": "separate"}), ("w:t", None), ("w:fldChar", {"w:fldCharType": "end"})]:
        el = OxmlElement(tag)
        if extra:
            for k, v in extra.items(): el.set(qn(k), v)
        if tag == "w:instrText": el.set(qn("xml:space"), "preserve"); el.text = instr
        if tag == "w:t": el.text = "Nhấn chuột phải → Update Field để cập nhật mục lục." if "TOC" in instr else "1"
        r._r.append(el)


jac_label = lambda v: "ổn định" if v >= .75 else "khá" if v >= .6 else "yếu" if v >= .5 else "tan rã"
cross = lambda i: repl["values"][i][:3]
robust = lambda i: "Vững" if min(cross(i)) >= .7 else "Vững một phần" if min(cross(i)) >= .5 else "Phụ thuộc thuật toán"
mean = lambda i, fe: PS[i]["mean"][fe]
z = lambda i, fe: PS[i]["z"][fe]

# Gop luat cay quyet dinh: persona co nhieu la nhat = "truong hop con lai"
rules = T["rules"]
by_p = {}
for r in rules: by_p.setdefault(r["persona"], []).append(r)
default_p = max(by_p, key=lambda c: len(by_p[c]))
merged = []
for c in range(K):
    rs = by_p.get(c, []); n = sum(r["n"] for r in rs); hit = sum(r["n"] * r["purity"] for r in rs)
    cond = "Các trường hợp còn lại" if c == default_p else " HOẶC ".join(f"({r['rule']})" for r in rs)
    merged.append(dict(persona=c, cond=cond, n=n, purity=hit / n if n else 0))
merged.sort(key=lambda m: m["persona"] == default_p)
pair = {(r["feature"], r["pair"]): r for r in R["pairwise"]}

# ================================================================ Trang bia + muc luc
for t, size, bold, italic, before in [
        ("BÁO CÁO PHÂN TÍCH NGHIÊN CỨU", 14, True, False, 150),
        ("RQ1 – NHẬN DIỆN CÁC NHÓM HÀNH VI HỌC TẬP", 18, True, False, 12),
        ("(Behavior Personas)", 15, False, True, 6),
        ("Kiến trúc Learning Analytics hai luồng – Luồng 1: Phân tích hành vi học tập", 12, False, False, 60),
        (f"Dữ liệu: xAPI-Edu-Data (N = {R['n']}) · Mô hình chính: K-Medoids, k = {K}", 12, False, False, 4),
        ("Đối chứng: K-Means, Gaussian Mixture, Hierarchical (Ward) · Luật IF-THEN: cây quyết định", 12, False, False, 4)]:
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(before)
    set_font(p.add_run(t), size, bold, italic, "1F4E79" if before == 150 else None)
page_break()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; set_font(p.add_run("MỤC LỤC"), 14, True)
field(doc.add_paragraph(), r'TOC \o "1-2" \h \z \u')
page_break()

# ================================================================ Tom tat
eps = [k["epsilon_sq"] for k in R["kruskal"]]
h1("Tóm tắt")
para(f"Nghiên cứu phân cụm {R['n']} sinh viên của bộ dữ liệu xAPI-Edu-Data, chỉ dựa trên **bốn chỉ số cường độ tương tác LMS** "
     f"(giơ tay, truy cập tài nguyên, xem thông báo, thảo luận), loại hoàn toàn biến nhân khẩu học. Mô hình chính là **K-Medoids với k = {K}**. "
     f"Mô hình này được chọn vì cho nghiệm ổn định nhất (ARI bootstrap = {f(ST['bootstrap_ARI'])}; Jaccard từng persona {f(min(ST['jaccard']))}–{f(max(ST['jaccard']))}), "
     f"và medoid là những sinh viên có thật. Ba Behavior Personas được xác định: "
     + ", ".join(f"**{PN(i)}** ({pct(PS[i]['pct'])})" for i in range(K)) +
     f". Cả ba persona được K-Means, GMM và Ward tái lập (Jaccard {f(min(min(cross(i)) for i in range(K)))}–{f(max(max(cross(i)) for i in range(K)))}), "
     f"và vẫn đứng vững khi thay đổi cách chuẩn hóa dữ liệu.")
para(f"Các persona khác biệt ở cả bốn chiều hành vi (Kruskal-Wallis, p < .001, ε² = {f(min(eps))}–{f(max(eps))}) và liên hệ chặt với kết quả học tập "
     f"(Cramér's V = {f(ph['Class']['cramers_V'])}). Trục phân biệt quan trọng thứ hai sau mức tương tác tổng thể là **Thảo luận so với Tiêu thụ nội dung** "
     f"(PC2, {pct(R['pca_var'][1] * 100)} phương sai). Persona phụ **\"Học đối phó\"** (thảo luận cao, tài nguyên thấp) được xác định bằng luật ngưỡng tường minh. "
     f"Nhóm này chỉ gồm {S['n']} sinh viên ({pct(S['pct'])}), và kết quả học tập của họ không khác biệt so với phần còn lại của {P(S['host'])} "
     f"(p = {f(S['test_vs_host']['p'], 2)}). Cây quyết định độ sâu 3 tái tạo persona với độ chính xác {pct(T['cv_accuracy'] * 100)} "
     f"(CV 10-fold, κ = {f(T['cv_kappa'])}), qua đó cung cấp luật IF-THEN trực tiếp cho RQ3.")

# ================================================================ 1
h1("1. Câu hỏi nghiên cứu và khung lý thuyết")
h2("1.1. Câu hỏi nghiên cứu")
para("**RQ1:** Các đặc trưng tương tác trên hệ thống LMS định hình những nhóm Hành vi học tập (Behavior Personas) nào khi quá trình phân cụm loại trừ hoàn toàn các yếu tố nhân khẩu học?")
para("Kết quả RQ1 là căn cứ hành vi (luồng 1) của kiến trúc Learning Analytics hai luồng. Ở RQ3, medoid và luật IF-THEN của các persona sẽ được dùng để kích hoạt lộ trình học tập cá nhân hóa.")
h2("1.2. Khung lý thuyết diễn giải")
para("Bốn chỉ số xAPI là các đại lượng của **gắn kết hành vi** (behavioral engagement; Fredricks và cộng sự, 2004). Để diễn giải persona vượt ra ngoài mức \"nhiều/ít tương tác\", báo cáo dùng ba khung lý thuyết bổ trợ:")
bullet("**ICAP** (Chi & Wylie, 2014) phân biệt các phương thức gắn kết nhận thức theo mức tăng dần: Passive (tiếp nhận) → Active (thao tác) → Constructive (tạo sản phẩm) → Interactive (đồng kiến tạo qua đối thoại). Theo khung này, mức độ học tập tăng theo phương thức gắn kết.")
bullet("**Community of Inquiry – CoI** (Garrison, Anderson & Archer, 2000) cho rằng học tập trực tuyến hiệu quả cần đồng thời hiện diện nhận thức (cognitive presence) và hiện diện xã hội (social presence).")
bullet("**Cách tiếp cận học sâu/học bề mặt** (deep/surface approach; Biggs, Kember & Leung, 2001) dùng để diễn giải các mẫu hành vi \"hiện diện nhưng không đầu tư vào nội dung\".")
table_cap("Ánh xạ bốn chỉ số tương tác vào các khung lý thuyết")
table(["Chỉ số xAPI", "Hành vi quan sát", "ICAP", "CoI"], [
    ["VisITedResources", "Mở/đọc học liệu", "Passive → Active", "Điều kiện cho hiện diện nhận thức"],
    ["raisedhands", "Phát biểu, đặt câu hỏi trong lớp", "Active", "Hiện diện nhận thức (tham gia)"],
    ["AnnouncementsView", "Theo dõi thông báo, tiến độ khóa học", "Passive (tự điều chỉnh)", "Gắn với hiện diện giảng dạy"],
    ["Discussion", "Đăng bài, phản hồi trên diễn đàn", "Interactive", "Hiện diện xã hội"]], [2.2, 3, 2, 3])
note("Ghi chú: ánh xạ mang tính diễn giải. Dữ liệu chỉ ghi nhận tần suất, không ghi nhận chất lượng nhận thức của tương tác.")

# ================================================================ 2
h1("2. Dữ liệu và phương pháp")
h2("2.1. Dữ liệu")
para(f"Bộ dữ liệu xAPI-Edu-Data (Amrieh và cộng sự, 2016) gồm {R['n']} sinh viên và 17 thuộc tính, thu thập qua chuẩn Experience API trên LMS Kalboard 360. "
     f"Dữ liệu không có giá trị khuyết. Có {R['duplicates']} dòng trùng lặp toàn bộ; các dòng này được giữ lại vì có thể là hai sinh viên khác nhau có hồ sơ giống nhau.")
table_cap("Phân vai các biến trong phân tích")
table(["Vai trò", "Biến", "Cách sử dụng"], [
    ["Đầu vào phân cụm", "raisedhands, VisITedResources, AnnouncementsView, Discussion", "Chuẩn hóa z-score, đưa vào thuật toán"],
    ["Đối chiếu kết quả", "Class (L / M / H)", "Chỉ dùng hậu nghiệm"],
    ["Bối cảnh học tập", "Topic, StageID, Semester", "Chỉ dùng hậu nghiệm, phục vụ cá nhân hóa theo môn"],
    ["Kiểm định thiên kiến", "gender, NationalITy", "Chỉ dùng hậu nghiệm, không vào mô hình"],
    ["Đối chiếu hành vi khác", "StudentAbsenceDays", "Chỉ dùng hậu nghiệm"],
    ["Loại bỏ hoàn toàn", "PlaceofBirth, GradeID, SectionID, Relation, khảo sát phụ huynh", "Không sử dụng"]], [2, 4, 3])

h2("2.2. Quy trình phân tích")
for s in [
    "**Tiền xử lý:** chọn đúng 4 biến tương tác, chuẩn hóa z-score. Phân tích độ nhạy lặp lại toàn bộ quy trình với 4 cách tiền xử lý khác: Min-Max, Robust, log(1+x) và căn bậc hai.",
    "**Cấu trúc tiềm ẩn:** dùng PCA để nhận diện các trục hành vi. Loading (tương quan biến – thành phần) được dùng để đặt tên trục.",
    f"**Mô hình chính – K-Medoids** (Kaufman & Rousseeuw, 1990): thuật toán alternate, khoảng cách Euclid trên z-score, khởi tạo k-means++ và 100 lần khởi tạo. K-Medoids được chọn vì ba lý do: (i) bền với ngoại lai; (ii) medoid là **một sinh viên có thật**, dễ diễn giải với giảng viên; (iii) cho nghiệm ổn định nhất trong các phương án đã thử.",
    "**Chọn k:** thử k = 2…8 với 5 tiêu chí: tổng khoảng cách tới medoid, Silhouette (Rousseeuw, 1987), Calinski-Harabasz, Davies-Bouldin, độ ổn định bootstrap (ARI; Hubert & Arabie, 1985). Bổ sung Jaccard nhỏ nhất theo từng cụm (Hennig, 2007) và BIC của GMM để tham chiếu.",
    "**Kiểm tra độ vững:** (i) so sánh với K-Means, GMM và Ward ở cùng k; (ii) Jaccard bootstrap 100 lần cho từng persona; (iii) độ tin cậy gán persona cho từng sinh viên, đo bằng margin = 1 − d₁/d₂ (d₁, d₂ là khoảng cách tới medoid gần nhất và gần thứ hai).",
    "**Persona phụ \"Học đối phó\":** xác định bằng luật ngưỡng tường minh, độc lập với thuật toán: Thảo luận ở mức \"Cao\" (z ≥ +0.5) VÀ Truy cập tài nguyên ở mức \"Thấp\" (z ≤ −0.5).",
    "**Luật IF-THEN:** huấn luyện cây quyết định CART (Breiman và cộng sự, 1984), độ sâu tối đa 3, mỗi lá ≥ 15 sinh viên, trên thang đo gốc để tái tạo nhãn persona. Đánh giá bằng kiểm định chéo 10-fold phân tầng.",
    "**Kiểm định:** Kruskal-Wallis (ε²) và Mann-Whitney từng cặp (hiệu chỉnh Bonferroni, kèm hệ số rank-biserial r); Chi-square, Cramér's V và phần dư chuẩn hóa cho các biến hậu nghiệm."]:
    bullet(s)

# ================================================================ 3
h1("3. Kết quả")
h2("3.1. Thống kê mô tả và cấu trúc tiềm ẩn")
table_cap("Thống kê mô tả bốn biến tương tác (thang 0–100)")
table(["Biến", "Mean", "SD", "Median", "Q1–Q3", "Skew"],
      [[f"{FV[i]} ({d['feature']})", f(d["mean"], 1), f(d["std"], 1), f(d["50%"], 0), f"{f(d['25%'], 0)}–{f(d['75%'], 0)}", f(d["skew"])]
       for i, d in enumerate(R["descriptives"])], [3.2, 1, 1, 1, 1.3, 1])
sp = R["spearman"]; a3 = [sp[0][1], sp[0][2], sp[1][2]]; d3 = [sp[3][0], sp[3][1], sp[3][2]]
L = R["pca_loadings"]
para(f"Giơ tay, truy cập tài nguyên và xem thông báo tương quan khá mạnh với nhau (Spearman ρ = {f(min(a3))}–{f(max(a3))}), "
     f"trong khi **Thảo luận tương quan yếu với các biến còn lại** (ρ = {f(min(d3))}–{f(max(d3))}). PCA xác nhận cấu trúc hai trục (Bảng {tab_no[0] + 1}):")
bullet(f"**PC1 – Mức tương tác tổng thể** ({pct(R['pca_var'][0] * 100)} phương sai): cả bốn biến đều có loading dương ({f(min(r[0] for r in L))}–{f(max(r[0] for r in L))}).")
bullet(f"**PC2 – Thảo luận ↔ Tiêu thụ nội dung** ({pct(R['pca_var'][1] * 100)} phương sai): Thảo luận có loading {sgn(L[3][1])}, "
       f"ngược chiều với Truy cập tài nguyên ({sgn(L[1][1])}) và Giơ tay ({sgn(L[0][1])}). Trục này tương ứng với khác biệt giữa hiện diện xã hội và tiếp nhận nội dung (CoI), "
       f"hay giữa phương thức Interactive và Passive/Active (ICAP).")
para(f"Hai trục đầu giải thích {pct((R['pca_var'][0] + R['pca_var'][1]) * 100)} phương sai, nên biplot ở Mục 3.3 biểu diễn trung thực cấu trúc dữ liệu.")
table_cap("PCA loadings (tương quan giữa biến và thành phần chính)")
table(["Biến", "PC1", "PC2", "PC3", "PC4"], [[FV[i]] + [sgn(v) for v in L[i]] for i in range(4)] +
      [["% phương sai"] + [pct(v * 100) for v in R["pca_var"]]], [2.5, 1, 1, 1, 1], highlight=[4])
figure("f03_pca_loadings.png", "Loading của hai thành phần chính đầu tiên", 12)

h2("3.2. Lựa chọn số cụm k")
table_cap("Các chỉ số đánh giá theo số cụm k (K-Medoids)")
table(["k", "Silhouette ↑", "CH ↑", "DB ↓", "ARI bootstrap ↑", "Jaccard nhỏ nhất ↑", "BIC-GMM ↓", "Cụm nhỏ nhất"],
      [[r["k"], f(r["silhouette"], 3), f(r["calinski_harabasz"], 1), f(r["davies_bouldin"], 3), f"{f(r['bootstrap_ARI'], 3)} (±{f(r['bootstrap_ARI_sd'], 2)})",
        f(r["min_jaccard"], 2), f(r["gmm_BIC"], 0), r["min_cluster_n"]] for r in R["k_selection"]],
      [0.6, 1.1, 1, 1, 1.6, 1.3, 1.1, 1.1], highlight=[K - 2], center_first=True)
note(f"Ghi chú: dòng tô màu là nghiệm được chọn (k = {K}). Silhouette → k = {R['k_silhouette']}; Davies-Bouldin → k = {R['k_db']}; "
     f"Jaccard nhỏ nhất → k = {R['k_stab']}; BIC (GMM) → k = {R['k_bic']}. ARI và Jaccard ở bảng này dựa trên 30 lần bootstrap.")
figure("f01_k_selection.png", "Các tiêu chí lựa chọn số cụm k (đường đứt = k được chọn)", 16)
s3, s4 = sel[K], sel[K + 1]
para(f"Silhouette và Davies-Bouldin chọn k = 2, nhưng nghiệm này chỉ chia mẫu theo PC1 (\"tương tác cao/thấp\"). Nó không phân biệt được kiểu tương tác, nên không đáp ứng mục tiêu xây dựng persona. "
     f"Nghiệm **k = {K}** là số cụm lớn nhất mà mọi cụm vẫn ổn định: Jaccard nhỏ nhất = {f(s3['min_jaccard'])}, ARI bootstrap = {f(s3['bootstrap_ARI'])}. "
     f"Khi tăng lên k = {K + 1}, độ ổn định giảm mạnh (ARI = {f(s4['bootstrap_ARI'])}, Jaccard nhỏ nhất = {f(s4['min_jaccard'])}, tức một cụm \"tan rã\"). "
     f"BIC của GMM ưu tiên k = {R['k_bic']}, nhưng nghiệm đó không lặp lại được qua các mẫu bootstrap. "
     f"Silhouette = {f(R['silhouette'], 3)} nằm trong khoảng \"cấu trúc yếu nhưng có thật\" (0.26–0.50; Kaufman & Rousseeuw, 1990).")

h2("3.3. Đặc trưng các Behavior Personas")
table_cap("Hồ sơ các persona: trung bình (z-score) và medoid – sinh viên đại diện")
table(["Persona", "n (%)", "Medoid (#dòng)"] + FV,
      [[PN(i), f"{PS[i]['n']} ({f(PS[i]['pct'], 1)}%)", f"#{PS[i]['medoid_row']}"] +
       [f"{f(mean(i, fe), 1)} ({sgn(z(i, fe))})\nmedoid: {f(PS[i]['medoid'][fe], 0)}" for fe in FE] for i in range(K)],
      [2.6, 1.2, 1.1, 1.3, 1.5, 1.4, 1.3])
note("Ghi chú: mỗi ô gồm trung bình nhóm (z-score) và giá trị của sinh viên medoid. Số thứ tự dòng tính từ 0 trong tệp dữ liệu gốc.")
figure("f04_persona_heatmap.png", "Hồ sơ persona: z-score trung bình (giá trị gốc trung bình và của medoid)", 15)
figure("f02_pca_biplot.png", "Biplot PCA: phân bố persona, medoid (★) và sinh viên mang cờ \"Học đối phó\" (vòng tròn)", 13)
figure("f05_radar.png", "Hồ sơ tương tác trung bình của các persona và persona phụ (thang 0–100)", 11.5)
table_cap("Kiểm định khác biệt giữa các persona")
pr = [f"{P(a)}–{P(b)}" for a in range(K) for b in range(a + 1, K)]
table(["Biến", "H (Kruskal)", "ε²"] + [f"r {x}" for x in pr],
      [[FV[i], f(k["H"], 1), f(k["epsilon_sq"], 3)] + [f(pair[(FE[i], x)]["r_rb"]) + ("" if pair[(FE[i], x)]["p_bonf"] < .05 else " (ns)") for x in pr]
       for i, k in enumerate(R["kruskal"])], [2.4, 1.2, 0.9] + [1.2] * len(pr))
note("Ghi chú: mọi kiểm định Kruskal-Wallis có p < .001. r là hệ số rank-biserial của kiểm định Mann-Whitney từng cặp (hiệu chỉnh Bonferroni); "
     "ns = không có ý nghĩa thống kê (p > .05). |r| ≥ 0.5 là hiệu ứng lớn.")
ns_pairs = [(FVS[r["feature"]], r["pair"]) for r in R["pairwise"] if r["p_bonf"] >= .05]
para("Kiểm định từng cặp cho thấy cấu trúc rất rõ: " + "; ".join(f"**{a}** không khác biệt giữa {b.replace('–', ' và ')}" for a, b in ns_pairs) +
     f". Như vậy {P(1)} học nội dung ngang {P(2)} nhưng thảo luận ít ngang {P(0)}. Đây là bằng chứng định lượng cho hai chiều hành vi độc lập mà PCA chỉ ra.")
figure("f06_boxplots.png", "Phân bố từng biến tương tác theo persona", 16)

h2("3.4. Độ vững của các persona")
table_cap(f"Chất lượng phân cụm của bốn thuật toán (k = {K})")
table(["Thuật toán", "Silhouette ↑", "CH ↑", "DB ↓", "ARI so với mô hình chính", "Cramér's V (Class)", "Kích thước cụm"],
      [[a["algorithm"], f(a["silhouette"], 3), f(a["calinski_harabasz"], 1), f(a["davies_bouldin"], 3), f(a["ARI_vs_main"], 3),
        f(a["cramers_V_Class"], 3), " / ".join(map(str, a["sizes"]))] for a in R["algorithms"]], [2.2, 1.1, 1, 1, 1.5, 1.3, 1.6], highlight=[0])
table_cap("Mức độ tái lập của từng persona (chỉ số Jaccard)")
table(["Persona"] + repl["cols"] + ["Đánh giá"],
      [[r] + [f"{f(x)} ({jac_label(x)})" for x in repl["values"][i]] + [robust(i)] for i, r in enumerate(repl["rows"])],
      [2.4, 1.3, 1.3, 1.4, 1.6, 1.2])
note("Ghi chú: ba cột đầu là Jaccard lớn nhất giữa persona và một cụm của thuật toán đối chứng; cột bootstrap là Jaccard trung bình qua 100 lần lấy mẫu lại (Hennig, 2007). "
     "Ngưỡng: ≥ 0.75 ổn định, 0.60–0.75 khá, 0.50–0.60 yếu, < 0.50 tan rã.")
allx = [x for i in range(K) for x in cross(i)]
para(f"Cả ba persona được mọi thuật toán đối chứng tái lập (Jaccard {f(min(allx))}–{f(max(allx))}). Mức đồng thuận cao nhất là với K-Means "
     f"(ARI = {f(alg['K-Means']['ARI_vs_main'])}), thấp nhất là với Ward (ARI = {f(alg['Hierarchical (Ward)']['ARI_vs_main'])}). "
     f"Giá trị dự báo đối với kết quả học tập gần như không đổi giữa các thuật toán (Cramér's V = {f(min(a['cramers_V_Class'] for a in R['algorithms']))}–"
     f"{f(max(a['cramers_V_Class'] for a in R['algorithms']))}). {P(0)} vững nhất; {P(1)} kém vững nhất vì nằm ở vùng chuyển tiếp giữa hai persona còn lại.")
figure("f07_algorithm_comparison.png", "Kết quả phân cụm của bốn thuật toán trên không gian PCA (★ = medoid)", 16)
figure("f08_ward_dendrogram.png", f"Dendrogram phân cụm Hierarchical (Ward), đường cắt tại k = {K}", 15)

sens = R["sensitivity"]
table_cap("Độ nhạy theo cách tiền xử lý dữ liệu")
table(["Tiền xử lý", "Silhouette", "ARI so với chính", "% SV giữ nguyên persona"] + [f"Jaccard {P(i)}" for i in range(K)] + ["Cramér's V (Class)"],
      [[s["preprocessing"], f(s["silhouette_own"], 3), f(s["ARI_vs_main"], 3), pct(s["agreement"] * 100)] + [f(s[f"J_{P(i)}"]) for i in range(K)] +
       [f(s["cramers_V_Class"], 3)] for s in sens], [2.6, 1, 1.1, 1.3] + [1] * K + [1.2], highlight=[0])
alt = sens[1:]
para(f"Khi thay đổi cách tiền xử lý, **{pct(min(s['agreement'] for s in alt) * 100, 0)}–{pct(max(s['agreement'] for s in alt) * 100, 0)} sinh viên giữ nguyên persona**, "
     f"ARI = {f(min(s['ARI_vs_main'] for s in alt))}–{f(max(s['ARI_vs_main'] for s in alt))}. Mọi persona đều được tái lập (Jaccard ≥ "
     f"{f(min(s[f'J_{P(i)}'] for s in alt for i in range(K)))}), và liên hệ với kết quả học tập giữ nguyên hoặc mạnh hơn (V = "
     f"{f(min(s['cramers_V_Class'] for s in alt))}–{f(max(s['cramers_V_Class'] for s in alt))}). Biến đổi log làm thay đổi nhiều nhất, "
     f"vì nó kéo giãn vùng giá trị thấp, nơi phần lớn sinh viên {P(0)} tập trung.")
lofo = R["lofo"]
table_cap("Kiểm định bỏ lần lượt từng biến (leave-one-feature-out)")
table(["Biến bị loại", "Silhouette", "ARI so với chính", "% SV giữ nguyên persona"] + [f"Jaccard {P(i)}" for i in range(K)] + ["Cramér's V (Class)"],
      [[FVS[r["dropped"]], f(r["silhouette"], 3), f(r["ARI_vs_main"], 3), pct(r["agreement"] * 100)] + [f(r[f"J_{P(i)}"]) for i in range(K)] +
       [f(r["cramers_V_Class"], 3)] for r in lofo], [2.4, 1, 1.1, 1.3] + [1] * K + [1.2])
worst = min(lofo, key=lambda r: r["ARI_vs_main"]); keep_ = [r for r in lofo if r is not worst]
para(f"Khi bỏ đi một trong ba biến giơ tay, tài nguyên hoặc thông báo, {pct(min(r['agreement'] for r in keep_) * 100, 0)}–{pct(max(r['agreement'] for r in keep_) * 100, 0)} "
     f"sinh viên vẫn giữ nguyên persona. Nghĩa là không persona nào phụ thuộc vào một chỉ số đơn lẻ trong nhóm biến \"tiêu thụ/tham gia lớp học\". "
     f"Bỏ **{FVS[worst['dropped']]}** gây thay đổi lớn nhất (ARI = {f(worst['ARI_vs_main'])}). Khi đó Jaccard của {P(1)} và {P(2)} giảm xuống "
     f"{f(worst['J_P2'])} và {f(worst['J_P3'])}, vì Thảo luận chính là chiều phân tách hai persona này. Kết quả xác nhận vai trò không thể thay thế "
     f"của chỉ số thảo luận trong mô hình.")
sm = R["semester"]
table_cap("Tái lập persona theo học kỳ")
table(["Học kỳ", "n", "Phân cụm độc lập: % trùng với mô hình chính (ARI)", "Gán chéo bằng medoid của học kỳ kia: % trùng (ARI)", "Kích thước P1 / P2 / P3"],
      [[lv_, sm[s_]["n"], f"{pct(sm[s_]['agreement_within'] * 100)} ({f(sm[s_]['ARI_within'])})",
        f"{pct(sm[s_]['agreement_cross_from_' + o_] * 100)} ({f(sm[s_]['ARI_cross_from_' + o_])})", " / ".join(map(str, sm[s_]["sizes"]))]
       for s_, o_, lv_ in [("F", "S", "Học kỳ 1 (F)"), ("S", "F", "Học kỳ 2 (S)")]], [1.6, 0.7, 2.6, 2.6, 1.8])
para(f"Khi phân cụm **độc lập** trong từng học kỳ, cấu trúc ba persona vẫn xuất hiện, với {pct(min(sm[s]['agreement_within'] for s in sm) * 100, 0)}–"
     f"{pct(max(sm[s]['agreement_within'] for s in sm) * 100, 0)} sinh viên trùng persona với mô hình chính. Khi gán sinh viên của học kỳ này bằng medoid "
     f"của học kỳ kia, mức trùng khớp đạt {pct(min(sm[s]['agreement_cross_from_' + o] for s, o in [('F', 'S'), ('S', 'F')]) * 100, 0)}–"
     f"{pct(max(sm[s]['agreement_cross_from_' + o] for s, o in [('F', 'S'), ('S', 'F')]) * 100, 0)}. Đây là bằng chứng persona **có thể khái quát cho một nhóm "
     f"sinh viên mới**, đúng với cách RQ3 sẽ dùng medoid để gán persona. Khác biệt chính giữa hai học kỳ nằm ở tỷ lệ {P(2)} "
     f"({sm['F']['sizes'][2]} so với {sm['S']['sizes'][2]} sinh viên), phù hợp với liên hệ Persona × Học kỳ ở Bảng {tab_no[0] + 2}.")

mg = R["margin"]
para(f"**Độ tin cậy gán persona:** margin trung bình = {f(mg['mean'])}. Có {pct(mg['share_below_0_2'] * 100)} sinh viên có margin < 0.20, tức nằm gần ranh giới hai persona; "
     f"tỷ lệ này cao nhất ở {P(int(max(range(K), key=lambda c: mg['by_cluster'][c])))} ({pct(max(mg['by_cluster']) * 100)}). "
     f"Trên Dashboard, các sinh viên này nên được hiển thị là \"persona chưa rõ\" và chuyển cho giảng viên xem xét, thay vì gán lộ trình tự động.")

h2("3.5. Persona phụ \"Học đối phó\"")
sp_ = S["by_persona"]; host = S["host"]
para(f"Luật ngưỡng **Thảo luận ≥ {f(S['thr_disc'], 1)} VÀ Truy cập tài nguyên ≤ {f(S['thr_res'], 1)}** gắn cờ **{S['n']} sinh viên ({pct(S['pct'])})**. "
     f"Phân bố theo persona: " + ", ".join(f"{sp_[i]} ở {P(i)}" for i in range(K) if sp_[i]) +
     f". Hồ sơ trung bình của nhóm: thảo luận {f(S['mean']['Discussion'], 0)}, trong khi tài nguyên {f(S['mean']['VisITedResources'], 0)}, "
     f"giơ tay {f(S['mean']['raisedhands'], 0)}, thông báo {f(S['mean']['AnnouncementsView'], 0)}.")
table_cap(f"So sánh persona phụ với phần còn lại của {PN(host)}")
table(["Nhóm", "n", "% L", "% M", "% H"], [
    ["Persona phụ \"Học đối phó\"", S["n"]] + [pct(x) for x in S["class_pct"]],
    [f"{PN(host)} – không mang cờ", S["host_rest_n"]] + [pct(x) for x in S["host_rest_class_pct"]]], [3.4, 0.8, 1, 1, 1])
tv = S["test_vs_host"]
para(f"Trong nội bộ {P(host)}, phân bố kết quả học tập của nhóm mang cờ **không khác biệt có ý nghĩa** so với phần còn lại "
     f"(χ²({tv['dof']}) = {f(tv['chi2'])}, p = {f(tv['p'], 3)}, V = {f(tv['V'])}). Nói cách khác, việc thảo luận nhiều mà không đọc học liệu "
     f"**không mang lại lợi thế kết quả** so với sinh viên thụ động hoàn toàn. Điều này phù hợp với giả thuyết học bề mặt (Biggs và cộng sự, 2001): "
     f"tham gia xã hội không gắn với nội dung không tạo ra hiện diện nhận thức. Tuy nhiên, nhóm quá nhỏ (n = {S['n']}) để kết luận chắc chắn. "
     f"Vì vậy persona phụ được dùng như **cờ theo dõi bổ sung** trên Dashboard, không phải một nhóm can thiệp độc lập.")

h2("3.6. Kiểm định hậu nghiệm với các biến không tham gia phân cụm")
vn = {"Class": "Kết quả học tập (Class)", "StudentAbsenceDays": "Số ngày nghỉ học", "gender": "Giới tính", "NationalITy": "Quốc tịch (gộp nhóm < 20)",
      "StageID": "Cấp học", "Semester": "Học kỳ", "Topic": "Môn học (Topic)"}
table_cap("Kiểm định Chi-square: Persona × biến bên ngoài")
table(["Biến", "χ²", "df", "p", "Cramér's V", "% ô kỳ vọng < 5"],
      [[vn[r["variable"]], f(r["chi2"], 1), r["dof"], pv(r["p"]), f(r["cramers_V"], 3), f(r["pct_expected_lt5"], 0)] for r in R["posthoc"]],
      [2.8, 1, 0.7, 1, 1.1, 1.4])
table_cap("Phân bố kết quả học tập theo persona (% theo hàng; phần dư chuẩn hóa trong ngoặc)")
table(["Persona", "L (thấp)", "M (trung bình)", "H (cao)"],
      [[PN(i)] + [f"{f(R['class_pct'][i][j], 1)}% ({sgn(R['class_resid'][i][j])})" for j in range(3)] for i in range(K)], [2.6, 1.5, 1.5, 1.5])
note("Ghi chú: |phần dư chuẩn hóa| > 1.96 cho biết ô có tần số khác biệt có ý nghĩa so với kỳ vọng (α = .05).")
figure("f09_persona_vs_class.png", "Phân bố kết quả học tập (Class) theo persona và persona phụ", 13)
para(f"Persona liên hệ mạnh với kết quả học tập (V = {f(ph['Class']['cramers_V'])}) và số ngày nghỉ học (V = {f(ph['StudentAbsenceDays']['cramers_V'])}). "
     f"Điều này xác nhận **giá trị tiêu chí** của các persona dù chúng được xây dựng thuần túy từ hành vi. {P(2)} gần như không có sinh viên nhóm L "
     f"({pct(R['class_pct'][2][0])}), trong khi {P(0)} có {pct(R['class_pct'][0][0])} thuộc nhóm L. "
     f"{P(1)} chủ yếu đạt mức M ({pct(R['class_pct'][1][1])}), ít đạt H hơn {P(2)} ({pct(R['class_pct'][1][2])} so với {pct(R['class_pct'][2][2])}). "
     f"Đây chính là khoảng cách mà can thiệp \"kích hoạt thảo luận\" hướng tới.")

h2("3.7. Persona theo bối cảnh học tập")
ctx = R["context"]
tp = ctx["Topic"]; big = [(t, n, p) for t, n, p in zip(tp["levels"], tp["n"], tp["pct"]) if n >= 20]
hi_pass = sorted(big, key=lambda x: -x[2][0])[:2]; hi_act = sorted(big, key=lambda x: -x[2][2])[:2]
para(f"Môn học là biến bối cảnh liên hệ mạnh nhất với persona (V = {f(ph['Topic']['cramers_V'])}), mạnh hơn cấp học (V = {f(ph['StageID']['cramers_V'])}) "
     f"và học kỳ (V = {f(ph['Semester']['cramers_V'])}). Trong các môn có từ 20 sinh viên trở lên, tỷ lệ {P(0)} cao nhất ở "
     + " và ".join(f"{t} ({pct(p[0], 0)}, n = {n})" for t, n, p in hi_pass) + f"; tỷ lệ {P(2)} cao nhất ở "
     + " và ".join(f"{t} ({pct(p[2], 0)}, n = {n})" for t, n, p in hi_act) +
     ". Phát hiện này gợi ý rằng **thiết kế học phần** (mức độ yêu cầu thảo luận, lượng học liệu) góp phần định hình persona. "
     "Do đó luật can thiệp ở RQ3 nên cho phép điều chỉnh ngưỡng theo môn học. Lưu ý: một số môn có cỡ mẫu nhỏ, nên tỷ lệ của các môn này kém ổn định.")
figure("f10_persona_by_topic.png", "Phân bố persona theo môn học (% sinh viên của từng môn)", 12)
table_cap("Phân bố persona theo cấp học và học kỳ (% theo hàng)")
lv = {"lowerlevel": "Tiểu học (lowerlevel)", "MiddleSchool": "THCS (MiddleSchool)", "HighSchool": "THPT (HighSchool)", "F": "Học kỳ 1 (F)", "S": "Học kỳ 2 (S)"}
rows = []
for var in ("StageID", "Semester"):
    for lvl_, n, p in zip(ctx[var]["levels"], ctx[var]["n"], ctx[var]["pct"]):
        rows.append([lv[lvl_], n] + [pct(x) for x in p])
table(["Nhóm", "n"] + [PN(i) for i in range(K)], rows, [2.6, 0.8] + [1.6] * K)

h2("3.8. Luật IF-THEN tái tạo persona (cây quyết định)")
imp = T["importances"]
para(f"Cây quyết định độ sâu 3 tái tạo nhãn K-Medoids với **độ chính xác {pct(T['cv_accuracy'] * 100)}** (CV 10-fold; macro-F1 = {f(T['cv_macro_f1'])}; "
     f"Cohen's κ = {f(T['cv_kappa'])}). Vì vậy persona có thể vận hành bằng một bộ luật ngắn, minh bạch với giảng viên. Hai biến quyết định là "
     f"**Truy cập tài nguyên** (tầm quan trọng {f(imp['VisITedResources'])}) và **Thảo luận** ({f(imp['Discussion'])}), đúng hai trục mà PCA đã chỉ ra.")
table_cap("Bộ luật IF-THEN rút gọn từ cây quyết định")
table(["Persona (THEN)", "Điều kiện (IF)", "Số SV khớp luật", "Độ thuần (% đúng persona)"],
      [[PN(m["persona"]), m["cond"], m["n"], pct(m["purity"] * 100)] for m in merged], [2.2, 4.6, 1.3, 1.6], left_cols=(0, 1))
note("Ghi chú: ngưỡng ở thang gốc của dữ liệu xAPI (0–100). Luật áp dụng theo thứ tự từ trên xuống. Độ thuần tính trên toàn bộ mẫu.")
figure("f11_decision_tree.png", "Cây quyết định tái tạo persona từ bốn chỉ số tương tác", 16)

# ================================================================ 4
h1("4. Phác họa các Behavior Personas")
ab, gm = R["absence_above7_pct"], R["gender_pct_male"]
P1_ = PS[0]; P2_ = PS[1]; P3_ = PS[2]
desc = [
    (f"Thấp ở cả bốn chiều: truy cập tài nguyên trung bình {f(mean(0, 'VisITedResources'), 0)} (median {f(P1_['median']['VisITedResources'], 0)}), "
     f"giơ tay {f(mean(0, 'raisedhands'), 0)}, xem thông báo {f(mean(0, 'AnnouncementsView'), 0)}. Thảo luận ({f(mean(0, 'Discussion'), 0)}) là chiều \"đỡ thấp\" nhất, "
     f"cho thấy một bộ phận vẫn giữ kết nối xã hội tối thiểu. Medoid #{P1_['medoid_row']}: "
     + ", ".join(f"{FVS[fe].lower()} {f(P1_['medoid'][fe], 0)}" for fe in FE) + ".",
     "Gắn kết hành vi thấp, dưới cả mức Passive của ICAP; thiếu cả hiện diện nhận thức lẫn hiện diện xã hội (CoI). Đây là nhóm có nguy cơ rút lui khỏi khóa học."),
    (f"Truy cập tài nguyên cao ({f(mean(1, 'VisITedResources'), 0)}), không khác {P(2)}; giơ tay khá ({f(mean(1, 'raisedhands'), 0)}); xem thông báo trung bình "
     f"({f(mean(1, 'AnnouncementsView'), 0)}). Tuy nhiên **thảo luận thấp ({f(mean(1, 'Discussion'), 0)}), không khác {P(0)}**. "
     f"Medoid #{P2_['medoid_row']}: " + ", ".join(f"{FVS[fe].lower()} {f(P2_['medoid'][fe], 0)}" for fe in FE) + ".",
     "Phương thức Passive–Active của ICAP: tiếp nhận và thao tác với nội dung nhưng không đồng kiến tạo. Có hiện diện nhận thức nhưng thiếu hiện diện xã hội (CoI)."),
    (f"Cao ở cả bốn chiều, nổi bật nhất ở Thảo luận ({f(mean(2, 'Discussion'), 0)}) và Xem thông báo ({f(mean(2, 'AnnouncementsView'), 0)}). "
     f"Medoid #{P3_['medoid_row']}: " + ", ".join(f"{FVS[fe].lower()} {f(P3_['medoid'][fe], 0)}" for fe in FE) + ".",
     "Phương thức Interactive của ICAP; hiện diện đầy đủ cả nhận thức và xã hội (CoI). Đây là hồ sơ gắn với học sâu."),
]
for i in range(K):
    h2(f"4.{i + 1}. {P(i)} – {N[i]} (n = {PS[i]['n']}; {pct(PS[i]['pct'])})")
    para(f"**Đặc trưng hành vi:** {desc[i][0]}")
    para(f"**Diễn giải lý thuyết:** {desc[i][1]}")
    para(f"**Đối chiếu hậu nghiệm:** {pct(R['class_pct'][i][0])} nhóm L, {pct(R['class_pct'][i][1])} nhóm M, {pct(R['class_pct'][i][2])} nhóm H; "
         f"{pct(ab[i])} nghỉ học trên 7 ngày. Độ vững qua các thuật toán: {robust(i).lower()} (Jaccard bootstrap {f(ST['jaccard'][i])}).")
h2(f"4.{K + 1}. Persona phụ – Học đối phó (n = {S['n']}; {pct(S['pct'])}; cờ theo dõi)")
para(f"**Đặc trưng hành vi:** thảo luận rất cao ({f(S['mean']['Discussion'], 0)}) trong khi gần như không đọc học liệu ({f(S['mean']['VisITedResources'], 0)}). "
     f"Phần lớn nhóm này nằm trong {P(host)}.")
para("**Diễn giải lý thuyết:** hiện diện xã hội không đi kèm hiện diện nhận thức, phù hợp với mô tả học bề mặt. Đây là diễn giải giả thuyết, vì dữ liệu không đo động cơ.")
para(f"**Đối chiếu hậu nghiệm:** {pct(S['class_pct'][0])} nhóm L; {pct(S['absence_above7'])} nghỉ học trên 7 ngày; không khác biệt về kết quả so với phần còn lại của {P(host)} (p = {f(tv['p'], 2)}).")
table_cap("Bảng tóm tắt các Behavior Personas")
lvl = lambda v: "Cao" if v >= .5 else "Thấp" if v <= -.5 else "TB"
sub_z = {fe: (S["mean"][fe] - R["descriptives"][j]["mean"]) / R["descriptives"][j]["std"] for j, fe in enumerate(FE)}
table(["Persona", "Tỷ lệ", "Giơ tay", "Tài nguyên", "Thông báo", "Thảo luận", "ICAP", "% L / H", "Độ vững"],
      [[PN(i), pct(PS[i]["pct"])] + [lvl(z(i, fe)) for fe in FE] + [["< Passive", "Passive–Active", "Interactive"][i] if K == 3 else "",
        f"{f(R['class_pct'][i][0], 0)} / {f(R['class_pct'][i][2], 0)}", robust(i)] for i in range(K)] +
      [["Phụ: Học đối phó", pct(S["pct"])] + [lvl(sub_z[fe]) for fe in FE] + ["Xã hội, không nội dung",
        f"{f(S['class_pct'][0], 0)} / {f(S['class_pct'][2], 0)}", "Cờ theo dõi"]],
      [2.3, 0.8, 0.8, 0.9, 0.9, 0.9, 1.3, 0.9, 1.1])

# ================================================================ 5
h1("5. Hàm ý can thiệp – đầu vào cho RQ3")
para("Bảng dưới chuyển mỗi persona thành một quy tắc can thiệp sơ bộ. Mỗi quy tắc gồm: điều kiện kích hoạt (lấy từ luật cây quyết định hoặc luật ngưỡng), "
     "hành động sư phạm (căn cứ vào khung ICAP/CoI), kênh hiển thị trên Dashboard và mức ưu tiên. Mọi điều kiện **chỉ dùng biến hành vi**.")
cond = {m["persona"]: m["cond"] for m in merged}
table_cap("Quy tắc can thiệp sơ bộ theo persona")
table(["Persona / Cờ", "Điều kiện kích hoạt", "Hành động sư phạm", "Kênh Dashboard", "Ưu tiên"], [
    [PN(0), cond[0], "Lộ trình tái kết nối: micro-video 5–7 phút, nhiệm vụ nhỏ có phản hồi tức thì, nhắc nhở cá nhân hóa", "SV: lộ trình; Cố vấn: cảnh báo sớm", "Cao"],
    [f"Cờ \"Học đối phó\"", f"Discussion ≥ {f(S['thr_disc'], 0)} VÀ VisITedResources ≤ {f(S['thr_res'], 0)}",
     "Neo thảo luận vào nội dung: mở chủ đề sau khi hoàn thành học liệu, yêu cầu trích dẫn học liệu, quiz ngắn", "SV: điều kiện mở khóa; GV: danh sách theo dõi", "Trung bình"],
    [PN(1), cond[1] if 1 in cond else "", "Kích hoạt tham gia (Active → Interactive): thảo luận có cấu trúc, nhóm 3–4 người, peer-review, vai trò luân phiên",
     "SV: gợi ý hoạt động; GV: tỷ lệ tham gia thảo luận", "Trung bình"],
    [PN(2), cond[2] if 2 in cond else "", "Mở rộng và dẫn dắt: học liệu nâng cao, dự án mở, vai trò peer-mentor/điều phối thảo luận", "SV: lộ trình nâng cao", "Thấp"],
    ["Persona chưa rõ", "margin < 0.20 (gần ranh giới hai persona)", "Không gán lộ trình tự động; giảng viên xem hồ sơ và quyết định", "GV: hàng chờ xem xét", "Trung bình"],
    ["Kiểm toán công bằng", "Định kỳ mỗi học kỳ", "So sánh tỷ lệ kích hoạt từng quy tắc theo giới tính và quốc tịch", "Quản trị hệ thống", "Định kỳ"]],
    [2, 3.2, 4, 2.6, 1.2], left_cols=(0, 1, 2, 3))
note("Ghi chú: ngưỡng cụ thể sẽ được hiệu chỉnh theo môn học ở RQ3 (Mục 3.7). Luồng 2 (cảnh báo rủi ro học thuật từ RQ2) sẽ được kết hợp với các quy tắc này.")

# ================================================================ 6
h1("6. Thảo luận")
h2("6.1. Hai chiều hành vi độc lập")
para(f"Phát hiện quan trọng nhất của RQ1: tương tác LMS **không phải một thang đo đơn chiều**. {P(1)} và {P(2)} truy cập tài nguyên tương đương "
     f"({f(mean(1, 'VisITedResources'), 0)} và {f(mean(2, 'VisITedResources'), 0)}; không khác biệt có ý nghĩa) nhưng khác biệt rất lớn về thảo luận "
     f"({f(mean(1, 'Discussion'), 0)} và {f(mean(2, 'Discussion'), 0)}). Khác biệt này gắn với tỷ lệ đạt loại H ({pct(R['class_pct'][1][2])} so với {pct(R['class_pct'][2][2])}). "
     f"Ngược lại, thảo luận mà không học nội dung (persona phụ) không giúp cải thiện kết quả. Như vậy, khớp với khung CoI, kết quả tốt nhất xuất hiện khi "
     f"**hiện diện nhận thức và hiện diện xã hội cùng có mặt**. Can thiệp hiệu quả cần nhắm vào sự kết hợp này, không chỉ tăng \"lượng\" truy cập.")
h2("6.2. Vì sao chọn K-Medoids với k = 3")
kp = {r["algorithm"]: r for r in R["kplus"]}; kmk = kp["K-Means"]
para(f"Bảng {tab_no[0] + 1} kiểm tra nghiệm k = {K + 1} của ba thuật toán (50 lần bootstrap). GMM và K-Medoids ở k = {K + 1} kém ổn định "
     f"(ARI = {f(kp['GMM']['bootstrap_ARI'])} và {f(kp['K-Medoids']['bootstrap_ARI'])}; Jaccard nhỏ nhất {f(kp['GMM']['min_jaccard'])} và {f(kp['K-Medoids']['min_jaccard'])}). "
     f"K-Means k = {K + 1} ổn định khi lặp lại chính nó (ARI = {f(kmk['bootstrap_ARI'])}). Nó cũng là thuật toán duy nhất tạo ra một cụm \"thảo luận cao – tài nguyên thấp\" "
     f"(n = {kmk['social_cluster_n']}; thảo luận {f(kmk['social_disc'], 0)}, tài nguyên {f(kmk['social_res'], 0)}). Nhưng cụm này **không được GMM, Ward hay K-Medoids tái lập** "
     f"(Jaccard ≤ {f(kmk['social_replication_max'])}). Nói cách khác, nó là sản phẩm của giả định cụm hình cầu trong K-Means hơn là một nhóm thật trong dữ liệu.")
table_cap(f"Kiểm tra nghiệm k = {K + 1}: độ ổn định và cụm thiên thảo luận nhất của từng thuật toán")
table(["Thuật toán (k = " + str(K + 1) + ")", "ARI bootstrap", "Jaccard nhỏ nhất", "Cụm thiên thảo luận nhất: n (thảo luận / tài nguyên)", "Tái lập bởi thuật toán khác (Jaccard tối đa)"],
      [[r["algorithm"], f(r["bootstrap_ARI"], 3), f(r["min_jaccard"]), f"{r['social_cluster_n']} ({f(r['social_disc'], 0)} / {f(r['social_res'], 0)})",
        f(r["social_replication_max"])] for r in R["kplus"]], [2, 1.2, 1.2, 2.8, 2.2])
note("Ghi chú: \"cụm thiên thảo luận nhất\" là cụm có hiệu z(Thảo luận) − z(Tài nguyên) lớn nhất. Ở GMM và K-Medoids, cụm này thực chất là nhóm thụ động (thảo luận vẫn thấp).")
para("Việc chọn nghiệm 3 cụm ổn định, rồi bổ sung \"Học đối phó\" như một luật tường minh, giúp tách hai câu hỏi khác nhau: "
     f"(i) dữ liệu có những nhóm hành vi nào một cách vững chắc; (ii) những mẫu hành vi nào có ý nghĩa sư phạm cần theo dõi. "
     f"Cách tiếp cận lai \"phân cụm + luật\" này cũng dễ giải thích với giảng viên hơn một nhãn cụm thuần túy.")
h2("6.3. Vai trò của thiết kế học phần")
para(f"Liên hệ khá mạnh giữa persona và môn học (V = {f(ph['Topic']['cramers_V'])}) cho thấy persona không chỉ là đặc điểm của sinh viên mà còn phản ánh thiết kế môn học. "
     "Hệ quả cho Dashboard: cần hiển thị persona **cùng với phân bố persona của lớp/môn**, để giảng viên phân biệt được vấn đề của cá nhân với vấn đề của thiết kế học phần.")
h2("6.4. Công bằng và thiên kiến")
para(f"Loại biến nhân khẩu học khỏi đầu vào **không** làm các persona trung tính về nhân khẩu học. Persona và giới tính có liên hệ ở mức nhỏ (V = {f(ph['gender']['cramers_V'])}): "
     f"tỷ lệ nam ở {P(0)} là {pct(gm[0])}, so với {pct(min(gm[1:]))}–{pct(max(gm[1:]))} ở các persona khác. Persona và quốc tịch cũng có liên hệ "
     f"(V = {f(ph['NationalITy']['cramers_V'])}). Đây là phân bố thực của hành vi trong mẫu. Vì vậy các quy tắc ở RQ3 chỉ dùng hành vi, và Dashboard cần "
     f"kiểm toán định kỳ tỷ lệ kích hoạt can thiệp theo nhóm nhân khẩu học (Bảng {tab_no[0]}).")

h1("7. Hạn chế")
for s in [
    f"Silhouette {f(R['silhouette'], 3)} cho thấy dữ liệu có cấu trúc cụm yếu, gần với một phổ liên tục. Persona nên được hiểu là **nguyên mẫu** (prototype), và {pct(mg['share_below_0_2'] * 100)} sinh viên nằm gần ranh giới.",
    "Các biến xAPI là số đếm tích lũy, không có dấu thời gian, nên chưa mô tả được quỹ đạo hay sự chuyển dịch persona trong học kỳ.",
    f"Mẫu nhỏ (N = {R['n']}) từ một nền tảng LMS tại khu vực Trung Đông. Một số môn học có cỡ mẫu nhỏ.",
    f"Persona phụ \"Học đối phó\" chỉ có {S['n']} sinh viên, nên kiểm định của nhóm này có lực thống kê thấp.",
    "Tên persona và ánh xạ ICAP/CoI là diễn giải dựa trên tần suất hành vi. Dữ liệu không đo chất lượng nhận thức hay động cơ học tập."]:
    bullet(s)

h1("8. Đầu ra chuyển giao cho RQ3")
table_cap("Các tệp đầu ra chuyển giao cho RQ3")
table(["Tệp", "Nội dung", "Cách dùng trong RQ3"], [
    ["rq1_model.json", "Tham số chuẩn hóa, medoid (z và thang gốc), luật cây quyết định, luật persona phụ", "Gán SV mới theo medoid gần nhất hoặc theo luật IF-THEN"],
    ["xapi_persona_assignments.csv", "Persona, cờ Học đối phó, margin, nhãn theo 3 thuật toán đối chứng và theo cây", "Kiểm thử quy tắc; lọc SV có độ tin cậy thấp"],
    ["t10_tree_rules.csv", "Các lá của cây quyết định", "Quy tắc kích hoạt lộ trình"],
    ["t12_persona_by_topic.csv", "Phân bố persona theo môn học", "Hiệu chỉnh ngưỡng theo môn"],
    ["t08_persona_replication.csv", "Độ vững từng persona", "Gán mức độ tin cậy cho từng quy tắc"]], [2.4, 3.4, 3])

h1("Tài liệu tham khảo")
for s in [
    "Amrieh, E. A., Hamtini, T., & Aljarah, I. (2016). Mining educational data to predict student's academic performance using ensemble methods. International Journal of Database Theory and Application, 9(8), 119–136.",
    "Biggs, J., Kember, D., & Leung, D. Y. P. (2001). The revised two-factor Study Process Questionnaire: R-SPQ-2F. British Journal of Educational Psychology, 71(1), 133–149.",
    "Breiman, L., Friedman, J. H., Olshen, R. A., & Stone, C. J. (1984). Classification and regression trees. Wadsworth.",
    "Chi, M. T. H., & Wylie, R. (2014). The ICAP framework: Linking cognitive engagement to active learning outcomes. Educational Psychologist, 49(4), 219–243.",
    "Fredricks, J. A., Blumenfeld, P. C., & Paris, A. H. (2004). School engagement: Potential of the concept, state of the evidence. Review of Educational Research, 74(1), 59–109.",
    "Garrison, D. R., Anderson, T., & Archer, W. (2000). Critical inquiry in a text-based environment: Computer conferencing in higher education. The Internet and Higher Education, 2(2–3), 87–105.",
    "Hennig, C. (2007). Cluster-wise assessment of cluster stability. Computational Statistics & Data Analysis, 52(1), 258–271.",
    "Hubert, L., & Arabie, P. (1985). Comparing partitions. Journal of Classification, 2(1), 193–218.",
    "Kaufman, L., & Rousseeuw, P. J. (1990). Finding groups in data: An introduction to cluster analysis. Wiley.",
    "Rousseeuw, P. J. (1987). Silhouettes: A graphical aid to the interpretation and validation of cluster analysis. Journal of Computational and Applied Mathematics, 20, 53–65."]:
    p = para(s, WD_ALIGN_PARAGRAPH.LEFT, size=11)
    p.paragraph_format.left_indent = Cm(1); p.paragraph_format.first_line_indent = Cm(-1)

hp = sec.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
set_font(hp.add_run("RQ1 – Behavior Personas · xAPI-Edu-Data"), 9, italic=True, color="7F7F7F")
fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER; field(fp, "PAGE")
s_ = OxmlElement("w:updateFields"); s_.set(qn("w:val"), "true"); doc.settings.element.append(s_)

out = HERE / "RQ1_BehaviorPersonas_BaoCao.docx"
doc.save(out)
sys.stdout.reconfigure(encoding="utf-8")
print("Wrote", out, "| tables:", tab_no[0], "| figures:", fig_no[0])
