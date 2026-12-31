# Developer guide

The rules are in [PRD.md](PRD.md), and the reasons behind the code are in [TECHNICAL-DESIGN.md](TECHNICAL-DESIGN.md).

## Set up and test

```powershell
python -m pip install -r requirements-dev.txt
```

```powershell
python -m unittest discover tests
```

`test_app.py` opens real windows for a few seconds. All tests use invented people.

## How the code fits together

```mermaid
flowchart TD
    app["quota_app.py<br/>windows"] --> core["quota_core.py<br/>all rules, no screen code"]
    app --> theme["ui_theme.py<br/>colours, buttons, animation"]
    app --> charts["ui_charts.py<br/>chart drawing"]
    charts --> theme
    core --> i18n["i18n.py<br/>English and Bangla"]
    app --> i18n
    core --> pdf["pdfium_tools.py<br/>PDF text and smooth drawing"]
    theme --> pdf
```

`quota_core.py` never touches the screen, so you can use it from a script:

```python
import quota_core as core

sheet, rows = core.read_quotas("examples/Monthly Print Quota.xlsx")
core.match_rows(rows, choices={})
core.write_upload_file("upload.txt", core.balances_of(rows))
```

## Common changes

| To change | Look at |
|---|---|
| The columns it reads | `read_quotas` and `_read_rows` in `quota_core.py` |
| The upload file | `write_upload_file` in `quota_core.py` |
| When a row gets a warning | `match_rows` and `_check_with_papercut` in `quota_core.py` |
| Any text | `TEXT` in `i18n.py`. A test checks that both languages have the same values |

## Rebuilding the generated files

| Command | Makes |
|---|---|
| `python tools/make_template.py` | `template/Quota-Template.xlsx` |
| `python tools/make_examples.py` | Everything in `examples/` except its README |
| `python tools/make_readme_images.py` | `docs/images/` |
| `python tools/make_guide.py` | Both PDF user guides |

The last two need Windows and Microsoft Edge.
