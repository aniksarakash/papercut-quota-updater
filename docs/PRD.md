# PRD: PaperCut Monthly Quota Updater

| | |
|---|---|
| Version | 1.8, 29 December 2026: the quota in the Excel file is always the balance to set |
| Users | IT team |
| Target system | PaperCut MF 19.2.2, Batch User Import and Update |

## 1. Problem

Every month IT sets each user's print balance in PaperCut by hand, one user at a time. The approved quotas already exist in an Excel file, so this is slow repeat work and easy to get wrong.

## 2. Goal

IT picks the Excel file, checks the rows, and gets one file to upload to PaperCut. That upload sets every listed user's balance and marks them Restricted.

**Success means**

- One upload replaces all individual edits for the month.
- No balance goes to the wrong person: anything uncertain is shown to IT, never guessed.
- A second upload in the same month does not refill existing users' balances unless IT chooses that.

## 3. Inputs and output

| Item | Details |
|---|---|
| Quota workbook | An Excel file such as [`Monthly Print Quota.xlsx`](../examples/). The tool uses the first sheet that has `Username`, `Full Name` and `Total Balance` columns. See [EXCEL-FORMAT.md](EXCEL-FORMAT.md). |
| PaperCut user list (automatic) | `user_list.pdf`, PaperCut's User list report. Read by itself if it is in the program's folder; there is no field for it. People join and leave, so the list may be out of date. It is only used to point out differences: it never adds, removes or blocks a user. The Excel file decides who gets a quota. |
| Quota month | Chosen by IT on every run. |
| **Output: upload file** | Tab-delimited `.txt` with username, balance and `Y`. |
| **Output: review report** | `.xlsx` showing what happened to every row. For IT's records, not for upload. |

PaperCut requires **tab-delimited** text. A normal comma-separated CSV is not the documented format.

## 4. Requirements

### Usernames

| ID | Requirement |
|---|---|
| M1 | Quota users come from the Excel file. The username is the `Username` column, in lower case. |
| M2 | If the username is blank, use the one saved for that full name. If none is saved, IT types it once and the tool remembers it. |
| M3 | The tool suggests usernames from PaperCut's list, but IT confirms each one, because two people can have the same name. |
| M4 | A username in the Excel file always wins over a saved one. |
| M5 | After each check, a warning lists rows that are left out, and rows that do not agree with PaperCut: username not in the list, username belongs to another name, or an unused account while the person has one in use. IT can confirm a row once. |
| M6 | If two rows use the same username, leave both out and flag them until the Excel is corrected. |

### Balance and restriction

| ID | Requirement |
|---|---|
| B1 | Balance is the Excel `Total Balance`, rounded to 2 decimals, with no currency symbol or thousands separator. |
| B2 | Every user in the upload file gets Restricted = `Y`. |
| B3 | Rows with a missing, negative or non-numeric balance are left out and flagged. |
| B4 | Zero balances and balances above 10,000 are allowed but flagged. |
| B5 | No other PaperCut field (name, email, department and so on) is changed. |

### Repeat uploads in the same month

| ID | Requirement |
|---|---|
| R1 | The tool keeps a history, per month, of which users were uploaded. |
| R2 | If the month already has an upload, the tool shows how many users are already uploaded, new, increased and reduced. |
| R3 | The recommended choice includes only new users and ticked quota changes, so nobody without a change is touched. |
| R4 | For a changed quota, up or down, the balance is set to exactly the quota in the Excel file. What was printed before is not counted, and nothing is added or taken off. For example, 400 changed to 200 sets 200. |
| R4a | Every changed user starts with a tick. Without a tick the user is not in the file, and is listed again next time. |
| R4c | Before a file that lowers balances is created, a second window lists each user with old quota, change and balance to set, says what it means, and asks to go on or go back. |
| R4d | Every change is recorded with the old quota and the balance set: in the report, the History and the history export. |
| R4b | "Everyone" refills all balances, so it needs a second confirmation. |
| R5 | A file enters the history only when IT clicks **I uploaded it**. A file marked **I did not use it** is never stored there, so it cannot hide new users. |

