"""Golden corpus for command parsing: one truth, three checkpoints.

``tests/parse_command.jsonl`` encodes Pyrogram 2.0.106's
``filters.command`` semantics. The offline fake re-implements it in Python
(the reference); the Rust core implements it natively (``cargo test`` runs the
same corpus); these tests pin the fake and — when the extension is built — the
real native core to it, so ``filters.command`` behaves identically online and
offline.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from oxigram import _fakenative

CORPUS = Path(__file__).parent / "parse_command.jsonl"


def cases() -> list[dict[str, Any]]:
    return [
        json.loads(line) for line in CORPUS.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def parse(module: Any, case: dict[str, Any]) -> tuple[str, list[str]] | None:
    return module.parse_command(
        case["text"],
        case["prefixes"],
        case["commands"],
        case["username"],
        case["case_sensitive"],
    )


def assert_matches_golden(got: tuple[str, list[str]] | None, expected: Any) -> None:
    if expected is None:
        assert got is None
    else:
        assert got is not None
        assert list(got) == expected


@pytest.mark.parametrize("case", cases(), ids=lambda c: c["label"])
def test_fake_native_matches_golden(case: dict[str, Any]) -> None:
    assert_matches_golden(parse(_fakenative, case), case["expected"])


@pytest.mark.parametrize("case", cases(), ids=lambda c: c["label"])
def test_real_native_matches_golden(case: dict[str, Any]) -> None:
    native = pytest.importorskip(
        "oxigram._oxigram", reason="native core not built (run maturin develop)"
    )
    if not hasattr(native, "parse_command"):
        pytest.skip("stale native build without parse_command; run maturin develop")
    assert_matches_golden(parse(native, case), case["expected"])
