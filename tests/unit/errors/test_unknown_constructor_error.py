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

from __future__ import annotations as _annotations

import copy
import pickle
from typing import Protocol

import pytest

from pyrogram.errors import UnknownConstructorError


class Rebuild(Protocol):
    def __call__(
        self,
        error: UnknownConstructorError,
        /,
    ) -> UnknownConstructorError: ...


@pytest.mark.parametrize(
    "rebuild",
    [
        pytest.param(lambda error: pickle.loads(pickle.dumps(error)), id="pickle"),
        pytest.param(copy.copy, id="copy"),
        pytest.param(copy.deepcopy, id="deepcopy"),
    ],
)
def test_an_unknown_constructor_error_survives_a_rebuild(
    *,
    rebuild: Rebuild,
) -> None:
    error = UnknownConstructorError(
        0x1234,
        request_ids=[1, 2],
    )
    # `add_note()` exists from Python 3.11 only and appends to this same attribute.
    #  https://docs.python.org/3/library/exceptions.html#BaseException.add_note
    error.__notes__ = ["while syncing chat 42"]

    rebuilt = rebuild(error)

    assert type(rebuilt) is UnknownConstructorError
    assert str(rebuilt) == "The server sent an unknown constructor: 0x1234"
    assert rebuilt.request_ids == [1, 2]
    assert rebuilt.__notes__ == ["while syncing chat 42"]
