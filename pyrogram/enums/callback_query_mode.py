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

from enum import auto

from .auto_name import AutoName


class CallbackQueryMode(AutoName):
    """Mode in which the bot receives callback queries from buttons in messages sent by the bot, used in :meth:`~pyrogram.Client.set_my_settings`."""

    # The server spells the default mode as an empty string.
    #  https://github.com/tdlib/td/blob/efc8bd090f5e26358dab9019714202c79ce5723e/td/telegram/BotInfoManager.cpp#L1061-L1062
    DEFAULT = ""
    "The field ``message`` of :obj:`~pyrogram.types.CallbackQuery` is always used and contains an inaccessible message if the message is inaccessible to the bot"

    AUTO = auto()
    "The field ``inline_message_id`` of :obj:`~pyrogram.types.CallbackQuery` is used instead of the field ``message`` if the message is inaccessible to the bot; the field ``message`` can still contain an inaccessible message if the message has just been deleted"

    INLINE = auto()
    "The field ``inline_message_id`` of :obj:`~pyrogram.types.CallbackQuery` is always used instead of the field ``message``"
