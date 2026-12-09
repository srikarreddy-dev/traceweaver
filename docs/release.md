# Release process

This document describes the manual release process. The repository CI validates the source on Python 3.11, 3.12 and 3.13, builds the wheel and checks the installed CLI commands.

## Checklist

1. Confirm the intended version in pyproject.toml and traceweaver/__init__.py matches.
2. Update CHANGELOG.md and README.md; review docs and optional dependency bounds.
3. Run ruff check ., python -m compileall -q traceweaver and pytest.
4. Build and inspect distributions:

       python -m pip install build twine
       python -m build
       python -m twine check dist/*

5. Install the wheel in a clean environment and run traceweaver --help, traceweaver-store --help and traceweaver-bench --help.
6. Merge the release PR after all CI jobs pass.
7. Create an annotated Git tag named vX.Y.Z on the verified main commit and push it.
8. Create the GitHub release from that tag and attach the wheel and source distribution if distributing artifacts.

The tag-triggered release-validation workflow repeats tests and distribution checks and uploads build artifacts. Publishing to PyPI is not configured; do not imply that a package is available there unless a separate publishing process is deliberately configured and verified.

The publish workflow can create the initial v1.0.0 source release only after CI and Portfolio demo succeed for the current main commit. It uses the built-in GitHub token. GitHub suppresses most downstream workflow triggers from that token, so the tag-triggered validation workflow is not assumed to run for the automatically created tag; the required main CI already builds and checks distributions. No wheel is attached automatically and PyPI is not configured.
