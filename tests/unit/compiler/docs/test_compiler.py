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

import os
from typing import TYPE_CHECKING

from compiler.docs.compiler import GeneratedPages

if TYPE_CHECKING:
    from pathlib import Path


def test_save_deletes_pages_an_earlier_run_left_under_its_roots(tmp_path: Path) -> None:
    root: Path = tmp_path / "telegram"
    removed_type: Path = root / "types" / "input-passkey-credential-firebase-pnv.rst"
    removed_type.parent.mkdir(parents=True)
    removed_type.write_text("left by an earlier layer", encoding="utf-8")

    hand_written: Path = tmp_path / "api" / "decorators.rst"
    hand_written.parent.mkdir()
    hand_written.write_text("hand-written", encoding="utf-8")

    pages = GeneratedPages(roots=[root])
    with pages.open(str(root / "types" / "user.rst")) as page:
        page.write("User")

    pages.save()

    assert sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*.rst")) == [
        "api/decorators.rst",
        "telegram/types/user.rst",
    ]


def test_save_leaves_an_unchanged_page_untouched(tmp_path: Path) -> None:
    page_path: Path = tmp_path / "user.rst"
    page_path.write_text("User", encoding="utf-8")
    os.utime(page_path, ns=(0, 0))

    pages = GeneratedPages(roots=[tmp_path])
    with pages.open(str(page_path)) as page:
        page.write("User")

    pages.save()

    assert page_path.stat().st_mtime_ns == 0
