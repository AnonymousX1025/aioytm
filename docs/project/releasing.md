# Releasing

Releases are automatic: **bumping the version on `master` publishes it.**

## Where the version lives

The version is written in exactly one place:

```python title="aioytm/__init__.py"
__version__ = "0.1.0"
```

Everything else reads it from there: the package build (hatch's
`[tool.hatch.version]`), `aioytm.__version__` at run time, and the release
workflow.

## Making a release

1. Add a section for the new version at the top of `CHANGELOG.md`, e.g.
   `## [0.2.0] - 2027-01-15`, describing the changes (rename an
   `## [Unreleased]` section if you kept one). This becomes the GitHub
   release notes.
2. Change `__version__` in `aioytm/__init__.py` to the same version.
3. Commit both and push to `master` (directly or by merging a pull request).

That's it. The **Release** workflow (`.github/workflows/publish.yml`) then:

1. reads the version and checks whether a `v<version>` tag already exists —
   if it does, nothing happens;
2. checks that `CHANGELOG.md` has a section for the version;
3. runs the linter and tests, and builds the package;
4. publishes it to PyPI;
5. creates the `v<version>` tag and a GitHub release with the changelog
   section as notes and the built files attached.

Versions with a pre-release suffix (`0.2.0a1`, `0.2.0b2`, `0.2.0rc1`) are
marked as pre-releases on GitHub; `pip` installs them only with `--pre`.

If a step fails, nothing after it runs. Fix the problem and push again, or
re-run the workflow from the **Actions** tab.

## Choosing the version number

aioytm follows [Semantic Versioning](https://semver.org/). Before 1.0:

| Change | Bump | Example |
| ------ | ---- | ------- |
| Bug fix, no API change | patch | `0.1.0` → `0.1.1` |
| New feature or breaking change | minor | `0.1.1` → `0.2.0` |

## One-time setup

These are needed once per repository:

- **PyPI Trusted Publishing**: on pypi.org, a publisher for project `aioytm`,
  repository `AnonymousX1025/aioytm`, workflow `publish.yml`, environment
  `pypi`.
- **GitHub environment**: *Settings → Environments → New environment*,
  named `pypi`.
- **GitHub Pages**: *Settings → Pages → Build and deployment → Source:
  GitHub Actions*.
