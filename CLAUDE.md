# CLAUDE.md

Read [AGENTS.md](AGENTS.md) first. It has the rules, the layout and the definition of done.

The two that are easiest to break:

- **Never run the full test suite locally.** Run the test files that cover your change, and
  `uv run nox` for the static gates. The full suite runs in GitHub Actions on `dev`.
- **Never install `lauren-middlewares` from PyPI.** The package there is not this project.
