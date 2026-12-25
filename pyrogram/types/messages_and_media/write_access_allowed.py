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

import pyrogram
from pyrogram import raw, types

from ..object import Object


class WriteAccessAllowed(Object):
    """This object represents a service message about a user allowing a bot to write messages after adding it to the attachment menu, launching a Web App from a link, or accepting an explicit request from a Web App sent by the method `requestWriteAccess <https://core.telegram.org/bots/webapps#initializing-mini-apps>`__, or about a user being invited to the private chat with the bot by the owner of the bot.

    Parameters:
        from_request (``bool``, *optional*):
            True, if the access was granted after the user accepted an explicit request from a Web App sent by the method `requestWriteAccess <https://core.telegram.org/bots/webapps#initializing-mini-apps>`__

        web_app_name (``str``, *optional*):
            Name of the Web App, if the access was granted when the Web App was launched from a link

        from_attachment_menu (``bool``, *optional*):
            True, if the access was granted when the bot was added to the attachment or side menu

        inviter (:obj:`~pyrogram.types.User`, *optional*):
            The owner of the bot, if the access was granted when the owner invited the user to the private chat with the bot.
            Bot owners can invite up to 10 users at once by pressing the link ``https://t.me/botinvite/<bot_username>``.

    """

    def __init__(
        self,
        *,
        from_request: bool | None = None,
        web_app_name: str | None = None,
        from_attachment_menu: bool | None = None,
        inviter: types.User | None = None,
    ):
        super().__init__()

        self.from_request = from_request
        self.web_app_name = web_app_name
        self.from_attachment_menu = from_attachment_menu
        self.inviter = inviter

    @staticmethod
    async def _parse(
        client: pyrogram.Client,
        action: raw.types.MessageActionBotAllowed | raw.types.MessageActionBotInvite,
        users: dict[int, raw.base.User],
    ) -> WriteAccessAllowed:
        if isinstance(action, raw.types.MessageActionBotInvite):
            return WriteAccessAllowed(
                inviter=await types.User._parse(client, users.get(action.inviter_id)),
            )

        return WriteAccessAllowed(
            from_request=getattr(action, "from_request", None),
            web_app_name=getattr(getattr(action, "app", None), "short_name", None),
            from_attachment_menu=getattr(action, "attach_menu", None),
        )
