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

"""What the sweeps share: which files they read, and how they read a name.

The name sweeps ask the same question of a different kind of text: does this name exist.
Neither can answer it statically, because the tree is one import cycle wide and half the
names it writes are only bound under `TYPE_CHECKING`, so both resolve against the imported
package.
"""

from __future__ import annotations as _annotations

import importlib
import pathlib
from typing import TYPE_CHECKING, Any, Final

if TYPE_CHECKING:
    from collections.abc import Generator, Iterator, Sequence

REPOSITORY_ROOT: Final[pathlib.Path] = pathlib.Path(__file__).resolve().parents[2]
PACKAGE_ROOT: Final[pathlib.Path] = REPOSITORY_ROOT / "pyrogram"
_RAW_ROOT: Final[pathlib.Path] = PACKAGE_ROOT / "raw"

# What `make api` writes, and only that: `pyrogram/raw/core` sits inside `raw` and is
#  hand-written. A repair anywhere below lives until the next schema update and no longer.
#  Same list as `[tool.ruff].extend-exclude` and `[tool.ty.src].exclude` in `pyproject.toml`.
_GENERATED: Final[tuple[pathlib.Path, ...]] = (
    _RAW_ROOT / "base",
    _RAW_ROOT / "functions",
    _RAW_ROOT / "types",
    _RAW_ROOT / "all.py",
    PACKAGE_ROOT / "errors" / "exceptions",
)


# Everything a person maintains that is not the package. Nothing here is generated, and
#  nothing here ships: `[tool.hatch.build.targets.wheel]` packages `pyrogram` alone.
_TOOLING_ROOTS: Final[tuple[pathlib.Path, ...]] = (
    REPOSITORY_ROOT / "tests",
    REPOSITORY_ROOT / "compiler",
)


# Where a `#` comment lives outside the package: the tooling configuration at the repository
#  root, `.gitignore` beside it, and the workflows and issue templates under `.github`. Nothing
#  under `pyrogram/`, `tests/` or `compiler/` is one of these formats. The root is read flat on
#  purpose, since a recursive walk from there descends into `.venv` and into every ignored
#  directory.
_CONFIGURATION_GLOBS: Final[tuple[str, ...]] = ("*.toml", "*.yml", "*.yaml")


def source_of(path: pathlib.Path) -> str:
    """Read a file of the tree as text, always as UTF-8.

    Every sweep reads the sources itself, and `read_text()` with no argument takes the
    encoding from the locale of the process: on Windows that is `cp1251`, and the first
    byte outside ASCII ends the read. The tree is written in UTF-8 whatever the machine,
    so the encoding is named here once rather than repeated at every call.
    """
    return path.read_text(encoding="utf-8")


def is_generated(path: pathlib.Path) -> bool:
    return path in _GENERATED or any(tree in path.parents for tree in _GENERATED)


def hand_written_files() -> Iterator[pathlib.Path]:
    """Every module of the package a person wrote and a person can repair."""
    for path in sorted(PACKAGE_ROOT.rglob("*.py")):
        if not is_generated(path):
            yield path


def generated_files() -> Generator[pathlib.Path]:
    """Every module `make api` writes, so nothing until it has run."""
    for root in _GENERATED:
        if root.is_dir():
            yield from sorted(root.rglob("*.py"))
        elif root.is_file():
            yield root


def tooling_files() -> Iterator[pathlib.Path]:
    """Every module beside the package: the suite and the code generators."""
    for root in _TOOLING_ROOTS:
        yield from sorted(root.rglob("*.py"))


def configuration_files() -> Iterator[pathlib.Path]:
    """Every file beside the package that is not Python and whose comments open with `#`."""
    found: set[pathlib.Path] = {REPOSITORY_ROOT / "Makefile", REPOSITORY_ROOT / ".gitignore"}

    for pattern in _CONFIGURATION_GLOBS:
        found.update(REPOSITORY_ROOT.glob(pattern))
        found.update((REPOSITORY_ROOT / ".github").rglob(pattern))

    yield from sorted(path for path in found if path.is_file())


def attribute_chain(
    root: Any,
    *,
    names: Sequence[str],
) -> bool:
    """Walk `names` from `root` with `getattr`, answering whether every step exists."""
    resolved = root

    for name in names:
        if not hasattr(resolved, name):
            return False

        resolved = getattr(resolved, name)

    return True


def resolves(target: str) -> bool:
    """Import the longest prefix of `target`, then walk the rest of it with `getattr`."""
    parts = target.split(".")

    for cut in range(len(parts), 0, -1):
        try:
            resolved = importlib.import_module(".".join(parts[:cut]))
        except ImportError:
            continue

        return attribute_chain(resolved, names=parts[cut:])

    return False
