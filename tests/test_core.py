"""Run with:  python -m unittest discover tests      (made-up users only)"""
import re
import string
import sys
import tempfile
import unittest
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import openpyxl
from reportlab.pdfgen import canvas

sys.path.insert(0, str(Path(__file__).parents[1]))
import i18n
import quota_core as core


def row(number, username, name, balance="100"):
    value, problem = core._read_balance(balance)
    return core.Row(number, "", username, name, value, problem)


class Languages(unittest.TestCase):
    def tearDown(self):
        i18n.set_language("en")

    def test_every_text_has_both_languages_with_the_same_values(self):
        def fields(text):
            return {name for _, name, _, _ in string.Formatter().parse(text) if name}
        for key, (english, bangla) in i18n.TEXT.items():
            self.assertTrue(english and bangla, key)
            self.assertEqual(fields(english), fields(bangla), key)

    def test_bangla_lines_in_wide_windows_are_short(self):
        """Tk draws text in pieces of 200 bytes, and a letter that is cut in two looks broken."""
        for key, (_, bangla) in i18n.TEXT.items():
            if key.startswith(("scope.", "reduce.", "warn.")) and not key.endswith(".tip") and key != "scope.first.text":
                for line in bangla.split("\n"):
                    self.assertLess(len(line.encode()), 200, key)

    def test_every_key_used_in_the_code_exists(self):
        root = Path(__file__).parents[1]
        for name in ("quota_core.py", "quota_app.py"):
            code = (root / name).read_text(encoding="utf-8")
            code = re.sub(r"\w+\.json", "", code)
            for key in re.findall(r"""["']((?:err|note|report|msg|scope|pick|done|file|pending|col|view|name|toast|enter|boost|tile|refill|reduce|warn|history|kind|charts|chart)\.[a-z_.]+)["']""", code):
                self.assertIn(key, i18n.TEXT, name)

    def test_notes_and_errors_follow_the_language(self):
        r = row(3, "", "Zed Zulu", -5)
        core.match_rows([r], {})
        error = core.QuotaError("err.xls_locked")
        english = r.notes_text(), str(error)
        i18n.set_language("bn")
        self.assertNotEqual(english[0], r.notes_text())
        self.assertNotEqual(english[1], str(error))
        self.assertIn("-5", r.notes_text())


class Temp(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)


