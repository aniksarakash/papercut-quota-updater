"""Makes the pictures in docs/images/: screenshots, charts, the banner and the walkthrough. All from examples/.

Run:  python tools/make_readme_images.py [screens] [charts] [banner]      Needs Pillow and Microsoft Edge.
The windows open for about a minute. Other windows do not matter.
"""
import ctypes
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageFont

import demo
from make_guide import EDGE, ROOT, app_module, picture, picture_of, ui

core = app_module.core
IMAGES = ROOT / "docs" / "images"
SHOWN_PATH = r"D:\IT\Monthly Print Quota.xlsx"


# ---------------------------------------------------------------- Screenshots

def screens():
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    ui.Tooltip.DELAY = 10 ** 8
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        app = app_module.App(demo.prepare(folder))
        app.toast.show = lambda *_: None
        workbook = app.excel.get()
        app.geometry(f"{app.px(1180)}x{app.px(720)}+30+20")

        def spin(seconds):
            end = time.time() + seconds
            while time.time() < end:
                app.update()
                time.sleep(.01)

        def grab(name, window):
            window.lift()
            spin(.8)
            picture_of(window).save(IMAGES / f"{name}.png", optimize=True)

        def dialog(action, then):
            app.after(600, lambda: then([w for w in app.winfo_children() if isinstance(w, app_module.Dialog)][-1]))
            action()

        def close_after(name):
            return lambda window: (grab(name, window), window.destroy())

        app.excel.set(SHOWN_PATH)
        grab("start", app)
        app.excel.set(workbook)
        warn, app.warn = app.warn, lambda: None
        app.check()
        while app.busy:
            app.update()
        app.month_box.current(0)
        app.pick_month()
        spin(.7)
        app.excel.set(SHOWN_PATH)
        app.set_view("all")
        grab("review", app)
        app.set_view("attention")
        grab("attention", app)
        dialog(warn, close_after("warnings"))

        app.excel.set(workbook)

        def repeat(window):
            grab("changes", window)

            def lower():
                question = [w for w in app.winfo_children() if isinstance(w, app_module.Reduce)][-1]
                grab("lower", question)
                question.destroy()
            app.after(600, lower)
            window.accept()
            window.destroy()
        dialog(app.create, repeat)
        dialog(lambda: app_module.History(app), close_after("history"))
        dialog(lambda: app_module.Charts(app), close_after("charts"))
        app.excel.set(SHOWN_PATH)
        app.change_language("bn")
        app.toast.show = lambda *_: None
        app.set_view("all")
        grab("review-bangla", app)
        app.destroy()
    walkthrough()


