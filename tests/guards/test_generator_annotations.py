#  Kurigram - Telegram MTProto API Client Library for Python
#
#  Copyright (C) 2017-present Dan <https://github.com/delivrance>
#  Copyright (C) 2024-present KurimuzonAkuma <https://github.com/KurimuzonAkuma>
#
#  This file is part of Kurigram.
#
#  Kurigram is free software: you can redistribute it and/or modify
#  it under the terms of the GNU Lesser General Public License as published
#  by the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
#  Kurigram is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
#  GNU Lesser General Public License for more details.
#
#  You should have received a copy of the GNU Lesser General Public License
#  along with Kurigram. If not, see <https://www.gnu.org/licenses/>.


"""A function that yields is annotated `Generator` or `AsyncGenerator`, never `Iterator`.

What a yielding function returns has `close()` / `aclose()`, `send()` and `throw()`. Annotated
`AsyncIterator`, the object loses `aclose()` for the type checker, which is how
`pyrogram/sync.py` came to call a method `ty` said did not exist. Typeshed also deprecates the
`Iterator` form on both context-manager decorators:
https://github.com/python/typeshed/blob/6d045a9fff15db83b49b89b14b8dd47ff382470c/stdlib/contextlib.pyi#L87-L117
"""

from __future__ import annotations as _annotations

import ast
import itertools
from typing import TYPE_CHECKING, Final

import pytest

from tests.guards.name_resolution import (
    REPOSITORY_ROOT,
    hand_written_files,
    source_of,
    tooling_files,
)

if TYPE_CHECKING:
    from collections.abc import Generator

_ITERATOR_NAMES: Final[frozenset[str]] = frozenset(
    {"Iterator", "AsyncIterator", "Iterable", "AsyncIterable"}
)

_SCOPES: Final[tuple[type[ast.AST], ...]] = (
    ast.FunctionDef,
    ast.AsyncFunctionDef,
    ast.Lambda,
    ast.ClassDef,
)


def own_body(function: ast.FunctionDef | ast.AsyncFunctionDef) -> Generator[ast.AST]:
    """Every node of `function`'s body, without descending into a nested scope."""
    pending: list[ast.AST] = list(function.body)

    while pending:
        node = pending.pop()
        yield node

        if not isinstance(node, _SCOPES):
            pending.extend(ast.iter_child_nodes(node))


def yields(function: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    return any(isinstance(node, (ast.Yield, ast.YieldFrom)) for node in own_body(function))


def annotated_name(annotation: ast.expr | None) -> str | None:
    """The outer name of a return annotation: `Iterator` for `typing.Iterator[int]`."""
    if isinstance(annotation, ast.Constant) and isinstance(annotation.value, str):
        annotation = ast.parse(annotation.value, mode="eval").body

    if isinstance(annotation, ast.Subscript):
        annotation = annotation.value

    if isinstance(annotation, ast.Name):
        return annotation.id

    if isinstance(annotation, ast.Attribute):
        return annotation.attr

    return None


def iterator_annotated_generators(
    tree: ast.Module,
    *,
    file: str,
) -> list[str]:
    return [
        f"{file}:{node.lineno}: {node.name} -> {annotated_name(node.returns)}"
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and annotated_name(node.returns) in _ITERATOR_NAMES
        and yields(node)
    ]


def test_no_yielding_function_is_annotated_as_an_iterator() -> None:
    offenders = [
        offender
        for path in itertools.chain(hand_written_files(), tooling_files())
        for offender in iterator_annotated_generators(
            ast.parse(source_of(path), filename=str(path)),
            file=str(path.relative_to(REPOSITORY_ROOT)),
        )
    ]

    assert offenders == []


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(
            "def numbers() -> Iterator[int]:\n    yield 1\n",
            ["probe.py:1: numbers -> Iterator"],
            id="yielding-iterator",
        ),
        pytest.param(
            "async def numbers() -> collections.abc.AsyncIterator[int]:\n    yield 1\n",
            ["probe.py:1: numbers -> AsyncIterator"],
            id="yielding-dotted-async-iterator",
        ),
        pytest.param(
            "def numbers(\n    first: int,\n    *,\n    last: int,\n) -> Iterable[int]:\n"
            "    yield from range(first, last)\n",
            ["probe.py:1: numbers -> Iterable"],
            id="multi-line-signature-yield-from",
        ),
        pytest.param(
            "def numbers() -> 'Iterator':\n    yield 1\n",
            ["probe.py:1: numbers -> Iterator"],
            id="string-annotation",
        ),
        pytest.param(
            "def numbers() -> Generator[int]:\n    yield 1\n",
            [],
            id="yielding-generator",
        ),
        pytest.param(
            "def numbers() -> Iterator[int]:\n    return itertools.chain([1], [2])\n",
            [],
            id="iterator-returned-not-yielded",
        ),
        pytest.param(
            "def numbers() -> Iterator[int]:\n"
            "    def inner():\n"
            "        yield 1\n"
            "    return inner()\n",
            [],
            id="yield-in-a-nested-def",
        ),
    ],
)
def test_the_sweep_reports_only_a_yielding_iterator(
    *,
    source: str,
    expected: list[str],
) -> None:
    assert iterator_annotated_generators(ast.parse(source), file="probe.py") == expected
