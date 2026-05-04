# Test Report Analyzer

A Python CLI tool that reads test execution results from a CSV file, detects flaky tests, and generates a clean HTML report — no external dependencies required.

Built by a QA automation engineer to solve a real problem: making sense of test runs fast.

---

## Features

- **Pass/fail/skip summary** with overall pass rate
- **Flaky test detection** — finds tests that pass sometimes and fail others across runs
- **Module breakdown** with per-module pass rates
- **Slowest test identification** to catch performance regressions
- **HTML report generation** — shareable, no server needed
- **Zero external dependencies** — uses only Python standard library

---

## Quick Start

```bash
# Clone the repo
git clone https://github.com/yourusername/test-report-analyzer.git
cd test-report-analyzer

# Run with the included sample data
python analyzer.py sample_data/test_results.csv

# Custom output filename
python analyzer.py sample_data/test_results.csv --output my_report.html
```

---

## CSV Format

Your test results CSV must have these columns:

| Column | Description |
|--------|-------------|
| `test_id` | Unique ID for each run |
| `test_name` | Name of the test case |
| `module` | Feature/module being tested |
| `status` | `PASS`, `FAIL`, or `SKIP` |
| `duration_seconds` | How long the test took |
| `run_date` | Date of the run (YYYY-MM-DD) |
| `error_message` | Error details (empty for passing tests) |

See `sample_data/test_results.csv` for a working example.

---

## Sample Output

**Terminal:**
```
[INFO] Loaded 28 test records

  TEST REPORT SUMMARY
  ──────────────────────
  Total runs : 28
  Passed     : 18
  Failed     : 8
  Pass rate  : 64.3%

⚠️  FLAKY TESTS (4 found)
  • Annuity surrender charge validation  [1P / 2F]
  • Verify login with invalid password  [2P / 1F]
```

An `test_report.html` file is also generated with a full visual report.

---

## Project Structure

```
test-report-analyzer/
├── analyzer.py              # Main script
├── sample_data/
│   └── test_results.csv     # Example input file
└── README.md
```

---

## How It Works

1. **Loads** the CSV using Python's built-in `csv` module
2. **Groups** test runs by test name to detect flakiness (same test = PASS on some runs, FAIL on others)
3. **Computes** per-module and overall statistics
4. **Generates** an HTML report with inline styles (no external CSS needed)

---

## Roadmap

- [ ] Support JUnit XML input format
- [ ] Trend charts across multiple run dates
- [ ] Email report delivery
- [ ] GitHub Actions integration

---

## Why I Built This

As a QA automation engineer working on US annuities systems, I constantly needed a fast way to analyze test run CSVs without spinning up a reporting tool. This script does it in seconds from the terminal.

---

## Requirements

- Python 3.8+
- No pip installs needed
