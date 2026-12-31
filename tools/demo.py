"""Opens the program with the invented data from examples/. Nothing in this folder is changed.

Run:  python tools/demo.py
"""
import json
import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import quota_app


def prepare(folder):
    """Copy the examples and move the newest month to this one, so that changes during a month can be tried."""
    folder = Path(folder) / "demo"
    shutil.copytree(ROOT / "examples", folder)
    history = folder / "data" / "history.json"
    runs = json.loads(history.read_text(encoding="utf-8"))
    newest = max(run["month"] for run in runs)
    for run in runs:
        if run["month"] == newest:
            run["month"] = f"{date.today():%Y-%m}"
    history.write_text(json.dumps(runs), encoding="utf-8")
    workbook = next(folder.glob("*.xlsx"))
    (folder / "data" / "settings.json").write_text(json.dumps({"excel": str(workbook)}), encoding="utf-8")
    return folder


def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        quota_app.App(prepare(folder)).mainloop()


if __name__ == "__main__":
    main()
