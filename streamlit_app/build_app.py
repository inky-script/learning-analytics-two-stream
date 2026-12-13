"""Sinh app.py (mot tep duy nhat, de dua len Streamlit Cloud / HF Spaces) tu app_template.py + params.json."""
import json, pprint
from pathlib import Path
H = Path(__file__).resolve().parent
P = json.loads((H / "params.json").read_text(encoding="utf-8"))
src = (H / "app_template.py").read_text(encoding="utf-8")
assert src.count("PARAMS = __PARAMS__") == 1
out = src.replace("PARAMS = __PARAMS__", "PARAMS = " + pprint.pformat(P, width=160, sort_dicts=False))
(H / "app.py").write_text(out, encoding="utf-8")
compile(out, "app.py", "exec")
print("Wrote app.py:", len(out.splitlines()), "lines")
