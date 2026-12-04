# Contributing

Thank you for considering a contribution. Questions, bug reports and ideas are all welcome as
[issues](https://github.com/LizaKing0/modalsense/issues).

## Reporting a problem

Please include the command you ran, the full error message, and your OS and Python version.
**Do not paste corpus text into issues.** The corpus may not be redistributed (see
[docs/data.md](docs/data.md)). Document ids and character offsets are enough to locate a problem.

## Making a change

1. Open an issue first for anything larger than a small fix, so we can agree on the approach.
2. Fork, create a branch, and set up the environment:

   ```bash
   uv sync --extra model
   uv run pre-commit install
   ```

3. Add or update tests. Fixtures must use invented sentences, never corpus text.
4. Check locally before pushing:

   ```bash
   uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
   ```

5. Open a pull request using the template. CI must pass.
6. If the change affects results, rerun `modalsense run` and commit the updated `results/`. If it
   is a non-obvious design choice, add an ADR in `docs/adr/`. Update `CHANGELOG.md` under
   "Unreleased".

## Style

- Code is formatted and linted by ruff and type-checked with `mypy --strict`.
- Docstrings follow the Google style and explain *why* as well as *what*.
- Data problems raise errors with the document id and offset. Never skip bad data silently.
