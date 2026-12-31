"""The real windows, with made-up users. They open for a moment.  Run with:  python -m unittest discover tests"""
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import openpyxl

sys.path.insert(0, str(Path(__file__).parents[1]))
import i18n
import quota_app
import quota_core as core
import ui_theme as ui


class Window(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        self.app = quota_app.App(self.dir)
        self.addCleanup(self.close)
        self.errors = []
        self.app.report_callback_exception = lambda kind, error, _: self.errors.append(repr(error))
        self.addCleanup(lambda: self.assertEqual(self.errors, []))

    def close(self):
        self.app.destroy()
        i18n.set_language("en")

    def check(self, **quotas):
        book = openpyxl.Workbook()
        book.active.append(["Department", "Username", "Full Name", "Total Balance"])
        for user, quota in quotas.items():
            book.active.append(["IT", user, user.title(), quota])
        book.save(self.dir / "q.xlsx")
        self.app.checked_files = None
        self.app.excel.set(str(self.dir / "q.xlsx"))
        self.app.warn = lambda: None
        self.app.check()
        while self.app.busy:
            self.app.update()
        self.app.month_box.current(0)
        self.app.pick_month()

    def create(self, *steps):
        """Click Create PaperCut file. Each step gets the window that is open then."""
        waiting, seen = list(steps), []

        def go():
            window = [w for w in self.app.winfo_children() if isinstance(w, quota_app.Dialog)][-1]
            step = waiting.pop(0)
            try:
                seen.append(type(window).__name__)
                step(window)
            except Exception as exc:
                self.errors.append(repr(exc))
                window.destroy()
            if waiting:
                self.app.after(150, go)
        self.app.after(150, go)
        self.app.create()
        return seen

    def upload(self, *steps):
        self.create(*steps, lambda window: window.destroy())
        file = Path(self.app.store.pending()["file"]).read_text(encoding="utf-8").splitlines()
        self.app.resolve(True)
        return [tuple(line.split("\t")[:2]) for line in file]

    def answer(self, window, key):
        """Click Create, then a button in the window that asks about the reductions. Returns the lines it showed."""
        shown = []

        def click():
            asking = [w for w in self.app.winfo_children() if isinstance(w, quota_app.Reduce)][-1]
            shown.extend([str(value) for value in asking.table.item(line, "values")] for line in asking.table.get_children())
            next(b for b in asking.buttons.winfo_children() if b.cget("text") == i18n.t(key)).invoke()
        self.app.after(150, click)
        window.accept()
        return shown

    def test_the_excel_quota_is_the_balance(self):
        self.check(ann=400, bob=200, cy=100, dan=100, fay=70)
        self.upload(lambda w: w.finish(("everyone", w.quotas, {})))
        self.check(ann=200, bob=150, cy=160, dan=100, eve=50, fay=0)

        def change(window):
            self.assertEqual((window.new, window.increased, window.reduced), (["eve"], ["cy"], ["ann", "bob", "fay"]))
            self.assertEqual(window.selection(), {"eve": 50, "cy": 160, "ann": 200, "bob": 150, "fay": 0})
            window.toggle("bob")
            self.assertNotIn("bob", window.selection())
            shown = [["400.00", "-200.00", "200.00"], ["70.00", "-70.00", "0.00"]]
            self.assertEqual(self.answer(window, "reduce.no"), shown)
            self.assertTrue(window.winfo_exists() and window.result is None)  # nothing was created
            self.assertEqual(self.answer(window, "reduce.yes"), shown)
        self.assertEqual(self.upload(change), [("eve", "50.00"), ("cy", "160.00"), ("ann", "200.00"), ("fay", "0.00")])

        def only_bob_is_left(window):
            self.assertEqual((window.new, window.increased, window.reduced), ([], [], ["bob"]))
            window.toggle("bob")
            self.assertTrue(window.update_button.instate(["disabled"]))
            window.toggle("bob")
            self.answer(window, "reduce.yes")
        self.assertEqual(self.upload(only_bob_is_left), [("bob", "150.00")])
        runs = self.app.store.runs
        self.assertEqual([run["mode"] for run in runs], ["everyone", "mixed", "reduced"])
        self.assertEqual([core.reduced_in(run) for run in runs], [[], ["ann", "fay"], ["bob"]])
        report, = (self.dir / "output").glob("*mixed*.xlsx")
        self.assertEqual(openpyxl.load_workbook(report).worksheets[0]["I2"].value, "Lowered from 400.00. Balance set to 200.00.")

        def look(history):
            self.assertEqual([history.table.set(line, "reduced") for line in history.table.get_children()], ["1", "2", ""])
            history.search.set("ann")
            self.assertEqual([[str(v) for v in history.table.item(line, "values")[3:]] for line in history.table.get_children()],
                             [["200.00", "-200.00", "200.00"], ["400.00", "", "400.00"]])
            history.destroy()
        self.app.after(150, lambda: look([w for w in self.app.winfo_children() if isinstance(w, quota_app.History)][-1]))
        quota_app.History(self.app)
        self.create(lambda window: (self.assertEqual(window.ticked, {}), window.destroy()))

    def test_both_languages_show_the_reduction(self):
        self.check(ann=400)
        self.upload(lambda w: w.finish(("everyone", w.quotas, {})))
        self.check(ann=300)
        for code in i18n.LANGUAGES:
            self.app.change_language(code)
            self.create(lambda window: (self.assertEqual(window.table.heading("set", "text"), i18n.t("boost.set")),
                                        window.destroy()))

    def test_closed_widgets_leave_no_timer_behind(self):
        """Tk may give the name of such a timer to another function, which then fails without its event."""
        def lost():
            call = self.app.tk.call
            names = [str(self.app.tk.splitlist(call("after", "info", timer))[0])
                     for timer in self.app.tk.splitlist(call("after", "info"))]
            return [name for name in names if not call("info", "commands", name)]
        for _ in range(5):
            box = quota_app.tk.Toplevel(self.app)
            label = quota_app.tk.Label(box, text="x")
            label.pack()
            tip = ui.Tooltip(self.app.theme, label, "text")
            tip.show(label, "text")
            tip.hide()
            tip.wait(SimpleNamespace(widget=label, type="7"))
            chart = quota_app.ui_charts.Columns(box, self.app.theme, [("a", "#123456")])
            chart.resized(None)
            progress = ui.Progress(box, self.app.theme)
            progress.start()
            ui.fade_in(box)
            self.app.toast.show("one")
            self.app.toast.show("two")
            box.destroy()
            self.assertEqual(lost(), [])


if __name__ == "__main__":
    unittest.main()
