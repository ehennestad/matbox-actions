"""Tests for report_before_after.py, run with python3 -m unittest."""

import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import report_before_after as report  # noqa: E402

FIXTURES = os.path.join(HERE, "fixtures")


def fixture(*parts):
    return os.path.join(FIXTURES, *parts)


class RenderTest(unittest.TestCase):
    def render(self, before="before.json", after="after.json", files="changed-tests.txt"):
        with tempfile.TemporaryDirectory() as folder:
            output = os.path.join(folder, "report.md")
            arguments = [
                "--files", fixture(files) if files else os.path.join(folder, "none.txt"),
                "--after", fixture(after) if after else os.path.join(folder, "missing.json"),
                "--base-tests", fixture("base"),
                "--head-tests", fixture("head"),
                "--base-label", "main @ abc1234",
                "--head-label", "#12 @ def5678",
                "--output", output,
            ]
            if before:
                arguments += ["--before", fixture(before)]
            report.main(arguments)
            with open(output, encoding="utf-8") as file:
                return file.read()

    def row(self, text, test_name):
        for line in text.splitlines():
            if line.startswith(f"| `{test_name}`"):
                return line
        self.fail(f"No row for {test_name} in:\n{text}")

    def test_starts_with_marker(self):
        self.assertTrue(self.render().startswith(report.MARKER))

    def test_test_fixed_by_pull_request(self):
        row = self.row(self.render(), "ParserTest/testParsesNegative")
        self.assertIn("(new)", row)
        self.assertIn("actual `3`, expected `-3`", row)
        self.assertIn("📝 `parse(\"-3\") = -3`", row)
        self.assertIn("fails on base, passes with PR", row)

    def test_changed_method_is_marked_changed(self):
        row = self.row(self.render(), "ParserTest/testParsesEmpty")
        self.assertIn("(changed)", row)

    def test_new_test_that_passes_on_base_is_flagged(self):
        row = self.row(self.render(), "ParserTest/testParsesHex")
        self.assertIn("passes on base too", row)

    def test_failure_on_pull_request_comes_first_and_escapes_pipes(self):
        text = self.render()
        table = [line for line in text.splitlines() if line.startswith("| `")]
        self.assertTrue(table[0].startswith("| `NewFeatureTest/testFeature`"))
        self.assertIn("fails with this PR", table[0])
        self.assertIn("suite error", table[0])
        self.assertIn("is not \\| ready", table[0])

    def test_unchanged_test_is_collapsed(self):
        text = self.render()
        self.assertNotIn("| `ParserTest/testParsesNumber`", text)
        self.assertIn("1 unchanged test with the same result on both", text)

    def test_no_changed_files(self):
        text = self.render(files=None)
        self.assertIn("No test files changed", text)

    def test_base_run_missing(self):
        text = self.render(before=None)
        self.assertIn("did not run on the base branch", text)
        self.assertIn("no base result", self.row(text, "ParserTest/testParsesHex"))

    def test_pull_request_run_missing(self):
        text = self.render(after=None)
        self.assertIn("did not run on the pull request", text)


class HelperTest(unittest.TestCase):
    def test_method_name(self):
        self.assertEqual(report.method_name("pkg.MyTest/testX(p=1)"), "testX")
        self.assertEqual(report.method_name("MyTest/testY"), "testY")
        self.assertIsNone(report.method_name("tests/MyTest.m"))

    def test_function_bodies_handle_output_arguments(self):
        bodies = report.function_bodies(
            "function [a, b] = first(x)\nend\nfunction out = second\nend\nfunction third()\nend\n"
        )
        self.assertEqual(sorted(bodies), ["first", "second", "third"])

    def test_short_diagnostic_without_values_uses_arrow_line(self):
        text = "VerificationFailed\nverifyTrue failed.\n--> The value must evaluate to \"true\"."
        self.assertEqual(report.short_diagnostic(text), '`The value must evaluate to "true".`')

    def test_short_diagnostic_uses_property_pair(self):
        text = (
            "AssertionFailed\nassertNumElements failed.\n"
            "--> The value did not have the correct number of elements.\n    \n"
            "    Actual Number of Elements:\n         0\n"
            "    Expected Number of Elements:\n         1\n\n"
            "Actual Value:\n  0×0 empty cell array"
        )
        self.assertEqual(
            report.short_diagnostic(text), "actual number of elements `0`, expected `1`"
        )

    def test_shorten_closes_code_block(self):
        text = "a" * 10 + "\n```text\n" + "b" * 100
        shortened = report.shorten(text, limit=30)
        self.assertEqual(shortened.count("```") % 2, 0)


if __name__ == "__main__":
    unittest.main()