class Usernames(unittest.TestCase):
    def match(self, *rows, choices=None):
        core.match_rows(rows, choices or {})
        return rows

    def test_username_from_excel_is_lower_cased(self):
        r, = self.match(row(3, "Ann.LEE", "Ann Lee"))
        self.assertEqual((r.status, r.username, r.notes), (core.READY, "ann.lee", []))

    def test_blank_username_is_never_guessed(self):
        r, = self.match(row(3, "", "Bob Ray"))
        self.assertEqual((r.status, r.username, r.included), (core.NO_USERNAME, "", False))

    def test_saved_username_ignores_case_and_spacing_of_the_name(self):
        choices = {core.choice_key(row(3, "", "Bob Ray")): "bob2"}
        r, = self.match(row(8, "", " BOB  ray"), choices=choices)
        self.assertEqual((r.status, r.username), (core.SAVED, "bob2"))

    def test_excel_username_wins_over_saved_one(self):
        r, = self.match(row(3, "bob9", "Bob Ray"), choices={"|bobray": "bob2"})
        self.assertEqual(r.username, "bob9")

    def check(self, *rows, confirmed=()):
        people = (("ann.lee", "Ann Lee", 5), ("bob1", "Bob Ray", 7), ("bob2", "Bob Ray", 0), ("cy.fox", "Cyrus Fox", 0))
        users = {u: core.User(u, name, Decimal(b), b > 0) for u, name, b in people}
        core.match_rows(rows, {}, core.UserList(users, datetime(2026, 12, 29)), confirmed)
        return [[key for key, _ in r.notes] for r in rows]

    def test_excel_is_checked_against_papercut(self):
        rows = [row(3, "ann.lee", "Ann Lee"), row(4, "bob1", "Bob Ray"), row(5, "cy.fox", "cy.fox")]
        self.assertEqual(self.check(*rows), [[], [], []])  # two accounts, but the one in use: no warning
        self.assertEqual(core.username_warnings(rows), [])
        self.assertEqual(self.check(row(3, "cy.fox", "Cy Fox")), [["note.name_differs"]])  # PaperCut's name counts
        rows = [row(3, "ann.lee", "Zed Zulu"), row(4, "bob2", "Bob Ray"), row(5, "cy.foxx", "Cyrus Fox")]
        self.assertEqual(self.check(*rows), [["note.name_differs"], ["note.other_account"], ["note.unknown", "note.similar"]])
        self.assertEqual(core.username_warnings(rows), rows)
        self.assertTrue(all(r.included for r in rows))
        confirmed = [core.confirm_key(r) for r in rows]
        self.assertEqual(self.check(*rows, confirmed=confirmed), [[], [], []])  # a new employee, say

    def test_suggestions(self):
        users = core.UserList({u: core.User(u, n, Decimal(b), False) for u, n, b in (
            ("bob2", "Bob Ray", 0), ("bob1", "Bob Ray", 3), ("mar", "Marlon Quill", 0))}, None)
        self.assertEqual([u.username for u in core.suggestions(row(1, "", "Bob Ray"), users)], ["bob1", "bob2"])
        self.assertEqual([u.username for u in core.suggestions(row(1, "", "Marlan Quill"), users)], ["mar"])

    def test_confirmed_rows_are_remembered(self):
        with tempfile.TemporaryDirectory() as folder:
            r = row(3, "ann.lee", "Zed Zulu")
            self.check(r)
            core.Store(folder).confirm([r])
            self.assertEqual(core.Store(folder).confirmed, ["ann.lee|zedzulu"])

    def test_duplicates_are_left_out(self):
        rows = self.match(row(3, "ann.lee", "Ann Lee"), row(9, "", "A Lee", "5"), choices={"|alee": "ann.lee"})
        self.assertEqual([r.status for r in rows], [core.PROBLEM] * 2)
        self.assertEqual(core.balances_of(rows), {})

    def test_unusual_usernames(self):
        rows = self.match(row(3, "ann lee", ""), row(4, "a\tb", ""), row(5, "x" * 51, ""))
        self.assertEqual([r.included for r in rows], [True, False, False])
        self.assertTrue(rows[0].needs_attention)

    def test_balances(self):
        for raw, expected in ((247.77777777777774, "247.78"), (0.125, "0.13"), (0, "0.00"), ("50", "50.00")):
            self.assertEqual(str(core._read_balance(raw)[0]), expected)
        for raw in (None, "", "#REF!", "nan", -1, "1,000", True):
            self.assertIsNone(core._read_balance(raw)[0], raw)
        r, = self.match(row(3, "ann.lee", "Ann Lee", "#REF!"))
        self.assertFalse(r.included)

    def test_zero_and_high_are_flagged_but_included(self):
        rows = self.match(row(3, "ann.lee", "Ann Lee", 0), row(4, "bob1", "Bob Ray", 10000.01))
        self.assertTrue(all(r.included and r.needs_attention for r in rows))


