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

from typing import TYPE_CHECKING

from pyrogram import raw

from .inline_query_result import InlineQueryResult

if TYPE_CHECKING:
    import pyrogram
    from pyrogram import types


class InlineQueryResultGame(InlineQueryResult):
    """An inline result for a Telegram game.

    Parameters:
        game_short_name (``str``):
            Short name of the game.

        id (``str``, *optional*):
            Unique result identifier, 1-64 bytes. Defaults to a randomly generated UUID4.

        reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup`, *optional*):
            Inline keyboard attached to the game. Its first button must launch the game.
    """

    def __init__(
        self,
        game_short_name: str,
        id: str | None = None,
        reply_markup: types.InlineKeyboardMarkup | None = None,
    ):
        super().__init__("game", id, None, reply_markup)
        self.game_short_name = game_short_name

    async def write(self, client: pyrogram.Client):
        return raw.types.InputBotInlineResultGame(
            id=self.id,
            short_name=self.game_short_name,
            send_message=raw.types.InputBotInlineMessageGame(
                reply_markup=await self.reply_markup.write(client) if self.reply_markup else None
            ),
        )