### Output and records

| ID | Requirement |
|---|---|
| O1 | Before creating a file, show how many users are included and how many rows are left out. |
| O2 | The source Excel file is never modified. |

### History and charts

| ID | Requirement |
|---|---|
| H1 | The History screen lists every uploaded file: when it was uploaded, month, who is in it, number of users, total balance, and the Windows user who made it. |
| H2 | Searching a name or username shows every quota that user was given. |
| H3 | The report and the upload file of any history entry open with one click, and the whole history exports to Excel. |
| H4 | The Charts screen shows quota by department, the ten highest quotas, users by size of quota, and uploaded balance by month. It covers the checked Excel file or any uploaded month. |
| H5 | The report and the history export contain the same charts as native Excel charts. |

### Interface

| ID | Requirement |
|---|---|
| U1 | One `.exe` that runs without installing anything. |
| U2 | English and Bangla, switched with one click and remembered. Covers buttons, messages, notes, tooltips and the report. |
| U3 | Professional, colourful design with a tooltip on every option. |
| U4 | All windows can be resized, and the layout adapts to small screens. |
| U5 | Short animations and feedback after each action. They follow the Windows "Animation effects" setting. |

### Security

| ID | Requirement |
|---|---|
| S1 | The program makes no network connections and needs no administrator rights. |
| S2 | Input files and saved data are treated as untrusted: limited in size, checked, and never run. |
| S3 | A changed upload file is noticed when the upload is confirmed. |
| S4 | A release contains no staff data. It includes the whitepaper, licences, a component list and SHA-256 values. |

## 5. Out of scope for version 1

- Uploading to PaperCut automatically. IT uploads the file, so a person always does the final check.
- Creating PaperCut users. "Create new users" stays unticked.
- Removing the restriction from users who leave the list.
- Adding quota on top of what is left. PaperCut's import sets the balance; it does not add to it.

## 6. What the example file shows

`examples/Monthly Print Quota.xlsx` holds invented people, with the mistakes that real workbooks have:

| Check | Result |
|---|---|
| Quota rows | 120 |
| Ready | 103 |
| Username filled in from the saved ones | 12 |
| Left out: no username | 2 |
| Left out: other problems | 3: two rows with the same username, and one balance that is not a number |
| Balances above 10,000 | 2 |

Three more rows stay in the file with a warning: a misspelled username, a new employee who is not in PaperCut's list, and a name that differs from PaperCut's.

## 7. Risks

| Risk | How it is handled |
|---|---|
| "Everyone" is uploaded mid-month and refills balances | Recommended choice comes first, and a second confirmation is needed (R3, R4b) |
| A user has already printed when the quota changes | The balance becomes the full Excel quota, so earlier printing is not counted. The windows and the guide say so |
| A username is misspelled or not in PaperCut | The tool warns if it is not in the list. It stays in the file, because it may be a new account. PaperCut skips unknown users when "Create new users" is unticked. IT compares PaperCut's updated count with the number the tool shows |
| A username belongs to someone else | The tool compares the Excel name with PaperCut's name |
| The user list is old | Its date is always shown, with a reminder after 31 days |
| Wrong import | Back up PaperCut and try two users first, as PaperCut recommends |

## 8. Acceptance criteria

1. With the example files, all 120 rows are accounted for: 115 included, and 5 left out with a reason.
2. Each line of the upload file is `username<TAB>balance<TAB>Y`, with no header.
3. After a confirmed upload, adding one person to the Excel and running again shows 1 new user, and that file has one line.
4. In a new month, everyone is included and no question is asked.
   A quota changed from 400 to 200 puts exactly 200 in the file, and is not offered again.
5. A two-user test import into PaperCut shows the right balance and Restricted = Yes. **IT must do this one, on the live server.**