class History(Temp):
    def test_only_confirmed_uploads_count(self):
        store = core.Store(self.dir)
        store.add_run("2027-01", "everyone", "a.txt", {"ann": Decimal("5.00"), "bob": Decimal("7.00")})
        self.assertEqual(store.uploaded("2027-01")[0], {})
        store.resolve(uploaded=True)
        store.add_run("2027-01", "new", "b.txt", {"cy": Decimal("1.00")})
        store.resolve(uploaded=False)

        store = core.Store(self.dir)  # as after a restart
        self.assertEqual([run["file"] for run in store.runs], ["a.txt"])  # the unused file is not in the history
        self.assertIsNone(store.pending())
        now = {"ann": Decimal("5.00"), "bob": Decimal("8.00"), "cy": Decimal("1.00")}
        self.assertEqual(core.compare(now, store.uploaded("2027-01")[0]), (["cy"], ["bob"], []))
        self.assertEqual(core.compare(now, store.uploaded("2027-02")[0]), (list(now), [], []))

    def test_new_joiner_and_boost_are_not_repeated(self):
        store, d = core.Store(self.dir), Decimal
        def upload(quotas):
            store.add_run("2027-01", "everyone", f"{len(store.runs)}.txt", quotas)
            store.resolve(uploaded=True)
        upload({"ann": d(100), "bob": d(200)})
        excel = {"ann": d(150), "bob": d(180), "cy": d(50)}
        self.assertEqual(core.compare(excel, store.uploaded("2027-01")[0]), (["cy"], ["ann"], ["bob"]))
        upload({"ann": d(150), "cy": d(50)})  # the full quota is recorded, not just the increase
        self.assertEqual(core.compare(excel, store.uploaded("2027-01")[0]), ([], [], ["bob"]))
        excel["ann"] = d(200)
        self.assertEqual(core.compare(excel, store.uploaded("2027-01")[0])[1], ["ann"])

    def test_history_search_and_export(self):
        store, d = core.Store(self.dir), Decimal
        store.add_run("2027-01", "everyone", "a.txt", {"ann": d(100), "bob": d(200)}, names={"ann": "Ann Lee"})
        store.resolve(uploaded=True)
        store.add_run("2027-01", "increased", "b.txt", {"ann": d(150)}, {"ann": d(50)}, {"ann": "=1+1"})
        self.assertEqual(len(core.Store(self.dir).runs), 1)  # still waiting, also after a restart
        self.assertEqual(core.Store(self.dir).pending()["file"], "b.txt")
        store.resolve(uploaded=True)
        runs = core.Store(self.dir).runs
        self.assertEqual([core.run_total(run) for run in runs], [300, 50])
        self.assertEqual([user for _, user in core.find_user(runs, "ANN")], ["ann", "ann"])
        self.assertEqual(len(core.find_user(runs, "ann lee")), 1)
        self.assertEqual(core.find_user(runs, " "), [])
        core.write_history(self.dir / "h.xlsx", runs)
        files, users, _ = openpyxl.load_workbook(self.dir / "h.xlsx").worksheets
        self.assertEqual([c.value for c in files["E"]][1:], [300, 50])
        self.assertEqual([[c.value for c in line[2:6]] for line in users.iter_rows(min_row=4)], [["ann", "=1+1", 150, 50]])
        self.assertEqual(users["D4"].data_type, "s")

    def test_figures_for_charts(self):
        store, d = core.Store(self.dir), Decimal
        def upload(month, quotas, balances=None):
            store.add_run(month, "new", str(len(store.runs)), quotas, balances, {}, {"ann": "IT", "bob": "HR"})
            store.resolve(uploaded=True)
        upload("2027-02", {"ann": d(10)})
        upload("2027-01", {"ann": d(100), "bob": d(200)})
        upload("2027-01", {"ann": d(150), "cy": d(6000)}, {"ann": d(50), "cy": d(6000)})
        self.assertEqual(core.by_month(store.runs), {"2027-01": [300, 6000, 50], "2027-02": [10, 0, 0]})
        quotas = core.quotas_of_month(store.runs, "2027-01")
        self.assertEqual(core.by_department(quotas), [("", 6000, 1), ("HR", 200, 1), ("IT", 150, 1)])
        self.assertEqual(core.by_department(quotas, limit=2), [("", 6000, 1), (None, 350, 2)])
        self.assertEqual([q.username for q in core.highest(quotas, 2)], ["cy", "bob"])
        self.assertEqual([number for _, number in core.by_size(quotas)], [0, 2, 0, 0, 1])

    def test_change_is_recorded_once(self):
        store, d = core.Store(self.dir), Decimal
        def upload(mode, quotas, changes=None):
            store.add_run("2027-01", mode, f"{len(store.runs)}.txt", quotas, changes=changes)
            store.resolve(uploaded=True)
        upload("everyone", {"ann": d(400), "bob": d(200)})
        excel = {"ann": d(200), "bob": d(200)}
        self.assertEqual(core.compare(excel, store.uploaded("2027-01")[0]), ([], [], ["ann"]))
        upload("reduced", {"ann": d(200)}, {"ann": d(400)})
        store = core.Store(self.dir)  # as after a restart
        self.assertEqual(core.compare(excel, store.uploaded("2027-01")[0]), ([], [], []))
        self.assertEqual(core.by_month(store.runs), {"2027-01": [600, 0, 0]})  # a reduction adds nothing
        upload("mixed", {"ann": d(150), "bob": d(260), "cy": d(50)}, {"ann": d(200), "bob": d(200)})
        self.assertEqual(core.by_month(store.runs), {"2027-01": [600, 50, 60]})
        upload("everyone", {"ann": d(150), "bob": d(260)})  # a refill does give the full quota again
        self.assertEqual(core.by_month(store.runs), {"2027-01": [600, 50, 470]})

    def test_changes_are_recorded(self):
        store, d = core.Store(self.dir), Decimal
        quotas, changes = {"ann": d(200), "cy": d(160), "eve": d(50)}, {"ann": d(400), "cy": d(100)}
        store.add_run("2027-01", "mixed", "a.txt", quotas, changes=changes)
        store.resolve(uploaded=True)
        run, = core.Store(self.dir).runs
        self.assertEqual((core.reduced_in(run), core.old_quota(run, "ann"), core.old_quota(run, "eve")), (["ann"], 400, None))
        core.write_history(self.dir / "h.xlsx", [run])
        files, users, _ = openpyxl.load_workbook(self.dir / "h.xlsx").worksheets
        self.assertEqual(files["F2"].value, 1)
        self.assertEqual([[c.value for c in line[4:7]] for line in users.iter_rows(min_row=2)],
                         [[200, 200, 400], [160, 160, 100], [50, 50, None]])
        rows = [row(3, "ann", "Ann", 200), row(4, "cy", "Cy", 160), row(5, "eve", "Eve", 50), row(6, "bob", "Bob", 9)]
        core.match_rows(rows, {})
        core.write_report(self.dir / "r.xlsx", rows, quotas, changes)
        self.assertEqual([c.value for c in openpyxl.load_workbook(self.dir / "r.xlsx")["All rows"]["I"]], [
            "Change made", "Lowered from 400.00. Balance set to 200.00.", "Raised from 100.00. Balance set to 160.00.", None, None])

    def test_old_and_edited_change_records(self):
        store = core.Store(self.dir)
        store.add_run("2027-01", "reduced", "a.txt", {"ann": Decimal(3)}, changes={"ann": Decimal(4)})
        store.resolve(uploaded=True)
        good = store.runs[0]
        old = {key: value for key, value in good.items() if key != "changes"}
        from_17 = {**good, "changes": {"ann": {"old": "4", "left": "2", "entered": True}}, "balances": {"ann": "1"}}
        self.assertTrue(core._is_run(good) and core._is_run(old) and core._is_run(from_17))
        self.assertEqual((core.reduced_in(old), core.old_quota(old, "ann"), core.old_quota(from_17, "ann")), ([], None, 4))
        for bad in ([], None, {"bob": {"old": "4"}}, {"ann": {}}, {"ann": {"old": "nan"}}, {"ann": "4"}):
            self.assertFalse(core._is_run({**good, "changes": bad}), bad)

    def test_kinds_of_files(self):
        kinds = {(n, i, r): core.mode_of(n, i, r) for n in (0, 1) for i in (0, 1) for r in (0, 1) if n or i or r}
        self.assertEqual(kinds, {(1, 0, 0): "new", (0, 1, 0): "increased", (1, 1, 0): "new-and-increased",
                                 (0, 0, 1): "reduced", (1, 0, 1): "mixed", (0, 1, 1): "mixed", (1, 1, 1): "mixed"})
        for mode in kinds.values():
            self.assertIn(f"kind.{mode}", i18n.TEXT)

    def test_change_notes(self):
        rows = [row(3, "ann", ""), row(4, "bob", ""), row(5, "cy", ""), row(6, "", "No Name")]
        core.match_rows(rows, {})
        core.note_changes(rows, {"ann": Decimal(100), "bob": Decimal(60)})
        self.assertEqual([r.notes[0][0] if r.notes else None for r in rows],
                         [None, "note.increased", "note.new", "note.no_username"])

    def test_damaged_history_is_not_ignored(self):
        (self.dir / "history.json").write_text("{oops")
        with self.assertRaises(core.QuotaError):
            core.Store(self.dir)


