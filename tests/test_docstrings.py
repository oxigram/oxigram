"""The public API's docstrings document everything the reference shows.

The website's API reference (oxigram.dev/docs/api) and its per-method pages
are rendered from griffe's reading of the package, so these checks read it
the same way: google-style docstrings, with `scripts/griffe_client_methods.py`
turning `Client`'s assigned methods into the functions they are. Each test
collects every problem first and reports them together, one per line, so a
sweep sees the whole list at once.

Checked: every public `Client` method documents each parameter (and only
those) and what it returns or yields; every `on_*` decorator, public type,
handler and enum member has a docstring, and types document their
constructor's attributes; and griffe parses all of it without a warning.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from pathlib import Path

import pytest

griffe = pytest.importorskip("griffe")

ROOT = Path(__file__).resolve().parent.parent

# Return annotations that mean "nothing to document under Returns".
_NO_RETURN = {"None", "NoReturn"}
# Return annotations of generators, whose docstrings say what they yield.
_GENERATORS = {"AsyncIterator", "AsyncGenerator", "Iterator", "Generator"}


@pytest.fixture(scope="module")
def package() -> griffe.Module:
    extensions = griffe.load_extensions(str(ROOT / "scripts" / "griffe_client_methods.py"))
    return griffe.load(
        "oxigram",
        search_paths=[str(ROOT / "python")],
        docstring_parser="google",
        extensions=extensions,
        resolve_aliases=False,
    )


class _Warnings(logging.Handler):
    def __init__(self) -> None:
        super().__init__(logging.WARNING)
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


def _parse(obj: griffe.Object | griffe.Alias, problems: list[str]) -> list:
    """The docstring's parsed sections, reporting what griffe warns about."""
    if obj.docstring is None:
        return []
    handler = _Warnings()
    logger = logging.getLogger("griffe")
    logger.addHandler(handler)
    try:
        sections = obj.docstring.parse("google")
    finally:
        logger.removeHandler(handler)
    problems.extend(f"{_where(obj)}: griffe: {message}" for message in handler.messages)
    return sections


def _where(obj: griffe.Object | griffe.Alias) -> str:
    target = obj.final_target if isinstance(obj, griffe.Alias) else obj
    path = Path(target.filepath).relative_to(ROOT) if target.filepath else "?"  # type: ignore[arg-type]
    return f"{path}:{target.lineno} {obj.path}"


def _documented(sections: list, *kinds: str) -> set[str]:
    names: set[str] = set()
    for section in sections:
        if section.kind.value in kinds:
            names.update(item.name.lstrip("*") for item in section.value)
    return names


def _has(sections: list, kind: str) -> bool:
    return any(section.kind.value == kind for section in sections)


def _check_summary(obj: griffe.Object | griffe.Alias, problems: list[str]) -> bool:
    if obj.docstring is None or not obj.docstring.value.strip():
        problems.append(f"{_where(obj)}: no docstring")
        return False
    summary = obj.docstring.value.strip().split("\n\n", 1)[0]
    if not summary.rstrip().endswith((".", ":")):
        problems.append(f"{_where(obj)}: the summary paragraph doesn't end with a period")
    return True


def _report(problems: list[str]) -> None:
    assert not problems, f"{len(problems)} docstring problem(s):\n" + "\n".join(sorted(problems))


def _client_methods(package: griffe.Module) -> Iterator[griffe.Object | griffe.Alias]:
    client = package["client.Client"]
    for name, member in client.all_members.items():
        if name.startswith("_"):
            continue
        target = member.final_target if isinstance(member, griffe.Alias) else member
        if target.is_function:
            yield member


def _check_function(func: griffe.Object | griffe.Alias, problems: list[str]) -> None:
    """A function documents each parameter (only those) and its result."""
    if not _check_summary(func, problems):
        return
    sections = _parse(func, problems)
    target = func.final_target if isinstance(func, griffe.Alias) else func
    params = {p.name for p in target.parameters if p.name not in ("self", "cls")}
    documented = _documented(sections, "parameters", "other parameters")
    for name in sorted(params - documented):
        problems.append(f"{_where(func)}: parameter {name!r} is not documented under Args")
    for name in sorted(documented - params):
        problems.append(f"{_where(func)}: documents {name!r}, which isn't a parameter")
    if "property" in target.labels:
        return
    returns = str(target.returns) if target.returns is not None else "None"
    head = returns.split("[", 1)[0].rsplit(".", 1)[-1]
    if head in _GENERATORS:
        if not _has(sections, "yields"):
            problems.append(f"{_where(func)}: a generator without a Yields section")
    elif returns not in _NO_RETURN and not _has(sections, "returns"):
        problems.append(f"{_where(func)}: returns {returns} but has no Returns section")