def walkthrough():
    """A small animation: the four steps, with each question on top of the main window."""
    steps = (("start", None, "1  Choose the Excel file and the month"), ("review", None, "2  Every row is checked"),
             ("attention", "warnings", "2  Anything uncertain is shown, never guessed"),
             ("review", "changes", "3  Only new people and changed quotas go in"),
             ("review", "lower", "3  Lowering a balance needs a second yes"), ("review", "history", "4  Upload, confirm, and it is on record"))
    font, frames = ImageFont.truetype("seguisb.ttf", 26), []
    for back, front, caption in steps:
        base = Image.open(IMAGES / f"{back}.png").convert("RGB")
        if front:
            top = Image.open(IMAGES / f"{front}.png").convert("RGB")
            top.thumbnail((base.width * 9 // 10, base.height * 9 // 10))
            base = Image.blend(base, Image.new("RGB", base.size, "#12294B"), .5)
            base.paste(top, ((base.width - top.width) // 2, (base.height - top.height) // 2))
        width = 1000
        base = base.resize((width, base.height * width // base.width), Image.LANCZOS)
        frame = Image.new("RGB", (width, base.height + 56), "#0B7A4B")
        frame.paste(base, (0, 56))
        ImageDraw.Draw(frame).text((22, 9), caption, "#FFFFFF", font)
        frames.append(frame.quantize(128, dither=Image.Dither.NONE))
    frames[0].save(IMAGES / "walkthrough.gif", save_all=True, append_images=frames[1:], duration=2600, loop=0, optimize=True)


# ---------------------------------------------------------------- Charts

LOOKS = {"light": {"surface": "#ffffff", "text": "#1B2A41", "muted": "#55657E", "line": "#E3E8F0", "series": ("#1F5FD0", "#16A66A", "#C77700"), "bad": "#C0322B"},
         "dark": {"surface": "#0d1117", "text": "#E6EDF3", "muted": "#9DA7B3", "line": "#262C36", "series": ("#3987e5", "#199e70", "#c98500"), "bad": "#e66767"}}


def svg(name, mode, height, title, note, body):
    look = LOOKS[mode]
    (IMAGES / f"{name}-{mode}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 {height}" width="860" height="{height}" role="img" '
        f'aria-label="{escape(title)}" font-family="\'Segoe UI\',-apple-system,Helvetica,Arial,sans-serif">'
        f'<rect x=".5" y=".5" width="859" height="{height - 1}" rx="10" fill="{look["surface"]}" stroke="{look["line"]}"/>'
        f'<text x="28" y="38" font-size="18" font-weight="600" fill="{look["text"]}">{escape(title)}</text>'
        f'<text x="28" y="60" font-size="13" fill="{look["muted"]}">{escape(note)}</text>{body}</svg>\n', encoding="utf-8", newline="\n")


def text(x, y, value, colour, size=13, anchor="start", weight=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{colour}">{escape(str(value))}</text>'


def column(x, top, width, bottom, colour, end):
    """A column segment, rounded only at the top of the stack."""
    r = min(4, bottom - top) if end else 0
    return (f'<path fill="{colour}" d="M{x} {bottom:.1f}V{top + r:.1f}q0 {-r:.1f} {r:.1f} {-r:.1f}H{x + width - r:.1f}'
            f'q{r:.1f} 0 {r:.1f} {r:.1f}V{bottom:.1f}z"/>')


def legend(entries, x, y, look):
    out = ""
    for colour, label in entries:
        out += f'<rect x="{x}" y="{y - 10}" width="12" height="12" rx="3" fill="{colour}"/>' + text(x + 18, y, label, look["text"])
        x += 40 + len(label) * 7
    return out


def charts():
    app_module.i18n.set_language("en")
    runs = json.loads((ROOT / "examples" / "data" / "history.json").read_text(encoding="utf-8"))
    months, newest = core.by_month(runs), max(run["month"] for run in runs)
    departments = core.by_department(core.quotas_of_month(runs, newest))
    _, rows = core.read_quotas(next((ROOT / "examples").glob("*.xlsx")))
    core.match_rows(rows, json.loads((ROOT / "examples" / "data" / "name_choices.json").read_text(encoding="utf-8")))
    for mode, look in LOOKS.items():
        # 1. Balance uploaded each month
        highest = float(max(map(sum, months.values())))
        step = app_module.ui_charts.nice_step(highest)
        top, base = 122, 330
        scale = (base - top) / (step * -(-highest // step))
        body, value = legend(zip(look["series"], ("First upload of the month", "People added later", "Extra during the month")), 28, 90, look), 0
        while value <= highest + step - 1:
            y = base - value * scale
            body += f'<path d="M84 {y:.1f}H832" stroke="{look["line"]}"/>' + text(76, y + 4, app_module.ui_charts.short(value), look["muted"], 12, "end")
            value += step
        for index, (month, parts) in enumerate(months.items()):
            x, bottom = 84 + 748 * (index + .5) / len(months) - 12, base
            shown = [(float(part), colour) for part, colour in zip(parts, look["series"]) if part]
            for number, (part, colour) in enumerate(shown):
                height = max(part * scale, 3)
                body += column(x, bottom - height, 24, bottom, colour, number == len(shown) - 1)
                bottom -= height + 2
            body += text(x + 12, bottom - 6, f"{sum(parts):,.0f}", look["text"], 13, "middle", 600)
            body += text(x + 12, base + 22, app_module.month_label(month), look["muted"], 12, "middle")
        svg("chart-months", mode, 372, "Balance uploaded each month", "Example data. A changed quota counts only the increase.", body)

        # 2. Quota by department
        widest, body = float(departments[0][1]), ""
        for index, (name, total, people) in enumerate(departments):
            y, width = 84 + index * 34, float(total) / widest * 500
            body += text(200, y + 13, core.department_label(name), look["text"], 13, "end")
            body += f'<path fill="{look["series"][0]}" d="M212 {y}h{width - 4:.1f}q4 0 4 4v10q0 4 -4 4H212z"/>'
            body += text(222 + width, y + 13, f"{total:,.0f}", look["text"], 13, weight=600)
        svg("chart-departments", mode, 100 + len(departments) * 34, "Quota by department", f"Example data, {app_module.month_label(newest)}.", body)

        # 3. What happened to every row
        colours = {core.READY: look["series"][1], core.SAVED: look["series"][0], core.NO_USERNAME: look["series"][2], core.PROBLEM: look["bad"]}
        x, body = 28, ""
        for index, (status, colour) in enumerate(colours.items()):
            number = sum(row.status == status for row in rows)
            width = number / len(rows) * (804 - 6)
            body += f'<rect x="{x:.1f}" y="84" width="{width:.1f}" height="28" rx="4" fill="{colour}"/>'
            x += width + 2
            left = 28 + index * 201
            body += f'<rect x="{left}" y="134" width="12" height="12" rx="3" fill="{colour}"/>' + text(left + 18, 145, status, look["text"])
            body += text(left + 18, 172, number, look["text"], 22, weight=600)
            body += text(left + 18, 190, "in the file" if status in core.INCLUDED else "left out, with a reason", look["muted"], 12)
        svg("chart-rows", mode, 210, f"All {len(rows)} rows are accounted for", "The example workbook after one check. Nothing is dropped silently.", body)


# ---------------------------------------------------------------- Banner

def banner():
    page = f"""<!DOCTYPE html><meta charset="utf-8"><style>* {{ margin: 0; box-sizing: border-box }}
body {{ width: 1280px; height: 520px; overflow: hidden; color: #fff; font-family: 'Segoe UI'; position: relative;
  background: linear-gradient(120deg, #12294B 0%, #1B3F78 55%, #0B7A4B 100%) }}
.words {{ position: absolute; left: 60px; top: 74px; width: 500px }} .words img {{ width: 76px }}
h1 {{ font-size: 50px; line-height: 1.08; font-weight: 700; margin: 24px 0 16px }} p {{ font-size: 22px; line-height: 1.42; color: #DCE6F7 }}
p.bn {{ font-family: 'Nirmala UI'; font-size: 18px; margin-top: 16px; color: #FFC845 }}
.shot {{ position: absolute; left: 610px; top: 58px; width: 900px; border-radius: 12px; box-shadow: 0 24px 70px rgba(0,0,0,.5) }}
</style><div class="words"><img src="{picture(ui.paint_logo().png(6))}"><h1>PaperCut<br>Quota Updater</h1>
<p>Set every monthly print balance with one upload, straight from your Excel file.</p>
<p class="bn">এক আপলোডেই সবার মাসিক প্রিন্ট ব্যালেন্স সেট করুন</p></div>
<img class="shot" src="{picture((IMAGES / 'review.png').read_bytes())}">"""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        source, target = Path(folder) / "banner.html", Path(folder) / "banner.png"
        source.write_text(page, encoding="utf-8")
        subprocess.run([str(EDGE), "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2", "--window-size=1280,520",
                        f"--user-data-dir={Path(folder) / 'edge'}", f"--screenshot={target}", source.as_uri()],
                       check=True, capture_output=True, timeout=60)
        Image.open(target).convert("RGB").crop((0, 0, 2560, 1040)).save(IMAGES / "banner.png", optimize=True)


if __name__ == "__main__":
    IMAGES.mkdir(parents=True, exist_ok=True)
    for part in (screens, charts, banner):
        if len(sys.argv) == 1 or part.__name__ in sys.argv[1:]:
            part()
