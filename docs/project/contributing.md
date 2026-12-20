# Contributing

Bug reports and pull requests are welcome on
[GitHub](https://github.com/AnonymousX1025/aioytm).

## Reporting a bug

[Open an issue](https://github.com/AnonymousX1025/aioytm/issues) with:

- the aioytm and Python versions (`python -c "import aioytm; print(aioytm.__version__)"`);
- the code that fails, and the ID or URL it used;
- the full traceback.

Because aioytm depends on YouTube's internal API, many bugs start when
YouTube changes something. A failing ID helps a lot.

## Development setup

The project uses [uv](https://docs.astral.sh/uv/):

```bash
git clone https://github.com/AnonymousX1025/aioytm.git
cd aioytm
uv sync
```

## Checks

The same checks run in CI on every push and pull request:

```bash
uv run pytest                      # tests
uv run ruff check .                # lint
uv run ruff format .               # format (CI runs --check)
uv run --group docs mkdocs build --strict   # docs
```

The tests never touch the network: they use fake responses built
in `tests/builders.py` and a local aiohttp server.

## Documentation

The docs are written in Markdown in `docs/` and built with
[Material for MkDocs](https://squidfunk.github.io/mkdocs-material/). Preview
them while you edit:

```bash
uv run --group docs mkdocs serve
```

Then open <http://127.0.0.1:8000>. Pushing to `master` publishes them to
GitHub Pages.

## Pull requests

- Add or update tests for behaviour changes.
- Update the docs when the public API changes.
- Add a line to the `Unreleased` section of `CHANGELOG.md` (create it at the
  top if it doesn't exist).
