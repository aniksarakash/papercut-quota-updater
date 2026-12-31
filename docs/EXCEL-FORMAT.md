# The Excel file this tool needs

Start from the ready-made template: **[Quota-Template.xlsx](../template/Quota-Template.xlsx)**. For a full example with 120 invented people, open [Monthly Print Quota.xlsx](../examples/Monthly%20Print%20Quota.xlsx).

## The columns

| Column heading | Needed? | What to enter | Example |
|---|---|---|---|
| `Department Name` | Optional | Used for the charts and the report. Merged cells are fine. `Department` also works. | `Finance` |
| `Username` | **Yes** | The person's username in PaperCut, up to 50 characters. It may be blank: the program asks once and remembers the answer. | `ada.example` |
| `Full Name` | **Yes** | Used to find a saved username and to compare with PaperCut's list. | `Ada Example` |
| `Total Balance` | **Yes** | The balance to set, as a number of 0 or more. | `1250.50` |

It looks like this:

| Department Name | Username | Full Name | Total Balance |
|---|---|---|---:|
| Finance | ada.example | Ada Example | 500.00 |
| Finance | bruno.example | Bruno Example | 1,250.50 |
| Design | | Celia Example | 200.00 |

The comma in `1,250.50` is only Excel's number format. The cell itself holds a plain number.

## Rules for the sheet

- The file is `.xlsx` or `.xlsm`. Macros are never run.
- The three needed headings are together in one row, within the **first 10 rows** of the sheet.
- Capital letters, spaces and punctuation in a heading do not matter: `TOTAL balance` and `User Name` both work. Other words do not: `User` or `Quota` is not recognised.
- The columns can be in any order, and extra columns are ignored.
- If the workbook has several sheets, the **first sheet that has all three headings** is used.
- Completely empty rows are skipped.
- **Save the file** before you check it. The program reads the saved file and never changes it.

## What happens to a balance

| In the cell | Result |
|---|---|
| `500` | 500.00 |
| `50.005` | 50.01, rounded to two decimals |
| A formula such as `=B2*3` | Its result, if the file was last saved in Excel |
| `0` | Allowed, with a note |
| More than 10,000 | Allowed, with a note, because it is often a typing mistake |
| Blank | Row left out |
| `-5` | Row left out |
| `$50`, or `1,250` typed as text | Row left out: enter the number only |
| `ask finance` | Row left out |

A row that is left out is always listed with its reason. Nothing disappears silently.

## What happens to a username

| In the cell | Result |
|---|---|
| `Ada.Example` | `ada.example`: usernames are written in lower case |
| Blank, but entered in the program before | Filled in from the saved usernames |
| Blank, and never entered | Row left out until you click **Enter username** |
| The same username on two rows | Both rows left out until you correct the file |
| Longer than 50 characters, or with a tab or line break | Row left out |

## The file it makes

The program turns the workbook into the tab-separated text file that PaperCut imports. There is no heading row:

```text
ada.example	500.00	Y
bruno.example	1250.50	Y
```

| Field | Meaning |
|---|---|
| 1 | Username |
| 2 | Credit balance to set |
| 3 | `Y` = Restricted, so the person cannot print past their balance |

PaperCut's format has eleven more fields, such as name and e-mail. They are not written, so PaperCut leaves them as they are. The full list is in [PaperCut's manual](https://www.papercut.com/help/manuals/ng-mf/applicationserver/user-import-update).

## Optional: PaperCut's user list

Export PaperCut's **User list** report as a PDF, name it `user_list.pdf`, and put it beside the program. Each check then also warns about usernames that are not in PaperCut or belong to somebody else. [This example](../examples/user_list.pdf) shows the layout.
