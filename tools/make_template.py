"""Makes template/Quota-Template.xlsx, the workbook to fill in for this program.  Run:  python tools/make_template.py"""
import sys
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import quota_core as core

TARGET = ROOT / "template" / "Quota-Template.xlsx"
HEAD = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="12294B")
SAMPLE = (("Finance", "ada.example", "Ada Example", 500), ("Finance", "bruno.example", "Bruno Example", 1250.5),
          ("Design", None, "Celia Example", 200))
RULES = (("Column", "Needed?", "What to enter"),
         ("Department Name", "Optional", "Used for the charts and the report. Merged cells are fine."),
         ("Username", "Yes", "The person's username in PaperCut. If it is blank, the program asks for it once and remembers it."),
         ("Full Name", "Yes", "Used to find a saved username and to compare with PaperCut's list."),
         ("Total Balance", "Yes", "The balance to set, as a plain number of 0 or more. A formula is fine if the file was saved in Excel."),
         ("", "", ""),
         ("Rule", "", "Why"),
         ("Keep the headings", "", "They must be in the first 10 rows of the sheet. Capital letters and extra spaces do not matter."),
         ("One row per username", "", "If two rows use the same username, both are left out until you correct the file."),
         ("Extra columns are fine", "", "The program ignores them, for example page counts or prices."),
         ("Save before checking", "", "The program reads the saved file, and never changes it."),
         ("Delete the three sample rows", "", "They show the format only. These people do not exist."))


def main():
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Quotas"
    sheet.append(("Department Name", "Username", "Full Name", "Total Balance"))
    for line in SAMPLE:
        sheet.append(line)
    for cell in sheet[1]:
        cell.font, cell.fill = HEAD
    for column, width in zip("ABCD", (24, 28, 30, 16)):
        sheet.column_dimensions[column].width = width
    for number in range(2, 1001):
        sheet.cell(number, 4).number_format = "#,##0.00"
        sheet.cell(number, 2).number_format = "@"  # a username such as 007 must keep its zeros
    amount = DataValidation(type="decimal", operator="between", formula1="0", formula2="999999999", allow_blank=True, showErrorMessage=True,
                            errorTitle="Total Balance", error="Enter a number of 0 or more, without a currency symbol.")
    sheet.add_data_validation(amount)
    amount.add("D2:D1000")
    sheet.freeze_panes = "A2"

    notes = book.create_sheet("How to fill it in")
    for line in RULES:
        notes.append(line)
    for number in (1, 7):
        for cell in notes[number]:
            cell.font, cell.fill = HEAD
    for column, width in zip("ABC", (30, 12, 95)):
        notes.column_dimensions[column].width = width
    for line in notes.iter_rows():
        for cell in line:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    TARGET.parent.mkdir(exist_ok=True)
    book.save(TARGET)

    name, rows = core.read_quotas(TARGET)
    core.match_rows(rows, {})
    print(name, [(row.username, str(row.balance), row.status) for row in rows])


if __name__ == "__main__":
    main()
