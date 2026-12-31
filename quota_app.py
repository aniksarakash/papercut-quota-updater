"""PaperCut Quota Updater: the window. The rules live in quota_core.py, the look in ui_theme.py."""
import ctypes
import os
import sys
import threading
import tkinter as tk
from datetime import date, datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import i18n
import quota_core as core
import ui_charts
import ui_theme as ui
from i18n import count, date_label, month_label, t
from ui_theme import AMBER, BLUE, CARD, GREEN, MUTED, NAVY, PAGE, PURPLE, RED, TEXT, TINT, Tooltip, wrap

OLD_LIST_DAYS = 31
USER_LIST = "user_list.pdf"  # read by itself when it is beside the program
BASE = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent

STATUS_LOOK = {core.READY: ("check", GREEN), core.SAVED: ("check", BLUE), core.NO_USERNAME: ("?", RED),
               core.PROBLEM: ("!", RED)}
VIEWS = {"all": (NAVY, lambda row: True), "saved": (BLUE, lambda row: row.status == core.SAVED),
         "attention": (AMBER, lambda row: row.needs_attention), "out": (RED, lambda row: not row.included)}
COLUMNS = {"row": (48, "e"), "department": (115, "w"), "name": (165, "w"), "user": (155, "w"), "new": (95, "e"),
           "notes": (240, "w")}


def shorten(names, limit=10):
    text = ", ".join(names[:limit])
    return t("more", names=text, n=len(names) - limit) if len(names) > limit else text