def test_client_methods_document_parameters_and_returns(package: griffe.Module) -> None:
    problems: list[str] = []
    methods = list(_client_methods(package))
    assert len(methods) > 200
    for method in methods:
        _check_function(method, problems)
    _report(problems)


def test_client_decorators_are_documented(package: griffe.Module) -> None:
    problems: list[str] = []
    client = package["client.Client"]
    decorators = [m for name, m in client.members.items() if name.startswith("on_")]
    assert len(decorators) > 10
    for decorator in decorators:
        if _check_summary(decorator, problems):
            _parse(decorator, problems)
    _report(problems)


def test_client_constructor_documents_its_arguments(package: griffe.Module) -> None:
    problems: list[str] = []
    client = package["client.Client"]
    if _check_summary(client, problems):
        sections = _parse(client, problems)
        known = package["client.base"].members["_KNOWN_KWARGS"].value
        kwargs = {str(e).strip("'\"") for e in known.elements}
        documented = _documented(sections, "parameters", "other parameters")
        for name in sorted({"name", "api_id", "api_hash"} | kwargs):
            if name not in documented:
                problems.append(f"{_where(client)}: constructor argument {name!r} not documented")
    _report(problems)


def _public_classes(module: griffe.Module) -> Iterator[griffe.Class]:
    for name, member in module.members.items():
        if name.startswith("_") or isinstance(member, griffe.Alias):
            continue
        if member.is_class:
            yield member  # type: ignore[misc]


def _type_modules(package: griffe.Module) -> list[griffe.Module]:
    types = package["types"]
    return [m for name, m in types.modules.items() if not name.startswith("_")] + [types]


def test_types_document_their_attributes(package: griffe.Module) -> None:
    problems: list[str] = []
    for module in _type_modules(package):
        for cls in _public_classes(module):
            if not _check_summary(cls, problems):
                continue
            sections = _parse(cls, problems)
            init = cls.members.get("__init__")
            if init is None or isinstance(init, griffe.Alias) or not init.is_function:
                continue
            documented = _documented(sections, "attributes", "parameters")
            for param in init.parameters:  # type: ignore[union-attr]
                # `client` binds a parsed object to its client: plumbing, not data
                if param.name in ("self", "client") or param.name.startswith("_"):
                    continue
                if param.kind.value in ("variadic positional", "variadic keyword"):
                    continue
                if param.name not in documented:
                    problems.append(f"{_where(cls)}: attribute {param.name!r} is not documented")
    _report(problems)


def test_type_methods_are_documented(package: griffe.Module) -> None:
    problems: list[str] = []
    for module in _type_modules(package):
        for cls in _public_classes(module):
            for name, member in cls.members.items():
                if name.startswith("_") or isinstance(member, griffe.Alias):
                    continue
                if member.is_function:
                    _check_function(member, problems)
    _report(problems)


def test_filters_are_documented(package: griffe.Module) -> None:
    problems: list[str] = []
    for name, member in package["filters"].members.items():
        if name.startswith("_") or isinstance(member, griffe.Alias):
            continue
        # the predicates behind `create(...)` filters are implementation
        if member.is_function and name.endswith("_filter"):
            continue
        if member.is_function:
            _check_function(member, problems)
        elif _check_summary(member, problems):
            _parse(member, problems)
    _report(problems)


def test_handlers_are_documented(package: griffe.Module) -> None:
    problems: list[str] = []
    for module in package["handlers"].modules.values():
        for cls in _public_classes(module):
            if not _check_summary(cls, problems):
                continue
            sections = _parse(cls, problems)
            init = cls.members.get("__init__")
            if init is None or isinstance(init, griffe.Alias) or not init.is_function:
                continue
            documented = _documented(sections, "parameters", "attributes")
            for param in init.parameters:  # type: ignore[union-attr]
                if param.name in ("self",) or param.name.startswith("_"):
                    continue
                if param.name not in documented:
                    problems.append(f"{_where(cls)}: argument {param.name!r} is not documented")
    _report(problems)


def test_enum_members_are_documented(package: griffe.Module) -> None:
    problems: list[str] = []
    for cls in _public_classes(package["enums"]):
        if not _check_summary(cls, problems):
            continue
        _parse(cls, problems)
        for name, member in cls.members.items():
            if name.startswith("_") or not member.is_attribute:
                continue
            if _check_summary(member, problems):
                _parse(member, problems)
    _report(problems)
