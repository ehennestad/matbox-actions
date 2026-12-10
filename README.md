<a href="https://github.com/user-attachments/assets/7309a8d9-eb9f-40ce-ac67-53769cca5af3">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://github.com/user-attachments/assets/7309a8d9-eb9f-40ce-ac67-53769cca5af3">
    <source media="(prefers-color-scheme: light)" srcset="https://github.com/user-attachments/assets/7309a8d9-eb9f-40ce-ac67-53769cca5af3">
    <img alt="matbox-actions-logo" src="https://github.com/user-attachments/assets/7309a8d9-eb9f-40ce-ac67-53769cca5af3" title="matbox-actions" align="right" height="70"​>
  </picture>
</a>


# matbox-actions

A collection of GitHub Actions for MATLAB toolbox development, testing, and release automation using the MatBox toolbox. These actions provide a complete CI/CD solution for MATLAB toolbox projects with automated testing, code analysis, packaging, and release management.

<div align="center">
  <img src="https://github.com/user-attachments/assets/99ff243f-f5b8-404b-85e0-b0984df15896" alt="chat_gpt_illustration_inspired_by_sven_nordquist" title="Illustration by ChatGPT, inspired by Sven Nordquist" width=550px height=auto>

</div>

<p align="center"><strong>
Is your toolbox full of code smells, bugs, and curious critters?<br>
matbox-actions helps you test, polish, and release with confidence!
</strong></p>

## Overview

matbox-actions enables automated workflows for MATLAB toolbox development by providing:

- **Code Quality Analysis** - Static code analysis with SARIF integration for GitHub's security tab
- **Automated Testing** - Test suite execution with report generation and badge creation
- **Release Management** - Automated toolbox packaging and GitHub release creation
- **Workflow Templates** - Ready-to-use workflow templates for common CI/CD scenarios

