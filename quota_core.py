"""Reading, matching, history and file writing for the PaperCut quota tool.

No screen code lives here. See docs/TECHNICAL-DESIGN.md.
"""
import collections
import difflib
import hashlib
import io
import json
import os
import re
import zipfile
from dataclasses import dataclass, field
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from functools import cached_property
from pathlib import Path

os.environ["OPENPYXL_LXML"] = "False"  # use the XML reader that defusedxml protects, also on a developer's computer
import defusedxml  # noqa: F401  (openpyxl uses it by itself; without it the program must not start)
import openpyxl
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.line import LineProperties
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from i18n import TEXT, month_label, t
from pdfium_tools import read_words

HIGH_BALANCE = Decimal(10000)
# Limits that no real file reaches, but a damaged or hostile one might.
MAX_FILE, MAX_UNPACKED, MAX_ROWS, MAX_BALANCE = 50_000_000, 60_000_000, 20_000, Decimal(10) ** 9
# openpyxl makes a cell object for every cell of a merged area, so one merged column would freeze the program.
Worksheet._clean_merge_range = lambda sheet, area: None
MONTH_COLOURS = ("#1F5FD0", "#16A66A", "#C77700")  # first upload, added later, extra; safe for colour blindness

READY = "Ready"  # username is in the Excel file
SAVED = "Saved username"  # blank in the Excel file, entered in the tool before
NO_USERNAME = "Needs a username"
PROBLEM = "Problem"
INCLUDED = (READY, SAVED)


class QuotaError(Exception):
    """A problem to show to the person using the tool, as a key from i18n.TEXT."""

    def __init__(self, key, **values):
        super().__init__(key)
        self.key, self.values = key, values

    def __str__(self):
        return t(self.key, **self.values)


@dataclass
class User:
    username: str
    full_name: str
    balance: Decimal
    restricted: bool

    @property
    def in_use(self):
        return self.restricted or self.balance != 0


@dataclass
class UserList:
    """PaperCut's own list of users on the day it was downloaded. People join and leave, so it is only a hint."""
    users: dict  # lower-case username -> User
    created: datetime

    @cached_property
    def by_name(self):
        names = collections.defaultdict(list)
        for user in self.users.values():
            if user.full_name:
                names[name_key(user.full_name)].append(user)
        return names

    @cached_property
    def similar(self):
        return {}  # finding similar names is slow, so results are kept

    def named(self, name):
        return self.by_name.get(name_key(name), [])


@dataclass
class Row:
    number: int  # row number in the Excel sheet
    department: str
    excel_username: str
    full_name: str
    balance: Decimal | None
    problem: tuple | None = None  # note about an unusable balance
    status: str = ""
    username: str = ""  # the PaperCut username that will be used
    papercut_name: str = ""  # full name of that account in PaperCut's list
    notes: list = field(default_factory=list)  # (key, values) pairs for i18n

    @property
    def included(self):
        return self.status in INCLUDED

    @property
    def needs_attention(self):
        return not self.included or bool(self.notes)

    def notes_text(self):
        return " ".join(t(key, **values) for key, values in self.notes)


def name_key(text):
    """Compare names without case, spaces or punctuation."""
    return "".join(c for c in str(text or "").casefold() if c.isalnum())


# ---------------------------------------------------------------- PaperCut user list

MONEY = re.compile(r"^-?\(?-?\D{0,3}[\d,]+\.\d{2}\)?$")


def read_user_list(path):
    """Read PaperCut's User list report (PDF).

    Plain text extraction mixes up rows on some pages, so the position of each word is used instead.
    """
    try:
        if os.path.getsize(path) > MAX_FILE:
            raise ValueError("the file is too large")
        # Read it all first: opening by name would keep a damaged file locked.
        pages = read_words(Path(path).read_bytes())
    except Exception as exc:
        raise QuotaError("err.pdf_open", detail=exc) from exc
    users, texts = {}, []
    for number, words in enumerate(pages, 1):
        texts.append(" ".join(w[4] for w in sorted(words, key=lambda w: (round(w[1]), w[0]))))
        for user in _read_page(words, number):
            if user.username.lower() in users:
                raise QuotaError("err.pdf_layout", page=number)
            users[user.username.lower()] = user
    text = " ".join(texts)
    stated = {int(number) for number in re.findall(r"Page \d+ of (\d+)", text)}
    found = re.search(r"([A-Z][a-z]{2} \d{1,2}, \d{4}) (\d{1,2}:\d{2}:\d{2} [AP]M)", text)
    if not users or not found or stated - {len(pages)}:
        raise QuotaError("err.pdf_incomplete")
    return UserList(users, datetime.strptime(" ".join(found.groups()), "%b %d, %Y %I:%M:%S %p"))


