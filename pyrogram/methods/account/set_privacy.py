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
from pyrogram import raw, types, enums, utils


class SetPrivacy:
    async def set_privacy(
        self: pyrogram.Client,
        key: enums.PrivacyKey,
        rules: list[
            types.InputPrivacyRuleAllowAll
            | types.InputPrivacyRuleAllowBots
            | types.InputPrivacyRuleAllowChats
            | types.InputPrivacyRuleAllowCloseFriends
            | types.InputPrivacyRuleAllowContacts
            | types.InputPrivacyRuleAllowPremium
            | types.InputPrivacyRuleAllowUsers
            | types.InputPrivacyRuleDisallowAll
            | types.InputPrivacyRuleDisallowBots
            | types.InputPrivacyRuleDisallowChats
            | types.InputPrivacyRuleDisallowContacts
            | types.InputPrivacyRuleDisallowUsers
        ],
    ) -> list[types.PrivacyRule]:
        """Set account privacy rules.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            key (:obj:`~pyrogram.enums.PrivacyKey`):
                Privacy key.

            rules (Iterable of :obj:`~pyrogram.types.InputPrivacyRule`):
                List of privacy rules.

        Returns:
            List of :obj:`~pyrogram.types.PrivacyRule`: On success, the list of privacy rules is returned.

        Example:
            .. code-block:: python

                from pyrogram import enums, types

                # Prevent everyone from seeing your phone number
                await app.set_privacy(enums.PrivacyKey.PHONE_NUMBER, [types.InputPrivacyRuleDisallowAll()])
        """
        r = await self.invoke(
            raw.functions.account.SetPrivacy(
                key=key.value(), rules=[await rule.write(self) for rule in rules]
            )
        )

        users = utils.users_by_id(r.users)
        chats = utils.chats_by_id(r.chats)

        return types.List(
            [await types.PrivacyRule._parse(self, rule, users, chats) for rule in r.rules]
        )
