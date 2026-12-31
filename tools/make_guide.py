"""Makes the PDF user guides in docs/, in English and Bangla, with fresh screenshots of the program.

Run:  python tools/make_guide.py      Needs Pillow and Microsoft Edge. The screenshots use made-up users.
The windows open for about 30 seconds. Other windows, or a locked screen, do not matter.
"""
import base64
import ctypes
import html
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import openpyxl
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import i18n
import quota_app as app_module
import ui_theme as ui

EDGE = next((p for p in (Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
                         Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")) if p.exists()), None)

PEOPLE = [("Admin", "anika.demo", "Anika Demo", 300), ("Admin", "rafi.demo", "Rafi Demo", 100),
          ("Commercial", "mitu.demo", "Mitu Demo", 200), ("Commercial", None, "Tania Demo", 150),
          ("Commercial", "sajid.demo", "Sajid Demo", 450), ("Fabrics", "nadia.demo", "Nadia Demo", 230),
          ("Fabrics", "imran.demo", "Imran Demo", 12500), ("Engineering", "farah.demo", "Farah Demo", 250),
          ("Engineering", None, "Kamal Demo", 80), ("Merchandising", "lamia.demo", "Lamia Demo", 590)]


# ---------------------------------------------------------------- Screenshots

def demo_user_list(_):
    """A made-up PaperCut list in which one name differs and one username is spelled another way."""
    changed = {"sajid.demo": ("sajid.demo", "Shahid Demo"), "lamia.demo": ("lamiya.demo", "Lamia Demo")}
    people = [(user or name.lower().replace(" ", "."), name) for _, user, name, _ in PEOPLE] + [("nabil.demo", "Nabil Demo")]
    people = [changed.get(user, (user, name)) for user, name in people]
    core = app_module.core
    return core.UserList({user: core.User(user, name, core.Decimal(5), True) for user, name in people},
                         app_module.datetime.now())


def demo_history(app):
    """Made-up uploads of earlier months."""
    amount = app_module.core.Decimal
    names = {row.username: row.full_name for row in app.rows}
    departments = {row.username: row.department for row in app.rows}
    january, app.store.runs[:] = list(app.store.runs), []
    for month, day, factor in (("2026-10", "2026-10-01", 70), ("2026-11", "2026-11-02", 85), ("2026-12", "2026-12-01", 95)):
        quotas = {row.username: row.balance * factor / 100 for row in app.rows if row.included}
        extra = {name: quotas[name] + 1500 for name in list(quotas)[:1]}
        old = {name: quotas[name] for name in extra}
        for mode, full, changes, time_of_day in (
                ("everyone", quotas, None, "T09:20:00"),
                ("new-and-increased", {**extra, "nabil.demo": amount(900)}, old, "T14:05:00")):
            app.store.add_run(month, mode, f"PaperCut_Quota_{month}_{mode}.txt", full, None, names, departments, changes)
            app.store.resolve(True)
            app.store.runs[-1]["uploaded"] = day + time_of_day
    app.store.runs += january


def picture_of(window):
    """The inside of a window, drawn by the window itself, so nothing on the screen can get into the picture."""
    user32, gdi32 = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
    for function in (user32.GetDC, gdi32.CreateCompatibleDC, gdi32.CreateCompatibleBitmap, gdi32.SelectObject):
        function.restype = ctypes.c_void_p
    handle = ctypes.c_void_p(int(window.frame(), 16))
    width, height = window.winfo_width(), window.winfo_height()
    screen = ctypes.c_void_p(user32.GetDC(None))
    memory = ctypes.c_void_p(gdi32.CreateCompatibleDC(screen))
    bitmap = ctypes.c_void_p(gdi32.CreateCompatibleBitmap(screen, width, height))
    before = ctypes.c_void_p(gdi32.SelectObject(memory, bitmap))
    drawn = user32.PrintWindow(handle, memory, 3)  # the client area only, with everything in it
    gdi32.SelectObject(memory, before)
    header = (ctypes.c_uint32 * 10)(40, width, 2 ** 32 - height, 1 | 32 << 16)  # 32 bits per pixel, top row first
    pixels = ctypes.create_string_buffer(width * height * 4)
    lines = gdi32.GetDIBits(memory, bitmap, 0, height, pixels, header, 0)
    gdi32.DeleteObject(bitmap), gdi32.DeleteDC(memory), user32.ReleaseDC(None, screen)
    image = Image.frombuffer("RGB", (width, height), pixels, "raw", "BGRX", 0, 1)
    if not drawn or lines != height or len(image.resize((60, 60)).getcolors(3600)) < 3:
        sys.exit("A window could not be drawn.")
    return image


def take_screenshots(language, folder):
    """Return {name: (PNG data, [marker positions in %])}."""
    base = Path(folder) / language
    base.mkdir()
    excel = base / "quota.xlsx"

    def save_excel(people):
        book = openpyxl.Workbook()
        book.active.title = "Admin"
        book.active.append(["Department Name", "Username", "Full Name", "Total Balance"])
        for person in people:
            book.active.append(person)
        book.save(excel)

    save_excel(PEOPLE)
    ui.Tooltip.DELAY = 10 ** 8  # no tooltips in the pictures
    (base / app_module.USER_LIST).touch()
    app_module.core.read_user_list = demo_user_list
    os.environ["USERNAME"] = "it.demo"
    app = app_module.App(base)
    app.toast.show = lambda *_: None
    app.geometry("1120x620+40+20")
    app.change_language(language)
    app.toast.show = lambda *_: None
    shots = {}

    def spin(seconds):
        end = time.time() + seconds
        while time.time() < end:
            app.update()
            time.sleep(.01)

    def grab(name, window, markers=(), top=None, bottom=None):
        window.lift()
        spin(.7)
        left, up = window.winfo_rootx(), window.winfo_rooty()
        y0 = top.winfo_rooty() - up - 8 if top else 0
        y1 = bottom.winfo_rooty() - up + bottom.winfo_height() + 8 if bottom else window.winfo_height()
        width = window.winfo_width()
        picture = picture_of(window).crop((0, y0, width, y1))
        path = base / f"{name}.png"
        picture.save(path)
        shots[name] = path.read_bytes(), [
            ((w.winfo_rootx() - left + x) / width * 100, (w.winfo_rooty() - up - y0 + y) / (y1 - y0) * 100)
            for w, x, y in markers]

    def dialog(action, then):
        def go():
            window = [w for w in app.winfo_children() if isinstance(w, app_module.Dialog)][-1]
            then(window)
        app.after(500, go)
        action()

    def check():
        app.excel.set(str(excel))
        app.warn = lambda: None
        app.check()
        while app.busy:
            app.update()
        del app.warn
        spin(.7)

    def middle(widget, x=0):
        return widget, x, widget.winfo_height() / 2

    display = r"D:\IT\Monthly Print Quota.xlsx"
    app.excel.set(display)
    app.month_box.current(1)
    app.pick_month()
    spin(.3)
    grab("choose", app, [middle(app.entry, app.entry.winfo_width() - 14), (app.month_box, 80, 2), (app.check_button, app.check_button.winfo_width() + 16, 14)])
    check()
    app.excel.set(display)
    app.view = "all"
    app.fill_table()
    app.table.selection_set("3")
    spin(.2)
    grab("review", app, [(app.stat["attention"]["card"], 150, 20), (app.table, 640, 135), (app.enter_button, app.enter_button.winfo_width() + 16, 14)])

    dialog(app.warn, lambda window: (grab("warn", window), window.destroy()))

    def enter(window):
        grab("username", window)
        window.accept()
    app.excel.set(str(excel))
    dialog(app.enter_username, enter)

    def first(window):
        grab("first", window)
        app.after(500, lambda: (grab("done", [w for w in app.winfo_children() if isinstance(w, app_module.Done)][-1]),
                                [w for w in app.winfo_children() if isinstance(w, app_module.Done)][-1].destroy()))
        window.finish(("everyone", window.quotas, {}))
    dialog(app.create, first)
    app.excel.set(display)
    grab("pending", app, top=app.pending_bar, bottom=app.pending_bar)
    app.excel.set(str(excel))
    app.resolve(True)

    changed = {"rafi.demo": 150, "mitu.demo": 300, "nadia.demo": 150}
    save_excel([(d, u, n, changed.get(u, b)) for d, u, n, b in PEOPLE] + [("Admin", "nabil.demo", "Nabil Demo", 120)])
    check()

    def repeat(window):
        window.refresh()
        window.update()
        grab("repeat", window, [(window.table, 6, 42), (window.table, window.table.winfo_width() - 116, 42),
                                middle(window.update_button, -22)])

        def asking():
            question = [w for w in app.winfo_children() if isinstance(w, app_module.Reduce)][-1]
            grab("reduce", question)
            question.destroy()
        app.after(500, asking)
        window.accept()
        window.destroy()
    dialog(app.create, repeat)
    dialog(lambda: app_module.Refill(app, 9), lambda window: (grab("refill", window), window.destroy()))
    demo_history(app)
    dialog(lambda: app_module.History(app), lambda window: (grab("history", window), window.destroy()))
    dialog(lambda: app_module.Charts(app), lambda window: (grab("charts", window), window.destroy()))
    app.destroy()
    return shots


# ---------------------------------------------------------------- Words

EN = {
    "font": "'Segoe UI'", "cover": ("User Guide", "PaperCut Quota Updater",
                                    "Set every user's monthly print balance with one upload",
                                    "For the IT team", "Version 1.8 · December 2026"),
    "contents": [("Every month", "Four steps from the Excel file to PaperCut"),
                 ("During the month", "New employees and changed quotas, with nothing repeated"),
                 ("Look back", "History, charts, common questions and safe keeping")],
    "glance": ("At a glance", "One Excel file in, one PaperCut file out. There is nothing to install."),
    "steps": [("Choose", "Pick the quota Excel file and the month."), ("Review", "Fix the rows that need attention."),
              ("Create", "Make the PaperCut file."), ("Upload", "Import it in PaperCut, then confirm.")],
    "ready_title": "Before you start",
    "ready": ["The quota Excel file is up to date and <b>saved</b>.",
              "Its sheet has the columns <b>Username</b>, <b>Full Name</b> and <b>Total Balance</b>.",
              "PaperCut's User list report is saved as <b>user_list.pdf</b> in the program's folder. It can be older than "
              "your Excel file, but a new one each month gives fewer warnings. The program reads it by itself.",
              "You can sign in to PaperCut as an administrator."],
    "tips_title": "Find your way around",
    "tips": ["Point at any button, box or column to see what it does.",
             "Switch between <b>English</b> and <b>বাংলা</b> at the top right.",
             "Every window can be resized."],
    "p1": ("Step 1", "Choose the file and month", [
        "Click <b>Browse</b> and choose the quota Excel file. This is the only file you choose.",
        "Choose the <b>month</b> the quotas are for.",
        "Click <b>Check file</b>. Nothing is sent to PaperCut."]),
    "p1_note": ("Tip", "Near the end of a month, choose the <b>next</b> month if you are preparing its quotas."),
    "p2": ("Step 2", "Review the rows", [
        "Click <b>Needs attention</b> to see only the rows to check.",
        "Read the <b>Notes</b>. They say what to look at.",
        "For a row with no username, select it and click <b>Enter username</b>."]),
    "status_head": ("Status", "In the file?", "What to do"),
    "status": [("g", "Ready", "Yes", "Nothing"), ("b", "Saved username", "Yes", "Check that it is the right person"),
               ("r", "Needs a username", "No", "Enter the username"),
               ("r", "Problem", "No", "Correct the Excel file, save it and check again")],
    "p2w": ("Step 2", "Warnings after the check", "The program compares the Excel file with the PaperCut list you downloaded. If something looks different, this window opens by itself."),
    "p2w_items": ["<b>Red rows</b> are left out of the file until you fix them.",
                  "<b>Yellow rows</b> stay in the file, but look different from the list. The list may be older than your Excel "
                  "file. If the user is new or the username is right, click <b>All are correct</b>. If it is a mistake, "
                  "correct the Excel file, save it and check again."],
    "p2b": ("Step 2", "Enter a missing username", [
        "Click a suggestion, or copy the username from PaperCut's <b>Users</b> page. Two people can have the same name, so "
        "check carefully.",
        "Click <b>Save username</b>. It is remembered for later months."]),
    "p3": ("Step 3", "Create the PaperCut file", [
        "Click <b>Create PaperCut file</b>, check the number of users, then click <b>Everyone</b>.",
        "The upload file and an Excel report are saved in the <b>output</b> folder. Upload only the <b>.txt</b> file."]),
    "p4": ("Step 4", "Import the file in PaperCut", [
        "Back up PaperCut first. An import cannot be undone.",
        "Go to <b>Users</b>, then <b>Batch import</b> in the Actions menu.",
        "Choose the <b>.txt</b> file from the output folder.",
        "<b>Untick</b> \"Create new users if they do not already exist\".",
        "Click <b>Import</b> and compare the number of updated users with the program."]),
    "p4_warn": ("If PaperCut updated fewer users", "A username is misspelled or does not exist in PaperCut."),
    "p4b": ("Then confirm it in the program", "Click <b>I uploaded it</b>. The file is then saved in the "
            "<b>History</b>, and the program knows who already has the month's quota. If you did not import the file, "
            "click <b>I did not use it</b>; it is not saved in the History."),
    "p5": ("During the month", "New employees and changed quotas", "Update the same Excel file, save it, and create the "
           "file again for the same month. The program compares it with what you already uploaded."),
    "p5_steps": ["Remove the tick of anyone whose balance should stay as it is.",
                 "<b>Balance to set</b> is the quota in the Excel file. PaperCut will show exactly this amount.",
                 "Click <b>Create for</b>. Only new users and ticked changes go into the file."],
    "tiles": [("b", "Already uploaded", "Left as they are"), ("g", "New users", "Get their full quota"),
              ("p", "Quota increased", "Balance is set to the new quota"), ("a", "Quota reduced", "Balance is set to the new quota")],
    "p5b": ("During the month", "The Excel quota is the balance", "Before a balance goes down", "The program lists the users "
            "and asks you to confirm. No file is created until you click <b>Yes, lower them</b>."),
    "p5b_items": ["The balance is always exactly the quota in the Excel file. Nothing is added or taken off.",
                  "What the user has printed so far is not counted. A user set to 150 can print for 150 more from then on.",
                  "The Excel report and the <b>History</b> show the old quota and the balance that was set."],
    "ex_head": ("User", "Old quota", "New quota in Excel", "Balance to set"),
    "ex": [("rafi.demo", "100", "150", "150"), ("mitu.demo", "200", "300", "300"), ("nadia.demo", "230", "150", "150")],
    "p5_note": ("Next month", "A changed quota stays in the Excel file. If it was for one month only, change it back."),
    "p6": ("During the month", "Which button do I need?"),
    "which_head": ("Situation", "What to do"),
    "which": [("Someone joined", "Add them to the Excel file, then click <b>Create for</b>"),
              ("Someone used up their quota and needs more", "Enter the balance they should have now as their quota in the Excel file, then click <b>Create for</b>"),
              ("Someone's balance should go down", "Lower their quota in the Excel file, then click <b>Create for</b> and confirm"),
              ("Everyone should start again with a full balance", "Click <b>Everyone</b>")],
    "p6_warn": ("Everyone gives the quota a second time", "Users who have already spent some get the full amount again. "
                "The program asks you to confirm."),
    "p8": ("Look back", "History", "Click <b>History</b> at the top. It lists every file you confirmed with <b>I uploaded "
           "it</b>."),
    "p8_items": ["<b>Find a user</b>: type a name to see every quota that person was given.",
                 "<b>Open report</b> shows what happened to every row. <b>Open upload file</b> shows what went to PaperCut.",
                 "<b>Export to Excel</b> saves the whole history, with a chart of all months."],
    "p9": ("Look back", "Charts", "Click <b>Charts</b> at the top. Choose the Excel file you just checked, or a month you "
           "uploaded."),
    "p9_items": ["Point at a bar to see the exact amount and its share.",
                 "Look at <b>Highest quotas</b> before you upload: a typing mistake in the Excel file stands out there.",
                 "The same charts are in the Excel report, ready to print or copy."],
    "p7": ("Good to know", "First time, questions and safe keeping"),
    "first_title": "First time: test with two users",
    "first": ["Make a copy of the .txt file and open it in Notepad.", "Keep two lines, save, and import that copy.",
              "Check both users in PaperCut: right balance, Restricted = Yes. Then import the full file."],
    "faq_title": "Common questions",
    "faq": [("A new employee did not get a balance.", "Check that the account exists in PaperCut and that the username is "
             "spelled the same way in the Excel file."),
            ("A saved username is wrong.", "Select the row, click <b>Enter username</b> and type the right one."),
            ("What is the report for?", "It shows what happened to every row. Keep it for your records."),
            ("Can several people use the program?", "Yes. Run the same copy from one shared folder, one person at a time.")],
    "keep": ("Keep the data folder", "It is beside the program and holds the saved usernames and the upload history. "
             "If you move the program, move this folder too."),
    "footer": "PaperCut Quota Updater · User Guide",
}
BN = {
    "font": "'Nirmala UI','Segoe UI'", "cover": ("ব্যবহার নির্দেশিকা", "পেপারকাট কোটা আপডেটার",
                                                 "এক আপলোডেই সবার মাসিক প্রিন্ট ব্যালেন্স সেট করুন",
                                                 "আইটি টিমের জন্য", "সংস্করণ 1.8 · ডিসেম্বর 2026"),
    "contents": [("প্রতি মাসে", "এক্সেল ফাইল থেকে পেপারকাট পর্যন্ত চারটি ধাপ"),
                 ("মাসের মাঝে", "নতুন কর্মী ও বদলানো কোটা, কিছুই দুবার নয়"),
                 ("ফিরে দেখা", "ইতিহাস, চার্ট, সাধারণ প্রশ্ন ও সংরক্ষণ")],
    "glance": ("এক নজরে", "একটি এক্সেল ফাইল দিন, একটি পেপারকাট ফাইল নিন। কিছু ইনস্টল করতে হবে না।"),
    "steps": [("বাছুন", "কোটার এক্সেল ফাইল ও মাস বাছুন।"), ("যাচাই", "যেসব সারিতে নজর দরকার সেগুলো ঠিক করুন।"),
              ("তৈরি", "পেপারকাট ফাইল তৈরি করুন।"), ("আপলোড", "পেপারকাটে ইমপোর্ট করে নিশ্চিত করুন।")],
    "ready_title": "শুরু করার আগে",
    "ready": ["কোটার এক্সেল ফাইল হালনাগাদ এবং <b>সেভ করা</b> আছে।",
              "শিটে <b>Username</b>, <b>Full Name</b> ও <b>Total Balance</b> কলাম আছে।",
              "পেপারকাটের User list রিপোর্ট প্রোগ্রামের ফোল্ডারে <b>user_list.pdf</b> নামে সেভ করা আছে। তালিকা পুরোনো হলেও "
              "চলবে, তবে প্রতি মাসে নতুনটি রাখলে সতর্কতা কম আসে। প্রোগ্রাম এটি নিজেই পড়ে।",
              "আপনি অ্যাডমিন হিসেবে পেপারকাটে সাইন ইন করতে পারেন।"],
    "tips_title": "প্রোগ্রামটি চিনে নিন",
    "tips": ["যেকোনো বাটন, ঘর বা কলামের ওপর মাউস রাখলে তার ব্যাখ্যা দেখাবে।",
             "ওপরে ডান দিকে <b>English</b> ও <b>বাংলা</b> বদলানো যায়।", "সব উইন্ডো ছোট-বড় করা যায়।"],
    "p1": ("ধাপ 1", "ফাইল ও মাস বাছুন", [
        "<b>ব্রাউজ</b> চেপে কোটার এক্সেল ফাইলটি বাছুন। শুধু এই ফাইলটিই বাছতে হয়।",
        "কোটা যে <b>মাসের</b> জন্য সেটি বাছুন।",
        "<b>ফাইল যাচাই করুন</b> চাপুন। পেপারকাটে কিছু পাঠানো হয় না।"]),
    "p1_note": ("পরামর্শ", "মাসের শেষে পরের মাসের কোটা তৈরি করলে <b>পরের</b> মাসটি বাছুন।"),
    "p2": ("ধাপ 2", "সারিগুলো যাচাই করুন", [
        "শুধু যাচাইয়ের সারিগুলো দেখতে <b>নজর দিন</b> কার্ডে ক্লিক করুন।",
        "<b>নোট</b> পড়ুন। কী দেখতে হবে তা সেখানে লেখা থাকে।",
        "কোনো সারিতে ইউজারনেম না থাকলে সেটি নির্বাচন করে <b>ইউজারনেম লিখুন</b> চাপুন।"]),
    "status_head": ("অবস্থা", "ফাইলে থাকবে?", "কী করবেন"),
    "status": [("g", "প্রস্তুত", "হ্যাঁ", "কিছু না"), ("b", "সেভ করা নাম", "হ্যাঁ", "সঠিক ব্যক্তি কি না দেখুন"),
               ("r", "ইউজারনেম দরকার", "না", "ইউজারনেম লিখুন"),
               ("r", "সমস্যা", "না", "এক্সেল ফাইল ঠিক করে সেভ করুন, আবার যাচাই করুন")],
    "p2w": ("ধাপ 2", "যাচাইয়ের পর সতর্কতা", "প্রোগ্রাম এক্সেল ফাইলকে ডাউনলোড করা পেপারকাট তালিকার সঙ্গে মেলায়। কোনো অমিল থাকলে এই উইন্ডোটি নিজে থেকেই খোলে।"),
    "p2w_items": ["<b>লাল সারি</b> ঠিক না করা পর্যন্ত ফাইলে থাকে না।",
                  "<b>হলুদ সারি</b> ফাইলে থাকে, কিন্তু তালিকার সঙ্গে মিলছে না। তালিকাটি এক্সেল ফাইলের চেয়ে পুরোনো হতে পারে। "
                  "ব্যবহারকারী নতুন হলে বা ইউজারনেম ঠিক থাকলে <b>সব ঠিক আছে</b> চাপুন। ভুল হলে এক্সেল ফাইল ঠিক করে সেভ "
                  "করুন, আবার যাচাই করুন।"],
    "p2b": ("ধাপ 2", "না থাকা ইউজারনেম লিখুন", [
        "পরামর্শে ক্লিক করুন, অথবা পেপারকাটের <b>Users</b> পাতা থেকে ইউজারনেম কপি করুন। একই নামে দুজন থাকতে পারেন, তাই ভালো করে দেখুন।",
        "<b>ইউজারনেম সেভ করুন</b> চাপুন। পরের মাসগুলোর জন্য তা মনে রাখা হবে।"]),
    "p3": ("ধাপ 3", "পেপারকাট ফাইল তৈরি করুন", [
        "<b>পেপারকাট ফাইল তৈরি করুন</b> চাপুন, ব্যবহারকারীর সংখ্যা দেখে <b>সবাই</b> চাপুন।",
        "আপলোড ফাইল ও একটি এক্সেল রিপোর্ট <b>output</b> ফোল্ডারে সেভ হয়। শুধু <b>.txt</b> ফাইলটি আপলোড করবেন।"]),
    "p4": ("ধাপ 4", "পেপারকাটে ফাইল ইমপোর্ট করুন", [
        "আগে পেপারকাটের ব্যাকআপ নিন। ইমপোর্ট ফিরিয়ে নেওয়া যায় না।",
        "<b>Users</b>-এ গিয়ে Actions মেনু থেকে <b>Batch import</b> বাছুন।",
        "output ফোল্ডার থেকে <b>.txt</b> ফাইলটি বাছুন।",
        "\"Create new users if they do not already exist\" থেকে <b>টিক তুলে দিন</b>।",
        "<b>Import</b> চাপুন এবং আপডেট হওয়া সংখ্যা প্রোগ্রামের সঙ্গে মিলিয়ে নিন।"]),
    "p4_warn": ("পেপারকাটে সংখ্যা কম হলে", "কোনো ইউজারনেমের বানান ভুল, অথবা সেটি পেপারকাটে নেই।"),
    "p4b": ("এরপর প্রোগ্রামে নিশ্চিত করুন", "<b>আপলোড করেছি</b> চাপুন। তখন ফাইলটি <b>ইতিহাসে</b> সেভ হয় এবং কে এ মাসের কোটা "
            "পেয়েছেন, প্রোগ্রাম তা জানে। ফাইলটি ইমপোর্ট না করলে <b>ব্যবহার করিনি</b> চাপুন; তখন এটি ইতিহাসে থাকে না।"),
    "p5": ("মাসের মাঝে", "নতুন কর্মী ও বদলানো কোটা", "একই এক্সেল ফাইল আপডেট করে সেভ করুন এবং একই মাসের জন্য আবার ফাইল তৈরি করুন। "
           "আগে যা আপলোড করেছেন, প্রোগ্রাম তার সঙ্গে মিলিয়ে দেখে।"),
    "p5_steps": ["কারও ব্যালেন্স আগের মতো রাখতে চাইলে তাঁর টিক তুলে দিন।",
                 "<b>যা সেট হবে</b> হলো এক্সেল ফাইলের কোটা। পেপারকাটে ঠিক এই পরিমাণই দেখাবে।",
                 "<b>তৈরি করুন</b> চাপুন। ফাইলে শুধু নতুনরা ও টিক দেওয়া পরিবর্তন থাকবে।"],
    "tiles": [("b", "আগেই আপলোড হয়েছে", "যেমন আছে তেমনই থাকে"), ("g", "নতুন ব্যবহারকারী", "পুরো কোটা পান"),
              ("p", "কোটা বেড়েছে", "ব্যালেন্স হয় নতুন কোটার সমান"), ("a", "কোটা কমেছে", "ব্যালেন্স হয় নতুন কোটার সমান")],
    "p5b": ("মাসের মাঝে", "এক্সেলের কোটাই ব্যালেন্স", "ব্যালেন্স কমানোর আগে", "প্রোগ্রাম ব্যবহারকারীদের তালিকা দেখিয়ে আপনার নিশ্চয়তা চায়। "
            "<b>হ্যাঁ, কমান</b> না চাপা পর্যন্ত কোনো ফাইল তৈরি হয় না।"),
    "p5b_items": ["ব্যালেন্স সব সময় ঠিক এক্সেল ফাইলের কোটার সমান হয়। কিছু যোগ বা বাদ হয় না।",
                  "আগে যা প্রিন্ট করেছেন তা হিসাবে আসে না। 150 সেট হলে তখন থেকে আরও 150 খরচ করতে পারবেন।",
                  "এক্সেল রিপোর্ট ও <b>ইতিহাসে</b> আগের কোটা এবং কত সেট হয়েছে তা থাকে।"],
    "ex_head": ("ব্যবহারকারী", "আগের কোটা", "এক্সেলে নতুন কোটা", "যা সেট হবে"),
    "ex": [("rafi.demo", "100", "150", "150"), ("mitu.demo", "200", "300", "300"), ("nadia.demo", "230", "150", "150")],
    "p5_note": ("পরের মাসে", "বদলানো কোটা এক্সেল ফাইলে থেকে যায়। শুধু এক মাসের জন্য হলে আগের পরিমাণে ফিরিয়ে দিন।"),
    "p6": ("মাসের মাঝে", "কোন বাটন চাপব?"),
    "which_head": ("পরিস্থিতি", "কী করবেন"),
    "which": [("নতুন কেউ যোগ দিয়েছেন", "এক্সেল ফাইলে যোগ করুন, তারপর <b>তৈরি করুন</b> চাপুন"),
              ("কারও কোটা শেষ, আরও দরকার", "এখন যত ব্যালেন্স থাকা দরকার, এক্সেল ফাইলে সেটিই কোটা হিসেবে লিখুন, তারপর <b>তৈরি করুন</b> চাপুন"),
              ("কারও ব্যালেন্স কমাতে হবে", "এক্সেল ফাইলে কোটা কমান, তারপর <b>তৈরি করুন</b> চেপে নিশ্চিত করুন"),
              ("সবাইকে আবার পুরো ব্যালেন্স দিতে হবে", "<b>সবাই</b> চাপুন")],
    "p6_warn": ("\"সবাই\" চাপলে কোটা দ্বিতীয়বার যায়", "যাঁরা কিছু খরচ করেছেন তাঁরাও আবার পুরো কোটা পাবেন। প্রোগ্রাম আগে আপনার "
                "নিশ্চয়তা চাইবে।"),
    "p8": ("ফিরে দেখা", "ইতিহাস", "ওপরে <b>ইতিহাস</b> চাপুন। <b>আপলোড করেছি</b> চেপে নিশ্চিত করা সব ফাইল এখানে থাকে।"),
    "p8_items": ["<b>ব্যবহারকারী খুঁজুন</b>: কাকে কবে কত কোটা দেওয়া হয়েছে দেখতে নাম লিখুন।",
                 "<b>রিপোর্ট খুলুন</b> চাপলে প্রতিটি সারির ফলাফল দেখাবে। <b>আপলোড ফাইল খুলুন</b> চাপলে পেপারকাটে কী গেছে তা দেখাবে।",
                 "<b>এক্সেলে নিন</b> চাপলে সব মাসের চার্টসহ পুরো ইতিহাস সেভ হয়।"],
    "p9": ("ফিরে দেখা", "চার্ট", "ওপরে <b>চার্ট</b> চাপুন। এইমাত্র যাচাই করা এক্সেল ফাইল অথবা আপলোড করা কোনো মাস বাছুন।"),
    "p9_items": ["সঠিক পরিমাণ ও অংশ দেখতে বারের ওপর মাউস রাখুন।",
                 "আপলোডের আগে <b>সবচেয়ে বেশি কোটা</b> দেখুন: এক্সেলে লেখার ভুল থাকলে সেখানে সহজে চোখে পড়ে।",
                 "একই চার্ট এক্সেল রিপোর্টেও থাকে, প্রিন্ট বা কপি করার জন্য প্রস্তুত।"],
    "p7": ("জেনে রাখুন", "প্রথমবার, প্রশ্ন ও সংরক্ষণ"),
    "first_title": "প্রথমবার: দুজনকে দিয়ে পরীক্ষা করুন",
    "first": [".txt ফাইলটির একটি কপি করে Notepad-এ খুলুন।", "দুটি লাইন রেখে সেভ করুন এবং ওই কপিটি ইমপোর্ট করুন।",
              "পেপারকাটে দুজনের ব্যালেন্স ঠিক আছে কি না এবং Restricted = Yes কি না দেখুন। তারপর পুরো ফাইল ইমপোর্ট করুন।"],
    "faq_title": "সাধারণ প্রশ্ন",
    "faq": [("নতুন কর্মী ব্যালেন্স পাননি।", "পেপারকাটে তাঁর অ্যাকাউন্ট আছে কি না এবং এক্সেল ফাইলে ইউজারনেমের বানান একই কি না দেখুন।"),
            ("সেভ করা ইউজারনেম ভুল।", "সারিটি নির্বাচন করে <b>ইউজারনেম লিখুন</b> চাপুন এবং সঠিকটি লিখুন।"),
            ("রিপোর্টটি কীসের জন্য?", "প্রতিটি সারির ফলাফল এতে থাকে। নথি হিসেবে রেখে দিন।"),
            ("একাধিক জন কি প্রোগ্রামটি চালাতে পারেন?", "হ্যাঁ। একটি শেয়ার করা ফোল্ডার থেকে একই কপি চালান, একবারে একজন।")],
    "keep": ("data ফোল্ডারটি রেখে দিন", "এটি প্রোগ্রামের পাশে থাকে এবং এতে সেভ করা ইউজারনেম ও আপলোডের ইতিহাস থাকে। প্রোগ্রাম সরালে "
             "এটিও সরান।"),
    "footer": "পেপারকাট কোটা আপডেটার · ব্যবহার নির্দেশিকা",
}

# ---------------------------------------------------------------- Pages

CSS = """
@page { size: A4; margin: 0 } * { box-sizing: border-box; margin: 0; -webkit-print-color-adjust: exact }
body { font: 10.5pt/1.5 FONT, sans-serif; color: #1B2A41 }
.page { width: 210mm; height: 297mm; position: relative; overflow: hidden; page-break-after: always; background: #fff }
.page:last-child { page-break-after: auto }
.head { color: #fff; padding: 11mm 16mm 9mm; background: var(--c) }
.head small { display: block; font-size: 10pt; font-weight: 600; opacity: .9 } .head h1 { font-size: 22pt; line-height: 1.25 }
.main { padding: 8mm 16mm 0 } .foot { position: absolute; bottom: 8mm; left: 16mm; right: 16mm; font-size: 8.5pt;
  color: #55657E; display: flex; justify-content: space-between; border-top: 1px solid #D5DDEA; padding-top: 2mm }
.g { --c: #0B7A4B; --t: #E3F5EC } .b { --c: #1F5FD0; --t: #E6EFFD } .a { --c: #B45F06; --t: #FFF3D6 }
.r { --c: #C0322B; --t: #FDE8E6 } .p { --c: #6B3FC4; --t: #EFE8FC } .n { --c: #12294B; --t: #E7ECF5 }
.shot { position: relative; border: 1px solid #C5D0E2; border-radius: 3mm; overflow: visible; margin: 0 auto 6mm;
  box-shadow: 0 1.5mm 5mm rgba(18,41,75,.18) } .shot img { display: block; width: 100%; border-radius: 3mm }
.mark { position: absolute; transform: translate(-50%,-50%); width: 7mm; height: 7mm; border-radius: 50%; background: #E0322B;
  color: #fff; font: 700 11pt/6mm 'Segoe UI'; text-align: center; border: .5mm solid #fff; box-shadow: 0 0 2mm rgba(0,0,0,.45) }
ol { list-style: none; padding: 0; counter-reset: n } ol li { counter-increment: n; position: relative; padding: 0 0 2.6mm 11mm }
ol li::before { content: counter(n); position: absolute; left: 0; top: -.3mm; width: 7mm; height: 7mm; border-radius: 50%;
  background: var(--c); color: #fff; font: 700 11pt/7mm 'Segoe UI'; text-align: center } ol.red li::before { background: #E0322B }
.box { background: var(--t); border-left: 1.4mm solid var(--c); border-radius: 2mm; padding: 3.5mm 5mm; margin: 4mm 0 }
.box b.t { display: block; color: var(--c) } h2 { font-size: 13.5pt; color: var(--c); margin: 5mm 0 3mm }
table { width: 100%; border-collapse: separate; border-spacing: 0; margin: 2mm 0 4mm; font-size: 10pt }
th { background: #12294B; color: #fff; text-align: left; padding: 2mm 3.5mm } th:first-child { border-radius: 2mm 0 0 0 }
th:last-child { border-radius: 0 2mm 0 0 } td { padding: 2.2mm 3.5mm; border-bottom: 1px solid #D5DDEA }
.num td:not(:first-child), .num th:not(:first-child) { text-align: right } .num td:last-child { font-weight: 700; color: #0B7A4B }
.tag { background: var(--t); color: var(--c); font-weight: 600; border-radius: 4mm; padding: .6mm 3mm; white-space: nowrap }
.row { display: flex; gap: 4mm } .row > * { flex: 1 } .card { background: var(--t); border-radius: 3mm; padding: 5mm;
  border-top: 1.6mm solid var(--c) } .card .no { font: 700 22pt/1.1 'Segoe UI'; color: var(--c) } .card b { font-size: 12pt; color: var(--c) }
.tiles .card { padding: 3mm 4mm; font-size: 9.5pt } .tiles .card b { font-size: 10pt; display: block }
ul { padding-left: 5mm } ul li { margin-bottom: 1.6mm } .lead { margin-bottom: 5mm }
.cover { background: linear-gradient(150deg, #12294B 0%, #1B3F78 52%, #0B7A4B 100%); color: #fff; padding: 34mm 22mm }
.cover img.logo { width: 30mm } .cover small { font-size: 14pt; display: block; margin-top: 14mm; color: #FFC845; font-weight: 600 }
.cover h1 { font-size: 33pt; line-height: 1.25; margin: 2mm 0 4mm } .cover p { font-size: 14pt }
.cover .shot { width: 166mm; margin: 14mm 0 10mm; border: 0; box-shadow: 0 4mm 14mm rgba(0,0,0,.4) }
.toc div { border-left: 1.2mm solid #FFC845; padding-left: 4mm; font-size: 9.5pt } .toc b { display: block; font-size: 11.5pt }
.cover .meta { position: absolute; bottom: 14mm; left: 22mm; font-size: 10pt; opacity: .9 }
.faq p { margin-bottom: 2.8mm } .faq b.q { display: block; color: #12294B }
"""


def picture(data):
    return "data:image/png;base64," + base64.b64encode(data).decode()


def build(words, shots, language):
    w = words

    def shot(name, width=178):
        data, marks = shots[name]
        dots = "".join(f'<span class="mark" style="left:{x:.2f}%;top:{y:.2f}%">{n}</span>'
                       for n, x, y in (m if len(m) == 3 else (i, *m) for i, m in enumerate(marks, 1)))
        return f'<div class="shot" style="width:{width}mm"><img src="{picture(data)}">{dots}</div>'

    def items(texts, red=False):
        return f'<ol{" class=red" if red else ""}>' + "".join(f"<li>{x}</li>" for x in texts) + "</ol>"

    def box(colour, title_text):
        return f'<div class="box {colour}"><b class="t">{title_text[0]}</b>{title_text[1]}</div>'

    def table(head, rows, kind=""):
        return (f'<table class="{kind}"><tr>' + "".join(f"<th>{x}</th>" for x in head) + "</tr>" + "".join(
            "<tr>" + "".join(f"<td>{x}</td>" for x in row) + "</tr>" for row in rows) + "</table>")

    pages = []

    def page(colour, kicker, title, body):
        pages.append(f'<section class="page {colour}"><div class="head"><small>{kicker}</small><h1>{title}</h1></div>'
                     f'<div class="main">{body}</div><div class="foot"><span>{w["footer"]}</span>'
                     f'<span>{len(pages) + 2}</span></div></section>')

    colours = "bapg"
    page("n", w["contents"][0][0], w["glance"][0], f'<p class="lead">{w["glance"][1]}</p><div class="row">' + "".join(
        f'<div class="card {c}"><div class="no">{n}</div><b>{title}</b><br>{text}</div>'
        for n, (c, (title, text)) in enumerate(zip(colours, w["steps"]), 1)) + "</div>"
        + f'<h2>{w["ready_title"]}</h2><ul>' + "".join(f"<li>{x}</li>" for x in w["ready"]) + "</ul>"
        + f'<h2>{w["tips_title"]}</h2><ul>' + "".join(f"<li>{x}</li>" for x in w["tips"]) + "</ul>"
        + '<div style="height:7mm"></div>' + shot("review_plain", 150))
    page("b", *w["p1"][:2], shot("choose") + items(w["p1"][2], True) + box("a", w["p1_note"]))
    page("a", *w["p2"][:2], shot("review") + items(w["p2"][2], True) + table(w["status_head"], [
        (f'<span class="tag {c}">{name}</span>', inside, todo) for c, name, inside, todo in w["status"]]))
    page("r", *w["p2w"][:2], f'<p class="lead">{w["p2w"][2]}</p>' + shot("warn", 150) + "<ul>" + "".join(
        f"<li>{x}</li>" for x in w["p2w_items"]) + "</ul>" + f'<h2>{w["p2b"][1]}</h2>' + shot("username", 112)
         + items(w["p2b"][2]))
    page("p", *w["p3"][:2], shot("first", 130) + items(w["p3"][2]) + '<div style="height:3mm"></div>' + shot("done", 130))
    page("g", *w["p4"][:2], shot("papercut", 118) + items(w["p4"][2], True) + box("r", w["p4_warn"])
         + f'<h2>{w["p4b"][0]}</h2>' + shot("pending") + f'<p>{w["p4b"][1]}</p>')
    page("p", *w["p5"][:2], f'<p class="lead">{w["p5"][2]}</p>' + shot("repeat", 138) + items(w["p5_steps"], True)
         + '<div class="row tiles">' + "".join(f'<div class="card {c}"><b>{name}</b>{text}</div>'
                                                for c, name, text in w["tiles"]) + "</div>")
    page("a", *w["p5b"][:2], table(w["ex_head"], w["ex"], "num") + f'<h2>{w["p5b"][2]}</h2><p class="lead">{w["p5b"][3]}</p>'
         + shot("reduce", 138) + items(w["p5b_items"]))
    page("a", *w["p6"], table(w["which_head"], [(f"<b>{x}</b>", y) for x, y in w["which"]]) + box("a", w["p5_note"])
         + box("r", w["p6_warn"]) + '<div style="height:5mm"></div>' + shot("refill", 120))
    for colour, key, name in (("b", "p8", "history"), ("g", "p9", "charts")):
        page(colour, *w[key][:2], f'<p class="lead">{w[key][2]}</p>' + shot(name) + items(w[key + "_items"]))
    page("n", *w["p7"], f'<h2>{w["first_title"]}</h2>' + items(w["first"]) + f'<h2>{w["faq_title"]}</h2><div class="faq">'
         + "".join(f'<p><b class="q">{q}</b>{a}</p>' for q, a in w["faq"]) + "</div>" + box("g", w["keep"]))

    logo = picture(ui.paint_logo().png(6))
    c = w["cover"]
    cover = (f'<section class="page cover"><img class="logo" src="{logo}"><small>{c[0]}</small><h1>{c[1]}</h1><p>{c[2]}</p>'
             + shot("review_plain") + '<div class="row toc">' + "".join(
                 f"<div><b>{a}</b>{b}</div>" for a, b in w["contents"]) + f'</div><div class="meta">{c[3]} · {c[4]}</div></section>')
    return (f'<!DOCTYPE html><html lang="{language}"><meta charset="utf-8"><title>{html.escape(c[1])}: {html.escape(c[0])}'
            f'</title><style>{CSS.replace("FONT", w["font"])}</style><body>{cover}{"".join(pages)}</body></html>')


def main():
    if not EDGE:
        sys.exit("Microsoft Edge was not found.")
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    papercut = (ROOT / "tools" / "images" / "papercut-import.png").read_bytes()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        for language, words, name in (("en", EN, "User-Guide-English.pdf"), ("bn", BN, "User-Guide-Bangla.pdf")):
            shots = take_screenshots(language, folder)
            shots["papercut"] = papercut, [(3, 38, 28), (4, 37.5, 71.3), (5, 92, 88)]
            shots["review_plain"] = shots["review"][0], []
            source = Path(folder) / f"{language}.html"
            source.write_text(build(words, shots, language), encoding="utf-8")
            target = ROOT / "docs" / name
            subprocess.run([str(EDGE), "--headless", "--disable-gpu", "--no-pdf-header-footer",
                            f"--user-data-dir={Path(folder) / 'edge'}", f"--print-to-pdf={target}", source.as_uri()],
                           check=True, capture_output=True, timeout=60)
            print(target.name, target.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