def _read_page(words, number):
    problem = QuotaError("err.pdf_layout", page=number)
    top = next((w for w in words if w[4] == "USERNAME"), None)
    header = {w[4]: w for w in words if top and abs(w[1] - top[1]) < 3}
    if not {"FULL", "BALANCE", "RESTRICTED"} <= header.keys():
        raise problem
    name_left, balance_right, restricted = header["FULL"][0] - 2, header["BALANCE"][2], header["RESTRICTED"]
    # The last page ends with a "CREATED DATE" table that is not user data.
    bottom = min((w[1] for w in words if w[4] == "CREATED" and w[0] < name_left), default=float("inf"))
    body = [w for w in words if top[3] - 1 < w[1] < bottom - 1]

    anchors = [w for w in body if abs(w[2] - balance_right) < 3 and MONEY.match(w[4])]  # one balance per user
    if not anchors:
        return
    rows = [{"user": [], "name": [], "flag": []} for _ in anchors]
    for w in body:
        index = min(range(len(anchors)), key=lambda i: abs(anchors[i][1] - w[1]))
        distance = abs(anchors[index][1] - w[1])
        if w[4] in ("Yes", "No") and restricted[0] - 3 <= (w[0] + w[2]) / 2 <= restricted[2] + 3:
            rows[index]["flag"].append(w)
        elif w[0] < name_left and distance < 3:
            rows[index]["user"].append(w)
        elif name_left <= w[0] and w[2] < anchors[index][0] and distance < 17:
            rows[index]["name"].append(w)  # long names wrap above and below the row
    for anchor, row in zip(anchors, rows):
        if not row["user"] or len(row["flag"]) != 1:
            raise problem
        balance = Decimal(re.sub(r"[^\d.]", "", anchor[4])) * (-1 if "(" in anchor[4] or "-" in anchor[4] else 1)
        yield User(" ".join(w[4] for w in sorted(row["user"])),
                   " ".join(w[4] for w in sorted(row["name"], key=lambda w: (round(w[1]), w[0]))),
                   balance, row["flag"][0][4] == "Yes")


# ---------------------------------------------------------------- Quota Excel

def read_quotas(path):
    """Return (sheet name, rows) from the first sheet with the needed columns."""
    try:
        if os.path.getsize(path) > MAX_FILE:
            raise ValueError("the file is too large")
        # Read it all first: opening by name would keep a damaged file locked.
        content = io.BytesIO(Path(path).read_bytes())
        with zipfile.ZipFile(content) as archive:
            if sum(entry.file_size for entry in archive.infolist()) > MAX_UNPACKED:
                raise ValueError("the file is too large")
        book = openpyxl.load_workbook(content, data_only=True)
    except PermissionError as exc:
        raise QuotaError("err.xls_locked") from exc
    except Exception as exc:
        raise QuotaError("err.xls_open", detail=exc) from exc

    for sheet in book.worksheets:
        for header_row in range(1, min(sheet.max_row, 10) + 1):
            columns = {}
            for cell in sheet[header_row]:
                columns.setdefault(name_key(cell.value), cell.column)
            if {"username", "fullname", "totalbalance"} <= columns.keys():
                return sheet.title, _read_rows(sheet, header_row, columns)
    raise QuotaError("err.xls_columns")


