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

"""Every docstring that points at `Other Parameters below` has that block.

The `progress` entry of an upload method tells the reader to look below for what the callback
receives. Copied into a method without the block, the pointer leads nowhere, and neither Sphinx
nor the suite notices: both read a docstring as an opaque string.
"""

from __future__ import annotations as _annotations

import ast
from typing import Final

import pytest

from tests.guards.name_resolution import REPOSITORY_ROOT, hand_written_files, source_of

_POINTER: Final[str] = "Other Parameters below"

_HEADING: Final[str] = "Other Parameters:"

_DOCUMENTED: Final[tuple[type[ast.AST], ...]] = (
    ast.FunctionDef,
    ast.AsyncFunctionDef,
    ast.ClassDef,
)


def broken_pointers(
    *,
    module: str,
    source: str,
) -> list[str]:
    """Every docstring of `source` that points at the block and does not carry it."""
    found: list[str] = []

    for node in ast.walk(ast.parse(source, filename=module)):
        if not isinstance(node, _DOCUMENTED):
            continue

        docstring = ast.get_docstring(node)

        if docstring is None:
            continue

        # The pointer is wrapped at whatever column the line reached, so it may span two lines.
        if _POINTER not in " ".join(docstring.split()):
            continue

        if any(line.strip() == _HEADING for line in docstring.splitlines()):
            continue

        found.append(f"{module}:{node.lineno}: {node.name}")

    return found


def test_every_pointer_to_other_parameters_has_the_block() -> None:
    broken: list[str] = []

    for path in hand_written_files():
        broken += broken_pointers(
            module=path.relative_to(REPOSITORY_ROOT).as_posix(),
            source=source_of(path),
        )

    assert broken == []


def test_the_sweep_reads_the_pointers_it_claims_to() -> None:
    """A pointer reworded upstream would leave the rule above passing over nothing."""
    pointing = [
        path for path in hand_written_files() if _POINTER in " ".join(source_of(path).split())
    ]

    assert len(pointing) > 10


@pytest.mark.parametrize(
    ("docstring", "expected"),
    [
        pytest.param(
            "Upload.\n\n    Parameters:\n        progress (``Callable``):\n"
            "            Look at Other Parameters below.\n",
            ["example.py:1: upload"],
            id="pointer-without-block",
        ),
        pytest.param(
            "Upload.\n\n    Parameters:\n        progress (``Callable``):\n"
            "            Look at Other\n            Parameters below.\n",
            ["example.py:1: upload"],
            id="pointer-wrapped-across-lines",
        ),
        pytest.param(
            "Upload.\n\n    Parameters:\n        progress (``Callable``):\n"
            "            Look at Other Parameters below.\n\n"
            "    Other Parameters:\n        current (``int``):\n            Bytes so far.\n",
            [],
            id="pointer-with-block",
        ),
        pytest.param(
            "Upload.\n\n    Parameters:\n        progress (``Callable``):\n"
            "            Look at Other Parameters below,\n"
            "            see Other Parameters: current, total.\n",
            ["example.py:1: upload"],
            id="heading-only-inline",
        ),
        pytest.param(
            "Upload.\n",
            [],
            id="no-pointer",
        ),
    ],
)
def test_the_sweep_tells_a_broken_pointer_from_a_kept_one(
    *,
    docstring: str,
    expected: list[str],
) -> None:
    source = f"def upload():\n    {docstring!r}\n"

    broken = broken_pointers(
        module="example.py",
        source=source,
    )

    assert broken == expected
