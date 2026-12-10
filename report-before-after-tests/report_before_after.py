#!/usr/bin/env python3
"""Write a Markdown before/after report from two test runs.

The "before" run is the pull request's test files run on the base branch's
source, the "after" run the same test files on the pull request. Each run is
a JSON file written by run-before-after-tests/runBeforeAfterTests.m.

The report is a table of the tests whose result matters to a reviewer:

- tests that fail on the base branch and pass with the pull request (the
  regression test shows the change),
- tests the pull request added or changed that pass on the base branch too
  (the test does not show the change),
- tests that fail with the pull request.

Tests the pull request did not touch and whose result is the same on both
sides are counted in a collapsed list. Whether a test method was added or
changed is found by comparing the method's text in the base branch's version
of the file with the pull request's version.

Usage:
  report_before_after.py --files changed-tests.txt --before before.json \
      --after after.json --base-tests base-tests --head-tests after \
      --base-label "main @ abc1234" --head-label "#12 @ def5678" \
      --output report.md
"""

import argparse
import difflib
import html
import json
import os
import re
import sys

MARKER = "<!-- matbox-actions:before-after-tests -->"
MAX_LENGTH = 60000
CELL_LENGTH = 140

FUNCTION_PATTERN = re.compile(
    r"^[ \t]*function\b[ \t]*(?:(?:\[[^\]\n]*\]|[A-Za-z]\w*)[ \t]*=[ \t]*)?([A-Za-z]\w*)",
    re.MULTILINE,
)

LABEL_PATTERN = re.compile(r"(Actual|Expected)( [^:]+)?:")

STATUS_ICONS = {
    "passed": "✅ passed",
    "failed": "❌ failed",
    "error": "💥 error",
    "incomplete": "⏭️ incomplete",
}


# --- Test methods in a file -------------------------------------------------


def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as file:
            return file.read()
    except OSError:
        return None


def function_bodies(text):
    """Map each function name in a MATLAB file to its normalized text.

    A function's text runs from its "function" line to the next one, which is
    close enough to tell whether a test method changed. Blank lines and
    indentation are ignored.
    """
    if text is None:
        return None
    matches = list(FUNCTION_PATTERN.finditer(text))
    bodies = {}
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        lines = [line.strip() for line in text[match.start():end].splitlines()]
        bodies[match.group(1)] = "\n".join(line for line in lines if line)
    return bodies


def method_name(test_name):
    """Return the method of a test name such as pkg.MyTest/testX(p=1)."""
    if "/" not in test_name or test_name.endswith(".m"):
        return None  # A suite error record is named by its file
    method = test_name.split("/", 1)[1]
    return method.split("(", 1)[0]


def change_kind(test, base_methods, head_methods):
    """Return "new", "changed", "unchanged" or "unknown" for a test."""
    method = method_name(test["name"])
    if method is None or head_methods is None:
        return "unknown"
    if base_methods is None or method not in base_methods:
        return "new"
    if base_methods[method] != head_methods.get(method):
        return "changed"
    return "unchanged"


# --- Runs -------------------------------------------------------------------


def load_run(path):
    """Return the list of test records of a run, or None if it did not run."""
    if not path or not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as file:
        data = json.load(file)
    tests = data.get("tests", [])
    if isinstance(tests, dict):  # MATLAB encodes a single record as an object
        tests = [tests]
    for test in tests:
        for key in ("diagnostics", "logs"):
            value = test.get(key) or []
            test[key] = [value] if isinstance(value, str) else list(value)
    return tests


def suite_errors(tests):
    """Map a file to its suite error record, for files whose suite failed."""
    return {
        test["file"]: test
        for test in tests or []
        if test["name"] == test["file"] and test["status"] == "error"
    }


# --- Formatting -------------------------------------------------------------


def one_line(text, limit=CELL_LENGTH):
    text = " ".join(str(text).split())
    if len(text) > limit:
        text = text[: limit - 1] + "…"
    return text


def code(text, limit=CELL_LENGTH):
    text = one_line(text, limit).replace("`", "'")
    return f"`{text}`" if text else ""


def cell(text):
    return text.replace("|", "\\|").replace("\n", "<br>")


def value_after(lines, label):
    """Return the value printed under a label such as "Actual Value:"."""
    for index, line in enumerate(lines):
        if line.strip() == label:
            values = []
            for next_line in lines[index + 1:]:
                stripped = next_line.strip()
                if not stripped or LABEL_PATTERN.fullmatch(stripped) or stripped.startswith("-->"):
                    break
                values.append(stripped)
            return " ".join(values)
    return None


