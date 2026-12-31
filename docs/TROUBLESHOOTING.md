# Troubleshooting

| What you see | Why | What to do |
|---|---|---|
| "No sheet has the columns..." | A heading is missing, spelled differently, or below row 10 | Compare with the [Excel format](EXCEL-FORMAT.md) |
| "Total Balance is not a number" | The cell holds text, a currency sign or a typed comma | Enter the plain number |
| A formula's balance is missing | The file was saved by a program that does not store results | Open it in Excel, save, and check again |
| "Rows 32, 51 all use..." | One username is on two rows | Correct one of them. Both are left out until then |
| "Not in the list" | The person is new, or the username is misspelled | If it is right, click **All are correct** |
| The program does not read `user_list.pdf` | It has another layout, or pages are missing | Export the User list report again, complete |
| PaperCut updated fewer users | Some usernames do not exist in PaperCut | Compare the report with PaperCut's Users page |
| **Create** asks about an earlier file | The last file was not confirmed | Click **I uploaded it** or **I did not use it** |
| Everybody shows as new | `data/history.json` is missing, or another month is chosen | Restore the `data` folder from your backup |
| A saved file is "damaged" at start | A file in `data` was edited or cut off | Restore that file. The program refuses it rather than guess |
| Windows shows "unknown publisher" | The `.exe` you built is not signed | Expected. Run from source, or sign it yourself |

Still stuck? [Open an issue](https://github.com/aniksarakash/papercut-quota-updater/issues/new/choose), and use invented names, never real staff data.
