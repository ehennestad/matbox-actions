# Run tests for a before/after comparison

Runs a list of MATLAB test files in one checkout and writes one JSON record per test: its name, file, status (`passed`, `failed`, `error` or `incomplete`), the diagnostics of each failure or error, and the messages the test logged with `testCase.log`. A test file whose suite cannot be built, for example because a test parameter calls a function the checkout does not have, gives one `error` record named by the file. Files that are not tests, such as helpers and mocks, are skipped.

The action does not fail when tests fail. It is used by [`before-after-tests-workflow.yml`](../.github/workflows/before-after-tests-workflow.yml), which runs it once on the base branch and once on the pull request and passes both JSON files to [`report-before-after-tests`](../report-before-after-tests/).

With `examples_file`, it also runs the examples of the pull request description (from [`extract-pr-examples`](../extract-pr-examples/)) that belong to this side, and writes what each printed to `examples_output_file`.

MATLAB and MatBox must be installed in earlier steps.

## Inputs

| Input | Default | Description |
|---|---|---|
| `working_directory` | | Root folder of the checkout. Paths in `test_file_list` are relative to it. |
| `test_file_list` | | Text file naming the test files, one per line |
| `output_file` | | JSON file to write |
| `label` | | `before` (the base branch) or `after` (the pull request) |
| `source_directory` | `src` | Added to the path with subfolders |
| `tests_directory` | `tests` | Added to the path with subfolders |
| `install_requirements` | `true` | Run `matbox.installRequirements` when the checkout has a `requirements.txt` |
| `setup_command` | `''` | MATLAB code to run before the tests |
| `exclude_tags` | `''` | Comma-separated test tags to leave out |
| `examples_file` | `''` | JSON file of examples to run; empty runs none |
| `examples_output_file` | `''` | JSON file to write the examples' output to |