class Files(Temp):
    def test_upload_file_bytes(self):
        path = self.dir / "out" / "x.txt"
        core.write_upload_file(path, {"ann.lee": Decimal("1234.50"), "bob ray": Decimal("0.00")})
        self.assertEqual(path.read_bytes(), b"ann.lee\t1234.50\tY\r\nbob ray\t0.00\tY\r\n")
        with self.assertRaises(core.QuotaError):
            core.write_upload_file(path, {})

    def test_reads_sheet_with_needed_columns(self):
        book = openpyxl.Workbook()
        book.active.append(["Full Name", "B&W Quota"])
        sheet = book.create_sheet("Quota")
        sheet.append(["System Data"])
        sheet.append(["Department Nme", "Username", "Full Name", "Total Balance "])
        sheet.append(["IT", "ann.lee", "Ann Lee", 10])
        sheet.append([None, None, "Bob Ray", 20.5])
        sheet.append(["", "", "", None])
        sheet.append(["HR", "cy.fox", "Cyrus Fox", "=1+1"])  # never calculated by Excel
        sheet.merge_cells("A3:A4")
        book.save(self.dir / "q.xlsx")
        title, rows = core.read_quotas(self.dir / "q.xlsx")
        self.assertEqual(title, "Quota")
        self.assertEqual([(r.number, r.department, r.balance) for r in rows],
                         [(3, "IT", Decimal("10.00")), (4, "IT", Decimal("20.50")), (6, "HR", None)])

    def test_report(self):
        rows = [row(3, "ann.lee", "=1+1"), row(4, "", "Bob Ray")]
        core.match_rows(rows, {})
        core.write_report(self.dir / "r.xlsx", rows, core.balances_of(rows))
        sheet = openpyxl.load_workbook(self.dir / "r.xlsx")["All rows"]
        self.assertEqual([c.value for c in sheet["F"]], ["Balance in upload file", 100, "-"])
        self.assertEqual(sheet["C2"].data_type, "s")


