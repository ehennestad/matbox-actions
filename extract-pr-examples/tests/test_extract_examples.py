"""Tests for extract_examples.py, run with python3 -m unittest."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import extract_examples  # noqa: E402


def read_fixture(name):
    with open(os.path.join(HERE, "fixtures", name), encoding="utf-8") as file:
        return file.read()


class ExtractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.examples = extract_examples.extract(read_fixture("pr-body.md"))
        cls.by_id = {example["id"]: example for example in cls.examples}

    def test_only_blocks_under_example_sections_are_found(self):
        self.assertEqual([example["id"] for example in self.examples],
                         ["E1", "E2", "E3", "E4", "E5", "E6"])
        self.assertFalse(any("not run" in example["code"].lower() for example in self.examples))

    def test_roles(self):
        self.assertEqual([example["role"] for example in self.examples],
                         ["setup", "before", "after", "both", "after", "both"])

    def test_before_and_after_blocks_take_the_next_output_block(self):
        self.assertEqual(self.by_id["E2"]["expected"], {"before": "value: 3", "after": None})
        self.assertEqual(self.by_id["E3"]["expected"], {"before": None, "after": "value: -30"})

    def test_two_outputs_after_untagged_block_are_before_then_after(self):
        self.assertEqual(self.by_id["E4"]["expected"], {"before": "     7", "after": "7"})

    def test_one_output_after_untagged_block_holds_on_both_sides(self):
        body = "## Examples\n```matlab\ndisp(1)\n```\n```text\n1\n```\n"
        example = extract_examples.extract(body)[0]
        self.assertEqual(example["expected"], {"before": "1", "after": "1"})

    def test_output_block_can_name_its_side(self):
        body = "## Examples\n```matlab\ndisp(1)\n```\n```text before\n0\n```\n"
        example = extract_examples.extract(body)[0]
        self.assertEqual(example["expected"], {"before": "0", "after": None})

    def test_setup_and_no_compare_are_not_compared(self):
        self.assertFalse(self.by_id["E1"]["compare"])
        self.assertFalse(self.by_id["E5"]["compare"])
        self.assertTrue(self.by_id["E2"]["compare"])

    def test_blocks_of_a_subsection_share_a_scope(self):
        scopes = [example["scope"] for example in self.examples]
        self.assertEqual(scopes[0], scopes[1])
        self.assertEqual(scopes[1], scopes[2])
        self.assertEqual(len(set(scopes)), 4)

    def test_heading(self):
        self.assertEqual(self.by_id["E2"]["heading"], "Examples / Negative numbers")
        self.assertEqual(self.by_id["E6"]["heading"], "How to test")

    def test_empty_body(self):
        self.assertEqual(extract_examples.extract(None), [])
        self.assertEqual(extract_examples.extract("No headings"), [])

    def test_windows_line_endings(self):
        body = "## Examples\r\n```matlab\r\ndisp(1)\r\n```\r\n```\r\n1\r\n```\r\n"
        example = extract_examples.extract(body)[0]
        self.assertEqual(example["code"], "disp(1)")
        self.assertEqual(example["expected"], {"before": "1", "after": "1"})


if __name__ == "__main__":
    unittest.main()
