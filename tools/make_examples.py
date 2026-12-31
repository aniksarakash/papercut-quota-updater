"""Makes everything in examples/: a quota workbook, a PaperCut user list, six months of history, and the files made from them.

Run:  python tools/make_examples.py      Needs reportlab (requirements-dev.txt).
Every person, username and amount is invented. The files are written by the program's own code, so they look exactly
like real ones.
"""
import json
import os
import random
import shutil
import sys
import tempfile
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import openpyxl
from openpyxl.styles import Font, PatternFill
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import quota_core as core

TARGET = ROOT / "examples"
WORKBOOK = "Monthly Print Quota.xlsx"
FIRST = ("Ada Bruno Celia Dario Elif Fenna Gideon Hana Ivo Juno Kaito Lena Milo Nadia Otto Petra Quincy Rhea Soren Talia "
         "Ugo Vera Wren Xenia Yusuf Zora Alma Boris Cleo Dmitri").split()
LAST = ("Marlowe Okonkwo Lindqvist Castellan Novak Brightwater Ferreira Hollis Ishikawa Jansen Kowalczyk Larkspur Moreau "
        "Nightingale Oakes Pemberton Quill Rosales Sandoval Thackeray Underhill Vasquez Whitlock Yarrow Zielinski").split()
DEPARTMENTS = {"Merchandising": 34, "Commercial": 24, "Production": 18, "Finance": 12, "Quality": 10, "Logistics": 8,
               "Design": 6, "HR": 5, "IT": 3}
AMOUNTS = (50, 50, 50, 80, 100, 100, 150, 200, 200, 250, 300, 400, 500, 600, 750, 1000, 1500, 2500)
MONTHS = (("2026-07", "2026-07-01T09:12:00", .78), ("2026-08", "2026-08-03T10:05:00", .84), ("2026-09", "2026-09-01T09:31:00", .95),
          ("2026-10", "2026-10-01T09:20:00", .88), ("2026-11", "2026-11-02T11:02:00", 1.04), ("2026-12", "2026-12-01T09:08:00", 1))


def people(chance):
    """[department, username, full name, quota], with no two people alike."""
    pairs = [(first, last) for first in FIRST for last in LAST]
    chance.shuffle(pairs)
    return [[department, f"{first}.{last}".lower(), f"{first} {last}", chance.choice(AMOUNTS)]
            for department, size in DEPARTMENTS.items() for first, last in (pairs.pop() for _ in range(size))]


def save_workbook(path, staff):
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Quotas"
    sheet.append(["Department Name", "Username", "Full Name", "Total Balance"])
    for person in staff:
        sheet.append(person)
    for cell in sheet[1]:
        cell.font, cell.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="12294B")
    for column, width in zip("ABCD", (20, 28, 26, 15)):
        sheet.column_dimensions[column].width = width
    for cell in sheet["D"][1:]:
        cell.number_format = "#,##0.00"
    sheet.freeze_panes = "A2"
    book.save(path)


def save_user_list(path, users, when, per_page=38):
    """The same layout as PaperCut's User list report. `users` holds (username, full name, balance, restricted)."""
    page = canvas.Canvas(str(path), pagesize=(842, 595), invariant=1)
    page.setTitle("User list (invented example data)")
    pages = [users[start:start + per_page] for start in range(0, len(users), per_page)]
    columns = ((30, "USERNAME"), (200, "FULL"), (224, "NAME"), (380, "BALANCE"), (470, "RESTRICTED"))
    right = 380 + page.stringWidth("BALANCE", "Helvetica-Bold", 8)
    for number, rows in enumerate(pages, 1):
        page.setFont("Helvetica-Bold", 14)
        page.drawString(30, 560, "User list")
        page.setFont("Helvetica", 8)
        page.drawString(100, 561, "Invented example data. No real people.")
        page.setFillColor(HexColor("#E7ECF5"))
        page.rect(24, 537, 794, 14, stroke=0, fill=1)
        page.setFillColor(HexColor("#1B2A41"))
        page.setFont("Helvetica-Bold", 8)
        for x, text in columns:
            page.drawString(x, 541, text)
        page.setFont("Helvetica", 8)
        for line, (username, name, balance, restricted) in enumerate(rows):
            y = 527 - line * 12
            page.drawString(30, y, username)
            page.drawString(200, y, name)
            page.drawRightString(right, y, f"${balance:,.2f}")
            page.drawString(486, y, "Yes" if restricted else "No")
        if number == len(pages):
            page.drawString(30, 45, "CREATED DATE")
            page.drawString(30, 33, f"{when:%b} {when.day}, {when.year} {when:%I:%M:%S %p}")
        page.drawString(740, 20, f"Page {number} of {len(pages)}")
        page.showPage()
    page.save()


