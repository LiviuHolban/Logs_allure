# Pytest + Allure Framework with Custom Hierarchical Logging

This example project provides a **ready-to-run testing framework** that combines:

- **pytest** for test execution  
- **Allure** for rich reports and attachments  
- A **custom hierarchical logging system** (session/module/class/test scopes) with levels:
  `trace`, `debug`, `info`, `warning`, `error`, `fail`, `critical`  
- **Per-run artifact isolation** using timestamped directories  
- **Per-test log files** (plain text and HTML) similar in spirit to Robot Framework's `log.html`

## Directory structure
```
pytest_allure_framework/
├── conftest.py
├── framework/
│   ├── allure_integration.py
│   ├── logger.py
│   └── utils.py
├── pytest.ini
├── results/
│   └── (auto-created run folders, e.g. YYYY-MM-DD_HH-MM-SS/)
├── tests/
│   ├── test_bulk.py
│   └── test_sample.py
└── README.md
```

Each **pytest run** creates `results/YYYY-MM-DD_HH-MM-SS/` with:

- `logs/` – per-test `*.log` and `*.html`  
- `run_log.html` – run summary linking to per-test HTML logs  
- `allure-results/` – if Allure is enabled for the run

Additionally, `results/collected/` contains copied Allure results for all runs.

## Installation

1. **Python & pip**: requires Python 3.8+
2. Create venv:
  ```python -m venv .venv```
3. Activate venv:
  ```.\.venv\Scripts\Activate``` for windows
4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. (Optional) Install **Allure commandline** to generate/serve reports:
   - macOS (brew): `brew install allure`
   - Windows (scoop): `scoop install allure`
   - Linux: download from https://github.com/allure-framework/allure2/releases and add `allure` to PATH

## Running tests

From the project root (`pytest_allure_framework/`):

### Option A — Simple run (auto logs)
```bash
pytest
```
- Creates a new folder under `./results/<timestamp>/` containing `logs/` and `run_log.html`.

### Option B — With Allure results
without creating python __pychace__
```bash
python -B -m pytest --alluredir .\results\allure-results\
```
```bash
pytest --alluredir results/$(date +%Y-%m-%d_%H-%M-%S)/allure-results
```
> **Windows PowerShell:**
> ```powershell
> pytest --alluredir "results/$(Get-Date -Format yyyy-MM-dd_HH-mm-ss)/allure-results"
> ```
- Per-test logs will be attached to Allure as `text-log` and `html-log`.
- At session end, the `allure-results` are copied to `results/collected/<timestamp>_allure-results/`.

### Option C — Custom results root
```bash
pytest --results-root /path/to/custom/results
```

## Viewing results

### Custom HTML logs (Robot-like)
Open the run summary:
```
results/<timestamp>/run_log.html
```
Then click individual test HTML logs under `results/<timestamp>/logs/`.

### Allure report
If you ran with `--alluredir`:
```bash
allure serve results/<timestamp>/allure-results
```
Or to generate static output:
```bash
allure generate results/<timestamp>/allure-results -o results/<timestamp>/allure-report --clean
```
Then open `results/<timestamp>/allure-report/index.html` in a browser.

## How it works

- `conftest.py`
  - Creates a **timestamped run directory** at session start.
  - Instantiates `AggregatingLogger` and `AllureManager` (fixtures: `session_logger`, `allure_manager`).
  - Provides `test_logger` fixture (function-scoped) to log per-test messages.
  - Autouse fixtures log **module** and **class** entry/exit.
  - Hooks write **per-test text/HTML logs** and a **run summary HTML**.
  - If Allure is enabled, attaches per-test logs and copies `allure-results` into `results/collected/`.

- `framework/logger.py`
  - Implements hierarchical log aggregation with **scopes**: session, module, class, test.
  - Levels: trace, debug, info, warning, error, fail, critical.
  - Renders a simple **HTML** reminiscent of Robot Framework `log.html`.

- `framework/allure_integration.py`
  - Thin wrapper over `allure` to **attach text/HTML/files**.
  - Gracefully degrades to **no-op** if `allure` is not installed.

## Extending

- Adjust minimum log level by changing `AggregatingLogger(..., min_level=Level.TRACE)` in `conftest.py`.
- Add additional fixtures to log at different scopes or enrich HTML templates.

## Notes

- Pass `--alluredir` to enable Allure collection if not relying on `ALLURE_RESULTS_DIR`.
- Filenames are sanitized to be OS-friendly; full test nodeids are preserved inside logs.
- The provided `test_bulk.py` creates **100 tests × 50 steps** of TRACE/DEBUG/INFO logs → large logs.
