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

from pathlib import Path
from typing import Final

import pytest

_TESTS_DIR: Final[Path] = Path(__file__).parent

# The marker comes from the directory a test file lives in, not from a decorator
#  on each test - a path cannot be forgotten the way a decorator can. These three are
#  the whole tree, and collection refuses anything outside them: `make test-unit` runs
#  `-m 'not integration'`, so a test that never reaches this mapping collects unmarked
#  and runs there whatever it opens. The environment `.env.test` carries is loaded by
#  the runner (see `Makefile`), not from here: a test process that reads files of its
#  own has two config sources.
_LAYER_MARKERS: Final[dict[str, str]] = {
    "unit": "unit",
    "guards": "guard",
    "integrations": "integration",
}


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        relative = Path(item.fspath).relative_to(_TESTS_DIR)
        layer = _LAYER_MARKERS.get(relative.parts[0])

        if layer is None:
            layers = ", ".join("tests/" + name for name in sorted(_LAYER_MARKERS))
            raise pytest.UsageError(
                f"{relative} is outside {layers} - every test lives in one of them."
            )

        item.add_marker(getattr(pytest.mark, layer))
