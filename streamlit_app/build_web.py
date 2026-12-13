"""Dong goi dashboard Streamlit thanh trang web tinh (chay bang stlite/Pyodide ngay trong trinh duyet)
de dang len GitHub Pages tu thu muc docs/. Chay: python build_web.py
"""
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "docs"
STLITE = "1.14.0"

OUT.mkdir(exist_ok=True)
shutil.copy(HERE / "app.py", OUT / "app.py")
for extra in ["lop_mau_BBB_2014J.csv"]:          # file mau cho nguoi dung tai ve (neu co)
    if (HERE / extra).exists(): shutil.copy(HERE / extra, OUT / extra)
(OUT / ".nojekyll").write_text("")

(OUT / "index.html").write_text(f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no" />
  <title>Radar cảnh báo sớm – Learning Analytics hai luồng</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@stlite/browser@{STLITE}/build/stlite.css" />
  <style>
    #loading {{ font-family: system-ui, sans-serif; max-width: 640px; margin: 15vh auto; text-align: center; color: #333; }}
    #loading p {{ color: #666; }}
  </style>
</head>
<body>
  <div id="root">
    <div id="loading">
      <h2>Đang khởi động dashboard…</h2>
      <p>Lần đầu mở có thể mất 20–60 giây để tải Python vào trình duyệt. Các lần sau sẽ nhanh hơn.</p>
    </div>
  </div>
  <script type="module">
    import {{ mount }} from "https://cdn.jsdelivr.net/npm/@stlite/browser@{STLITE}/build/stlite.js";
    mount(
      {{
        requirements: ["plotly"],
        entrypoint: "app.py",
        files: {{ "app.py": {{ url: "./app.py" }} }},
      }},
      document.getElementById("root"),
    );
  </script>
</body>
</html>
""", encoding="utf-8")
print("Wrote", OUT)
