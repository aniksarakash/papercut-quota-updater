# Administrator guide

## Where to put it

Use a folder that **only the IT team** can open and write to. The program has no sign-in of its own, and its files are not encrypted. If several people use it, run one copy from one shared folder, one person at a time: two people at once can overwrite each other's history.

## What it stores

Everything is beside the program. Nothing is sent anywhere.

| Path | Contents | Keep it? |
|---|---|---|
| `data/history.json` | Every confirmed upload | **Yes.** Without it the program cannot tell who already has this month's quota |
| `data/name_choices.json` | Usernames entered by IT | **Yes** |
| `data/confirmed.json` | Rows IT marked as correct | **Yes** |
| `data/pending.json` | The last file, until it is confirmed | Yes |
| `data/settings.json` | Language and the last Excel file | Not important |
| `output/` | Upload files and reports | As long as your records policy says |
| `user_list.pdf` | PaperCut's user list, if you put it there | Replace it monthly |

These files hold names, usernames and quotas. Include `data` and `output` in your backups, and turn on disk encryption such as BitLocker.

## Before each import

- Back up PaperCut. PaperCut also advises running imports when few people are printing.
- Keep "Create new users" unticked, so a misspelled username cannot create an account.
- Compare PaperCut's updated count with the program's count. If PaperCut updated fewer, a username does not exist there.

## Is this the right tool for you?

PaperCut has [quota scheduling](https://www.papercut.com/help/manuals/ng-mf/applicationserver/user-quota-allocation) built in. It works by **group**, and runs by itself.

| Your situation | Better choice |
|---|---|
| Everyone in a group gets the same amount | PaperCut's own quota scheduling |
| Unused balance should carry over, up to a limit | PaperCut's own quota scheduling |
| Each person has their own approved amount, kept in Excel | This tool |
| You need a record of who was given what, and why a row was left out | This tool |

Do not use both for the same people. PaperCut's schedule would change the balances this tool sets.

## Checking a built .exe

```powershell
& ".\PaperCut Quota Updater.exe" --self-test "D:\IT\Quota.xlsx" "D:\IT\test-folder"
```

The folder must exist. The result is written there in `self-test.txt`.

The [security whitepaper](Security-Whitepaper.pdf) covers threats, tests and remaining risks. It describes the 1.8.0 build. The author tested it; it is not an independent audit.
