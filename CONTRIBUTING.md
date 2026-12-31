# Contributing

Bug reports, ideas and translations are welcome as [issues](https://github.com/aniksarakash/papercut-quota-updater/issues/new/choose).

**Never post real staff data**, in files, screenshots or logs. Use the template or `python tools/demo.py`.

This project has no licence yet, so please open an issue before you write code for it.

For a code change:

1. Set up as described in the [developer guide](docs/DEVELOPER-GUIDE.md).
2. Keep rules in `quota_core.py` and screen code in `quota_app.py`.
3. Add a test. For a bug, write one that fails first.
4. Add every new text in both English and Bangla.
5. Run `python -m unittest discover tests`.

Three promises must stay true: the program makes no network connections, it never changes the Excel file, and it never guesses who a row belongs to.