def short_diagnostic(text):
    """Condense a failure diagnostic into one line for a table cell."""
    lines = text.splitlines()
    # A comparison prints "Actual Value:" and "Expected Value:", and some
    # print a pair for a property, such as "Actual Number of Elements:"
    for match in re.finditer(r"^[ \t]*Actual( [^:\n]+)?:[ \t]*$", text, re.MULTILINE):
        suffix = match.group(1) or ""
        actual = value_after(lines, f"Actual{suffix}:")
        expected = value_after(lines, f"Expected{suffix}:")
        if actual is not None and expected is not None:
            what = suffix.strip().lower()
            what = "" if what in ("", "value") else f" {what}"
            return f"actual{what} {code(actual, 60)}, expected {code(expected, 60)}"
    actual = value_after(lines, "Actual Value:")
    if actual is not None:
        return f"actual {code(actual, 100)}"

    meaningful = [
        line.strip()
        for line in lines
        if line.strip()
        and not re.fullmatch(r"\w+(Failed|Thrown)", line.strip())
        and not set(line.strip()) <= set("=-")
    ]
    if not meaningful:
        return code(text)
    for line in meaningful:
        if line.startswith("-->"):
            return code(line[3:].strip())
    return code(meaningful[0])


def side_summary(test, suite_error, ran):
    """Describe one side of a row: its status, why it failed, what it logged."""
    if not ran:
        return "not run"
    if test is None:
        if suite_error is not None:
            return f"💥 suite error: {short_diagnostic(suite_error['diagnostics'][0])}"
        return "not found"

    parts = [STATUS_ICONS.get(test["status"], test["status"])]
    if test["status"] != "passed" and test["diagnostics"]:
        parts[0] += ": " + short_diagnostic(test["diagnostics"][0])
        if len(test["diagnostics"]) > 1:
            parts.append(f"(+{len(test['diagnostics']) - 1} more)")
    for log in test["logs"][:2]:
        parts.append("📝 " + code(log, 100))
    if len(test["logs"]) > 2:
        parts.append(f"📝 (+{len(test['logs']) - 2} more)")
    return cell("\n".join(parts))


def full_text(test, suite_error):
    if test is None:
        test = suite_error
    if test is None:
        return ""
    sections = []
    if test["diagnostics"]:
        sections.append("\n\n".join(test["diagnostics"]))
    if test["logs"]:
        sections.append("Logged:\n" + "\n".join(test["logs"]))
    return "\n\n".join(sections)


# --- Report -----------------------------------------------------------------

VERDICTS = {
    "fails": "❌ fails with this PR",
    "fixed": "✅ fails on base, passes with PR",
    "not_shown": "⚠️ passes on base too",
    "no_base": "➖ no base result",
    "same": "same result",
}
VERDICT_ORDER = ["fails", "fixed", "not_shown", "no_base", "same"]


def verdict(before, before_ran, after, change):
    after_passed = after["status"] == "passed"
    if not after_passed:
        return "fails"
    if not before_ran:
        return "no_base"
    before_passed = before is not None and before["status"] == "passed"
    if not before_passed:
        return "fixed"
    if change in ("new", "changed"):
        return "not_shown"
    return "same"


def build_rows(files, before_tests, after_tests, base_tests_dir, head_tests_dir):
    before_ran = before_tests is not None
    before_by_name = {test["name"]: test for test in before_tests or []}
    before_suite_errors = suite_errors(before_tests)

    methods = {}
    for path in files:
        methods[path] = (
            function_bodies(read_text(os.path.join(base_tests_dir, path))),
            function_bodies(read_text(os.path.join(head_tests_dir, path))),
        )

    rows = []
    for after in after_tests or []:
        base_methods, head_methods = methods.get(after["file"], (None, None))
        change = change_kind(after, base_methods, head_methods)
        before = before_by_name.get(after["name"])
        suite_error = None if before else before_suite_errors.get(after["file"])
        rows.append({
            "name": after["name"],
            "file": after["file"],
            "change": change,
            "before": before,
            "before_suite_error": suite_error,
            "after": after,
            "verdict": verdict(before, before_ran, after, change),
        })
    rows.sort(key=lambda row: (VERDICT_ORDER.index(row["verdict"]), row["name"]))
    return rows


