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

"""The generated decorators and handlers pages name every decorator and handler, and nothing else.

`compiler/docs/compiler.py` builds `docs/source/api/decorators.rst` from the methods of
`pyrogram.methods.decorators`, and `docs/source/api/handlers.rst` from `pyrogram.handlers`.
Nothing builds the docs in CI, so a compiler that stopped collecting them would leave an empty
page behind every green gate. The expected decorators come from the `Decorators` aggregate class,
not from `Client`, which is what the compiler walks.
"""

from __future__ import annotations as _annotations

import inspect
import pathlib
import re
from typing import Final

import pytest

import pyrogram.handlers
from compiler.docs.compiler import GeneratedPages, pyrogram_api
from pyrogram.methods.decorators import Decorators

from tests.guards.name_resolution import REPOSITORY_ROOT

_DECORATORS_PAGE: Final[pathlib.Path] = pathlib.Path("docs/source/api/decorators.rst")
_HANDLERS_PAGE: Final[pathlib.Path] = pathlib.Path("docs/source/api/handlers.rst")

_DECORATORS_INDEX_ENTRY: Final[re.Pattern[str]] = re.compile(
    r"^    - :meth:`~Client\.(\w+)`$",
    re.MULTILINE,
)

_DECORATORS_DETAILS_ENTRY: Final[re.Pattern[str]] = re.compile(
    r"^\.\. autodecorator:: pyrogram\.Client\.(\w+)\(\)$",
    re.MULTILINE,
)

_HANDLERS_INDEX_ENTRY: Final[re.Pattern[str]] = re.compile(
    r"^    - :class:`(\w+)`$",
    re.MULTILINE,
)

_HANDLERS_DETAILS_ENTRY: Final[re.Pattern[str]] = re.compile(
    r"^\.\. autoclass:: (\w+)\(\)$",
    re.MULTILINE,
)


@pytest.fixture
def pages(monkeypatch: pytest.MonkeyPatch) -> GeneratedPages:
    # The compiler opens its templates by paths relative to the repository root.
    monkeypatch.chdir(REPOSITORY_ROOT)

    generated = GeneratedPages()
    pyrogram_api(generated)
    return generated


def test_the_decorators_page_names_every_decorator(pages: GeneratedPages) -> None:
    page = pages.pages[_DECORATORS_PAGE]

    decorators = sorted(
        name
        for name, _ in inspect.getmembers(Decorators, inspect.isfunction)
        if not name.startswith("_")
    )

    assert len(decorators) > 30
    assert sorted(_DECORATORS_INDEX_ENTRY.findall(page)) == decorators
    assert sorted(_DECORATORS_DETAILS_ENTRY.findall(page)) == decorators


def test_the_handlers_page_names_every_handler_but_the_base_class(pages: GeneratedPages) -> None:
    page = pages.pages[_HANDLERS_PAGE]

    handlers = sorted(
        name
        for name in pyrogram.handlers.__all__
        if getattr(pyrogram.handlers, name) is not pyrogram.handlers.Handler
    )

    assert len(handlers) > 30
    assert sorted(_HANDLERS_INDEX_ENTRY.findall(page)) == handlers
    assert sorted(_HANDLERS_DETAILS_ENTRY.findall(page)) == handlers
