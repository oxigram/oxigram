"""Prepare a release: bump the version, write the changelog, commit and tag.

    python scripts/release.py            # the version git-cliff derives from the commits
    python scripts/release.py 0.3.0      # or an explicit one (SemVer: 0.3.0-rc.1)

The version lives in Cargo.toml only (pyproject.toml reads it from there), so
this sets it there and in Cargo.lock, regenerates CHANGELOG.md for the new tag,
commits both as ``chore(release): vX.Y.Z`` and makes an annotated ``vX.Y.Z``
tag. Nothing is pushed: the command to do it is printed at the end, and pushing
the tag starts .github/workflows/release.yml. See RELEASING.md.

git-cliff runs from PATH if it is installed, through ``uvx`` otherwise.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CARGO_TOML = ROOT / "Cargo.toml"
CARGO_LOCK = ROOT / "Cargo.lock"
CHANGELOG = ROOT / "CHANGELOG.md"
BRANCH = "master"
# SemVer, which maturin turns into PEP 440 (0.3.0-rc.1 -> 0.3.0rc1)
SEMVER = re.compile(r"\d+\.\d+\.\d+(-(alpha|beta|rc)\.\d+)?")


def run(*args: str) -> str:
    return subprocess.run(args, cwd=ROOT, check=True, capture_output=True, text=True).stdout


def cliff(*args: str) -> str:
    exe = ["git-cliff"] if shutil.which("git-cliff") else ["uvx", "git-cliff"]
    return run(*exe, *args).strip()


def fail(message: str) -> None:
    sys.exit(f"release: {message}")


def set_version(version: str) -> None:
    toml = CARGO_TOML.read_text()
    toml, n = re.subn(r'(?m)^version = ".*"$', f'version = "{version}"', toml, count=1)
    if n != 1:
        fail("no version line in Cargo.toml")
    CARGO_TOML.write_text(toml)
    lock = CARGO_LOCK.read_text()
    lock, n = re.subn(r'(name = "oxigram-core"\nversion = )".*"', rf'\1"{version}"', lock, count=1)
    if n != 1:
        fail("no oxigram-core entry in Cargo.lock")
    CARGO_LOCK.write_text(lock)


def main() -> None:
    if run("git", "status", "--porcelain"):
        fail("the working tree has uncommitted changes")
    if (branch := run("git", "branch", "--show-current").strip()) != BRANCH:
        fail(f"releases are cut from {BRANCH}, not {branch or 'a detached HEAD'}")

    if len(sys.argv) > 2:
        fail("usage: python scripts/release.py [VERSION]")
    version = sys.argv[1] if len(sys.argv) == 2 else cliff("--bumped-version")
    version = version.removeprefix("v")
    if not SEMVER.fullmatch(version):
        fail(f"{version!r} is not a version like 0.3.0 or 0.3.0-rc.1")
    tag = f"v{version}"
    if run("git", "tag", "--list", tag):
        fail(f"tag {tag} already exists")

    set_version(version)
    cliff("--tag", tag, "--output", str(CHANGELOG))
    run("git", "add", str(CARGO_TOML), str(CARGO_LOCK), str(CHANGELOG))
    run("git", "commit", "--quiet", "--message", f"chore(release): {tag}")
    run("git", "tag", "--annotate", tag, "--message", tag)

    print(f"Tagged {tag}. Check the commit (git show), then publish it with:\n")
    print(f"    git push origin {BRANCH} {tag}\n")
    print(f"To undo instead: git tag -d {tag} && git reset --hard HEAD~1")


if __name__ == "__main__":
    main()