def _read_rows(sheet, header_row, columns):
    department_col = next((columns[k] for k in ("departmentname", "departmentnme", "department") if k in columns), None)
    last = max((row for (row, _), cell in sheet._cells.items() if cell.value is not None), default=header_row)
    if last > MAX_ROWS:
        raise QuotaError("err.xls_rows", limit=f"{MAX_ROWS:,}")
    merged = {}
    for area in sheet.merged_cells.ranges:
        if department_col and area.min_col <= department_col <= area.max_col:
            for number in range(area.min_row, min(area.max_row, last) + 1):
                merged[number] = sheet.cell(area.min_row, area.min_col).value

    rows = []
    for number in range(header_row + 1, last + 1):
        username = str(sheet.cell(number, columns["username"]).value or "").strip()
        full_name = str(sheet.cell(number, columns["fullname"]).value or "").strip()[:255]
        raw = sheet.cell(number, columns["totalbalance"]).value
        if not username and not full_name and not raw:
            continue
        department = merged.get(number) or (sheet.cell(number, department_col).value if department_col else "")
        balance, problem = _read_balance(raw)
        rows.append(Row(number, str(department or "").strip()[:200], username, full_name, balance, problem))
    if not rows:
        raise QuotaError("err.xls_empty", sheet=sheet.title)
    return rows


def _read_balance(raw):
    if raw is None or raw == "":
        return None, ("note.no_balance", {})
    try:
        if isinstance(raw, bool):
            raise InvalidOperation
        value = Decimal(str(raw).strip())
        if not value.is_finite():
            raise InvalidOperation
    except InvalidOperation:
        return None, ("note.not_number", {"raw": raw})
    if value < 0:
        return None, ("note.negative", {"raw": raw})
    if value >= MAX_BALANCE:
        return None, ("note.too_large", {})
    return value.quantize(Decimal("0.01"), ROUND_HALF_UP), None


# ---------------------------------------------------------------- Usernames

def match_rows(rows, choices, user_list=None, confirmed=()):
    """Fill in username, status and notes.

    `choices` maps choice_key(row) to a saved username. `confirmed` holds confirm_key(row) of rows that IT
    already checked by hand.
    """
    for row in rows:
        row.username, row.notes, row.papercut_name = row.excel_username.lower(), [], ""
        row.status = READY
        if not row.username:
            row.username = choices.get(choice_key(row), "")
            row.status = SAVED if row.username else NO_USERNAME
        if row.status == NO_USERNAME:
            row.notes.append(("note.no_username", {}))
        elif not valid_username(row.username):
            row.status = PROBLEM
            row.notes.append(("note.bad_username", {}))
        elif user_list:
            _check_with_papercut(row, user_list, confirm_key(row) in confirmed)
        elif " " in row.username and confirm_key(row) not in confirmed:
            row.notes.append(("note.space", {}))
        if row.problem:
            row.status = PROBLEM
            row.notes.append(row.problem)

    by_user = collections.defaultdict(list)
    for row in rows:
        if row.username:
            by_user[row.username].append(row)
    for username, group in by_user.items():
        if len(group) > 1:
            numbers = ", ".join(str(r.number) for r in group)
            for row in group:
                row.status = PROBLEM
                row.notes.append(("note.duplicate", {"rows": numbers, "user": username}))

    for row in rows:
        if row.included and row.balance == 0:
            row.notes.append(("note.zero", {}))
        elif row.included and row.balance > HIGH_BALANCE:
            row.notes.append(("note.high", {"limit": f"{HIGH_BALANCE:,}"}))


MAX_HINTS = 25


def _check_with_papercut(row, user_list, confirmed):
    user = user_list.users.get(row.username)
    if not user and confirmed:
        return  # for example a new employee who is not in an older list
    if not user:
        row.notes.append(("note.unknown", {}))
        key = confirm_key(row)
        # With a wrong or very old list everybody is unknown; hints for the first ones are enough.
        if key not in user_list.similar and len(user_list.similar) < MAX_HINTS:
            user_list.similar[key] = suggestions(row, user_list)
        similar = user_list.similar.get(key)
        if similar:
            row.notes.append(("note.similar", {"users": ", ".join(u.username for u in similar)}))
        return
    row.papercut_name = user.full_name
    if confirmed:
        return
    # Some Excel rows repeat the username instead of a name; there is nothing to compare then.
    if row.full_name.lower() not in ("", row.username) and name_key(row.full_name) != name_key(user.full_name):
        row.notes.append(("note.name_differs", {"name": user.full_name or "-"}))
    # Some people have two accounts. That only matters if the Excel file has the unused one.
    others = [u.username for u in user_list.named(user.full_name) if u.in_use and u is not user]
    if others and not user.in_use:
        row.notes.append(("note.other_account", {"users": ", ".join(others)}))