class App(tk.Tk):
    def __init__(self, base=BASE):
        super().__init__()
        self.withdraw()
        self.base = Path(base)
        self.store = core.Store(self.base / "data")
        i18n.set_language(self.store.settings.get("language", "en"))
        self.theme = ui.Theme(self, i18n.language())
        self.px, self.fonts = self.theme.px, self.theme.fonts

        self.rows, self.sheet, self.checked_files, self.user_list = [], "", None, None
        self.view, self.month, self.busy, self.finished = "all", None, False, False
        self.excel = tk.StringVar(value=self.store.settings.get("excel", ""))

        width = min(self.px(1240), self.winfo_screenwidth() - self.px(40))
        height = min(self.px(780), self.winfo_screenheight() - self.px(90))
        self.geometry(f"{width}x{height}+{(self.winfo_screenwidth() - width) // 2}+{self.px(10)}")
        self.minsize(self.px(800), self.px(570))
        self.layout_timer = None
        self.build()
        self.bind("<Configure>", self.resized)
        self.attributes("-alpha", 0)
        self.deiconify()
        ui.fade_in(self, 220)

    # ------------------------------------------------------------ building blocks

    def label(self, parent, text="", font="body", colour=TEXT, back=CARD, **options):
        return tk.Label(parent, text=text, font=self.fonts[font], foreground=colour, background=back,
                        justify="left", **options)

    def button(self, parent, key, command, style="Plain", tip=None, **values):
        button = ttk.Button(parent, text=t(key, **values), command=command, style=f"{style}.TButton", cursor="hand2")
        Tooltip(self.theme, button, t(tip or key + ".tip"))
        return button

    # ------------------------------------------------------------ layout

    def build(self):
        """Build everything in the current language. Called again when the language changes."""
        self.title(t("app.title"))
        self.shell = tk.Frame(self, background=PAGE)
        self.shell.place(x=0, y=0)
        self.build_header()
        self.progress = ui.Progress(self.shell, self.theme)
        self.progress.pack(fill="x")
        page = tk.Frame(self.shell, background=PAGE)
        page.pack(fill="both", expand=True, padx=self.px(14), pady=(self.px(10), self.px(12)))
        self.build_files(page)
        self.build_pending(page)
        self.build_stats(page)
        self.build_table(page)
        self.toast = ui.Toast(self.theme, self.shell)
        self.compact = None
        self.update_idletasks()
        self.lay_out()
        self.refresh_pending()
        self.refresh()

    def build_header(self):
        px = self.px
        header = tk.Frame(self.shell, background=NAVY)
        header.pack(fill="x")
        inner = self.header_parts = tk.Frame(header, background=NAVY)
        inner.pack(fill="x", padx=px(16), pady=px(10))
        tk.Label(inner, image=self.theme.logo(40), background=NAVY).pack(side="left", padx=(0, px(12)))
        for code, name in reversed(i18n.LANGUAGES.items()):
            style = "HeaderOn" if code == i18n.language() else "Header"
            button = ttk.Button(inner, text=name, style=f"{style}.TButton", cursor="hand2",
                                command=lambda c=code: self.change_language(c))
            button.pack(side="right", padx=(px(6), 0))
            Tooltip(self.theme, button, t("lang.tip", name=name))
        self.button(inner, "history", lambda: History(self), "Header").pack(side="right", padx=(0, px(10)))
        self.button(inner, "charts", lambda: Charts(self), "Header").pack(side="right", padx=(0, px(6)))
        self.steps = tk.Frame(inner, background=NAVY)
        self.step_labels = []
        for number in range(1, 5):
            label = self.label(self.steps, "  " + t(f"step.{number}"), "small", back=NAVY, compound="left")
            label.pack(side="left", padx=(0, px(14)))
            Tooltip(self.theme, label, t(f"step.{number}.tip"))
            self.step_labels.append(label)
        titles = tk.Frame(inner, background=NAVY)
        titles.pack(side="left")
        self.label(titles, t("app.title"), "title", CARD, NAVY).pack(anchor="w")
        self.subtitle = self.label(titles, t("app.subtitle"), "small", "#B9C9E4", NAVY)
        self.subtitle.pack(anchor="w")

    def build_files(self, page):
        px = self.px
        card = ui.Panel(page, self.theme, padding=(16, 8))
        card.pack(fill="x")
        card.columnconfigure(1, weight=1)
        label = self.label(card, t("file.excel"), "bold")
        label.grid(row=0, column=0, sticky="w", padx=(0, px(12)), pady=px(3))
        self.entry = ttk.Entry(card, textvariable=self.excel, font=self.fonts["body"])
        self.entry.grid(row=0, column=1, sticky="ew")
        self.entry.after_idle(self.entry.xview_moveto, 1)
        Tooltip(self.theme, [label, self.entry], t("file.excel.tip"))
        self.button(card, "file.browse", self.browse).grid(row=0, column=2, padx=(px(10), 0), pady=px(3))

        today = date.today()
        following = date(today.year + today.month // 12, today.month % 12 + 1, 1)
        self.months = [f"{day:%Y-%m}" for day in (today, following)]
        label = self.label(card, t("month"), "bold")
        label.grid(row=1, column=0, sticky="w", pady=px(3))
        line = tk.Frame(card, background=CARD)
        line.grid(row=1, column=1, columnspan=2, sticky="ew", pady=px(3))
        self.month_box = ttk.Combobox(line, values=[month_label(m) for m in self.months], state="readonly", width=20,
                                      font=self.fonts["body"])
        self.month_box.set(month_label(self.month) if self.month else t("month.choose"))
        self.month_box.bind("<<ComboboxSelected>>", self.pick_month)
        self.month_box.pack(side="left")
        Tooltip(self.theme, [label, self.month_box], t("month.tip"))
        self.check_button = self.button(line, "check", self.check, "Blue")
        self.check_button.pack(side="left", padx=px(12))
        self.busy_label = self.label(line, "", "small", MUTED)
        self.busy_label.pack(side="left")

    def build_pending(self, page):
        px = self.px
        self.pending_bar = ui.Panel(page, self.theme, TINT[AMBER], "#F0C766", padding=(14, 8))
        code = f"On{AMBER[1:]}"
        self.button(self.pending_bar, "pending.no", lambda: self.resolve(False), f"{code}.Plain").pack(side="right")
        self.button(self.pending_bar, "pending.yes", lambda: self.resolve(True), f"{code}.Primary").pack(
            side="right", padx=px(8))
        tk.Label(self.pending_bar, image=self.theme.symbol("?", AMBER, 24), background=TINT[AMBER]).pack(
            side="left", padx=(0, px(10)))
        texts = tk.Frame(self.pending_bar, background=TINT[AMBER])
        texts.pack(side="left", fill="x", expand=True)
        wrap(self.label(texts, t("pending.ask"), "bold", "#5C3503", TINT[AMBER], anchor="w")).pack(fill="x")
        self.pending_text = wrap(self.label(texts, "", "small", "#5C3503", TINT[AMBER], anchor="w"))
        self.pending_text.pack(fill="x")

    def build_stats(self, page):
        px = self.px
        self.stats = tk.Frame(page, background=PAGE)
        self.stats.pack(fill="x", pady=px(10))
        self.stat = {}
        for column, (key, colour) in enumerate([(key, look[0]) for key, look in VIEWS.items()] + [("total", GREEN)]):
            card = ui.Panel(self.stats, self.theme, bar=colour, padding=(16, 3))
            card.grid(row=0, column=column, sticky="nsew", padx=(px(8) if column else 0, 0))
            self.stats.columnconfigure(column, weight=4 if key == "total" else 3, uniform="stat")
            number = self.label(card, "0", "number", colour, anchor="w")
            number.pack(fill="x")
            caption = self.label(card, t("total" if key == "total" else f"view.{key}"), "small", MUTED, anchor="w")
            caption.pack(fill="x")
            parts = [card, number, caption]
            self.stat[key] = {"card": card, "number": number, "parts": parts, "colour": colour, "value": 0}
            Tooltip(self.theme, parts, t("total.tip" if key == "total" else f"view.{key}.tip"))
            if key != "total":
                for part in parts:
                    part.configure(cursor="hand2")
                    part.bind("<Button-1>", lambda _, k=key: self.set_view(k), add="+")

    def build_table(self, page):
        px = self.px
        card = ui.Panel(page, self.theme, padding=(12, 10))
        card.pack(fill="both", expand=True)

        top = tk.Frame(card, background=CARD)
        top.pack(fill="x", pady=(0, px(8)))
        self.view_box = ttk.Combobox(top, values=[t(f"view.{key}") for key in VIEWS], state="readonly", width=20,
                                     font=self.fonts["body"])
        self.view_box.bind("<<ComboboxSelected>>", lambda _: self.set_view(list(VIEWS)[self.view_box.current()]))
        self.view_box.pack(side="right")
        show = self.label(top, t("view"), colour=MUTED)
        show.pack(side="right", padx=px(8))
        Tooltip(self.theme, [show, self.view_box], t("view.tip"))
        self.summary = self.label(top, "", "heading", NAVY)
        self.summary.pack(side="left")

        # Packed before the table so the buttons stay visible in a small window.
        bottom = tk.Frame(card, background=CARD)
        bottom.pack(side="bottom", fill="x", pady=(px(10), 0))
        self.create_button = self.button(bottom, "create", self.create, "Primary")
        self.create_button.pack(side="right")
        self.button(bottom, "folder", self.open_folder).pack(side="right", padx=px(8))
        self.enter_button = self.button(bottom, "enter", self.enter_username)
        self.enter_button.pack(side="left")
        self.info = wrap(self.label(bottom, "", "small", MUTED, anchor="w"))

        area = tk.Frame(card, background=CARD)
        area.pack(fill="both", expand=True)
        self.table = ttk.Treeview(area, columns=list(COLUMNS), selectmode="browse", height=4)
        self.table.heading("#0", text=t("col.status"), anchor="w")
        self.table.column("#0", width=px(150), minwidth=px(110), stretch=False)
        for key, (width, anchor) in COLUMNS.items():
            self.table.heading(key, text=t(f"col.{key}"), anchor=anchor)
            self.table.column(key, width=px(width), minwidth=px(40), anchor=anchor, stretch=key == "notes")
        for tag, colour in (("stripe", ui.STRIPE), ("check", TINT[AMBER]), ("out", TINT[RED]), ("flash", "#A9E5C6")):
            self.table.tag_configure(tag, background=colour)
        scroll = ttk.Scrollbar(area, command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.table.pack(side="left", fill="both", expand=True)
        self.empty = self.label(self.table, "", colour=MUTED, compound="top", image=self.theme.logo(48),
                                pady=px(8))
        self.empty.configure(justify="center")
        Tooltip(self.theme, self.table, self.table_tip)
        self.table.bind("<<TreeviewSelect>>", lambda _: self.update_buttons())
        self.table.bind("<Double-1>", lambda event: self.table.identify_row(event.y) and self.enter_username())
        self.table.bind("<Return>", lambda _: self.enter_username())

    def resized(self, event):
        """Lay out once the size settles. Moving every widget at each step of a drag is too slow in Tk."""
        if event.widget is self and (event.width, event.height) != self.laid_out:
            if self.layout_timer:
                self.after_cancel(self.layout_timer)
            self.layout_timer = self.after(60, self.lay_out)

    def lay_out(self):
        """Fit the content to the window, hiding the extras when there is little room."""
        self.layout_timer = None
        self.laid_out = self.winfo_width(), self.winfo_height()
        self.shell.place_configure(width=self.laid_out[0], height=self.laid_out[1])
        width, height = (size / self.theme.scale for size in self.laid_out)
        needed = sum(part.winfo_reqwidth() for part in self.header_parts.winfo_children()) / self.theme.scale + 120
        look = (width >= needed, width >= 900, height >= 620)
        if look == self.compact:
            return
        self.compact = look
        steps, wide, tall = look
        self.steps.pack(side="right", padx=(0, self.px(8))) if steps else self.steps.pack_forget()
        self.subtitle.pack(anchor="w") if tall else self.subtitle.pack_forget()
        self.info.pack(side="left", fill="x", expand=True, padx=self.px(10)) if wide else self.info.pack_forget()
        self.table.configure(displaycolumns=[c for c in COLUMNS if wide or c != "department"])

    # ------------------------------------------------------------ feedback

    def notice(self, text, error=False):
        Notice(self, "msg.error" if error else "msg.title", text, RED if error else AMBER)

    def count_up(self, key, value):
        """Run the number on a card up (or down) to its new value."""
        stat, final = self.stat[key], f"{value:,.2f}" if key == "total" else f"{value:,}"
        start, stat["value"] = stat["value"], value
        ui.animate(stat["number"], 500, lambda part: stat["value"] == value and stat["number"].configure(
            text=f"{round(start + (value - start) * part):,}" if part < 1 else final))

    def flash_pending(self):
        def step(part):
            self.pending_bar.pack_configure(padx=(round(abs((part * 4) % 2 - 1) * self.px(12)) if part < 1 else 0, 0))
        ui.animate(self.pending_bar, 500, step)

    def flash_row(self, index):
        if self.table.exists(index):
            self.table.see(index)
            tags = self.table.item(index, "tags")
            self.table.item(index, tags=("flash",))
            ui.later(self.table, 900, lambda: self.table.winfo_exists() and self.table.exists(index)
                             and self.table.item(index, tags=tags))

    def report_callback_exception(self, kind, error, _):
        self.notice(f"{kind.__name__}: {error}", error=True)

    # ------------------------------------------------------------ showing data

    def change_language(self, code):
        if code == i18n.language() or self.busy:
            return
        i18n.set_language(code)
        self.theme.set_language(code)
        self.store.save_settings(language=code)
        self.shell.destroy()
        self.build()

    def set_view(self, key):
        self.view = key
        self.fill_table()

    def refresh(self):
        """Show the current rows everywhere."""
        ready = [row for row in self.rows if row.included]
        for key, (_, test) in VIEWS.items():
            self.count_up(key, sum(map(test, self.rows)))
        self.count_up("total", float(sum(row.balance for row in ready)))
        self.summary.configure(text=t("summary", users=count(len(ready), "user"), rows=count(
            len(self.rows) - len(ready), "row")) if self.rows else t("summary.none"))
        info = ""
        if self.rows:
            info = t("info", sheet=self.sheet) + " "
            if self.user_list:
                info += t("info.list", date=date_label(self.user_list.created))
                if (datetime.now() - self.user_list.created).days > OLD_LIST_DAYS:
                    info += " " + t("info.old")
            else:
                info += t("info.no_list")
        self.info.configure(text=info)
        self.fill_table()
        self.update_steps()

    def fill_table(self):
        self.view_box.current(list(VIEWS).index(self.view))
        for key in VIEWS:
            stat, on = self.stat[key], key == self.view
            stat["card"].paint(*((TINT[stat["colour"]], stat["colour"]) if on else (CARD, ui.LINE)))
            for part in stat["parts"][1:]:
                part.configure(background=TINT[stat["colour"]] if on else CARD)
        self.table.delete(*self.table.get_children())
        shown = [(index, row) for index, row in enumerate(self.rows) if VIEWS[self.view][1](row)]
        for line, (index, row) in enumerate(shown):
            tag = "out" if not row.included else "check" if row.notes else "stripe" if line % 2 else ""
            self.table.insert("", "end", iid=str(index), text="  " + t(f"status.{row.status}"),
                              image=self.theme.symbol(*STATUS_LOOK[row.status]), tags=(tag,), values=(
                row.number, row.department, row.full_name,
                row.username or "-",
                "-" if row.balance is None else f"{row.balance:,.2f}", row.notes_text()))
        if shown:
            self.empty.place_forget()
        else:
            self.empty.configure(text=t("table.none" if self.rows else "table.empty"))
            self.empty.place(relx=.5, rely=.55, anchor="center")
        self.update_buttons()

    def table_tip(self, event):
        column = self.table.identify_column(event.x)
        name = "status" if column == "#0" else self.table.column(column, "id") if column else ""
        if self.table.identify_region(event.x, event.y) == "heading" and name:
            return t(f"col.{name}.tip")
        item = self.table.identify_row(event.y)
        return self.rows[int(item)].notes_text() if item else ""

    def update_steps(self):
        if self.store.pending():
            current = 4
        elif self.finished:
            current = 5
        elif self.rows:
            current = 2 if any(not row.included for row in self.rows) else 3
        else:
            current = 1
        for number, label in enumerate(self.step_labels, 1):
            done, now = number < current, number == current
            label.configure(
                image=self.theme.symbol("check", "#16A66A", 20) if done else self.theme.symbol(
                    str(number), "#C77700" if now else "#4A6695", 20),
                foreground=CARD if now else "#B9C9E4", font=self.fonts["bold" if now else "small"])

    def update_buttons(self):
        idle = not self.busy
        self.check_button.state(["!disabled" if idle else "disabled"])
        self.create_button.state(["!disabled" if idle and any(r.included for r in self.rows) else "disabled"])
        self.enter_button.state(["!disabled" if idle and self.can_enter(self.selected_row()) else "disabled"])

    # ------------------------------------------------------------ steps

    def browse(self):
        folder = Path(self.excel.get()).parent if self.excel.get() else self.base
        chosen = filedialog.askopenfilename(parent=self, filetypes=[(t("file.kind.excel"), "*.xlsx *.xlsm")],
                                            initialdir=folder)
        if chosen:
            self.excel.set(chosen)
            self.entry.xview_moveto(1)

    def pick_month(self, _=None):
        self.month = self.months[self.month_box.current()]
        self.month_box.selection_clear()
        self.compare_rows()

    def compare_rows(self):
        """Redo all notes, including who is new or has another quota this month, and show them."""
        core.match_rows(self.rows, self.store.choices, self.user_list, self.store.confirmed)
        if self.month:
            core.note_changes(self.rows, self.store.uploaded(self.month)[0])
        self.refresh()

    def file_state(self):
        path = self.excel.get().strip()
        return path, os.path.getmtime(path)

    def check(self):
        if not os.path.isfile(self.excel.get().strip()):
            self.notice(t("msg.choose_excel"))
            return
        state, result = self.file_state(), {}

        def read():
            try:
                result["sheet"], result["rows"] = core.read_quotas(state[0])
                user_list = self.base / USER_LIST
                result["list"] = core.read_user_list(user_list) if user_list.exists() else None
            except Exception as exc:  # shown to the user by finish()
                result["error"] = exc

        def finish():
            if worker.is_alive():
                self.after(40, finish)
                return
            self.busy = False
            self.progress.stop()
            self.busy_label.configure(text="")
            self.update_buttons()
            if "error" in result:
                self.notice(str(result["error"]), error=True)
                return
            self.rows, self.sheet, self.user_list = result["rows"], result["sheet"], result["list"]
            self.checked_files, self.view, self.finished = state, "all", False
            self.store.save_settings(excel=state[0])
            self.compare_rows()
            self.toast.show(t("toast.checked", users=count(sum(r.included for r in self.rows), "user")))
            self.warn()

        self.busy = True
        self.busy_label.configure(text=t("busy"))
        self.update_buttons()
        self.progress.start()
        worker = threading.Thread(target=read, daemon=True)  # keeps the window alive while reading
        worker.start()
        finish()

    def warn(self):
        """Show the rows that are left out or may belong to somebody else."""
        rows = core.username_warnings(self.rows)
        if not rows:
            return
        answer = Warnings(self, rows).result
        if answer == "show":
            self.set_view("attention")
            self.table.selection_set(str(self.rows.index(rows[0])))
            self.table.see(str(self.rows.index(rows[0])))
        elif answer == "confirm":
            self.store.confirm(rows)
            self.compare_rows()

    def selected_row(self):
        selection = self.table.selection()
        return self.rows[int(selection[0])] if selection else None

    def can_enter(self, row):
        # A username typed in the Excel file wins, so it must be corrected there.
        return bool(row) and not row.excel_username

    def enter_username(self):
        row = self.selected_row()
        if self.busy or not self.can_enter(row):
            return
        username = EnterUsername(self, row).result
        if username:
            self.store.remember_choice(row, username)
            row.username, row.status = username, core.SAVED
            self.store.confirm([row])  # chosen by hand, so no need to ask again
            self.compare_rows()
            self.flash_row(str(self.rows.index(row)))
            self.toast.show(t("toast.saved", user=username), BLUE)

    def create(self):
        if self.store.pending():
            self.notice(t("msg.pending"))
            self.flash_pending()
            return
        if not self.month:
            self.notice(t("msg.choose_month"))
            self.month_box.focus_set()
            return
        try:
            changed_on_disk = self.file_state() != self.checked_files
        except OSError:
            changed_on_disk = True
        if changed_on_disk:
            self.notice(t("msg.changed"))
            return

        quotas = core.balances_of(self.rows)
        earlier, last = self.store.uploaded(self.month)
        left_out = sum(not row.included for row in self.rows)
        if earlier:
            answer = RepeatUpload(self, quotas, earlier, last, left_out).result
        else:
            answer = FirstUpload(self, quotas, left_out).result
        if not answer:
            return
        mode, balances, changes = answer

        name = f"PaperCut_Quota_{self.month}_{mode}_{datetime.now():%Y%m%d-%H%M%S}"
        path = self.base / "output" / f"{name}.txt"
        try:
            core.write_upload_file(path, balances)
            core.write_report(path.with_name(f"{name}_report.xlsx"), self.rows, balances, changes)
            self.store.add_run(self.month, mode, path, {user: quotas[user] for user in balances},
                               balances, {row.username: row.full_name for row in self.rows},
                               {row.username: row.department for row in self.rows}, changes)
        except (core.QuotaError, OSError) as exc:
            self.notice(t("msg.not_created", detail=exc), error=True)
            return
        self.refresh_pending()
        if Done(self, path.name, len(balances)).result:
            self.open_folder()

    def open_folder(self):
        folder = self.base / "output"
        folder.mkdir(parents=True, exist_ok=True)
        os.startfile(folder)

    def refresh_pending(self):
        run = self.store.pending()
        if run:
            self.pending_text.configure(text=t(
                "pending.info", file=Path(run["file"]).name, month=month_label(run["month"]),
                users=count(len(run["users"]), "user"),
                date=date_label(datetime.fromisoformat(run["created"]), time=True)))
            self.pending_bar.pack(fill="x", before=self.stats, pady=(self.px(10), 0))
        else:
            self.pending_bar.pack_forget()
        self.update_steps()

    def resolve(self, uploaded):
        run = self.store.pending()
        if uploaded and core.fingerprint(self.base / "output" / Path(run["file"]).name) != run["sha256"]:
            self.notice(t("msg.tampered"), error=True)
        self.store.resolve(uploaded)
        self.finished = uploaded
        self.compare_rows()
        self.refresh_pending()
        if uploaded:
            self.toast.show(t("toast.uploaded", month=month_label(run["month"])))
        else:
            self.toast.show(t("toast.unused"), AMBER, "i")


class Dialog(tk.Toplevel):
    """A resizable window that blocks the main one until it closes; the answer is in `result`."""
    WIDTH, NARROWEST, COLOUR, SYMBOL = 600, 440, BLUE, "i"

    def __init__(self, app, title, heading):
        super().__init__(app, background=CARD)
        self.withdraw()
        self.app, self.px, self.fonts, self.result = app, app.px, app.fonts, None
        self.title(title)
        self.transient(app)
        px = self.px
        head = tk.Frame(self, background=self.COLOUR)
        head.pack(fill="x")
        tk.Label(head, image=app.theme.symbol(self.SYMBOL, ui.mix(self.COLOUR, "#000000", .3), 30),
                 background=self.COLOUR).pack(side="left", padx=(px(18), px(12)), pady=px(12))
        self.text(head, heading, "heading", CARD, self.COLOUR, padx=(0, px(18)), pady=px(12), gap=px(80))
        self.buttons = tk.Frame(self, background=CARD)
        self.buttons.pack(side="bottom", fill="x", padx=px(18), pady=(px(4), px(16)))
        self.body = tk.Frame(self, background=CARD)
        self.body.pack(fill="both", expand=True, padx=px(18), pady=px(14))
        self.build()

        self.bind("<Escape>", lambda _: self.destroy())
        self.update_idletasks()
        width, height = max(px(self.WIDTH), self.winfo_reqwidth()), self.winfo_reqheight()
        x = app.winfo_rootx() + (app.winfo_width() - width) // 2
        y = app.winfo_rooty() + max(px(20), (app.winfo_height() - height) // 3)
        self.geometry(f"{width}x{height}+{max(0, x)}+{max(0, min(y, self.winfo_screenheight() - height - px(80)))}")
        self.minsize(min(width, px(self.NARROWEST)), min(height, px(260)))
        self.grow_timer = None
        self.bind("<Configure>", self.grow)
        self.attributes("-alpha", 0)
        self.deiconify()
        ui.fade_in(self)
        self.grab_set()
        self.focus_first()
        app.wait_window(self)

    def build(self):
        raise NotImplementedError

    def focus_first(self):
        self.focus_set()

    def text(self, parent, text, font="body", colour=TEXT, back=CARD, gap=0, **pack):
        label = self.app.label(parent, text, font, colour, back, anchor="w",
                               wraplength=self.px(self.WIDTH - 40) - gap)
        wrap(label).pack(**{"fill": "x", "expand": parent is not getattr(self, "body", None), **pack})
        return label

    def add_button(self, key, result, style="Plain", tip=None):
        button = self.app.button(self.buttons, key, lambda: self.finish(result), style, tip)
        button.pack(side="right", padx=(self.px(8), 0))
        return button

    def grow(self, event):
        """Narrower text needs more lines, so make sure nothing gets cut off."""
        if self.grow_timer:
            self.grow_timer()
        self.grow_timer = ui.later(self, 30, self._grow)

    def _grow(self):
        self.grow_timer = None
        if self.winfo_exists():
            needed = min(self.winfo_reqheight(), self.winfo_screenheight() - self.px(80))
            if needed != self.minsize()[1]:
                self.minsize(self.minsize()[0], needed)
            if self.winfo_height() < needed:
                lowest = self.winfo_screenheight() - needed - self.px(80)  # keep the buttons on the screen
                self.geometry(f"{self.winfo_width()}x{needed}+{self.winfo_x()}+{max(0, min(self.winfo_y(), lowest))}")

    def finish(self, result):
        self.result = result
        self.destroy()


class Notice(Dialog):
    WIDTH, SYMBOL = 480, "!"

    def __init__(self, app, title, message, colour):
        self.message, self.COLOUR = message, colour
        super().__init__(app, t("app.title"), t(title))

    def build(self):
        self.text(self.body, self.message)
        self.ok = self.add_button("ok", True, "Blue")
        self.bind("<Return>", lambda _: self.destroy())

    def focus_first(self):
        self.ok.focus_set()
        if self.COLOUR == RED:
            ui.shake(self)


class Warnings(Dialog):
    """Shown after a check: rows that are left out, or that do not agree with PaperCut's list."""
    WIDTH, NARROWEST, COLOUR, SYMBOL = 940, 700, AMBER, "!"

    def __init__(self, app, rows):
        self.rows = rows
        super().__init__(app, t("warn.title"), t("warn.head", rows=count(len(rows), "row")))

    def build(self):
        px, theme = self.px, self.app.theme
        out = [row for row in self.rows if not row.included]
        doubtful = [row for row in self.rows if row.included]
        if out:
            self.text(self.body, t("warn.out", rows=count(len(out), "row")), "bold", RED)
        if doubtful:
            self.text(self.body, t("warn.doubt", rows=count(len(doubtful), "row")), "bold", AMBER, pady=(px(4), 0))
            if self.app.user_list:
                self.text(self.body, t("warn.date", date=date_label(self.app.user_list.created)), pady=(px(2), 0))
        area = tk.Frame(self.body, background=CARD)
        area.pack(fill="both", expand=True, pady=(px(10), 0))
        table = ttk.Treeview(area, columns=("name", "user", "papercut", "notes"), selectmode="browse",
                             height=min(8, len(self.rows)))
        for key, title, width in (("#0", "col.row", 75), ("name", "warn.excel", 150), ("user", "col.user", 145),
                                  ("papercut", "warn.papercut", 150), ("notes", "warn.what", 380)):
            table.heading(key, text=t(title), anchor="w")
            table.column(key, width=px(width), minwidth=px(50), anchor="w", stretch=key == "notes")
        table.tag_configure("out", background=TINT[RED])
        table.tag_configure("doubt", background=TINT[AMBER])
        for index, row in enumerate(out + doubtful):
            look = (STATUS_LOOK[row.status], "out") if not row.included else (("!", AMBER), "doubt")
            table.insert("", "end", iid=str(index), text=f"  {row.number}", image=theme.symbol(*look[0]), tags=(look[1],),
                         values=(row.full_name, row.username or "-", row.papercut_name or "-", row.notes_text()))
        scroll = ttk.Scrollbar(area, command=table.yview)
        table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        table.pack(side="left", fill="both", expand=True)

        def tip(event):
            item = table.identify_row(event.y)
            return (out + doubtful)[int(item)].notes_text() if item else ""
        Tooltip(theme, table, tip)
        self.show = self.add_button("warn.show", "show", "Blue")
        if not out:
            self.add_button("warn.confirm", "confirm", "Primary")
        self.add_button("warn.later", None)

    def focus_first(self):
        self.show.focus_set()


class Done(Dialog):
    COLOUR, SYMBOL = GREEN, "check"

    def __init__(self, app, file, users):
        self.file, self.users = file, users
        super().__init__(app, t("done.title"), t("done.head", users=count(users, "user")))

    def build(self):
        self.text(self.body, t("done.text", file=self.file, n=self.users))
        self.add_button("close", False)
        self.add_button("folder", True, "Primary")


class Refill(Dialog):
    """A last check before users who already have this month's quota get it again."""
    WIDTH, COLOUR, SYMBOL = 520, RED, "!"

    def __init__(self, app, users):
        self.users = users
        super().__init__(app, t("app.title"), t("refill.head"))

    def build(self):
        self.text(self.body, t("refill.text", users=count(self.users, "user")))
        self.cancel = self.add_button("cancel", False, "Blue")
        self.add_button("refill.yes", True)

    def focus_first(self):
        self.cancel.focus_set()


class Reduce(Dialog):
    """A last check before balances go down: who is affected and what it means."""
    WIDTH, NARROWEST, COLOUR, SYMBOL = 760, 640, AMBER, "!"

    def __init__(self, app, people):
        self.people = people  # (username, old quota, balance to set)
        super().__init__(app, t("app.title"), t("reduce.head", users=count(len(people), "user")))

    def build(self):
        px = self.px
        self.text(self.body, t("reduce.text"))
        area = tk.Frame(self.body, background=CARD)
        area.pack(fill="both", expand=True, pady=px(10))
        self.table = table = ttk.Treeview(area, columns=("was", "extra", "set"), selectmode="none",
                                          height=min(8, len(self.people)))
        table.heading("#0", text=t("col.user"), anchor="w")
        table.column("#0", width=px(230), minwidth=px(120))
        for key in ("was", "extra", "set"):
            table.heading(key, text=t(f"boost.{key}"), anchor="e")
            table.column(key, width=px(115), minwidth=px(60), anchor="e")
        table.tag_configure("empty", background=TINT[RED])
        for user, old, new in self.people:
            table.insert("", "end", text=user, values=(f"{old:,.2f}", f"{new - old:+,.2f}", f"{new:,.2f}"),
                         tags=() if new else ("empty",))
        scroll = ttk.Scrollbar(area, command=table.yview)
        table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        table.pack(side="left", fill="both", expand=True)
        empty = [user for user, _, new in self.people if not new]
        if empty:
            self.text(self.body, t("reduce.empty", names=shorten(empty)), "bold", RED, pady=(0, px(8)))
        self.text(self.body, t("reduce.saved"), "small", MUTED)
        self.cancel = self.add_button("reduce.no", False, "Blue")
        self.add_button("reduce.yes", True)

    def focus_first(self):
        self.cancel.focus_set()


class CreateDialog(Dialog):
    """Shared parts of the two windows that ask who goes into the file.

    The result is (mode, balances, changes), with the changes as in Store.add_run().
    """

    def option(self, colour, style, key, text, command, number, side="bottom"):
        px, back = self.px, TINT[colour]
        box = ui.Panel(self.body, self.app.theme, back, ui.mix(back, colour, .35), CARD, padding=(14, 9))
        box.pack(side=side, fill="x", pady=(px(8), 0))
        button = self.app.button(box, key, command, f"On{colour[1:]}.{style}", n=number)
        button.pack(side="right", padx=(px(12), 0))
        self.text(box, text, back=back, gap=px(250))
        return button

    def warn_left_out(self, side="bottom"):
        if self.left_out:
            self.text(self.body, t("scope.left", rows=count(self.left_out, "row")), colour=RED, side=side,
                      pady=(self.px(8), 0))


class FirstUpload(CreateDialog):
    def __init__(self, app, quotas, left_out):
        self.quotas, self.left_out = quotas, left_out
        super().__init__(app, t("scope.title"), t("scope.first", month=month_label(app.month)))

    def build(self):
        self.add_button("cancel", None)
        self.option(GREEN, "Primary", "scope.all", t("scope.first.text"),
                    lambda: self.finish(("everyone", self.quotas, {})), len(self.quotas), side="top")
        self.warn_left_out(side="top")


class RepeatUpload(CreateDialog):
    """The month already has an upload: show what changed, so that nobody gets the same quota twice."""
    WIDTH, NARROWEST = 760, 680

    def __init__(self, app, quotas, earlier, last, left_out):
        self.quotas, self.earlier, self.left_out = quotas, earlier, left_out
        self.new, self.increased, self.reduced = core.compare(quotas, earlier)
        # The quota in the Excel file is the balance to set, whether it went up or down.
        self.ticked = dict.fromkeys(self.increased + self.reduced, True)
        super().__init__(app, t("scope.title"), t("scope.again", month=month_label(app.month), date=date_label(last)))

    def build(self):
        px = self.px
        already = len(self.quotas) - len(self.new)
        same = already - len(self.ticked)
        tiles = tk.Frame(self.body, background=CARD)
        tiles.pack(fill="x")
        for column, (key, number, colour) in enumerate((
                ("have", already, BLUE), ("new", len(self.new), GREEN), ("up", len(self.increased), PURPLE),
                ("down", len(self.reduced), AMBER))):
            back = TINT[colour]
            tile = ui.Panel(tiles, self.app.theme, back, ui.mix(back, colour, .35), CARD, colour, (15, 3))
            tile.grid(row=0, column=column, sticky="nsew", padx=(px(8) if column else 0, 0))
            tiles.columnconfigure(column, weight=1, uniform="tile")
            value = self.app.label(tile, f"{number:,}", "number", colour, back, anchor="w")
            value.pack(fill="x")
            caption = wrap(self.app.label(tile, t(f"tile.{key}"), "small", TEXT, back, anchor="w", wraplength=px(140)))
            caption.pack(fill="x")
            Tooltip(self.app.theme, [tile, value, caption], t(f"tile.{key}.tip"))

        gap = {"pady": (px(10), 0)}
        if self.new or self.ticked:
            if same:
                self.text(self.body, t("scope.safe", users=count(same, "user")), "bold", GREEN, **gap)
        else:
            self.text(self.body, t("scope.nothing"), "bold", GREEN, **gap)
        if self.new:
            self.text(self.body, t("scope.new", names=shorten(self.new)), **gap)

        self.add_button("cancel", None)
        self.warn_left_out()
        self.option(RED, "Plain", "scope.all", t("scope.all.text"), self.refill, len(self.quotas))
        if self.new or self.ticked:
            self.update_button = self.option(GREEN, "Primary", "scope.update", t("scope.update.text"), self.accept, 0)
        if self.ticked:
            self.text(self.body, t("scope.changed"), **gap)
            self.build_changes()
        self.refresh()

    def build_changes(self):
        px, theme = self.px, self.app.theme
        area = tk.Frame(self.body, background=CARD)
        area.pack(fill="both", expand=True, pady=(px(6), 0))
        self.table = ttk.Treeview(area, columns=("was", "extra", "set"), selectmode="browse",
                                  height=min(5, len(self.ticked)))
        self.table.heading("#0", text=t("col.user"), anchor="w")
        self.table.column("#0", width=px(260), minwidth=px(120))
        for key in ("was", "extra", "set"):
            self.table.heading(key, text=t(f"boost.{key}"), anchor="e")
            self.table.column(key, width=px(140), minwidth=px(60), anchor="e")
        self.table.tag_configure("off", foreground="#8291A8")
        self.table.tag_configure("reduced", background=TINT[AMBER])
        scroll = ttk.Scrollbar(area, command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.table.pack(side="left", fill="both", expand=True)
        for user in self.ticked:
            self.table.insert("", "end", iid=user)
        self.table.bind("<ButtonRelease-1>", self.click)
        self.table.bind("<space>", lambda _: self.toggle(self.table.focus()))
        Tooltip(theme, self.table, self.change_tip)

    def change_tip(self, event):
        column = self.table.identify_column(event.x)
        name = "tick" if column == "#0" else self.table.column(column, "id") if column else "tick"
        return t(f"boost.{name}.tip")

    def selection(self):
        return {user: self.quotas[user] for user in [*self.new, *(user for user, on in self.ticked.items() if on)]}

    def refresh(self):
        for user, on in self.ticked.items():
            old, new = self.earlier[user], self.quotas[user]
            tags = (("reduced",) if new < old else ()) + (() if on else ("off",))
            self.table.item(user, text="  " + user, image=self.app.theme.tick_box(on), tags=tags, values=(
                f"{old:,.2f}", f"{new - old:+,.2f}", f"{new:,.2f}" if on else "-"))
        if self.new or self.ticked:
            number = len(self.selection())
            self.update_button.configure(text=t("scope.update", n=number))
            self.update_button.state(["!disabled" if number else "disabled"])

    def click(self, event):
        if self.table.identify_column(event.x) == "#0":
            self.toggle(self.table.identify_row(event.y))

    def toggle(self, user):
        if user:
            self.ticked[user] = not self.ticked[user]
            self.refresh()

    def accept(self):
        balances = self.selection()
        reduced = [user for user in self.reduced if user in balances]
        if reduced and not self.ask(Reduce, [(user, self.earlier[user], balances[user]) for user in reduced]):
            return
        self.finish((core.mode_of(bool(self.new), any(user in balances for user in self.increased), bool(reduced)), balances,
                     {user: self.earlier[user] for user, on in self.ticked.items() if on}))

    def ask(self, window, about):
        """Open a second window on top of this one and return its answer."""
        answer = window(self.app, about).result
        self.grab_set()
        self.lift()
        return answer

    def refill(self):
        if self.ask(Refill, len(self.quotas) - len(self.new)):
            self.finish(("everyone", self.quotas, {}))


class History(Dialog):
    """Every uploaded file. Typing a name shows each quota that user was given instead."""
    WIDTH, NARROWEST, COLOUR, SYMBOL = 1060, 760, NAVY, "i"
    FILES = (("month", 115, "w"), ("kind", 150, "w"), ("count", 60, "e"), ("total", 120, "e"), ("reduced", 80, "e"),
             ("by", 150, "w"))
    USERS = (("month", 115, "w"), ("user", 150, "w"), ("name", 165, "w"), ("quota", 90, "e"),
             ("change", 100, "e"), ("given", 100, "e"))

    def __init__(self, app):
        self.runs = app.store.runs[::-1]  # newest first
        super().__init__(app, t("history"), t("history.head"))

    def build(self):
        px, theme = self.px, self.app.theme
        top = tk.Frame(self.body, background=CARD)
        top.pack(fill="x")
        label = self.app.label(top, t("history.search"), "bold")
        label.pack(side="left", padx=(0, px(8)))
        self.search = tk.StringVar(self)
        self.entry = ttk.Entry(top, textvariable=self.search, font=self.fonts["body"], width=28)
        self.entry.pack(side="left", fill="x", expand=True)
        Tooltip(theme, [label, self.entry], t("history.search.tip"))
        self.months = [None, *sorted({run["month"] for run in self.runs}, reverse=True)]
        self.month_box = ttk.Combobox(top, state="readonly", width=20, font=self.fonts["body"], values=[
            t("history.all"), *map(month_label, self.months[1:])])
        self.month_box.current(0)
        self.month_box.pack(side="right", padx=(px(12), 0))
        Tooltip(theme, self.month_box, t("history.month.tip"))
        self.summary = self.text(self.body, " ", "bold", NAVY, pady=px(8))

        area = tk.Frame(self.body, background=CARD)
        area.pack(fill="both", expand=True)
        self.table = ttk.Treeview(area, selectmode="browse", height=10)
        self.table.tag_configure("stripe", background=ui.STRIPE)
        scroll = ttk.Scrollbar(area, command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.table.pack(side="left", fill="both", expand=True)
        Tooltip(theme, self.table, self.tip)

        self.add_button("close", None, tip="history.close.tip")
        self.open_report = self.app.button(self.buttons, "history.report", lambda: self.open("_report.xlsx"), "Primary")
        self.open_report.pack(side="right", padx=(px(8), 0))
        self.open_file = self.app.button(self.buttons, "history.txt", lambda: self.open(".txt"))
        self.open_file.pack(side="right")
        self.export_button = self.app.button(self.buttons, "history.export", self.export)
        self.export_button.pack(side="left")
        self.export_button.state(["!disabled" if self.runs else "disabled"])

        self.search.trace_add("write", lambda *_: self.fill())
        self.month_box.bind("<<ComboboxSelected>>", lambda _: (self.month_box.selection_clear(), self.fill()))
        self.table.bind("<<TreeviewSelect>>", lambda _: self.update_buttons())
        self.table.bind("<Double-1>", lambda event: self.table.identify_row(event.y) and self.open("_report.xlsx"))
        self.fill()

    def focus_first(self):
        self.entry.focus_set()

    def columns(self, columns):
        self.table.delete(*self.table.get_children())
        self.table.configure(columns=[key for key, _, _ in columns])
        self.table.heading("#0", text=t("history.uploaded"), anchor="w")
        self.table.column("#0", width=self.px(225), minwidth=self.px(150), stretch=False)
        for key, width, anchor in columns:
            self.table.heading(key, text=t(f"history.{key}"), anchor=anchor)
            self.table.column(key, width=self.px(width), minwidth=self.px(50), anchor=anchor)

    def fill(self):
        month = self.months[self.month_box.current()]
        runs = [run for run in self.runs if month in (None, run["month"])]
        if self.search.get().strip():
            found = core.find_user(runs, self.search.get())
            self.columns(self.USERS)
            self.shown = [run for run, _ in found]
            lines = []
            for run, user in found:
                quota, old = core.Decimal(run["users"][user]), core.old_quota(run, user)
                lines.append((month_label(run["month"]), user, run["names"][user], f"{quota:,.2f}",
                              "" if old is None else f"{quota - old:+,.2f}",
                              f"{core.Decimal(run['balances'][user]):,.2f}"))
            text = t("history.found", n=len(found), users=count(len({user for _, user in found}), "user"))
        else:
            self.columns(self.FILES)
            self.shown = runs
            lines = [(month_label(run["month"]), t(f"kind.{run['mode']}"), len(run["users"]),
                      f"{core.run_total(run):,.2f}", len(core.reduced_in(run)) or "", run["by"]) for run in runs]
            text = t("history.sum", n=len(runs), total=f"{sum(map(core.run_total, runs)):,.2f}") if runs else t(
                "history.none")
        self.summary.configure(text=text)
        for index, (run, line) in enumerate(zip(self.shown, lines)):
            self.table.insert("", "end", iid=str(index), tags=("stripe",) if index % 2 else (), values=line,
                              image=self.app.theme.symbol("check", GREEN),
                              text="  " + date_label(datetime.fromisoformat(run["uploaded"]), time=True))
        if self.shown:
            self.table.selection_set("0")
        self.update_buttons()

    def tip(self, event):
        column = self.table.identify_column(event.x)
        if self.table.identify_region(event.x, event.y) == "heading" and column:
            return t("history.uploaded.tip" if column == "#0" else f"history.{self.table.column(column, 'id')}.tip")
        item = self.table.identify_row(event.y)
        return Path(self.shown[int(item)]["file"]).name if item else ""

    def update_buttons(self):
        for button in (self.open_report, self.open_file):
            button.state(["!disabled" if self.table.selection() else "disabled"])

    def warn(self, text):
        self.app.notice(text)
        self.grab_set()
        self.lift()

    def open(self, ending):
        if self.table.selection():
            name = Path(self.shown[int(self.table.selection()[0])]["file"]).stem + ending
            path = self.app.base / "output" / name  # still right if the program's folder was moved
            if path.exists():
                if ending == ".txt" and core.fingerprint(path) != self.shown[int(self.table.selection()[0])]["sha256"]:
                    self.warn(t("msg.tampered"))
                os.startfile(path)
            else:
                self.warn(t("history.missing", file=name))

    def export(self):
        path = self.app.base / "output" / f"PaperCut_History_{datetime.now():%Y%m%d-%H%M%S}.xlsx"
        try:
            core.write_history(path, self.runs)
        except OSError as exc:
            self.warn(t("msg.not_created", detail=exc))
            return
        os.startfile(path)


class Charts(Dialog):
    """Four charts about the checked Excel file or an uploaded month."""
    WIDTH, NARROWEST, COLOUR, SYMBOL = 1180, 760, NAVY, "i"

    def __init__(self, app):
        self.runs = app.store.runs
        self.current = core.quotas_of_rows(app.rows)
        super().__init__(app, t("charts"), t("charts.head"))

    def build(self):
        px, theme = self.px, self.app.theme
        months = sorted({run["month"] for run in self.runs}, reverse=True)
        self.sources = ([(t("charts.current"), self.current)] if self.current or not months else []) + [
            (t("charts.month", month=month_label(month)), core.quotas_of_month(self.runs, month)) for month in months]
        top = tk.Frame(self.body, background=CARD)
        top.pack(fill="x", pady=(0, px(8)))
        label = self.app.label(top, t("charts.show"), "bold")
        label.pack(side="left", padx=(0, px(8)))
        self.source = ttk.Combobox(top, state="readonly", width=34, font=self.fonts["body"],
                                   values=[name for name, _ in self.sources])
        self.source.current(0)
        self.source.bind("<<ComboboxSelected>>", lambda _: (self.source.selection_clear(), self.fill()))
        self.source.pack(side="left")
        Tooltip(theme, [label, self.source], t("charts.show.tip"))

        tiles = tk.Frame(self.body, background=CARD)
        tiles.pack(fill="x")
        self.numbers = {}
        for column, (key, colour) in enumerate((("users", BLUE), ("total", GREEN), ("average", PURPLE), ("top", AMBER))):
            back = TINT[colour]
            tile = ui.Panel(tiles, theme, back, ui.mix(back, colour, .35), CARD, colour, (15, 2))
            tile.grid(row=0, column=column, sticky="nsew", padx=(px(8) if column else 0, 0))
            tiles.columnconfigure(column, weight=1, uniform="tile")
            number = self.app.label(tile, "0", "heading", colour, back, anchor="w")
            number.pack(fill="x")
            caption = self.app.label(tile, t(f"charts.{key}"), "small", TEXT, back, anchor="w")
            caption.pack(fill="x")
            Tooltip(theme, [tile, number, caption], t(f"charts.{key}.tip"))
            self.numbers[key] = number

        grid = tk.Frame(self.body, background=CARD)
        grid.pack(fill="both", expand=True, pady=(px(8), 0))
        self.charts = []
        for index, make in enumerate((
                lambda parent: ui_charts.BarList(parent, theme, BLUE),
                lambda parent: ui_charts.BarList(parent, theme, PURPLE),
                lambda parent: ui_charts.Columns(parent, theme, list(zip(
                    (t("chart.first"), t("chart.added"), t("chart.extra")), core.MONTH_COLOURS))),
                lambda parent: ui_charts.BarList(parent, theme, "#16A66A"))):
            row, column = divmod(index, 2)
            panel = ui.Panel(grid, theme, behind=CARD, padding=(12, 8))
            panel.grid(row=row, column=column, sticky="nsew", padx=(px(8) if column else 0, 0),
                       pady=(px(8) if row else 0, 0))
            grid.columnconfigure(column, weight=1, uniform="chart")
            grid.rowconfigure(row, weight=5 if row == 0 else 4, uniform="chart")
            chart = make(panel)
            chart.pack(fill="both", expand=True)
            self.charts.append(chart)
        self.add_button("close", None, tip="charts.close.tip")
        self.fill()

    def fill(self):
        quotas = self.sources[self.source.current()][1]
        total = sum(quota.amount for quota in quotas)
        top = core.highest(quotas)
        for key, value in (("users", len(quotas)), ("total", total), ("average", total / len(quotas) if quotas else 0),
                           ("top", top[0].amount if top else 0)):
            self.numbers[key].configure(text=f"{value:,.0f}")

        def share(amount):
            return f"{amount / total * 100:.0f}%" if total else "0%"
        department, highest, months, sizes = self.charts
        department.title = t("chart.department")
        department.rows = [(core.department_label(name), float(amount), t(
            "chart.department.tip", name=core.department_label(name), total=f"{amount:,.2f}", share=share(amount),
            users=count(users, "user"))) for name, amount, users in core.by_department(quotas)]
        highest.title = t("chart.highest")
        highest.note = t("chart.highest.note", n=len(top), share=share(sum(quota.amount for quota in top)))
        highest.rows = [(quota.username, float(quota.amount), t(
            "chart.highest.tip", name=quota.full_name or quota.username, department=core.department_label(quota.department),
            total=f"{quota.amount:,.2f}", share=share(quota.amount))) for quota in top]
        sizes.title = t("chart.sizes")
        sizes.rows = [(label, number, t("chart.sizes.tip", users=count(number, "user"), label=label))
                      for label, number in core.by_size(quotas)]
        months.title = t("chart.months")
        months.rows = [(month_label(month).replace(" ", "\n"), [float(value) for value in parts], t(
            "chart.months.tip", month=month_label(month), first=f"{parts[0]:,.2f}", added=f"{parts[1]:,.2f}",
            extra=f"{parts[2]:,.2f}", total=f"{sum(parts):,.2f}")) for month, parts in core.by_month(self.runs).items()]
        for chart in self.charts:
            chart.empty = t("chart.months.empty" if chart is months else "charts.empty")
            chart.show()


class EnterUsername(Dialog):
    """Type the PaperCut username for an Excel row that has none."""
    WIDTH, COLOUR, SYMBOL = 560, PURPLE, "?"

    def __init__(self, app, row):
        self.row = row
        self.taken = {other.username: other.number for other in app.rows if other.username and other is not row}
        super().__init__(app, t("name.title"), t("name.row", n=row.number, name=row.full_name))

    def build(self):
        px = self.px
        if self.row.balance is not None:
            self.text(self.body, t("name.balance", balance=f"{self.row.balance:,.2f}"), "bold")
        self.text(self.body, t("name.ask"), pady=(px(6), px(4)))
        self.value = tk.StringVar(self, self.row.username)
        self.entry = ttk.Entry(self.body, textvariable=self.value, font=self.fonts["body"])
        self.entry.pack(fill="x")
        Tooltip(self.app.theme, self.entry, t("name.entry.tip"))
        self.message = self.text(self.body, t("name.hint"), "small", MUTED, pady=(px(6), 0))
        found = core.suggestions(self.row, self.app.user_list) if self.app.user_list else []
        if found:
            self.text(self.body, t("name.found"), "bold", pady=(px(10), px(2)))
        for user in found:
            button = ttk.Button(self.body, text=f"{user.username}   ({user.full_name})" + (
                t("name.in_use") if user.in_use else ""), style="Plain.TButton",
                                cursor="hand2", command=lambda name=user.username: self.value.set(name))
            button.pack(fill="x", pady=(px(4), 0))
            Tooltip(self.app.theme, button, t("name.found.tip", balance=f"{user.balance:,.2f}"))
        if len(found) == 1 and not self.row.username:
            self.value.set(found[0].username)
        self.add_button("cancel", None)
        self.save = self.app.button(self.buttons, "name.save", self.accept, "Primary")
        self.save.pack(side="right")
        self.value.trace_add("write", lambda *_: self.update_save())
        self.bind("<Return>", lambda _: self.accept())
        self.update_save()

    def focus_first(self):
        self.entry.focus_set()
        self.entry.selection_range(0, "end")

    def username(self):
        return self.value.get().strip().lower()

    def update_save(self):
        name, users = self.username(), self.app.user_list
        used_by = self.taken.get(name)
        self.save.state(["!disabled" if core.valid_username(name) and not used_by else "disabled"])
        text, colour = t("name.hint"), MUTED
        if used_by:
            text, colour = t("name.taken", n=used_by), RED
        elif name and users and name in users.users:
            text, colour = t("name.is", name=users.users[name].full_name or "-"), GREEN
        elif name and users:
            text, colour = t("name.unknown", date=date_label(users.created)), AMBER
        self.message.configure(text=text, foreground=colour)

    def accept(self):
        if self.save.instate(["!disabled"]):
            self.finish(self.username())


def self_test(excel, folder):
    """Run every step without a user and write the outcome to self-test.txt. Used to check the built .exe."""
    app = App(folder)
    app.warn = lambda: None  # nobody is there to answer
    try:
        app.excel.set(excel)
        app.check()
        while app.busy:
            app.update()
        for code in i18n.LANGUAGES:
            app.change_language(code)
            app.update()
        balances = core.balances_of(app.rows)
        core.write_upload_file(app.base / "output" / "self-test-upload.txt", balances)
        core.write_report(app.base / "output" / "self-test-report.xlsx", app.rows, balances)
        outcome = f"OK: {len(app.rows)} rows, {len(balances)} in file"
    except Exception as exc:
        outcome = f"FAILED: {exc!r}"
    (app.base / "self-test.txt").write_text(outcome, encoding="utf-8")
    app.destroy()


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--self-test":
        self_test(*sys.argv[2:])
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # sharp text on scaled displays
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("QuotaUpdater")  # own taskbar icon
    except (AttributeError, OSError):
        pass
    try:
        app = App()
    except core.QuotaError as exc:
        messagebox.showerror(t("app.title"), str(exc))
        return
    app.mainloop()


if __name__ == "__main__":
    main()