class UserListPdf(Temp):
    def make(self, lines, pages="1", date="Dec 29, 2026 12:33:17 PM"):
        page = canvas.Canvas(str(self.dir / "u.pdf"), pagesize=(842, 595))
        page.setFont("Helvetica", 8)
        for x, text in ((30, "USERNAME"), (150, "FULL"), (175, "NAME"), (300, "BALANCE"), (360, "RESTRICTED")):
            page.drawString(x, 595 - 50, text)
        right = 300 + page.stringWidth("BALANCE")
        for y, username, name, balance, flag in lines:
            page.drawString(30, 595 - y, username)
            for offset, part in name:
                page.drawString(150, 595 - y - offset, part)
            page.drawRightString(right, 595 - y, balance)
            page.drawString(370, 595 - y, flag)
        page.drawString(30, 95, "CREATED DATE")
        page.drawString(30, 83, date)
        page.drawString(700, 35, f"Page 1 of {pages}")
        page.save()
        return self.dir / "u.pdf"

    def test_wrapped_names_negative_and_large_balances(self):
        users = core.read_user_list(self.make([
            (70, "ann.lee", [(0, "Ann Lee")], "$1,234.50", "Yes"),
            (91, "long.one", [(-5, "Very Long"), (6, "Name")], "($9.00)", "No"), (112, "nameless", [], "$0.00", "No")]))
        self.assertEqual(users.created, datetime(2026, 12, 29, 12, 33, 17))
        self.assertEqual([(u.username, u.full_name, str(u.balance), u.restricted) for u in users.users.values()],
                         [("ann.lee", "Ann Lee", "1234.50", True), ("long.one", "Very Long Name", "-9.00", False),
                          ("nameless", "", "0.00", False)])

    def test_bad_lists_are_refused(self):
        good = (70, "ann", [(0, "Ann")], "$1.00", "Yes")
        for lines, pages in (([good], "2"), ([good, (91,) + good[1:]], "1"),
                             ([good, (91, "bob", [], "$1.00", "Maybe")], "1"), ([], "1")):
            with self.assertRaises(core.QuotaError):
                core.read_user_list(self.make(lines, pages))
        path = self.dir / "damaged.pdf"
        path.write_bytes(b"not a pdf")
        with self.assertRaises(core.QuotaError):
            core.read_user_list(path)
        path.unlink()  # must not stay locked


if __name__ == "__main__":
    unittest.main()
