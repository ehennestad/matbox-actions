# Report before/after test results

Compares the JSON results of [`run-before-after-tests`](../run-before-after-tests/) on the base branch (before) and on a pull request (after), writes a Markdown table to the job summary and posts it as a pull request comment. Later runs update the same comment.

The table lists:

- tests that fail on the base branch and pass with the pull request,
- test methods the pull request added or changed that pass on the base branch too, so they do not show the change,
- tests that fail with the pull request.

A failed side shows the actual and expected values, or the error identifier and message; full diagnostics are in collapsed sections below the table. Messages a test logs with `testCase.log(...)` are shown in its cells. Tests the pull request did not change and whose result is the same on both sides are counted in a collapsed list.

A test method is new or changed when its text, from its `function` line to the next, differs from the base branch's version of the file.

When given the examples of the pull request description (from [`extract-pr-examples`](../extract-pr-examples/)) and their real output on each side, the report gets a second table: one row per example and side, saying whether the output shown in the description matches the real output, differs from it (with a diff) or is missing (with the real output).

## Inputs

| Input | Default | Description |
|---|---|---|
| `test_file_list` | | Text file naming the changed test files |
| `before_results` | | JSON results on the base branch; a missing file means that run failed |
| `after_results` | | JSON results on the pull request |
| `base_tests_directory` | | Folder holding the base branch versions of the changed test files |
| `head_tests_directory` | | Folder holding the pull request versions |
| `examples_file` | `''` | JSON file of the description's examples; empty leaves the section out |
| `before_examples_output`, `after_examples_output` | `''` | JSON output of the examples on each side |
| `base_label`, `head_label` | | How the report names each side |
| `post_comment` | `true` | Post or update the pull request comment |
| `only_update_comment` | `false` | Post only if an earlier comment exists, for a run with nothing to compare |
| `github_token` | `github.token` | Token with `pull-requests: write` |

## Tests

```bash
python3 -m unittest discover -s report-before-after-tests/tests -v
```
