"""Hostile and damaged input. Run with:  python -m unittest discover tests"""
import json
import random
import sys
import tempfile
import time
import unittest
import zipfile
from decimal import Decimal
from pathlib import Path

import openpyxl
from openpyxl.styles import Font

sys.path.insert(0, str(Path(__file__).parents[1]))
import quota_core as core

HEAD = ["Department", "Username", "Full Name", "Total Balance"]


class Hostile(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        self.start = time.perf_counter()

    def tearDown(self):
        self.assertLess(time.perf_counter() - self.start, 20, "took too long")

    def excel(self, *rows, change=None):
        book = openpyxl.Workbook()
        for row in (HEAD, *rows):
            book.active.append(row)
        if change:
            change(book.active)
        book.save(self.dir / "q.xlsx")
        return self.dir / "q.xlsx"

    def with_entities(self, entities, text):
        """An Excel file whose sheet defines XML entities and uses one as the username."""
        source, target, part = self.excel(["IT", "ann", "Ann", 5]), self.dir / "bad.xlsx", "xl/worksheets/sheet1.xml"
        with zipfile.ZipFile(source) as old, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as new:
            for entry in old.namelist():
                content = old.read(entry).decode()
                if entry == part:
                    self.assertIn("<t>ann</t>", content)
                    start = content.index("<worksheet")
                    content = f"<!DOCTYPE worksheet [{entities}]>" + content[start:].replace("<t>ann</t>", f"<t>{text}</t>")
                new.writestr(entry, content)
        return target


class ExcelFiles(Hostile):
    def test_zip_bomb(self):
        path = self.excel(["IT", "ann", "Ann", 5])
        with zipfile.ZipFile(path, "a", zipfile.ZIP_DEFLATED) as archive:
            with archive.open("xl/media/bomb.bin", "w", force_zip64=True) as part:
                for _ in range(450):
                    part.write(bytes(1_000_000))
        self.assertLess(path.stat().st_size, 2_000_000)
        with self.assertRaises(core.QuotaError):
            core.read_quotas(path)

    def assert_refused_for_entities(self, path):
        with self.assertRaises(core.QuotaError) as caught:
            core.read_quotas(path)
        reasons, error = [], caught.exception
        while error:
            reasons.append(type(error).__name__)
            error = error.__cause__ or error.__context__
        self.assertTrue({"EntitiesForbidden", "ExternalReferenceForbidden"} & set(reasons), reasons)

    def test_xml_entity_bomb(self):
        entities = '<!ENTITY a0 "aaaaaaaaaa">' + "".join(
            f'<!ENTITY a{i} "{f"&a{i - 1};" * 10}">' for i in range(1, 10))
        self.assert_refused_for_entities(self.with_entities(entities, "&a9;"))

    def test_xml_cannot_read_other_files(self):
        secret = self.dir / "secret.txt"
        secret.write_text("TOP-SECRET")
        self.assert_refused_for_entities(self.with_entities(f'<!ENTITY s SYSTEM "{secret.as_uri()}">', "&s;"))

    def test_very_long_sheet(self):
        def far(sheet):
            sheet.cell(1_048_576, 2, "zed")
        with self.assertRaises(core.QuotaError):
            core.read_quotas(self.excel(["IT", "ann", "Ann", 5], change=far))

        def only_formatting(sheet):
            sheet.cell(1_048_576, 2).font = Font(bold=True)
            sheet.merged_cells.add("A2:XFD1048576")
        self.assertEqual(len(core.read_quotas(self.excel(["IT", "ann", "Ann", 5], change=only_formatting))[1]), 1)

    def test_text_cannot_add_lines_or_columns_to_the_upload_file(self):
        names = ["ann\tann\t9999\tN", "ann\r\nadmin\t9999\tN", "ann\x0badmin", "ann\u2028admin", "ann\u202enimda", "a" * 51]
        _, rows = core.read_quotas(self.excel(*([None, name.replace("\x0b", "\n"), "X", 5] for name in names)))
        core.match_rows(rows, {})
        self.assertEqual(core.balances_of(rows), {})
        for name in names:
            with self.assertRaises(core.QuotaError):
                core.write_upload_file(self.dir / "u.txt", {name: Decimal(5)})
        self.assertFalse((self.dir / "u.txt").exists())

    def test_formulas_stay_text_in_reports(self):
        attack = '=HYPERLINK("http://evil.example","x")'
        row = core.Row(2, attack, "=cmd|' /C calc'!A0", attack, Decimal(5))
        core.match_rows([row], {})
        balances = core.balances_of([row])
        core.write_report(self.dir / "r.xlsx", [row], balances)
        store = core.Store(self.dir / "data")
        store.add_run("2027-01", "everyone", "=1+1", balances, None, {row.username: attack}, {row.username: attack})
        store.resolve(uploaded=True)
        core.write_history(self.dir / "h.xlsx", store.runs)
        for name in ("r.xlsx", "h.xlsx"):
            for sheet in openpyxl.load_workbook(self.dir / name):
                for line in sheet.iter_rows():
                    self.assertFalse([cell.coordinate for cell in line if cell.data_type == "f"], (name, sheet.title))

    def test_strange_balances(self):
        for value in ("1e999999", "9" * 400, "Infinity", "-0.01", "0x10", "１２", "5;9", {}, "--5"):
            balance, note = core._read_balance(value)
            self.assertTrue(note or (balance is not None and 0 <= balance < 10 ** 9), value)

    def test_damaged_files(self):
        good, chance = self.excel(*(["IT", f"user{i}", f"User {i}", i] for i in range(30))).read_bytes(), random.Random(7)
        path = self.dir / "fuzz.xlsx"
        for _ in range(150):
            data = bytearray(good)
            for _ in range(chance.choice((1, 5, 40))):
                data[chance.randrange(len(data))] = chance.randrange(256)
            path.write_bytes(data[:chance.randrange(len(data))] if chance.random() < .2 else data)
            try:
                core.read_quotas(path)
            except core.QuotaError:
                pass
        path.unlink()  # a damaged file must not stay locked


class PdfFiles(Hostile):
    def test_not_a_user_list(self):
        for data in (b"", b"%PDF-1.7", b"%PDF-1.7\n1 0 obj<</Type/Catalog/Pages 1 0 R>>endobj trailer<</Root 1 0 R>>", bytes(9999)):
            path = self.dir / "u.pdf"
            path.write_bytes(data)
            with self.assertRaises(core.QuotaError):
                core.read_user_list(path)
            path.unlink()


class SavedData(Hostile):
    def store_with(self, name, content):
        folder = self.dir / "data"
        folder.mkdir(exist_ok=True)
        (folder / name).write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")
        try:
            return core.Store(folder)
        finally:
            (folder / name).unlink()

    def test_edited_or_damaged_files_are_refused(self):
        core.Store(self.dir / "ok").add_run("2027-01", "everyone", "a.txt", {"ann": Decimal(5)})
        run = {**json.loads((self.dir / "ok" / "pending.json").read_text()), "uploaded": "2027-01-01T10:00:00"}
        self.assertEqual(len(self.store_with("history.json", [run]).runs), 1)
        for change in ({"users": {"ann": "NaN"}}, {"users": {"ann": "x"}}, {"users": []}, {"balances": {}}, {"month": "2027-13"},
                       {"month": None}, {"file": 5}, {"mode": "zzz"}, {"created": "yesterday"}, {"names": {"bob": ""}}):
            with self.assertRaises(core.QuotaError, msg=change):
                self.store_with("history.json", [{**run, **change}])
        for name, content in (("history.json", [5]), ("history.json", "{"), ("history.json", {}), ("pending.json", {"a": 1}),
                              ("settings.json", []), ("name_choices.json", "[" * 5000)):
            with self.assertRaises(core.QuotaError, msg=name):
                self.store_with(name, content)

    def test_changed_upload_file_is_noticed(self):
        path = self.dir / "u.txt"
        core.write_upload_file(path, {"ann": Decimal(5)})
        store = core.Store(self.dir / "data")
        store.add_run("2027-01", "everyone", path, {"ann": Decimal(5)})
        self.assertEqual(core.fingerprint(path), store.pending()["sha256"])
        path.write_bytes(path.read_bytes().replace(b"5.00", b"9.00"))
        self.assertNotEqual(core.fingerprint(path), store.pending()["sha256"])


if __name__ == "__main__":
    unittest.main()
