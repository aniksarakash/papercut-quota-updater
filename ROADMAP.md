# Roadmap

Everything here is an **idea, not a promise**. What works today is in the [README](README.md). Effort is a rough guess: S is small, M is medium, L is large.

```mermaid
flowchart LR
    now["Today<br/>Excel in, one file out,<br/>a person imports it"] --> next["Next<br/>fits more workplaces"]
    next --> later["Later<br/>less routine work"]
    later --> explore["To explore<br/>smarter decisions"]
```

## Next: fit more workplaces

| Idea | Why | Effort |
|---|---|:-:|
| Usernames up to 255 characters | [PaperCut's current manual](https://www.papercut.com/help/manuals/ng-mf/applicationserver/user-import-update) allows 255. This tool stops at 50, the limit in version 19.2 | S |
| Settings for the 10,000 warning and the Restricted status | Currencies differ, and some people should stay unrestricted | S |
| Choose your own column headings | Use an existing workbook without renaming anything | M |
| Read CSV files | Many HR and finance systems export CSV | S |
| More languages | Text is stored as English and Bangla pairs today. One file per language would let anyone add theirs | M |
| Signed downloads built on GitHub | No Python needed, and no "unknown publisher" warning | M |

## Later: less routine work

| Idea | Why | Effort |
|---|---|:-:|
| Command-line mode | The rules are already separate from the windows, so a scheduled check is within reach | M |
| Import helper for the PaperCut server | PaperCut's [`server-command batch-import-users`](https://www.papercut.com/help/manuals/ng-mf/common/tools-server-command) can import the same file, with creating new users turned off | M |
| Top-up mode | Add to a balance instead of setting it, with PaperCut's `api.adjustUserAccountBalance` | L |
| Check after the import | Read balances back and list every difference | L |
| Safe use by several people | A small database instead of JSON files, so two people cannot overwrite each other | L |

> [!NOTE]
> Anything that talks to PaperCut's [web services](https://www.papercut.com/help/manuals/ng-mf/common/tools-web-services) needs a token that gives access to **every** API method. It would be a separate, optional add-on. The main program stays offline.

## To explore: smarter decisions

- **Unusual changes.** Flag a quota that is far from the person's own history, not only above a fixed amount.
- **Department budgets.** Warn when a department's total goes over its limit.
- **Approval step.** Let a manager sign off the report before the file is created.
- **Used and unused.** Compare quotas with what was printed, and suggest better amounts.
- **Paper and cost trends.** Turn the history into a yearly summary for management.
- **Other print systems.** Keep the checks, and write files for systems other than PaperCut.

## Not planned

- Guessing a missing username. Two people can have the same name.
- Creating PaperCut accounts.
- Sending data to any online service.

Is something here useful to you? [Say so in an issue](https://github.com/aniksarakash/papercut-quota-updater/issues/new/choose).
