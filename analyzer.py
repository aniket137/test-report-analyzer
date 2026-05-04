"""
Test Report Analyzer
====================
Reads test execution CSVs, detects flaky tests, and generates an HTML report.

Usage:
    python analyzer.py sample_data/test_results.csv
    python analyzer.py sample_data/test_results.csv --output my_report.html
"""

import csv
import sys
import os
import argparse
from collections import defaultdict
from datetime import datetime


# ── Data loading ────────────────────────────────────────────────────────────

def load_results(filepath):
    """Load test results from a CSV file and return a list of dicts."""
    if not os.path.exists(filepath):
        print(f"[ERROR] File not found: {filepath}")
        sys.exit(1)

    results = []
    with open(filepath, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row["duration_seconds"] = float(row["duration_seconds"] or 0)
            results.append(row)

    print(f"[INFO] Loaded {len(results)} test records from '{filepath}'")
    return results


# ── Analysis ─────────────────────────────────────────────────────────────────

def compute_summary(results):
    """Return overall pass/fail/skip counts and pass rate."""
    counts = defaultdict(int)
    for r in results:
        counts[r["status"]] += 1

    total = len(results)
    passed = counts["PASS"]
    failed = counts["FAIL"]
    skipped = counts["SKIP"]
    pass_rate = (passed / total * 100) if total else 0

    return {
        "total": total,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "pass_rate": round(pass_rate, 1),
    }


def detect_flaky_tests(results):
    """
    A test is flaky if it has BOTH a PASS and a FAIL across different runs.
    Returns a list of flaky test names with their pass/fail counts.
    """
    test_statuses = defaultdict(set)
    test_counts = defaultdict(lambda: defaultdict(int))

    for r in results:
        name = r["test_name"]
        test_statuses[name].add(r["status"])
        test_counts[name][r["status"]] += 1

    flaky = []
    for name, statuses in test_statuses.items():
        if "PASS" in statuses and "FAIL" in statuses:
            flaky.append({
                "test_name": name,
                "pass_count": test_counts[name]["PASS"],
                "fail_count": test_counts[name]["FAIL"],
            })

    return sorted(flaky, key=lambda x: x["fail_count"], reverse=True)


def get_failing_tests(results):
    """Return unique failing tests with their latest error message."""
    failures = {}
    for r in results:
        if r["status"] == "FAIL":
            name = r["test_name"]
            if name not in failures:
                failures[name] = {
                    "test_name": name,
                    "module": r["module"],
                    "error_message": r["error_message"],
                    "duration_seconds": r["duration_seconds"],
                }
    return list(failures.values())


def get_slowest_tests(results, top_n=5):
    """Return the top N slowest individual test runs."""
    sorted_results = sorted(results, key=lambda x: x["duration_seconds"], reverse=True)
    return sorted_results[:top_n]


def get_module_breakdown(results):
    """Return pass/fail/skip counts per module."""
    modules = defaultdict(lambda: defaultdict(int))
    for r in results:
        modules[r["module"]][r["status"]] += 1

    breakdown = []
    for module, counts in sorted(modules.items()):
        total = sum(counts.values())
        passed = counts.get("PASS", 0)
        breakdown.append({
            "module": module,
            "total": total,
            "passed": passed,
            "failed": counts.get("FAIL", 0),
            "skipped": counts.get("SKIP", 0),
            "pass_rate": round(passed / total * 100, 1) if total else 0,
        })
    return breakdown


# ── CLI output ───────────────────────────────────────────────────────────────

def print_summary(summary, flaky, failing, modules):
    """Print a formatted summary to the terminal."""
    sep = "─" * 50

    print(f"\n{sep}")
    print("  TEST REPORT SUMMARY")
    print(sep)
    print(f"  Total runs : {summary['total']}")
    print(f"  Passed     : {summary['passed']}")
    print(f"  Failed     : {summary['failed']}")
    print(f"  Skipped    : {summary['skipped']}")
    print(f"  Pass rate  : {summary['pass_rate']}%")
    print(sep)

    print("\n📦 MODULE BREAKDOWN")
    for m in modules:
        bar = "█" * int(m["pass_rate"] / 10)
        print(f"  {m['module']:<20} {m['pass_rate']:>5}%  {bar}")

    if flaky:
        print(f"\n⚠️  FLAKY TESTS ({len(flaky)} found)")
        for f in flaky:
            print(f"  • {f['test_name']}  [{f['pass_count']}P / {f['fail_count']}F]")
    else:
        print("\n✅ No flaky tests detected.")

    if failing:
        print(f"\n❌ CONSISTENTLY FAILING TESTS ({len(failing)} found)")
        for f in failing:
            print(f"  • [{f['module']}] {f['test_name']}")
            if f["error_message"]:
                print(f"    → {f['error_message'][:80]}")

    print()


# ── HTML report ───────────────────────────────────────────────────────────────

def generate_html(summary, flaky, failing, slowest, modules, source_file):
    """Build and return the full HTML report as a string."""
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    def status_badge(status):
        colors = {"PASS": "#22c55e", "FAIL": "#ef4444", "SKIP": "#f59e0b"}
        color = colors.get(status, "#888")
        return f'<span style="background:{color};color:#fff;padding:2px 8px;border-radius:4px;font-size:12px;font-weight:600;">{status}</span>'

    def pass_rate_bar(rate):
        color = "#22c55e" if rate >= 80 else "#f59e0b" if rate >= 50 else "#ef4444"
        return (
            f'<div style="background:#e5e7eb;border-radius:4px;height:8px;width:100%;">'
            f'<div style="width:{rate}%;background:{color};height:8px;border-radius:4px;"></div></div>'
            f'<small style="color:#6b7280;">{rate}%</small>'
        )

    # Module rows
    module_rows = ""
    for m in modules:
        module_rows += f"""
        <tr>
          <td>{m['module']}</td>
          <td>{m['total']}</td>
          <td style="color:#22c55e;font-weight:600;">{m['passed']}</td>
          <td style="color:#ef4444;font-weight:600;">{m['failed']}</td>
          <td style="color:#f59e0b;">{m['skipped']}</td>
          <td style="min-width:120px;">{pass_rate_bar(m['pass_rate'])}</td>
        </tr>"""

    # Flaky rows
    if flaky:
        flaky_rows = ""
        for f in flaky:
            flaky_rows += f"""
            <tr>
              <td>{f['test_name']}</td>
              <td style="color:#22c55e;">{f['pass_count']}</td>
              <td style="color:#ef4444;">{f['fail_count']}</td>
            </tr>"""
        flaky_section = f"""
        <h2>⚠️ Flaky Tests <span style="font-size:14px;font-weight:400;color:#6b7280;">({len(flaky)} detected)</span></h2>
        <table>
          <thead><tr><th>Test Name</th><th>Passes</th><th>Failures</th></tr></thead>
          <tbody>{flaky_rows}</tbody>
        </table>"""
    else:
        flaky_section = "<h2>✅ No Flaky Tests Detected</h2>"

    # Failing rows
    if failing:
        fail_rows = ""
        for f in failing:
            err = f["error_message"][:90] + "..." if len(f["error_message"]) > 90 else f["error_message"]
            fail_rows += f"""
            <tr>
              <td>{f['module']}</td>
              <td>{f['test_name']}</td>
              <td style="color:#ef4444;font-size:13px;">{err}</td>
            </tr>"""
        fail_section = f"""
        <h2>❌ Failing Tests <span style="font-size:14px;font-weight:400;color:#6b7280;">({len(failing)} unique)</span></h2>
        <table>
          <thead><tr><th>Module</th><th>Test Name</th><th>Last Error</th></tr></thead>
          <tbody>{fail_rows}</tbody>
        </table>"""
    else:
        fail_section = "<h2>✅ All Tests Passing</h2>"

    # Slowest rows
    slow_rows = ""
    for r in slowest:
        slow_rows += f"""
        <tr>
          <td>{r['test_name']}</td>
          <td>{r['module']}</td>
          <td>{status_badge(r['status'])}</td>
          <td>{r['duration_seconds']}s</td>
        </tr>"""

    pass_color = "#22c55e" if summary["pass_rate"] >= 80 else "#f59e0b" if summary["pass_rate"] >= 50 else "#ef4444"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Test Report — {generated_at}</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f9fafb; color: #111827; line-height: 1.6; }}
    .header {{ background: #111827; color: #fff; padding: 2rem; }}
    .header h1 {{ font-size: 22px; font-weight: 600; }}
    .header p {{ color: #9ca3af; font-size: 13px; margin-top: 4px; }}
    .container {{ max-width: 960px; margin: 0 auto; padding: 2rem 1.5rem; }}
    .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 12px; margin-bottom: 2rem; }}
    .stat {{ background: #fff; border: 1px solid #e5e7eb; border-radius: 10px; padding: 1rem; text-align: center; }}
    .stat .number {{ font-size: 28px; font-weight: 700; }}
    .stat .label {{ font-size: 12px; color: #6b7280; margin-top: 2px; }}
    h2 {{ font-size: 17px; font-weight: 600; margin: 2rem 0 1rem; color: #111827; }}
    table {{ width: 100%; border-collapse: collapse; background: #fff; border: 1px solid #e5e7eb; border-radius: 10px; overflow: hidden; }}
    th {{ background: #f3f4f6; padding: 10px 14px; text-align: left; font-size: 13px; color: #374151; font-weight: 600; }}
    td {{ padding: 10px 14px; font-size: 13px; border-top: 1px solid #f3f4f6; vertical-align: middle; }}
    tr:hover td {{ background: #f9fafb; }}
    .footer {{ text-align: center; font-size: 12px; color: #9ca3af; margin-top: 3rem; padding-bottom: 2rem; }}
  </style>
</head>
<body>

<div class="header">
  <h1>Test Execution Report</h1>
  <p>Source: {source_file} &nbsp;|&nbsp; Generated: {generated_at}</p>
</div>

<div class="container">

  <div class="stats">
    <div class="stat">
      <div class="number">{summary['total']}</div>
      <div class="label">Total Runs</div>
    </div>
    <div class="stat">
      <div class="number" style="color:#22c55e;">{summary['passed']}</div>
      <div class="label">Passed</div>
    </div>
    <div class="stat">
      <div class="number" style="color:#ef4444;">{summary['failed']}</div>
      <div class="label">Failed</div>
    </div>
    <div class="stat">
      <div class="number" style="color:#f59e0b;">{summary['skipped']}</div>
      <div class="label">Skipped</div>
    </div>
    <div class="stat">
      <div class="number" style="color:{pass_color};">{summary['pass_rate']}%</div>
      <div class="label">Pass Rate</div>
    </div>
  </div>

  <h2>📦 Module Breakdown</h2>
  <table>
    <thead><tr><th>Module</th><th>Total</th><th>Passed</th><th>Failed</th><th>Skipped</th><th>Pass Rate</th></tr></thead>
    <tbody>{module_rows}</tbody>
  </table>

  {flaky_section}
  {fail_section}

  <h2>🐢 Slowest Tests</h2>
  <table>
    <thead><tr><th>Test Name</th><th>Module</th><th>Status</th><th>Duration</th></tr></thead>
    <tbody>{slow_rows}</tbody>
  </table>

  <div class="footer">Generated by Test Report Analyzer &nbsp;·&nbsp; github.com/yourusername/test-report-analyzer</div>
</div>
</body>
</html>"""

    return html


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Analyze test results CSV and generate an HTML report.")
    parser.add_argument("csv_file", help="Path to the test results CSV file")
    parser.add_argument("--output", default="test_report.html", help="Output HTML file name (default: test_report.html)")
    args = parser.parse_args()

    results = load_results(args.csv_file)
    summary = compute_summary(results)
    flaky = detect_flaky_tests(results)
    failing = get_failing_tests(results)
    slowest = get_slowest_tests(results, top_n=5)
    modules = get_module_breakdown(results)

    print_summary(summary, flaky, failing, modules)

    html = generate_html(summary, flaky, failing, slowest, modules, args.csv_file)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"[INFO] HTML report saved → {args.output}")


if __name__ == "__main__":
    main()
