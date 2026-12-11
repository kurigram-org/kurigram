from __future__ import annotations as _annotations

from io import BytesIO

import pytest

from pyrogram import raw
from pyrogram.raw.core import TLObject


@pytest.mark.parametrize("fields", [{"token": "abc"}, {"app_sandbox": False}])
def test_code_settings_rejects_an_incomplete_flag_group(fields: dict[str, str | bool]) -> None:
    with pytest.raises(ValueError, match="^CodeSettings requires all of: token, app_sandbox$"):
        raw.types.CodeSettings(**fields).write()


@pytest.mark.parametrize(
    "token, app_sandbox, wire",
    [
        (None, None, "783d25ad00000000"),
        ("abc", False, "783d25ad0001000003616263379779bc"),
        ("", True, "783d25ad0001000000000000b5757299"),
    ],
)
def test_code_settings_preserves_valid_flag_groups(
    token: str | None,
    app_sandbox: bool | None,
    wire: str,
) -> None:
    data = raw.types.CodeSettings(
        token=token,
        app_sandbox=app_sandbox,
    ).write()
    assert data == bytes.fromhex(wire)
    restored = TLObject.read(BytesIO(data))
    assert (restored.token, restored.app_sandbox) == (token, app_sandbox)


def test_flag_only_field_requires_its_shared_payload() -> None:
    with pytest.raises(ValueError, match="^User requires all of: bot_info_version$"):
        raw.types.User(
            id=1,
            bot=True,
        ).write()

    data = raw.types.User(
        id=1,
        bot_info_version=0,
    ).write()
    restored = TLObject.read(BytesIO(data))
    assert restored.bot is True
    assert restored.bot_info_version == 0


@pytest.mark.parametrize(
    ("request_object", "message"),
    [
        # `send_poll()` passes `solution_entities=[]` for an explanation without entities.
        pytest.param(
            raw.types.InputMediaPoll(
                poll=raw.types.Poll(
                    id=1,
                    question=raw.types.TextWithEntities(
                        text="?",
                        entities=[],
                    ),
                    answers=[],
                    hash=0,
                    quiz=True,
                ),
                solution="explanation",
            ),
            "^InputMediaPoll requires all of: solution, solution_entities$",
            id="vector-payload",
        ),
        pytest.param(
            raw.functions.channels.CreateChannel(
                title="title",
                about="about",
                address="address",
            ),
            "^CreateChannel requires all of: geo_point, address$",
            id="object-payload",
        ),
    ],
)
def test_a_payload_missing_under_a_bit_its_sibling_set_is_refused(
    request_object: TLObject,
    *,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        request_object.write()
