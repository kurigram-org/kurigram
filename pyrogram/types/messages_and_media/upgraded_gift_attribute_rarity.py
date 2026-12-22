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

from pyrogram import raw

from ..object import Object


class UpgradedGiftAttributeRarity(Object):
    """Describes rarity of an upgraded gift attribute.

    It can be one of:
    - :obj:`~pyrogram.types.UpgradedGiftAttributeRarityPerMille`
    - :obj:`~pyrogram.types.UpgradedGiftAttributeRarityUncommon`
    - :obj:`~pyrogram.types.UpgradedGiftAttributeRarityRare`
    - :obj:`~pyrogram.types.UpgradedGiftAttributeRarityEpic`
    - :obj:`~pyrogram.types.UpgradedGiftAttributeRarityLegendary`
    """

    def __init__(self):
        super().__init__()

    @staticmethod
    def _parse(
        rarity: raw.base.StarGiftAttributeRarity,
    ) -> UpgradedGiftAttributeRarity | None:
        if isinstance(rarity, raw.types.StarGiftAttributeRarity):
            return UpgradedGiftAttributeRarityPerMille(per_mille=rarity.permille)
        elif isinstance(rarity, raw.types.StarGiftAttributeRarityUncommon):
            return UpgradedGiftAttributeRarityUncommon()
        elif isinstance(rarity, raw.types.StarGiftAttributeRarityRare):
            return UpgradedGiftAttributeRarityRare()
        elif isinstance(rarity, raw.types.StarGiftAttributeRarityEpic):
            return UpgradedGiftAttributeRarityEpic()
        elif isinstance(rarity, raw.types.StarGiftAttributeRarityLegendary):
            return UpgradedGiftAttributeRarityLegendary()


class UpgradedGiftAttributeRarityPerMille(UpgradedGiftAttributeRarity):
    """The rarity is represented as the numeric frequence of the model.

    Parameters:
        per_mille (``int``):
            The number of upgraded gifts that receive this attribute for each 1000 gifts upgraded.
            If 0, then it can be shown as "<0.1%".
    """

    def __init__(self, *, per_mille: int):
        super().__init__()

        self.per_mille = per_mille

    @staticmethod
    def _parse(
        rarity: raw.base.StarGiftAttributeRarity,
    ) -> UpgradedGiftAttributeRarityPerMille | None:
        if isinstance(rarity, raw.types.StarGiftAttributeRarity):
            return UpgradedGiftAttributeRarityPerMille(per_mille=rarity.permille)


class UpgradedGiftAttributeRarityUncommon(UpgradedGiftAttributeRarity):
    """The attribute is uncommon."""

    def __init__(self):
        super().__init__()

    @staticmethod
    def _parse(
        rarity: raw.base.StarGiftAttributeRarity,
    ) -> UpgradedGiftAttributeRarityUncommon | None:
        if isinstance(rarity, raw.types.StarGiftAttributeRarityUncommon):
            return UpgradedGiftAttributeRarityUncommon()


class UpgradedGiftAttributeRarityRare(UpgradedGiftAttributeRarity):
    """The attribute is rare."""

    def __init__(self):
        super().__init__()

    @staticmethod
    def _parse(
        rarity: raw.base.StarGiftAttributeRarity,
    ) -> UpgradedGiftAttributeRarityRare | None:
        if isinstance(rarity, raw.types.StarGiftAttributeRarityRare):
            return UpgradedGiftAttributeRarityRare()


class UpgradedGiftAttributeRarityEpic(UpgradedGiftAttributeRarity):
    """The attribute is epic."""

    def __init__(self):
        super().__init__()

    @staticmethod
    def _parse(
        rarity: raw.base.StarGiftAttributeRarity,
    ) -> UpgradedGiftAttributeRarityEpic | None:
        if isinstance(rarity, raw.types.StarGiftAttributeRarityEpic):
            return UpgradedGiftAttributeRarityEpic()


class UpgradedGiftAttributeRarityLegendary(UpgradedGiftAttributeRarity):
    """The attribute is legendary."""

    def __init__(self):
        super().__init__()

    @staticmethod
    def _parse(
        rarity: raw.base.StarGiftAttributeRarity,
    ) -> UpgradedGiftAttributeRarityLegendary | None:
        if isinstance(rarity, raw.types.StarGiftAttributeRarityLegendary):
            return UpgradedGiftAttributeRarityLegendary()
