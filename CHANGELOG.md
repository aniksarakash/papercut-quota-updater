# Changelog

## Unreleased

- Fixed: on Python before 3.14, a damaged file in `data` with very deep nesting stopped the program with a technical error. It is now refused with a clear message, like other damaged files.
- Added: Excel template, format guide, invented example data, a demo, and automated tests on GitHub.

## 1.8.0 (29 December 2026)

- The quota in the Excel file is always the balance to set, up or down.
- A second window lists every user before balances are lowered.
- Versions before 1.8 refuse a history with changed quotas, so replace every copy that uses the same `data` folder.

## 1.7

- Changed quotas are recorded with the old quota.
- Fixed: a closed window could leave a timer behind and cause an error.
