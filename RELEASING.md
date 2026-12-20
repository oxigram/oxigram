# Releasing

Pushing a `vX.Y.Z` tag runs `.github/workflows/release.yml`, which:

1. checks that the tag matches the version in `Cargo.toml`;
2. builds wheels for CPython 3.11–3.15 on Linux (manylinux and musllinux,
   x86_64 and aarch64), macOS (x86_64 and arm64) and Windows (x64), plus the
   sdist;
3. runs the unit tests against the built wheels (3.11 and 3.15, on every
   platform except musllinux);
4. uploads everything to PyPI;
5. opens a GitHub release with the files attached, build provenance
   attestations, and the tag's changelog section as its notes. It also
   attaches `oxigram-api.json`, the API surface extracted by
   [griffe](https://mkdocstrings.github.io/griffe/) (with
   `scripts/griffe_client_methods.py`), which the API reference on
   [oxigram.dev](https://oxigram.dev/docs/) is built from;
6. calls the deploy hook of [oxigram/website](https://github.com/oxigram/website)'s
   Workers Builds, so oxigram.dev documents the new release. Pre-releases
   skip this.

## Cutting a release

From an up-to-date `master` with a clean tree:

```sh
python scripts/release.py          # next version, derived from the commits
python scripts/release.py 0.3.0    # or name it
git show                           # check the bump and the changelog
git push origin master v0.3.0      # starts the release workflow
```

`scripts/release.py` sets the version in `Cargo.toml` and `Cargo.lock` (the
only places it lives; `pyproject.toml` and `oxigram.__version__` read it from
there), rewrites `CHANGELOG.md` with [git-cliff](https://git-cliff.org)
(`cliff.toml`), commits `chore(release): vX.Y.Z` and tags it. It pushes
nothing.

The changelog comes from the commit messages: `feat`, `fix`, `perf`,
`refactor`, `docs` and `revert` commits appear in it, and `chore`, `build`,
`ci`, `test` and `style` ones don't. Before 1.0, a `feat` or a breaking change
(`feat!:` or a `BREAKING CHANGE:` footer) bumps the minor version, anything
else the patch.

**Pre-releases:** `python scripts/release.py 0.3.0-rc.1` tags `v0.3.0-rc.1`.
It goes to PyPI as `0.3.0rc1`, which pip only installs when asked for
(`pip install --pre`), and the GitHub release is marked as a pre-release.

**Dry run:** start the Release workflow by hand from the Actions tab
(`workflow_dispatch`). It builds and tests every wheel and renders the
unreleased changelog, but publishes nothing.

## One-time setup

PyPI accepts uploads from the workflow through
[trusted publishing](https://docs.pypi.org/trusted-publishers/), so no API
token is stored anywhere. Before the first release:

1. On PyPI, add a trusted publisher for the `oxigram` project (or a *pending*
   publisher, if the project doesn't exist yet): owner `oxigram`, repository
   `oxigram`, workflow `release.yml`, environment `pypi`.
2. On GitHub, create the `pypi` environment (Settings → Environments).
   Required reviewers on it make every upload wait for approval, and a
   deployment tag rule (`v*`) keeps other refs from using it.
3. For the website redeploy, add a `WEBSITE_DEPLOY_HOOK` secret to this
   repository: the URL of a deploy hook on the `oxigram-website` Worker's
   builds (`cf builds deploy-hooks create`). Without it, the release still
   succeeds and the `website` job warns that oxigram.dev needs deploying by
   hand.

## When a release fails

If the workflow fails before the PyPI upload, nothing has been published:
delete the tag, fix the problem on `master` and release again.

```sh
git push --delete origin v0.3.0 && git tag -d v0.3.0
```

PyPI never accepts the same file twice, so once the upload has happened the
version is spent: fix forward with the next patch release. If only the GitHub
release job failed, re-run it from the Actions tab.
