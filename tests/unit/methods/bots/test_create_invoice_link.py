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

import io
from typing import TYPE_CHECKING

import pytest

from pyrogram import raw, types
from pyrogram.raw.core import TLObject

if TYPE_CHECKING:
    from pyrogram import Client

    from ..conftest import Capture


@pytest.mark.parametrize(
    ("max_tip_amount", "suggested_tip_amounts", "expected_maximum", "expected_tips"),
    [
        # `invoice` puts both on `flags.8`, so one without the other left a request the
        #  server misread; tips alone must keep the tips and send the documented 0.
        pytest.param(None, [100], 0, [100], id="tips-only"),
        pytest.param(500, [100], 500, [100], id="both"),
        pytest.param(500, None, 500, [], id="maximum-only"),
        pytest.param(None, None, None, None, id="neither"),
    ],
)
async def test_the_tip_maximum_is_written_whenever_tips_are(
    client: Client,
    capture: Capture,
    *,
    max_tip_amount: int | None,
    suggested_tip_amounts: list[int] | None,
    expected_maximum: int | None,
    expected_tips: list[int] | None,
) -> None:
    request = await capture(
        client.create_invoice_link(
            title="title",
            description="description",
            payload="payload",
            currency="USD",
            prices=[
                types.LabeledPrice(
                    label="item",
                    amount=100,
                )
            ],
            max_tip_amount=max_tip_amount,
            suggested_tip_amounts=suggested_tip_amounts,
        )
    )

    assert isinstance(request, raw.functions.payments.ExportInvoice)
    written = TLObject.read(io.BytesIO(request.write()))

    assert (
        written.invoice_media.invoice.max_tip_amount,
        written.invoice_media.invoice.suggested_tip_amounts,
    ) == (expected_maximum, expected_tips)
