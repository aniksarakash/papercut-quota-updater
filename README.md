<div align="center">

<img src="docs/images/banner.png" alt="PaperCut Quota Updater: set every monthly print balance with one upload, straight from your Excel file" width="100%">

[![Tests](https://github.com/aniksarakash/papercut-quota-updater/actions/workflows/tests.yml/badge.svg)](https://github.com/aniksarakash/papercut-quota-updater/actions/workflows/tests.yml)
![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-1F5FD0)
![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-12294B)
![Languages](https://img.shields.io/badge/Interface-English%20%7C%20%E0%A6%AC%E0%A6%BE%E0%A6%82%E0%A6%B2%E0%A6%BE-0B7A4B)
![Network](https://img.shields.io/badge/Network-never%20used-6B3FC4)

**[Quick start](#quick-start)** · **[Excel format](#the-excel-file-it-needs)** · **[Screenshots](#a-closer-look)** · **[Guides](#guides)** · **[Roadmap](#what-could-come-next)**

</div>

Some workplaces give every person their own monthly print balance. The approved amounts are already in an Excel file, but someone still types them into PaperCut one user at a time.

This Windows app reads that Excel file, checks every row, and writes **one file that PaperCut imports in one go**. Anything uncertain is shown to you, never guessed.

<div align="center">
<img src="docs/images/walkthrough.gif" alt="The four steps: choose the file, review the rows, create the upload file, and confirm the upload" width="88%">
</div>

## What you get

- **One upload instead of hundreds of edits.** It sets each balance and marks the person Restricted.
- **Every row accounted for.** Blank usernames, duplicates and bad amounts are left out, each with a reason.
- **Safe to run twice.** It remembers what you uploaded, so a second file in the same month holds only new people and changed quotas.
- **A record you can search.** See who was given what, when and by whom, and export it to Excel.
- **Offline and private.** No network, no password, no administrator rights.
- **English and বাংলা**, switched with one click.

## Quick start

You need Windows and Python 3.12 or later.

```powershell
git clone https://github.com/aniksarakash/papercut-quota-updater.git
```

```powershell
cd papercut-quota-updater
```

```powershell
python -m pip install -r requirements.txt
```

Try it with invented data. It works on a copy, so you can click everything:

```powershell
python tools/demo.py
```

Then start it for real:

```powershell
python quota_app.py
```

## The Excel file it needs

**[Get the template: Quota-Template.xlsx](template/Quota-Template.xlsx)**

| Department Name | Username | Full Name | Total Balance |
|---|---|---|---:|
| Finance | ada.example | Ada Example | 500.00 |
| Finance | bruno.example | Bruno Example | 1,250.50 |
| Design | | Celia Example | 200.00 |

- **Username**, **Full Name** and **Total Balance** are needed. The department is optional.
- Keep the headings in the first 10 rows. Column order and extra columns do not matter.
- **Total Balance** is a plain number, without a currency sign.
- A blank username is fine: the program asks once and remembers it.

All the rules are in the **[Excel format guide](docs/EXCEL-FORMAT.md)**.

## How it works

```mermaid
flowchart LR
    excel["Quota Excel file"] --> check{"Check<br/>every row"}
    list["PaperCut user list<br/>(optional PDF)"] -.-> check
    history[("Upload history")] -.-> check
    check -->|ready| file["Upload file (.txt)"]
    check -->|uncertain| person["You decide"]
    person --> check
    check --> report["Excel report"]
    file --> papercut["You import it<br/>in PaperCut"]
    papercut -->|"I uploaded it"| history
```

The program never connects to PaperCut. A person always does the import, so a person always makes the last check.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/chart-rows-dark.svg">
  <img src="docs/images/chart-rows-light.svg" alt="Of 120 example rows, 103 are ready, 12 use a saved username, 2 need a username and 3 have a problem" width="100%">
</picture>

## A closer look

| Every row, checked | What to look at first |
|:-:|:-:|
| ![Main window with 120 checked rows](docs/images/review.png) | ![Warnings with a reason for each row](docs/images/warnings.png) |
| **Only what changed** | **A second yes before lowering** |
| ![New, increased and reduced quotas in the same month](docs/images/changes.png) | ![Confirmation that lists each lowered balance](docs/images/lower.png) |
| **Searchable history** | **The same app in Bangla** |
| ![List of uploaded files](docs/images/history.png) | ![Main window in Bangla](docs/images/review-bangla.png) |

### Charts, on screen and in the Excel report

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/chart-months-dark.svg">
  <img src="docs/images/chart-months-light.svg" alt="Balance uploaded each month from July to December 2026, split into first upload, people added later and extra" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/chart-departments-dark.svg">
  <img src="docs/images/chart-departments-light.svg" alt="Quota by department in December 2026, with Production highest" width="100%">
</picture>

These two are drawn from the [example data](examples/). Here is the app's own view:

![Charts window with four charts](docs/images/charts.png)

## Is it right for you?

PaperCut already has [quota scheduling](https://www.papercut.com/help/manuals/ng-mf/applicationserver/user-quota-allocation). If everyone in a group gets the same amount, use that: it runs by itself. This tool is for **individual amounts per person** that live in a spreadsheet.

Three things to know before you start:

- The import **sets** the balance. It does not add to what is left, and earlier printing is not counted.
- It was designed for **PaperCut MF 19.2.2**. The three fields it writes are the same in PaperCut's current manual, but test with two users first.
- An import cannot be undone, so back up PaperCut before each one.

## Guides

| Guide | For |
|---|---|
| [Getting started](docs/GETTING-STARTED.md) | Your first ten minutes |
| [Excel format](docs/EXCEL-FORMAT.md) | Preparing the quota file |
| [Monthly workflow](docs/MONTHLY-WORKFLOW.md) | The routine, and changes during the month |
| [Administrator guide](docs/ADMIN-GUIDE.md) | Where to put it, backups and permissions |
| [Troubleshooting](docs/TROUBLESHOOTING.md) | Messages, and what to do about them |
| [Developer guide](docs/DEVELOPER-GUIDE.md) | Changing the code |
| Illustrated PDF: [English](docs/User-Guide-English.pdf) · [বাংলা](docs/User-Guide-Bangla.pdf) | Handing to the IT team |
| [Requirements](docs/PRD.md) · [Technical design](docs/TECHNICAL-DESIGN.md) · [Security whitepaper](docs/Security-Whitepaper.pdf) | The reasoning behind it |

## What could come next

| Next | Later | To explore |
|---|---|---|
| Your own column headings | Command-line mode | Flagging unusual changes |
| CSV files | Import helper for the server | Department budgets |
| More languages | Check balances after the import | Manager approval |
| Signed downloads | Safe use by several people | Suggested quotas from real use |

These are ideas, not promises. The reasons and rough effort are in the **[roadmap](ROADMAP.md)**.

## Privacy

Everyone in this repository is invented. If you use the tool for real, `.gitignore` keeps `data/`, `output/`, `user_list.pdf` and workbooks in the main folder out of git. Please never post real staff data in an issue.

## Licence

No licence has been chosen yet, so all rights are reserved. You can read the code and try it. Please [ask](https://github.com/aniksarakash/papercut-quota-updater/issues/new/choose) before you reuse it in your own work. Third-party licence texts are in [tools/licences](tools/licences).

PaperCut is a trademark of its owner. This is an independent project. It is not made, endorsed or supported by PaperCut Software.
