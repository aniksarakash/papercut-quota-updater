# Getting started

You need Windows and [Python](https://www.python.org/downloads/windows/) 3.12 or later. The program itself needs no administrator rights and no network.

## 1. Get the program

```powershell
git clone https://github.com/aniksarakash/papercut-quota-updater.git
```

```powershell
cd papercut-quota-updater
```

```powershell
python -m pip install -r requirements.txt
```

## 2. Try it with invented data

```powershell
python tools/demo.py
```

This opens a **copy** of the example data, so you can click everything. Try this:

1. Choose this month, then click **Check file**. A window lists 8 rows to look at.
2. Click **Needs attention** to see why each row is there.
3. Click **Create PaperCut file**. This month already has an upload, so only new and changed people are offered.
4. Open **History** and **Charts**.

The copy is deleted when you close the program.

## 3. Use your own file

1. Fill in [Quota-Template.xlsx](../template/Quota-Template.xlsx), or give your own workbook the [headings the tool needs](EXCEL-FORMAT.md).
2. Optional: export PaperCut's User list report as `user_list.pdf` into the program's folder.
3. Start the program:

```powershell
python quota_app.py
```

Then follow the [monthly workflow](MONTHLY-WORKFLOW.md).

> [!IMPORTANT]
> The first time, test with two people. Copy the `.txt` file, keep two lines, import that copy, and check both users in PaperCut.

## 4. Optional: build one .exe

The `.exe` runs on computers without Python. Building needs Python 3.14.11 or later:

```powershell
.\build.bat
```

It is not signed, so Windows may show an "unknown publisher" warning on other computers.