def render_tests(args, files):
    before_tests = load_run(args.before)
    after_tests = load_run(args.after)
    """Return the lines of the section on the changed test files."""
    lines = ["## Before/after: tests changed in this pull request", ""]

    file_word = "file" if len(files) == 1 else "files"
    lines.append(
        f"The {len(files)} test {file_word} this pull request added or changed, run on "
        f"**{args.base_label}** with the pull request's tests laid over it (before) "
        f"and on **{args.head_label}** (after)."
    )
    lines.append("")

    if after_tests is None:
        lines.append(
            "⚠️ The tests did not run on the pull request, so there is nothing to compare. "
            "See the workflow log."
        )
        lines.append("")
        return lines
    if before_tests is None:
        lines.append(
            "⚠️ The tests did not run on the base branch (its setup failed), so only the "
            "pull request's results are shown. See the workflow log."
        )
        lines.append("")

    rows = build_rows(files, before_tests, after_tests, args.base_tests, args.head_tests)
    counts = {key: sum(1 for row in rows if row["verdict"] == key) for key in VERDICT_ORDER}
    summary = [
        f"{counts[key]} {VERDICTS[key].split(' ', 1)[1]}"
        for key in VERDICT_ORDER
        if counts[key] and key != "same"
    ]
    if counts["same"]:
        summary.append(f"{counts['same']} unchanged with the same result")
    if summary:
        lines.append("**" + " · ".join(summary) + "**")
        lines.append("")

    shown = [row for row in rows if row["verdict"] != "same"]
    if shown:
        lines.append("| Test | Before (base) | After (PR) | |")
        lines.append("|---|---|---|---|")
        for row in shown:
            change = f" ({row['change']})" if row["change"] in ("new", "changed") else ""
            lines.append(
                f"| {cell(code(row['name'], 100))}{change} "
                f"| {side_summary(row['before'], row['before_suite_error'], before_tests is not None)} "
                f"| {side_summary(row['after'], None, True)} "
                f"| {VERDICTS[row['verdict']]} |"
            )
        lines.append("")
    else:
        lines.append("No test changed its result, and the pull request added or changed no test method.")
        lines.append("")

    same = [row for row in rows if row["verdict"] == "same"]
    if same:
        noun = "test" if len(same) == 1 else "tests"
        lines.append(f"<details><summary>{len(same)} unchanged {noun} with the same result on both</summary>")
        lines.append("")
        for row in same:
            lines.append(f"- {code(row['name'], 200)}: {row['after']['status']}")
        lines.append("")
        lines.append("</details>")
        lines.append("")

    details = []
    for row in shown:
        before_text = full_text(row["before"], row["before_suite_error"])
        after_text = full_text(row["after"], None)
        if not before_text and not after_text:
            continue
        details.append(f"<details><summary><code>{html.escape(one_line(row['name'], 200))}</code></summary>")
        details.append("")
        for title, text in (("Before (base)", before_text), ("After (PR)", after_text)):
            if text:
                details.append(f"**{title}**")
                details.append("")
                details.append("```text")
                details.append(text.replace("```", "'''"))
                details.append("```")
                details.append("")
        details.append("</details>")
        details.append("")
    if details:
        lines.append("### Diagnostics")
        lines.append("")
        lines.extend(details)

    lines.append("<sub>A test can put a value in this table with `testCase.log(...)`.</sub>")
    lines.append("")
    return lines


# --- Examples in the pull request description ------------------------------

EXAMPLE_RESULTS = {
    "match": "✅ matches",
    "differ": "❌ differs",
    "missing": "➖ no output in the description",
    "skipped": "⏭️ not compared",
    "not_run": "⚠️ not run",
}
SIDE_NAMES = {"before": "before (base)", "after": "after (PR)"}


def load_examples(path):
    if not path or not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8") as file:
        return json.load(file).get("examples", [])


def load_example_outputs(path):
    """Map example id to its real output, or return None if the run failed."""
    if not path or not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as file:
        records = json.load(file).get("examples", [])
    if isinstance(records, dict):  # MATLAB encodes a single record as an object
        records = [records]
    return {record["id"]: record.get("output") or "" for record in records}


def normalize_output(text):
    """Reduce output to what a reader compares: the non-blank lines."""
    text = re.sub(r"</?a\b[^>]*>", "", text or "")
    lines = [line.strip() for line in text.replace("\r", "").split("\n")]
    return [line for line in lines if line]


def fenced(language, text):
    return [f"```{language}", text.strip("\n").replace("```", "'''"), "```", ""]


def example_rows(examples, outputs):
    """Return one row per example and side it runs on."""
    rows = []
    for example in examples:
        if example["role"] == "setup":
            continue
        sides = ["before", "after"] if example["role"] == "both" else [example["role"]]
        for side in sides:
            expected = example["expected"].get(side)
            actual = None if outputs[side] is None else outputs[side].get(example["id"])
            if actual is None:
                result = "not_run"
            elif not example["compare"]:
                result = "skipped"
            elif expected is None:
                result = "missing"
            elif normalize_output(expected) == normalize_output(actual):
                result = "match"
            else:
                result = "differ"
            rows.append({
                "example": example,
                "side": side,
                "expected": expected,
                "actual": actual,
                "result": result,
            })
    return rows


