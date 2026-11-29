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

from typing import NoReturn

import pyrogram


class Update:
    """Mixin that controls how an incoming update is passed to handler groups.

    Call ``stop_propagation()`` to stop dispatching the update to any remaining
    handlers, or ``continue_propagation()`` to let the next matching handler in the
    current group process it.
    See :doc:`/topics/more-on-updates` for examples.
    """

    def stop_propagation(self) -> NoReturn:
        raise pyrogram.StopPropagation

    def continue_propagation(self) -> NoReturn:
        raise pyrogram.ContinuePropagation
