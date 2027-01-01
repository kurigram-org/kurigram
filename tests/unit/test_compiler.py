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

"""Namespaced base types are grouped under their return type's namespace.

`agentModel ... = agent.Model` has an empty constructor namespace and a `typespace` of
`agent`. Grouping it by the constructor namespace writes a root `from .model import Model`
for a module that only exists under `base/agent/`, and `import pyrogram` fails on it.
"""

from __future__ import annotations as _annotations

from pathlib import Path

import pytest

from compiler.api import compiler

_REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def generated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(compiler, "HOME_PATH", _REPOSITORY_ROOT / "compiler" / "api")
    monkeypatch.setattr(compiler, "NOTICE_PATH", _REPOSITORY_ROOT / "NOTICE")
    monkeypatch.setattr(compiler, "DESTINATION_PATH", tmp_path)
    monkeypatch.setattr(compiler, "types_to_constructors", {})
    monkeypatch.setattr(compiler, "types_to_functions", {})
    monkeypatch.setattr(compiler, "constructors_to_functions", {})
    monkeypatch.setattr(compiler, "namespaces_to_types", {})
    monkeypatch.setattr(compiler, "namespaces_to_constructors", {})
    monkeypatch.setattr(compiler, "namespaces_to_functions", {})

    compiler.start(format=False)

    return tmp_path / "base"


def test_namespaced_base_types_live_under_their_typespace(generated: Path) -> None:
    assert (generated / "agent" / "model.py").is_file()
    assert (generated / "agent" / "provider.py").is_file()

    agent_init = (generated / "agent" / "__init__.py").read_text(encoding="utf-8")
    assert "from .model import Model" in agent_init
    assert "from .provider import Provider" in agent_init


def test_root_base_init_does_not_import_namespaced_types(generated: Path) -> None:
    root_init = (generated / "__init__.py").read_text(encoding="utf-8")

    assert "from .model import Model" not in root_init
    assert "from .provider import Provider" not in root_init
    assert "from . import " in root_init
    assert "agent" in root_init.split("from . import ", 1)[1]
