"""Makes docs/Security-Whitepaper.pdf. Run:  python tools/make_whitepaper.py      Needs Microsoft Edge.

Every statement here was tested or checked for the version named below. Check them again before changing VERSION.
"""
import subprocess
import tempfile
from pathlib import Path

from make_guide import CSS, EDGE, ROOT, picture, ui

VERSION, DATE = "1.8.0", "29 December 2026"

EXTRA_CSS = """
.flow { display: flex; align-items: stretch; gap: 3mm; margin: 3mm 0 5mm } .flow .card { flex: 1; padding: 4mm; font-size: 9.5pt }
.flow .card b { display: block; font-size: 10.5pt; margin-bottom: 1mm } .flow .to { align-self: center; font-size: 17pt; color: #55657E }
.edge { border: .5mm dashed #1F5FD0; border-radius: 4mm; padding: 4mm 5mm 1mm; margin: 3mm 0 5mm }
.edge > span { font-weight: 600; color: #1F5FD0; font-size: 9.5pt } td { vertical-align: top } .main { font-size: 10pt }
code { font: 9pt Consolas, monospace; background: #EEF2F9; border-radius: 1mm; padding: .4mm 1.4mm }
pre { font: 9pt/1.5 Consolas, monospace; background: #12294B; color: #E7ECF5; border-radius: 2mm; padding: 3.5mm 5mm; margin: 2mm 0 4mm;
  white-space: pre-wrap } .tight td { padding: 1.7mm 3mm; font-size: 9.3pt } .tight th { padding: 1.7mm 3mm; font-size: 9.3pt }
"""


def table(head, rows):
    return ('<table class="tight"><tr>' + "".join(f"<th>{x}</th>" for x in head) + "</tr>"
            + "".join("<tr>" + "".join(f"<td>{x}</td>" for x in row) + "</tr>" for row in rows) + "</table>")


def bullets(items):
    return "<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>"


def box(colour, title, text):
    return f'<div class="box {colour}"><b class="t">{title}</b>{text}</div>'


def tag(colour, text):
    return f'<span class="tag {colour}">{text}</span>'


def cards(items):
    return '<div class="row tiles">' + "".join(
        f'<div class="card {c}"><b>{title}</b>{text}</div>' for c, title, text in items) + "</div>"