def suggestions(row, user_list):
    """PaperCut accounts that may belong to the row: the same name first, otherwise a similar name or username."""
    found = user_list.named(row.full_name)
    if not found:
        close = difflib.get_close_matches(name_key(row.full_name), user_list.by_name, 3, .82)
        found = [user for key in close for user in user_list.by_name[key]]
        if row.excel_username:
            close = difflib.get_close_matches(row.excel_username.lower(), user_list.users, 3, .82)
            found += [user_list.users[key] for key in close if user_list.users[key] not in found]
    return sorted(found, key=lambda user: not user.in_use)[:4]


DOUBTS = {"note.unknown", "note.name_differs", "note.other_account", "note.space"}


def username_warnings(rows):
    """Rows to show right after a check: left out, or not in agreement with PaperCut."""
    return [row for row in rows if not row.included
            or any(key in DOUBTS for key, _ in row.notes)]


def confirm_key(row):
    return f"{row.username}|{name_key(row.full_name)}"


def valid_username(username):
    """PaperCut allows up to 50 characters, and a tab or line break would damage the file."""
    return 0 < len(username) <= 50 and username.isprintable()


def choice_key(row):
    return f"{row.excel_username.lower()}|{name_key(row.full_name)}"


# ---------------------------------------------------------------- Saved data

def _is_run(run):
    """Check a history entry, because the file may have been edited or damaged."""
    try:
        users = run["users"].keys()
        changes = run.get("changes", {})  # not in files made before version 1.7
        numbers = [Decimal(value) for part in ("users", "balances") for value in run[part].values()]
        numbers += [Decimal(change["old"]) for change in changes.values()]
        texts = [run["by"], run["file"], run["sha256"], *run["names"].values(), *run["departments"].values()]
        return (all(run[part].keys() == users for part in ("balances", "names", "departments")) and changes.keys() <= users
                and all(number.is_finite() for number in numbers) and all(isinstance(text, str) for text in texts)
                and f"kind.{run['mode']}" in TEXT and bool(month_label(run["month"]))
                and bool(datetime.fromisoformat(run["created"]) and datetime.fromisoformat(run["uploaded"])))
    except (AttributeError, IndexError, InvalidOperation, KeyError, TypeError, ValueError):
        return False


def fingerprint(path):
    """SHA-256 of a file, or an empty text if it cannot be read."""
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return ""


class Store:
    """Upload history, remembered choices and last-used files, saved in the data folder."""

    def __init__(self, folder):
        self.folder = Path(folder)
        self.runs = self._load("history.json", [])  # uploaded files only
        if not all(map(_is_run, self.runs)):
            raise QuotaError("err.data_damaged", path=self.folder / "history.json")
        self.waiting = self._load("pending.json", {})  # the last file, until IT says whether it was uploaded
        if self.waiting and not _is_run({**self.waiting, "uploaded": self.waiting.get("created")}):
            raise QuotaError("err.data_damaged", path=self.folder / "pending.json")
        if any(run["file"] == self.waiting.get("file") for run in self.runs):
            self.waiting = {}  # the program was closed between the two saves in resolve()
        self.choices = self._load("name_choices.json", {})
        self.confirmed = self._load("confirmed.json", [])
        self.settings = self._load("settings.json", {})

    def _load(self, name, default):
        path = self.folder / name
        if not path.exists():
            return default
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError) as exc:  # very deep JSON, on Python before 3.14
            raise QuotaError("err.data_read", path=path, detail=exc) from exc
        if not isinstance(data, type(default)):
            raise QuotaError("err.data_damaged", path=path)
        return data

    def _save(self, name, data):
        self.folder.mkdir(parents=True, exist_ok=True)
        temporary = self.folder / (name + ".tmp")
        temporary.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(temporary, self.folder / name)

    def save_settings(self, **values):
        self.settings.update(values)
        self._save("settings.json", self.settings)

    def remember_choice(self, row, username):
        self.choices[choice_key(row)] = username.lower()
        self._save("name_choices.json", self.choices)

    def confirm(self, rows):
        """Remember that IT checked these rows by hand, so that they are not flagged again."""
        self.confirmed += [confirm_key(row) for row in rows if confirm_key(row) not in self.confirmed]
        self._save("confirmed.json", self.confirmed)

    def add_run(self, month, mode, file, quotas, balances=None, names=None, departments=None, changes=None):
        """Remember a created file until resolve() is called.

        `quotas` holds the quotas in the Excel file and `balances` what the upload file contains. They are the same,
        except in files made before version 1.8. `changes` maps users whose quota went up or down to the old quota.
        """
        balances, names, departments = balances or quotas, names or {}, departments or {}
        self.waiting = {
            "month": month, "mode": mode, "file": str(file), "sha256": fingerprint(file),
            "created": datetime.now().isoformat(timespec="seconds"), "by": os.environ.get("USERNAME", ""),
            "users": {name: str(balance) for name, balance in quotas.items()},
            "balances": {name: str(balances[name]) for name in quotas},
            "names": {name: names.get(name, "") for name in quotas},
            "departments": {name: departments.get(name, "") for name in quotas},
            "changes": {name: {"old": str(old)} for name, old in (changes or {}).items()},
        }
        self._save("pending.json", self.waiting)

    def pending(self):
        return self.waiting or None

    def resolve(self, uploaded):
        """Answer the question about the waiting file. Only an uploaded file enters the history."""
        if uploaded:
            self.runs.append({**self.waiting, "uploaded": datetime.now().isoformat(timespec="seconds")})
            self._save("history.json", self.runs)
        self.waiting = {}
        self._save("pending.json", self.waiting)

    def uploaded(self, month):
        """Return (quotas already uploaded for the month, date of the last upload)."""
        quotas, last = {}, None
        for run in self.runs:
            if run["month"] == month:
                quotas.update({name: Decimal(value) for name, value in run["users"].items()})
                last = datetime.fromisoformat(run["uploaded"])
        return quotas, last


