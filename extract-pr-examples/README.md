# Extract examples from a pull request description

Finds the runnable MATLAB examples in the description of the pull request, and the output the description shows for each, and writes them to a JSON file. [`before-after-tests-workflow.yml`](../.github/workflows/before-after-tests-workflow.yml) runs the examples on the base branch and on the pull request with [`run-before-after-tests`](../run-before-after-tests/), and [`report-before-after-tests`](../report-before-after-tests/) compares the output shown in the description with the real output.

## Writing examples

Examples are the fenced `matlab` code blocks under a level-2 heading named `Examples` or `How to test`. A word after `matlab` says where a block runs:

| Fence line | Runs on | Output compared |
|---|---|---|
| ` ```matlab setup ` | both sides | no |
| ` ```matlab before ` | the base branch | yes |
| ` ```matlab after ` | the pull request | yes |
| ` ```matlab ` | both sides | yes |
| ` ```matlab no-run ` | nothing | no |

Add `no-compare`, as in ` ```matlab after no-compare `, to run a block and show its real output without comparing it. Use it for output that differs between runs, such as a time or a temporary path.

The output a block is claimed to print goes in the next fenced block, with no language or with `text`:

- after a `before` or `after` block, it is that side's output;
- after an untagged block, one output block is the output on both sides (the example shows something that did not change), and two are the base branch's and then the pull request's.

Blocks under the same subsection heading share a workspace on each side, so the variables of a `setup` block are visible to the blocks after it. Each subsection starts with an empty workspace.

A block that throws gives the output it printed before the error, then the line `Error: <message>`. Write the same line in the description for an example that is meant to fail, for instance a new function called on the base branch.

Outputs are compared line by line, ignoring blank lines and leading and trailing spaces.

````markdown
## Examples

### Negative numbers

```matlab setup
text = "-3";
```

**Before**, the sign is dropped.

```matlab before
fprintf("value: %d\n", parse(text))
```

```text
value: 3
```

**After**, the sign is kept.

```matlab after
fprintf("value: %d\n", parse(text))
```

```text
value: -3
```
````

## Inputs and outputs

| Input | Default | Description |
|---|---|---|
| `output_file` | | JSON file to write the examples to |
| `github_token` | `github.token` | Token used to read the pull request |

| Output | Description |
|---|---|
| `count` | Number of runnable example blocks found |

## Tests

```bash
python3 -m unittest discover -s extract-pr-examples/tests -v
```