PAGES = [
    ("n", "Summary", "Security at a glance", cards([
        ("g", "No connections", "It does not use the network. It has no server, account, update check or telemetry."),
        ("b", "No administrator rights", "It runs as the signed-in Windows user and installs nothing."),
        ("p", "No passwords", "It never asks for or stores a password, PIN or card number."),
        ("a", "A person decides", "It cannot change PaperCut. An administrator imports the file.")])
        + "<h2>What the program does</h2><p>PaperCut Quota Updater reads a quota Excel file and creates a text file that a PaperCut "
          "administrator imports to set print balances. It is a single Windows program for IT staff, used on their own computer or "
          "from a shared folder.</p>"
        + "<h2>What this paper covers</h2>" + bullets([
            "How data moves through the program, what is stored, and where.",
            "The protections in the program, and how they were tested.",
            "The weaknesses found during testing, and the risks that remain.",
            "What you should do to use it safely."])
        + box("a", "About the testing", f"The developer carried out this assessment on version {VERSION}, on {DATE}. It is not an "
              "independent penetration test or a certification. The results describe that version only.")),
    ("b", "Design", "How data moves", '<div class="edge"><span>Your computer, as the signed-in Windows user</span><div class="flow">'
        '<div class="card b"><b>Input</b>Quota Excel file, and optionally PaperCut\'s User list report (PDF). Both are only read.</div>'
        '<div class="to">➜</div><div class="card p"><b>Program</b>Checks every row, shows warnings and asks who to include.</div>'
        '<div class="to">➜</div><div class="card g"><b>Output</b>Upload file (.txt), Excel report, and the local history.</div></div></div>'
        '<div class="flow"><div class="card a"><b>Outside the program</b>The administrator signs in to PaperCut and imports the text '
        "file. The program takes no part in this step and has no access to PaperCut.</div></div>"
        + "<h2>Where trust changes</h2>" + table(("Point", "Why it matters", "What the program does"), [
            ("Input files", "They come from other people and may be damaged or hostile.", "Treats every file as untrusted, with limits on "
             "size, rows and pages."),
            ("Saved data", "Anyone who can write to the folder can edit it.", "Checks the structure of the history and refuses damaged data."),
            ("Upload file", "It sets balances in PaperCut.", "Records its SHA-256 fingerprint and warns if the file was changed."),
            ("Reports", "They are opened in Excel.", "Writes text as text, so a name cannot become a formula.")])
        + "<h2>Network</h2><p>The Python networking modules are left out of the program. Its window library (Tcl/Tk) contains general "
          "network functions, as it does in every program that uses it; this program never calls them. No connection or open port was "
          "seen while it was monitored.</p>"),
    ("g", "Data", "What is stored, and where", "<p class='lead'>Everything stays in the program's own folder. Nothing is sent to the "
        "developer or anyone else.</p>" + table(("Location", "Contents", "Personal data"), [
            ("<code>output</code>", "Upload files, reports and exported histories", "Usernames, names, departments, quotas"),
            ("<code>data\\history.json</code>", "Uploaded files: month, time, quotas, and the Windows user who made each file",
             "Usernames, names, departments, quotas"),
            ("<code>data\\pending.json</code>", "The last file, until it is confirmed", "Same as the history"),
            ("<code>data\\name_choices.json</code><br><code>data\\confirmed.json</code>", "Usernames that IT entered or confirmed",
             "Names and usernames"),
            ("<code>data\\settings.json</code>", "Language and the last Excel file's location", "None, unless the path contains a name"),
            ("<code>user_list.pdf</code>", "PaperCut's report, if you place it there", "Names, usernames, e-mail addresses, balances")])
        + "<h2>Not collected</h2><p>Passwords, PINs, card numbers, document names, print contents, location or usage statistics.</p>"
        + "<h2>Keeping and deleting</h2>" + bullets([
            "The program does not delete records by itself. Your organisation decides how long to keep them.",
            "To remove old records, delete files from <code>output</code>. Deleting <code>history.json</code> removes the whole history; the "
            "program then no longer knows who already has this month's quota.",
            "The program unpacks its own components to the user's temporary folder while it runs, and removes them when it closes. "
            "These hold no personal data."])
        + box("a", "The files are not encrypted", "Anyone who can open the folder can read them. Limit access to the folder, and use disk "
              "encryption such as BitLocker.")),
    ("p", "Protections", "Threats and controls", table(("Threat", "Control in the program"), [
        ("Hostile Excel file: archive bomb, huge sheet or merged area", "Limits: 50 MB file, 60 MB unpacked, 20,000 rows. Merged areas are "
         "not expanded in memory."),
        ("XML attacks in Excel files (entity bomb, reading other files)", "Refused by a hardened XML reader (defusedxml)."),
        ("Macros", "Never run. The program reads saved values only."),
        ("Hostile PDF", "Limits on size, pages and text. The PDF engine is built without JavaScript. Unexpected layouts are refused."),
        ("Extra lines hidden in a username, to change another user's balance", "Usernames with tabs, line breaks or invisible characters are "
         "left out and flagged."),
        ("Formula injection in reports", "Text from input files is always written as text."),
        ("Edited or damaged history", "Every entry is checked when the program starts. Damaged data stops it with a clear message."),
        ("Upload file changed after it was created", "SHA-256 fingerprint is compared when you confirm the upload, and when you open the file "
         "from the History."),
        ("Quota given twice by mistake", "The history shows who already has it. Refilling everyone needs a second confirmation."),
        ("Balance lowered by mistake", "A second window lists every user and amount, and asks to confirm. "
         "Each change is recorded."),
        ("Quota given to the wrong person", "Usernames are compared with PaperCut's list, and never guessed from a name."),
        ("Memory attacks on the program", "ASLR, high-entropy ASLR, DEP and Control Flow Guard are on."),
        ("Outdated components", "Built with the newest maintenance release of Python 3.14, and packages scanned before release.")])),
    ("a", "Testing", "How it was tested", f"<p class='lead'>Results for version {VERSION}, {DATE}, on Windows 11.</p>" + table(
        ("Test", "Method", "Result"), [
            ("Code scan", "Bandit, on about 2,700 lines of program code", "0 high, 0 medium, 3 low. The 3 are the program opening its own output "
             "folder and files."),
            ("Known vulnerabilities", "pip-audit, on all bundled Python packages", "None found"),
            ("Attack tests", "11 automated tests with hostile files and edited data", "All pass"),
            ("Function tests", "33 automated tests, 3 of them in the real windows", "All pass"),
            ("Damaged files", "6,076 randomly corrupted Excel and PDF files", "No crash or hang; the slowest took 0.15 seconds"),
            ("Network", "TCP connections, UDP ports and listeners checked 40 times while running", "None seen"),
            ("Contents of the program", "Unpacked and searched", "No customer data, usernames, internal addresses or secrets"),
            ("Privileges", "Program manifest", "Runs as the current user; never asks for administrator rights"),
            ("Malware", "Microsoft Defender scan", "No threats found"),
            ("Independence", "Run with no Python on the path", "Works")])
        + "<h2>Weaknesses found and fixed</h2>" + table(("Finding", "Effect before the fix", "Status"), [
            ("Merged areas were expanded in memory", "A tiny Excel file could freeze the program", tag("g", "Fixed")),
            ("Very large balances were not limited", "The check stopped with an error", tag("g", "Fixed")),
            ("Damaged Excel or PDF files stayed open", "The file could not be replaced until the program closed", tag("g", "Fixed")),
            ("Invalid positions in a PDF", "The check stopped with an error", tag("g", "Fixed")),
            ("Saved history was trusted without checks", "Edited data could cause errors later", tag("g", "Fixed")),
            ("Python 3.14.3 was bundled", "Later security fixes were missing", tag("g", "Fixed")),
        ]) + "<p>The first five were in the program itself. They could stop or freeze it, but testing showed no way to read other data or run code.</p>"),
    ("r", "Remaining risks", "What you should know", table(("Risk", "What to do"), [
        ("<b>The program is not digitally signed.</b> Windows may show an \"unknown publisher\" warning, and cannot prove who made it.",
         "Compare its SHA-256 value with the one your supplier gives you (next page)."),
        ("<b>No sign-in inside the program.</b> Anyone who can open the folder can use it.", "Give only the IT team access to the folder."),
        ("<b>Records can be edited</b> by someone with write access. The history is a working record, not tamper-proof evidence.",
         "Limit write access and back up the folder. PaperCut's own logs show what was really changed."),
        ("<b>A changed program file.</b> If others can write to the folder, they could replace the program or add files beside it.",
         "Do not run it from a folder that ordinary users can write to."),
        ("<b>Several people at once.</b> Two people working in the same folder could overwrite each other's history.", "One person at a time."),
        ("<b>New vulnerabilities</b> may be found in bundled components.", "Install new versions from your supplier. The program does not check "
         "for updates."),
        ("<b>PaperCut itself.</b> The program does not protect the PaperCut server.", "Keep PaperCut up to date. Versions 8.0 and later that are "
         "older than 20.1.7, 21.2.11 or 22.0.9 have a critical flaw that is actively exploited (CVE-2023-27350).")])
        + "<h2>Bundled components</h2>" + table(("Component", "Version", "Used for", "Licence"), [
            ("Python", "3.14.11", "Running the program", "PSF"), ("Tcl/Tk", "9.0.4", "Window", "Tcl/Tk (BSD style)"),
            ("OpenSSL (libcrypto)", "3.5.10", "SHA-256", "Apache 2.0"), ("Expat", "2.11.0", "Reading XML", "MIT"),
            ("PDFium, pypdfium2", "161.0.8216, 5.16.1", "Reading PDF, drawing", "BSD, Apache 2.0"),
            ("openpyxl, et_xmlfile", "3.1.5, 2.0.0", "Excel files", "MIT"), ("defusedxml", "0.7.1", "Safe XML", "PSF"),
            ("PyInstaller loader", "6.22.3", "Packing into one file", "GPL with exception for bundled programs")])
        + "<p>The full list is in <code>sbom.cdx.json</code> (CycloneDX). Licence texts are in <code>THIRD-PARTY-LICENSES.txt</code>.</p>"),
    ("g", "For your team", "Using it safely", "<h2>Check the program before first use</h2><p>In PowerShell, in the program's folder:</p>"
        "<pre>Get-FileHash \"PaperCut Quota Updater.exe\" -Algorithm SHA256</pre><p>The value must match <code>SHA256SUMS.txt</code>. Get that "
        "value from your supplier in a separate message, so that one changed download cannot fool you.</p>"
        "<h2>Checklist</h2><ol>" + "".join(f"<li>{x}</li>" for x in [
            "Put the program in a folder that only the IT team can open and write to.",
            "Turn on disk encryption on that computer or server.",
            "Include the folder's <code>data</code> and <code>output</code> in your backups.",
            "Back up PaperCut before each import, and test with two users the first time.",
            "Keep \"Create new users\" unticked when importing.",
            "Compare the number of users PaperCut updated with the number the program shows.",
            "Decide how long to keep reports and user lists, and delete old ones.",
            "Keep Windows, Excel and PaperCut up to date."]) + "</ol>"
        "<h2>Data protection</h2><p>Your organisation controls the data and is responsible for it under the laws that apply to you. The "
        "developer receives none of it, so no data processing by the developer takes place through the program.</p>"
        + box("b", "Reporting a security problem", "Contact the supplier who gave you the program. Please include the program version, what "
              "happened, and how to repeat it. Do not send files with real personal data.")
        + "<p style='font-size:8.5pt;color:#55657E;margin-top:4mm'>PaperCut is a trademark of its owner. This program is an independent tool. "
          "It is not made, endorsed or supported by PaperCut Software.</p>"),
]