# ---------------------------------------------------------------- Figures for the charts

@dataclass
class Quota:
    username: str
    full_name: str
    department: str
    amount: Decimal


def quotas_of_rows(rows):
    return [Quota(row.username, row.full_name, row.department, row.balance) for row in rows if row.included]


def quotas_of_month(runs, month):
    """The latest quota of every user in the month's uploads."""
    found = {}
    for run in runs:
        if run["month"] == month:
            for user, quota in run["users"].items():
                found[user] = Quota(user, run["names"][user], run["departments"][user], Decimal(quota))
    return list(found.values())


def by_department(quotas, limit=8):
    """Return (department, total, users), highest first. The smallest are joined under None."""
    groups = collections.defaultdict(list)
    for quota in quotas:
        groups[quota.department].append(quota.amount)
    rows = sorted(((name, sum(amounts), len(amounts)) for name, amounts in groups.items()), key=lambda row: -row[1])
    if len(rows) > limit:
        rest = rows[limit - 1:]
        rows = rows[:limit - 1] + [(None, sum(row[1] for row in rest), sum(row[2] for row in rest))]
    return rows


def highest(quotas, limit=10):
    return sorted(quotas, key=lambda quota: -quota.amount)[:limit]


SIZES = (("≤ 100", 100), ("100 – 500", 500), ("500 – 1,000", 1000), ("1,000 – 5,000", 5000), ("> 5,000", None))


def by_size(quotas):
    """Return (label, number of users) for each range of quota."""
    counts = [0] * len(SIZES)
    for quota in quotas:
        counts[next(i for i, (_, top) in enumerate(SIZES) if top is None or quota.amount <= top)] += 1
    return [(label, number) for (label, _), number in zip(SIZES, counts)]


def by_month(runs):
    """Return {month: [first upload, users added later, extra for users who already had a quota]}.

    For a changed quota the extra is the increase. A reduction adds nothing.
    """
    months, seen = {}, collections.defaultdict(set)
    for run in runs:
        month = run["month"]
        first = month not in months
        parts = months.setdefault(month, [Decimal(0)] * 3)
        for user, amount in run["balances"].items():
            old = old_quota(run, user)
            extra = Decimal(amount) if old is None else max(Decimal(run["users"][user]) - old, Decimal(0))
            parts[0 if first else 2 if user in seen[month] else 1] += extra
        seen[month].update(run["users"])
    return dict(sorted(months.items()))


# ---------------------------------------------------------------- Looking things up

def run_total(run):
    return sum((Decimal(value) for value in run["balances"].values()), Decimal(0))


def old_quota(run, user):
    """The user's quota before this file changed it, or None if it was not changed."""
    change = run.get("changes", {}).get(user)
    return Decimal(change["old"]) if change else None


