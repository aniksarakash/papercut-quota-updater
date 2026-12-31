# Technical Design: PaperCut Monthly Quota Updater

Implements [PRD.md](PRD.md). It is a Windows desktop app with no server, and it never connects to PaperCut.

## Files

| Path | Purpose |
|---|---|
| `quota_core.py` | Reading, usernames, history, chart figures and file writing. No screen code. |
| `quota_app.py` | The windows (tkinter). |
| `ui_theme.py` | Colours, fonts, buttons, tooltips and animations. |
| `ui_charts.py` | Drawing the charts. |
| `pdfium_tools.py` | Everything that uses PDFium: reading PDF text and drawing smooth pictures. |
| `i18n.py` | All text, in English and Bangla. |
| `assets/app.ico` | Program icon. |
| `tests/test_core.py` | Automated tests, using made-up users. |
| `tests/test_security.py` | Attack tests with hostile files and edited data. |
| `tests/test_app.py` | Tests of the real windows. They open for a moment. |
| `build.bat` | Builds `PaperCut Quota Updater.exe`. |
| `tools/make_guide.py` | Makes both PDF user guides with fresh screenshots. |
| `tools/make_whitepaper.py` | Makes the security whitepaper. |
| `tools/make_release.py` | Makes the customer package in `release/`, after checking it for staff data. |
| `tools/make_examples.py` | Makes the invented data in `examples/`. |
| `tools/make_template.py` | Makes `template/Quota-Template.xlsx`. |
| `tools/make_readme_images.py` | Makes the pictures in `docs/images/`. |
| `tools/demo.py` | Opens the program with a copy of the example data. |
| `data/` | `history.json`, `name_choices.json`, `confirmed.json`, `pending.json`, `settings.json`. |
| `output/` | Created on first use: upload files and reports. |

The `.exe` contains Python and every library it needs. Bangla uses Nirmala UI, a font that comes with Windows.

To check the `.exe` on another computer, run it with `--self-test EXCEL FOLDER`. It runs the main steps and writes the result to `self-test.txt` in that existing folder.

`data` and `output` sit beside the program. **Keep the `data` folder**: without it the tool loses the saved usernames and cannot tell who is new this month. If several people run the tool, they should all run the same copy from one shared folder, one person at a time.

## Upload file format

From the PaperCut 19.2 help page "Batch import and update user data":

| Field | Value written |
|---|---|
| 1. Username | From the Excel file, or saved in the tool, in lower case |
| 2. Credit balance | For example `590.00` |
| 3. Restricted status | `Y` |
| 4 to 14 | Not written, so PaperCut leaves them unchanged |

No header row, plain text without a byte-order mark, Windows line endings.

## Reading the Excel file

- Uses the first sheet with `Username`, `Full Name` and `Total Balance` headers in its first 10 rows. Header case and extra spaces are ignored.
- Reads the results Excel saved for formulas. The tool does not hold print prices, so a price change in the Excel formula needs no change here. If a formula has no saved result, the row is flagged and IT is asked to open and save the file in Excel.

## Row statuses

| Status | Included? | Meaning |
|---|---|---|
| Ready | Yes | Username is in the Excel file |
| Saved username | Yes | Username is blank in the Excel file and was filled in from `name_choices.json` |
| Needs a username | No | Username is blank and none is saved for this name |
| Problem | No | Balance or username is unusable, or two rows use the same username |

Saved usernames are stored by full name. Names are compared without case, spaces or punctuation.

## Checking against PaperCut's list

If `user_list.pdf` is beside the program, it is read at every check. Plain text extraction mixes up rows on some pages, so the tool uses the position of each word: every balance is one user row, and wrapped names join the nearest row. A list with an unexpected layout, a repeated username or missing pages is refused.

| Warning | When | Can be confirmed |
|---|---|---|
| Not in the PaperCut list | Username is not in the list | Yes, for example for a new employee |
| The list has this username as... | The Excel name and PaperCut's name differ | Yes |
| Unused in the list | It has no balance and is not Restricted, and the same person has another account that is in use | Yes |

The list is a snapshot, so these are hints: the rows stay in the file. Confirmed rows are stored in `confirmed.json` as username and name, so changing either one brings the check back.

## Window resizing

Tk moves each control separately, which is too slow to do at every step of a drag. The main window therefore lays out its content once, 60 ms after the size stops changing.

## Timers

Use `ui_theme.later()` for anything that runs later on a widget that can close. Tk keeps a closed widget's timer but gives its name to the next function, which then runs without its event ("missing 1 required positional argument: 'event'", fixed in 1.7).

## History

A created file is first kept alone in `pending.json`. It must be answered before another file can be created:

- **I uploaded it**: the entry moves to `history.json` with the time of the click.
- **I did not use it**: the entry is dropped. The files stay in `output`, but they are not in the history.

Each history entry holds the month, the file name, the Windows user, and per user the full quota, the balance in the file, the full name and the department. Reports and upload files are opened from `output` by file name, so moving the program's folder does not break them.

The history decides what a later file in the same month contains:

- **New**: not in the history for that month.
- **Changed**: in the history with a lower or higher quota. The upload file gets exactly the quota in the Excel file. The history stores it, so the same change is not offered twice.

Changed quotas are also kept in the entry's `changes`: per user the old quota. Entries made before 1.7 do not have it. Entries made with 1.7 may also hold the balance that was left at that time; it is ignored.

The history entry's `mode` is `everyone`, `new`, `increased`, `new-and-increased`, `reduced` or `mixed`. Versions before 1.8 refuse a history with changed quotas, so replace every copy that uses the same `data` folder.

## Charts

`quota_core.py` works out the figures, and both the screen and the Excel files use them. Departments beyond the eighth are joined as "Other departments". In the monthly chart, a month's first upload, users added later and extra balance are separate colours, checked for colour blindness. For a changed quota only the increase is counted there; a reduction adds nothing. All axes start at zero.

## Security

The threats, controls, test results and remaining risks are in `Security-Whitepaper.pdf`. For a new release:

1. Run `build.bat` with the newest Python 3.14 or later (`BUILD_PYTHON` chooses which). It leaves out all Python networking modules.
2. Run all tests, and scan the code and packages (`bandit`, `pip-audit`).
3. Update the version in `assets/version.txt`, `tools/make_whitepaper.py` and `tools/make_release.py`, and every result in the whitepaper.
4. Run the three `tools` scripts. Give customers only the package from `release/`, **never the folder you work in**: after real use it contains staff data in `user_list.pdf`, `data` and `output`. `.gitignore` keeps those out of the repository.

PyMuPDF was replaced by PDFium because its AGPL licence would require publishing the source code.
