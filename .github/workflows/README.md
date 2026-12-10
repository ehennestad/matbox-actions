# Reusable GitHub Actions Workflows

This directory contains reusable GitHub Actions workflows for MATLAB toolbox development and release management.

## Overview

The reusable workflows are organized into two levels:

1. **Complete Workflows** (`*-workflow.yml`): Full end-to-end processes
2. **Job Workflows** (`*-job.yml`): Individual job components that can be mixed and matched

Reusable workflows are intended for downstream MATLAB toolbox repositories. Workflows prefixed with `_internal-` are maintenance workflows for this repository only and are not part of the reusable workflow API.

## Complete Workflows

### `prepare-release-workflow.yml`

A complete release workflow that validates versions, runs tests, packages the toolbox, and verifies toolbox installation.

**Usage:**
```yaml
name: Release

on:
  push:
    tags:
      - 'v*'

jobs:
  release:
    uses: ./.github/workflows/prepare-release-workflow.yml
    with:
      ref_name: ${{ github.ref_name }}
      needs_python: true
    secrets:
      DEPLOY_KEY: ${{ secrets.DEPLOY_KEY }}
```

### `check-code-workflow.yml`
A workflow for checking code using MATLAB's Code Analyzer


### `test-code-workflow.yml`
A workflow for running test suites in MATLAB

### `before-after-tests-workflow.yml`
Runs the test files a pull request added or changed on the base branch (with the pull request's tests laid over it) and on the pull request, and posts a before/after table as a pull request comment. See [Before/After Tests on Pull Requests](../../README.md#beforeafter-tests-on-pull-requests).


## Job Workflows

Individual job workflows that can be used independently or combined in custom workflows:

### `validate-version-job.yml`

Validates version numbers.

**Inputs:**
- `version` (optional): Version number for manual triggers
- `ref_name` (optional): GitHub ref name for tag triggers

**Outputs:**
- `version_number`: Validated version number

### `create-matrix-job.yml`

Creates test matrices for MATLAB and Python versions. Before that, it fails when `MLToolboxInfo.json` is missing, or when the toolbox package would have no readme (see [`check-package-readme`](../../check-package-readme/)). The release workflows run this job before the tests, so both problems stop a release before any test job starts.

**Inputs:**
- `tools_directory` (default: 'tools'): Directory containing tools
- `matlab_versions` (default: '[]'): JSON array of MATLAB versions
- `python_versions` (default: ''): JSON object mapping MATLAB to Python versions
- `needs_python` (default: false): Whether Python is needed

**Outputs:**
- `matrix`: Test matrix JSON
- `matlab_versions`: MATLAB versions array

### `run-test-matrix-job.yml`

Runs MATLAB tests across multiple versions.

**Inputs:**
- `source_directory` (default: 'src'): Source code directory
- `tools_directory` (default: 'tools'): Tools directory
- `matlab_products` (default: ''): MATLAB products to install
- `needs_python` (default: false): Whether Python is needed
- `matrix_json` (required): Test matrix from build-matrix job

### `package-toolbox-job.yml`

Packages the toolbox and creates a GitHub draft release.

**Inputs:**
- `version_number` (required): Version number for the release
- `source_directory` (default: 'src'): Source code directory
- `tools_directory` (default: 'tools'): Tools directory
- `push_checkins` (default: true): Whether to commit and push the release check-ins (Contents.m, codemeta.json, CITATION.cff)
- `checkin_branch` (default: ''): Branch to push the check-in commit to instead of the checked-out branch, e.g. `release/v{version}`. The action substitutes the release version for the literal text `{version}`, so `release/v{version}` becomes `release/v1.2.3` when releasing 1.2.3. The release tag then points at the check-in commit, which joins the default branch's history only if the release pull request is merged with a merge commit.

**Secrets:**
- `DEPLOY_KEY` (optional): SSH deploy key for pushing to protected branches. Not needed when `checkin_branch` names an unprotected branch or `push_checkins` is false. Without it, the branch push, the tag push and the tag delete use `GITHUB_TOKEN`, which then needs `contents: write` (grant it in the calling job's `permissions` block or via the repository's default workflow permissions).

**Outputs:**
- `toolbox_name`: Name of the packaged toolbox
- `mltbx_path`: Path to the packaged MLTBX file

### `verify-installation-job.yml`

Verifies toolbox installation across multiple operating systems.

**Inputs:**
- `toolbox_name` (required): Name of the toolbox to verify
- `os_matrix` (default: '["ubuntu-latest", "windows-latest", "macos-latest"]'): OS array
- `tools_directory` (default: 'tools'): Tools directory

## Customization Examples

### Adding Virtual Display Support

When you need to add custom setup (like virtual displays) to the test job, you can create a custom workflow that uses most of the reusable jobs but implements a custom test job:

```yaml
name: Custom Release with Virtual Display

on:
  push:
    tags:
      - 'v*'

jobs:
  validate_version:
    uses: ./.github/workflows/validate-version-job.yml
    with:
      ref_name: ${{ github.ref_name }}

  configure_test_matrix:
    uses: ./.github/workflows/create-matrix-job.yml
    with:
      needs_python: true

  # Custom test job with virtual display
  test:
    name: Run MATLAB tests with virtual display
    needs: [validate_version, configure_test_matrix]
    runs-on: ubuntu-latest
    strategy:
      matrix: ${{ fromJSON(needs.configure_test_matrix.outputs.matrix) }}
    steps:
      - uses: actions/checkout@v4
      
      # Custom virtual display setup
      - name: Setup virtual display
        run: |
          sudo apt-get install -y xvfb
          echo "DISPLAY=:99.0" >> $GITHUB_ENV
          Xvfb :99 -screen 0 1024x768x24 > /dev/null 2>&1 &
      
      # Continue with standard test steps...
      - name: Set up MATLAB
        uses: matlab-actions/setup-matlab@v2
        with:
          release: ${{ matrix.MATLABVersion }}
      
      - name: Run tests
        uses: ehennestad/matbox-actions/test-code@v1
        with:
          source_directory: src
          tools_directory: tools

  release:
    needs: [test, validate_version]
    uses: ./.github/workflows/package-toolbox-job.yml
    with:
      version_number: ${{ needs.validate_version.outputs.version_number }}
    secrets:
      DEPLOY_KEY: ${{ secrets.DEPLOY_KEY }}

  verify_installation:
    needs: [release]
    uses: ./.github/workflows/verify-installation-job.yml
    with:
      toolbox_name: ${{ needs.release.outputs.toolbox_name }}
```

### Adding Custom Secrets

If you need additional secrets for specific jobs, you can pass them through:

```yaml
jobs:
  custom_test:
    name: Custom test with additional secrets
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      # Use custom secret
      - name: Setup custom service
        env:
          API_KEY: ${{ secrets.CUSTOM_API_KEY }}
        run: |
          echo "Setting up custom service with API key"
      
      # Continue with standard steps...
```