def reduced_in(run):
    """The users whose quota and balance this file lowered."""
    return [user for user, change in run.get("changes", {}).items() if Decimal(run["users"][user]) < Decimal(change["old"])]


def find_user(runs, text):
    """Return (run, username) for every quota given to users whose username or name contains the text."""
    key = name_key(text)
    return [(run, user) for run in runs for user in run["users"]
            if key and (key in name_key(user) or key in name_key(run["names"][user]))]


def balances_of(rows):
    return {row.username: row.balance for row in rows if row.included}


def compare(current, earlier):
    """Return usernames that are (new, increased, reduced) since the month's earlier uploads."""
    new = [name for name in current if name not in earlier]
    increased = [name for name in current if name in earlier and current[name] > earlier[name]]
    reduced = [name for name in current if name in earlier and current[name] < earlier[name]]
    return new, increased, reduced


def mode_of(new, increased, reduced):
    """The kind of file, for the history. Each argument says whether such users are in it."""
    if reduced:
        return "mixed" if new or increased else "reduced"
    return "new-and-increased" if new and increased else "new" if new else "increased"


def note_changes(rows, earlier):
    """Add a note to each row that is new or has another quota than in the month's earlier uploads."""
    if not earlier:
        return
    for row in rows:
        if not row.included:
            continue
        if row.username not in earlier:
            row.notes.insert(0, ("note.new", {}))
        elif row.balance != earlier[row.username]:
            key = "note.increased" if row.balance > earlier[row.username] else "note.reduced"
            row.notes.insert(0, (key, {"old": f"{earlier[row.username]:,.2f}", "new": f"{row.balance:,.2f}"}))


# ---------------------------------------------------------------- Output

def write_upload_file(path, balances):
    if not balances:
        raise QuotaError("err.no_users")
    lines = []
    for username, balance in balances.items():
        if not valid_username(username):
            raise QuotaError("err.bad_username", user=username)
        lines.append(f"{username}\t{balance:.2f}\tY\r\n")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as file:
        file.writelines(lines)


def write_report(path, rows, balances, changes=None):
    """`balances` is what the upload file holds. `changes` is as in Store.add_run()."""
    changes = changes or {}
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = t("report.rows")
    sheet.append([t(key) for key in ("col.row", "col.department", "col.name", "col.user", "col.new",
                                     "report.in_file", "col.status", "col.notes", "report.change")])
    for row in rows:
        in_file, old = balances.get(row.username) if row.included else None, changes.get(row.username)
        sheet.append([
            row.number, row.department, row.full_name,
            row.username, row.balance,
            "-" if in_file is None else in_file, t(f"status.{row.status}"), row.notes_text(),
            "" if in_file is None or old is None else t(
                "report.lowered" if in_file < old else "report.raised", old=f"{old:,.2f}", new=f"{in_file:,.2f}"),
        ])
        colour = "FDE8E6" if not row.included else "FFF3D6" if row.notes else "F7F9FD" if row.number % 2 else None
        if colour:
            for cell in sheet[sheet.max_row]:
                cell.fill = PatternFill("solid", fgColor=colour)

    _finish_sheet(sheet, (10, 22, 28, 26, 14, 24, 19, 60, 75), "EF")
    quotas = quotas_of_rows(rows)
    if quotas:
        page = book.create_sheet(t("charts"))
        _add_chart(page, 1, t("chart.department"), t("total"), [
            (department_label(name), total) for name, total, _ in by_department(quotas)], "1F5FD0")
        _add_chart(page, 18, t("chart.highest"), t("history.quota"), [
            (quota.username, quota.amount) for quota in highest(quotas)], "6B3FC4")
        _add_chart(page, 35, t("chart.sizes"), t("history.count"), by_size(quotas), "16A66A")
    book.save(path)


def department_label(name):
    return t("chart.other") if name is None else name or t("chart.no_department")