def main():
    pages = []
    for number, (colour, kicker, title, body) in enumerate(PAGES, 2):
        pages.append(f'<section class="page {colour}"><div class="head"><small>{kicker}</small><h1>{title}</h1></div><div class="main">{body}'
                     f'</div><div class="foot"><span>PaperCut Quota Updater {VERSION} · Security Whitepaper</span><span>{number}</span></div>'
                     "</section>")
    cover = (f'<section class="page cover"><img class="logo" src="{picture(ui.paint_logo().png(6))}"><small>Security Whitepaper</small>'
             "<h1>PaperCut Quota Updater</h1><p>How the program protects your data, how it was tested, and what remains your "
             'responsibility</p><div style="height:42mm"></div><div class="row toc">' + "".join(
                 f"<div><b>{a}</b>{b}</div>" for a, b in (
                     ("Design", "Data flow, storage and protections"), ("Testing", "Methods, results and fixed weaknesses"),
                     ("Your part", "Remaining risks and a safe-use checklist")))
             + f'</div><div class="meta">Version {VERSION} · {DATE}</div></section>')
    page = (f'<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>PaperCut Quota Updater: Security Whitepaper</title><style>'
            f'{CSS.replace("FONT", "Segoe UI")}{EXTRA_CSS}</style><body>{cover}{"".join(pages)}</body></html>')
    target = ROOT / "docs" / "Security-Whitepaper.pdf"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        source = Path(folder) / "paper.html"
        source.write_text(page, encoding="utf-8")
        subprocess.run([str(EDGE), "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={Path(folder) / 'edge'}",
                        f"--print-to-pdf={target}", source.as_uri()], check=True, capture_output=True, timeout=60)
    print(target.name, target.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