All actions are built around the [MatBox toolbox](https://github.com/ehennestad/MatBox) and support both custom task functions and built-in MatBox functionality.

## Quick Start

### 1. Repository Structure

Organize your MATLAB toolbox repository with the following structure:

```
your-toolbox/
├── src/                    # Main MATLAB source code
├── tests/                  # Unittests and test helpers
├── tools/                  # CI tools and metadata
│   ├── MLToolboxInfo.json  # Toolbox metadata
│   └── tasks/              # Custom/extended MatBox task functions (optional)
└── .github/
    └── workflows/          # GitHub workflow files
```

### 2. Basic Workflow Example

```yaml
name: Test and Analyze Code

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    permissions:
      security-events: write
    steps:
      - name: Checkout
        uses: actions/checkout@v6
        
      - name: Setup MATLAB
        uses: matlab-actions/setup-matlab@v3
          
      - name: Install MatBox
        uses: ehennestad/matbox-actions/install-matbox@v1
        
      - name: Test Code
        uses: ehennestad/matbox-actions/test-code@v1
        
      - name: Check Code Quality
        uses: ehennestad/matbox-actions/check-code@v1
```

### 3. Required Permissions

The calling workflow must grant the permissions used by the steps it runs:

| Permission | Needed for |
|------------|------------|
| `contents: read` | Checking out the repository |
| `security-events: write` | Uploading the code-analysis SARIF report (`check-code`) |
| `contents: write` | Committing/pushing badge updates and release tags (`push-badges`, `create-github-release`, reusable test/analyse workflows when `update_badges` is `true`) |
| `checks: write` | Publishing test results (`test-code`) |

Grant only what a given workflow actually exercises. The reusable `test-code-workflow.yml` and `prepare-release-workflow.yml` need `contents: write` and `checks: write` in addition to the permissions above.

### 4. Pinning

Reference this repo by version tag:

- `@v1` — latest `v1.x`; recommended, receives fixes automatically.
- `@v1.5` — an exact release, for reproducible builds.

Do not pin to a commit SHA. The reusable workflows reference this repo's own actions internally by version tag, so a SHA pin on the entry workflow does **not** freeze the nested actions — they still resolve through the release tag, and a SHA that points at a `main` commit will run the development tip.

## Available Actions

### Core Actions

| Action | Description |
|--------|-------------|
| [`install-matbox`](./install-matbox/) | Install MatBox framework in MATLAB environment |
| [`test-code`](./test-code/) | Run MATLAB test suites with report generation |
| [`check-code`](./check-code/) | Analyze MATLAB code quality with SARIF integration |
| [`package-toolbox`](./package-toolbox/) | Package MATLAB toolbox into MLTBX file |

### Release and Utility Actions

| Action | Description |
|--------|-------------|
| [`create-github-release`](./create-github-release/) | Create GitHub releases with MLTBX attachments |
| [`validate-version`](./validate-version/) | Validate version numbers and extract from git tags |
| [`configure-matlab-test-matrix`](./configure-matlab-test-matrix/) | Configure MATLAB version test matrices |
| [`generate-tested-with-badge`](./generate-tested-with-badge/) | Generate "tested with" badges for MATLAB versions |
| [`push-badges`](./push-badges/) | Push generated badges to repository |
| [`check-package-readme`](./check-package-readme/) | Fail a release whose toolbox package would have no readme |
| [`update-codemeta`](./update-codemeta/) | Update the release fields of a `codemeta.json` file |
| [`update-citation`](./update-citation/) | Update the release fields of a `CITATION.cff` file |
| [`run-before-after-tests`](./run-before-after-tests/) | Run a list of test files and save each result, with diagnostics and logged values, as JSON |
| [`report-before-after-tests`](./report-before-after-tests/) | Compare a base-branch run with a pull request run and post the table on the pull request |
| [`extract-pr-examples`](./extract-pr-examples/) | Find the runnable MATLAB examples, and their claimed output, in a pull request description |

## Badge Updates

The reusable code analysis and test workflows handle badges differently depending on the event:

- Draft pull requests run CI without badge generation or badge commits.
- Ready pull requests generate badges. If `update_badges` is `true`, badge updates are committed back to same-repository pull request branches. If `update_badges` is `false`, the workflow reports whether committed badges are stale and the `Badges current` job fails when they are.
- Push events generate and commit badge updates when `update_badges` is `true`.

Use the `update_badges` input to opt out of badge commits or restrict stable branch updates:

```yaml
jobs:
  test:
    uses: ehennestad/matbox-actions/.github/workflows/test-code-workflow.yml@v1
    with:
      update_badges: ${{ github.event_name == 'push' && (
        github.ref == 'refs/heads/main' ||
        github.ref == 'refs/heads/dev' ||
        startsWith(github.ref, 'refs/heads/release/')
      ) }}
```

If `update_badges` is omitted, badge updates run for all `push` events and same-repository pull requests that are ready for review. To run badge logic when a draft pull request becomes ready, include the `ready_for_review` activity type in the calling workflow's `pull_request` trigger.

The reusable workflows also expose a `badges_stale` output. Branch protection cannot require this output directly, but it can require the dependent `Badges current` job.

## Before/After Tests on Pull Requests

`before-after-tests-workflow.yml` shows a reviewer what each new or changed test in a pull request demonstrates, without running anything locally. It runs the test files the pull request added or changed twice:

- **after**: on the pull request, where they should pass;
- **before**: on the base branch's source with the pull request's tests folder laid over it, where a regression test should fail.

It then posts one comment on the pull request, updated on every push, with a row for each test that fails on the base branch and passes with the pull request, each added or changed test method that passes on the base branch too (it does not show the change), and each test that fails with the pull request. A failed side shows the actual and expected values or the error identifier. A test can put a value in the table with `testCase.log(...)`. Tests the pull request did not change and whose result is the same are counted in a collapsed list.

Test files are selected by file: every `.m` file under `tests_directory` that the pull request added or changed. Within those files, the report compares each test method's text with the base branch to tell which methods are new or changed.

```yaml
name: Before/after tests

on:
  pull_request:
    branches: [ main ]

jobs:
  before-after:
    permissions:
      contents: read
      pull-requests: write
    uses: ehennestad/matbox-actions/.github/workflows/before-after-tests-workflow.yml@v1
    with:
      source_directory: src
      tests_directory: tests
      # MATLAB code to run in each checkout before the tests
      setup_command: openminds.startup()
      exclude_tags: LiveIntegration
```

A pull request from a fork gets a read-only token, so the comment is not posted; the report is still in the job summary. The job does not fail when tests fail: the regular test workflow gates the pull request.

### Examples in the pull request description

The same workflow checks the examples a pull request description shows. It runs each `matlab` code block under an `Examples` or `How to test` heading, a `matlab before` block on the base branch and a `matlab after` block on the pull request, and compares the output block that follows it with the real output. The comment gets a second table with one row per example and side: the output in the description matches, differs (with a diff), or is missing (with the real output to paste). So an output in a description is either confirmed by CI or flagged, and an example of a new function shows its real output. See [`extract-pr-examples`](./extract-pr-examples/) for how to write the blocks.

To check the examples again when only the description changes, add the `edited` activity type to the calling workflow:

```yaml
on:
  pull_request:
    branches: [ main ]
    types: [ opened, synchronize, reopened, edited ]
```

The examples are code from the description, so they are never run for a pull request from a fork. Set `run_description_examples: false` to turn the check off.

## Workflow Templates

Pre-configured workflow templates are available in [`.github/workflow-templates/`](./.github/workflow-templates/) for common scenarios:

- **`analyse-code.yml`** - Code analysis workflow
- **`test-code.yml`** - Comprehensive testing workflow  
- **`prepare-release.yml`** - Complete release automation
- **`run-codespell.yml`** - Spell checking for documentation
- **`before-after-tests.yml`** - Before/after table of changed tests on each pull request

See the [workflow templates README](./.github/workflow-templates/README.md) for detailed usage instructions.

## Features

### 🔍 Code Quality Analysis
- Static code analysis with MATLAB Code Analyzer
- SARIF report generation for GitHub security integration
- Custom code check task support

### 🧪 Automated Testing
- Unit test execution with customizable test runners
- Test report generation and publishing
- Badge creation for test status
- Multi-version MATLAB testing support

### 📦 Release Automation
- Automated toolbox packaging with version management
- GitHub release creation with MLTBX attachments
- Version validation and tag processing
- Release notes generation

### 🎯 Customization
- Support for custom MatBox task functions
- Configurable directory structures
- Flexible MATLAB version matrices
- Optional Python integration support

## Requirements

- **MATLAB**: Actions require MATLAB to be installed (use [`matlab-actions/setup-matlab`](https://github.com/matlab-actions/setup-matlab))
- **MatBox toolbox**: Automatically installed by the `install-matbox` action
- **Repository Structure**: Follow the recommended directory layout with `src/`, `tests/` and `tools/` directories
- **Metadata**: `MLToolboxInfo.json` file required for packaging and release workflows

## Advanced Usage

### Custom Task Functions

You can override default behavior by providing custom MatBox task functions in your `tools/` directory:

- `testToolbox.m` - Custom test execution
- `codecheckToolbox.m` - Custom code analysis  
- `packageToolbox.m` - Custom packaging logic
- `verifyToolboxInstallation` - Verify installation of a packaged toolbox

### Release Workflow

Automate releases on version tags:

```yaml
on:
  push:
    tags:
      - 'v[0-9]+.[0-9]+.[0-9]+' # Matches v1.2.3

jobs:
  release:
    uses: ehennestad/matbox-actions/.github/workflows/prepare-release-workflow.yml@v1
    with:
      source_directory: src
      tools_directory: tools
    secrets:
      DEPLOY_KEY: ${{ secrets.DEPLOY_KEY }}
```

If the repository root contains a `codemeta.json`, the release workflow updates its `version`, `downloadUrl`, `releaseNotes`, `runtimePlatform` and `dateModified` fields and includes the file in the release check-in commit. All other fields are left untouched. `runtimePlatform` is derived from `MinimumMatlabRelease` and `MaximumMatlabRelease` in `MLToolboxInfo.json`. Repositories without a `codemeta.json` are unaffected.

In the same way, if the repository root contains a `CITATION.cff`, the release workflow sets its `version` and `date-released` and includes it in the release check-in commit, leaving every other line of the file as it was. Repositories without a `CITATION.cff` are unaffected.

By default the check-in commit is pushed to the branch the workflow runs on, which needs a `DEPLOY_KEY` that may push to it if that branch is protected. If your default branch only accepts pull requests, either push the check-ins to a separate branch and open a pull request from it:

```yaml
    with:
      checkin_branch: release/v{version}
```

The action substitutes the release version for the literal text `{version}`, so `release/v{version}` becomes `release/v1.2.3` when releasing 1.2.3. Unlike a push to the checked-out branch, this check-in commit carries no `[skip actions]` marker, so the pull request opened from it gets its checks.

Or skip the check-in commit with `push_checkins: false`. In both cases no `DEPLOY_KEY` is needed, and the packaged MLTBX still contains the updated files. Without a `DEPLOY_KEY`, however, the branch push, the tag push and the tag delete use `GITHUB_TOKEN`, which then needs `contents: write`. The reusable workflows do not set a `permissions` block, so either grant it in the calling workflow:

```yaml
jobs:
  release:
    permissions:
      contents: write
      checks: write
    uses: ehennestad/matbox-actions/.github/workflows/prepare-release-workflow.yml@v1
```

or set the repository's default workflow permissions to read and write.

The two options differ in where the release tag ends up:

- With `checkin_branch`, the tag points at the check-in commit, one commit off the default branch. It joins the default branch's history only if the release pull request is merged with a merge commit; after a squash or rebase merge the tag stays off the default branch, so `git describe` and any "commits since last release" tooling on that branch will not see it. Installing from the tag is unaffected.
- With `push_checkins: false`, the tag stays on the default branch, but the version strings in `Contents.m`, `codemeta.json` and `CITATION.cff` in the tagged source are stale.

## Contributing

Contributions are welcome! Please see individual action directories for specific documentation and examples.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Related Projects

- [MatBox](https://github.com/ehennestad/MatBox) - MATLAB toolbox development framework
- [matlab-actions](https://github.com/matlab-actions) - Official MATLAB GitHub Actions