def _add_chart(page, row, title, header, lines, colour):
    """Write a small table at the row, with a bar chart beside it."""
    page.column_dimensions["A"].width, page.column_dimensions["B"].width = 38, 16
    page.cell(row, 1, title), page.cell(row, 2, header)
    for index, (name, value) in enumerate(lines, row + 1):
        page.cell(index, 1, name).data_type = "s"
        page.cell(index, 2, value).number_format = "#,##0"
    for cell in page[row][:2]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="12294B")
    chart = BarChart(barDir="bar", gapWidth=60)
    chart.legend = None
    chart.add_data(Reference(page, min_col=2, min_row=row + 1, max_row=row + len(lines)))
    chart.set_categories(Reference(page, min_col=1, min_row=row + 1, max_row=row + len(lines)))
    chart.series[0].graphicalProperties.solidFill = colour
    chart.dataLabels = DataLabelList(showVal=True, showSerName=False, showCatName=False, showLegendKey=False)
    chart.x_axis.scaling.orientation = "maxMin"  # highest at the top, as in the table
    chart.x_axis.delete, chart.y_axis.delete, chart.y_axis.majorGridlines = False, True, None
    chart.y_axis.scaling.min = 0
    chart.width, chart.height = 20, 7.4
    _place_chart(page, chart, title, f"D{row}")


def write_history(path, runs):
    """Export the history: one sheet with the files, one with every quota given to every user."""
    book = openpyxl.Workbook()
    files = book.active
    files.title = t("history.files")
    files.append([t(key) for key in ("history.uploaded", "history.month", "history.kind", "history.count",
                                     "history.total", "history.reduced", "history.by", "history.file")])
    users = book.create_sheet(t("history.users"))
    users.append([t(key) for key in ("history.uploaded", "history.month", "col.user", "col.name", "history.quota",
                                     "report.in_file", "boost.was", "history.by")])
    for run in runs:
        when, month, by = datetime.fromisoformat(run["uploaded"]), month_label(run["month"]), run["by"]
        files.append([when, month, t(f"kind.{run['mode']}"), len(run["users"]), run_total(run), len(reduced_in(run)), by,
                      Path(run["file"]).name])
        for user, quota in run["users"].items():
            users.append([when, month, user, run["names"][user], Decimal(quota), Decimal(run["balances"][user]),
                          old_quota(run, user), by])
    for sheet, widths, money in ((files, (19, 17, 24, 10, 16, 16, 22, 62), "E"),
                                 (users, (19, 17, 26, 30, 14, 24, 14, 22), "EFG")):
        for cell in sheet["A"][1:]:
            cell.number_format = "yyyy-mm-dd hh:mm"
        _finish_sheet(sheet, widths, money)

    page = book.create_sheet(t("charts"))
    parts = ("chart.first", "chart.added", "chart.extra")
    page.append([t("history.month"), *map(t, parts)])
    for month, values in by_month(runs).items():
        page.append([month_label(month), *values])
    _finish_sheet(page, (20, 18, 18, 18), "BCD")
    chart = BarChart(barDir="col", grouping="stacked", overlap=100, gapWidth=80)
    chart.add_data(Reference(page, min_col=2, max_col=4, min_row=1, max_row=page.max_row), titles_from_data=True)
    chart.set_categories(Reference(page, min_col=1, min_row=2, max_row=page.max_row))
    for series, colour in zip(chart.series, MONTH_COLOURS):
        series.graphicalProperties.solidFill = colour[1:]
    chart.x_axis.delete, chart.y_axis.delete, chart.y_axis.number_format = False, False, "#,##0"
    chart.y_axis.scaling.min = 0
    chart.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill="D5DDEA"))
    chart.legend.position, chart.legend.overlay, chart.width, chart.height = "t", False, 24, 11
    _place_chart(page, chart, t("chart.months"), "F1")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    book.save(path)


def _place_chart(page, chart, title, cell):
    """Put the title in the cell above the chart: chart titles cover the bars and break Bangla letters."""
    page[cell] = title
    page[cell].font, page[cell].fill = Font(bold=True, size=12, color="12294B"), PatternFill()
    page.add_chart(chart, page[cell].offset(1).coordinate)


def _finish_sheet(sheet, widths, money):
    for index, width in enumerate(widths, 1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="12294B")
    for column in money:
        for cell in sheet[column][1:]:
            cell.number_format = "#,##0.00"
            cell.alignment = Alignment(horizontal="right")
    # Text from the workbook must never run as a formula.
    for line in sheet.iter_rows(min_row=2):
        for cell in line:
            if cell.data_type == "f":
                cell.data_type = "s"
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
