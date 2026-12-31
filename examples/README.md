# Example data

**Everyone here is invented.** Names, usernames and amounts come from a random generator, [tools/make_examples.py](../tools/make_examples.py). They only imitate the shape of a real month: several departments, some blank usernames, and the usual mistakes.

| File | What it is |
|---|---|
| `Monthly Print Quota.xlsx` | The input: 120 rows, with deliberate mistakes |
| `user_list.pdf` | The layout of PaperCut's User list report |
| `data/` | What the program remembers: 11 uploads over 6 months, and saved usernames |
| `output/*.txt` | Files ready for PaperCut's Batch import |
| `output/*_report.xlsx` | The report for each file: what happened to every row, with charts |
| `output/History export.xlsx` | The whole history in one workbook |

Open it all in the program with `python tools/demo.py`. It works on a copy, so these files stay as they are.

> [!CAUTION]
> Do not import these files into a live PaperCut server.