def render_examples(args):
    """Return the lines of the section on the description's examples."""
    examples = load_examples(args.examples)
    if not examples:
        return []
    outputs = {
        "before": load_example_outputs(args.before_examples),
        "after": load_example_outputs(args.after_examples),
    }
    rows = example_rows(examples, outputs)
    lines = ["## Before/after: examples in the pull request description", ""]
    lines.append(
        f"The MATLAB examples in the description, run on **{args.base_label}** (before) "
        f"and on **{args.head_label}** (after), and the output the description shows "
        "compared with the real output."
    )
    lines.append("")
    for side in ("before", "after"):
        if outputs[side] is None:
            lines.append(f"⚠️ The examples did not run on the {SIDE_NAMES[side]} side. See the workflow log.")
            lines.append("")

    counts = {key: sum(1 for row in rows if row["result"] == key) for key in EXAMPLE_RESULTS}
    summary = [
        f"{counts[key]} {EXAMPLE_RESULTS[key].split(' ', 1)[1]}"
        for key in ("differ", "missing", "not_run", "match", "skipped")
        if counts[key]
    ]
    if summary:
        lines.append("**" + " · ".join(summary) + "**")
        lines.append("")

    lines.append("| Example | Under | Side | Output in description |")
    lines.append("|---|---|---|---|")
    for row in rows:
        example = row["example"]
        first_line = next((line for line in example["code"].splitlines() if line.strip()), "")
        lines.append(
            f"| {example['id']}: {cell(code(first_line, 70))} "
            f"| {cell(one_line(example['heading'], 60))} "
            f"| {SIDE_NAMES[row['side']]} "
            f"| {EXAMPLE_RESULTS[row['result']]} |"
        )
    lines.append("")

    details = []
    for row in rows:
        if row["result"] in ("match", "not_run"):
            continue
        example = row["example"]
        result = EXAMPLE_RESULTS[row["result"]].split(" ", 1)[1]
        title = f"{example['id']}, {SIDE_NAMES[row['side']]}: {result}"
        details.append(f"<details><summary>{html.escape(title)}</summary>")
        details.append("")
        details.extend(fenced("matlab", example["code"]))
        if row["result"] == "differ":
            diff = difflib.unified_diff(
                normalize_output(row["expected"]),
                normalize_output(row["actual"]),
                "description", "real output", lineterm="", n=2,
            )
            details.extend(fenced("diff", "\n".join(diff)))
        details.append("**Real output**")
        details.append("")
        details.extend(fenced("text", row["actual"]))
        details.append("</details>")
        details.append("")
    if details:
        lines.append("### Outputs to check")
        lines.append("")
        lines.extend(details)
    return lines


def render(args, files):
    examples_section = render_examples(args)
    lines = [MARKER]
    if files:
        lines.extend(render_tests(args, files))
    elif not examples_section:
        lines.extend([
            "## Before/after: tests changed in this pull request",
            "",
            "No test files changed in this pull request, so there is nothing to compare.",
            "",
        ])
    lines.extend(examples_section)
    lines.append("<sub>Generated by matbox-actions before-after-tests.</sub>")
    return "\n".join(lines) + "\n"


def shorten(report, limit=MAX_LENGTH):
    """Cut a report to fit in a pull request comment."""
    if len(report) <= limit:
        return report
    cut = report[:limit]
    if cut.count("```") % 2:
        cut += "\n```"
    return cut + "\n\n…report cut to fit a comment; the full report is in the job summary.\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--files", required=True, help="Text file naming the changed test files")
    parser.add_argument("--before", help="JSON results of the run on the base branch")
    parser.add_argument("--after", help="JSON results of the run on the pull request")
    parser.add_argument("--base-tests", required=True, help="Folder with the base branch's versions of the files")
    parser.add_argument("--head-tests", required=True, help="Folder with the pull request's versions of the files")
    parser.add_argument("--base-label", default="the base branch")
    parser.add_argument("--head-label", default="the pull request")
    parser.add_argument("--examples", help="JSON file of examples from extract_examples.py")
    parser.add_argument("--before-examples", help="JSON output of the examples on the base branch")
    parser.add_argument("--after-examples", help="JSON output of the examples on the pull request")
    parser.add_argument("--output", required=True, help="Markdown file to write")
    parser.add_argument("--full-output", help="Markdown file to write the uncut report to")
    args = parser.parse_args(argv)

    files = []
    if os.path.isfile(args.files):
        with open(args.files, encoding="utf-8") as file:
            files = [line.strip() for line in file if line.strip()]

    report = render(args, files)
    with open(args.output, "w", encoding="utf-8") as file:
        file.write(shorten(report))
    if args.full_output:
        with open(args.full_output, "w", encoding="utf-8") as file:
            file.write(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