def upload(store, folder, rows, month, when):
    """Do what the window does when a file is created and confirmed, at the given time."""
    earlier, _ = store.uploaded(month)
    core.match_rows(rows, store.choices)
    core.note_changes(rows, earlier)
    quotas, mode, changes = core.balances_of(rows), "everyone", {}
    if earlier:
        new, increased, reduced = core.compare(quotas, earlier)
        mode = core.mode_of(new, increased, reduced)
        changes = {user: earlier[user] for user in increased + reduced}
        quotas = {user: quotas[user] for user in new + increased + reduced}
    name = f"PaperCut_Quota_{month}_{mode}_{datetime.fromisoformat(when):%Y%m%d-%H%M%S}"
    path = folder / "output" / f"{name}.txt"
    core.write_upload_file(path, quotas)
    core.write_report(path.with_name(f"{name}_report.xlsx"), rows, quotas, changes)
    store.add_run(month, mode, path, quotas, None, {row.username: row.full_name for row in rows},
                  {row.username: row.department for row in rows}, changes)
    store.waiting.update(file=path.name, created=when)
    store.resolve(True)
    store.runs[-1]["uploaded"] = when


def main():
    os.environ["USERNAME"] = "it.demo"  # recorded as the person who made each file
    chance = random.Random(2026)
    staff = people(chance)
    for name in ("data", "output"):
        shutil.rmtree(TARGET / name, ignore_errors=True)
    TARGET.mkdir(exist_ok=True)
    store = core.Store(TARGET / "data")

    blank = chance.sample(range(len(staff)), 14)  # people whose username is missing in the workbook
    for index in blank[:12]:
        store.choices[f"|{core.name_key(staff[index][2])}"] = staff[index][1]
    special = [index for index in range(len(staff)) if index not in blank]
    chance.shuffle(special)
    staff[special[0]][3], staff[special[1]][3], staff[special[2]][3] = 12500, 10800, 0
    joined, raised, lowered = special[10:13], special[13:17], special[17:19]
    broken = special[3:9]

    def month_rows(people_now):
        with tempfile.TemporaryDirectory() as folder:
            save_workbook(Path(folder) / "q.xlsx", people_now)
            return core.read_quotas(Path(folder) / "q.xlsx")[1]

    for month, when, factor in MONTHS:
        now = {index: [d, u, n, round(q * factor / 10) * 10] for index, (d, u, n, q) in enumerate(staff)
               if index not in joined and index not in blank[12:] and index not in broken[:2]}
        late = chance.sample([index for index in now if index not in special[:19]], chance.randint(2, 5)) if month != "2026-12" else []
        upload(store, TARGET, month_rows([person for index, person in now.items() if index not in late]), month, when)
        if month != "2026-12":  # during the month, some people join and some need more
            for index in chance.sample([i for i in now if now[i][3]], chance.randint(3, 7)):
                now[index][3] += chance.choice((500, 1000, 1500, 2000))
            upload(store, TARGET, month_rows(list(now.values())), month, when[:8] + f"{chance.randint(12, 24)}T14:26:00")
    store._save("history.json", store.runs)
    store._save("name_choices.json", store.choices)

    # The workbook as it is today: a few changes, and the mistakes that real workbooks have.
    truth = [list(person) for person in staff]
    for index, extra in zip(raised, (200, 500, 100, 1000)):
        staff[index][3] += extra
    for index in lowered:
        staff[index][3] = 50 if staff[index][3] > 50 else 20
    for index in blank:
        staff[index][1] = None
    staff[broken[0]][1] = staff[broken[2]][1]          # one username on two rows
    staff[broken[1]][3] = "ask finance"                # not a number
    staff[broken[3]][1] += "e"                         # a typing mistake
    staff[broken[4]][2] = staff[broken[4]][2].split()[0] + " Example"  # another name than in PaperCut
    save_workbook(TARGET / WORKBOOK, staff)

    listed = [(u, n, Decimal(chance.randint(0, max(int(q), 1))), True) for i, (_, u, n, q) in enumerate(truth) if i != joined[0]]
    listed += [(f"former.user{n:02}", f"Former User {n:02}", Decimal(0), False) for n in range(1, 16)]
    save_user_list(TARGET / "user_list.pdf", sorted(listed), datetime(2026, 12, 29, 9, 15))
    core.write_history(TARGET / "output" / "History export.xlsx", store.runs)

    _, rows = core.read_quotas(TARGET / WORKBOOK)
    core.match_rows(rows, store.choices, core.read_user_list(TARGET / "user_list.pdf"))
    counts = {status: sum(row.status == status for row in rows) for status in (core.READY, core.SAVED, core.NO_USERNAME, core.PROBLEM)}
    print(json.dumps({"rows": len(rows), **counts, "warnings": len(core.username_warnings(rows)), "uploads": len(store.runs)}))


if __name__ == "__main__":
    main()
