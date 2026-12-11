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

import pyrogram
from pyrogram import enums, raw, types, utils

from ..object import Object
from ..update import Update

if TYPE_CHECKING:
    from datetime import datetime


class Poll(Object, Update):
    """A Poll.

    Parameters:
        id (``str``):
            Unique poll identifier.

        question (:obj:`~pyrogram.types.FormattedText`, *optional*):
            Poll question, 1-300 characters.

        options (List of :obj:`~pyrogram.types.PollOption`):
            List of poll options.

        total_voter_count (``int``, *optional*):
            Total number of users that voted in the poll.

        is_closed (``bool``):
            True, if the poll is closed.

        is_anonymous (``bool``, *optional*):
            True, if the poll is anonymous.

        type (:obj:`~pyrogram.enums.PollType`, *optional*):
            Poll type.

        allows_multiple_answers (``bool``, *optional*):
            True, if the poll allows multiple answers.

        allows_revoting (``bool``, *optional*):
            True, if the poll allows to change the chosen answer options.

        members_only (``bool``, *optional*):
            True, if only the users that are members of the chat for more than a day will be able to vote.

        country_codes (List of ``str``, *optional*):
            The list of two-letter ISO 3166-1 alpha-2 codes of countries, users from which will be able to vote.
            If None, then all users can participate in the poll.

        chosen_option_ids (List of ``int``, *optional*):
            Array of 0-based index of the chosen option), None in case of no vote yet.

        correct_option_ids (List of ``int``, *optional*):
            Array of 0-based identifiers of the correct answer options.
            Available only for polls in quiz mode which are closed or were sent (not forwarded) by the bot or to the private chat with the bot.

        explanation (:obj:`pyrogram.types.FormattedText`, *optional*):
            Text that is shown when a user chooses an incorrect answer or taps on the lamp icon in a quiz-style poll,
            0-200 characters.

        explanation_media (:obj:`~pyrogram.types.MessageContent`, *optional*):
            Media that is shown when the user chooses an incorrect answer or taps on the lamp icon.
            May be None if none or the poll is unanswered yet.

        open_period (``int``, *optional*):
            Amount of time in seconds the poll will be active after creation.

        close_date (:py:obj:`~datetime.datetime`, *optional*):
            Point in time when the poll will be automatically closed.

        description (:obj:`~pyrogram.types.FormattedText`, *optional*):
            Description of the poll.
            Only for polls inside the :obj:`~pyrogram.types.Message` object.

        description_media (:obj:`~pyrogram.types.MessageContent`, *optional*):
            Media attached to the poll.
            Only for polls inside the :obj:`~pyrogram.types.Message` object.

        voter (:obj:`~pyrogram.types.User`, *optional*):
            The user that voted in the poll.
    """

    def __init__(
        self,
        *,
        client: pyrogram.Client | None = None,
        id: str,
        question: types.FormattedText | None = None,
        options: list[types.PollOption],
        total_voter_count: int | None = None,
        is_closed: bool,
        is_anonymous: bool | None = None,
        type: enums.PollType | None = None,
        allows_multiple_answers: bool | None = None,
        allows_revoting: bool | None = None,
        members_only: bool | None = None,
        country_codes: list[str] | None = None,
        chosen_option_ids: list[int] | None = None,
        correct_option_ids: list[int] | None = None,
        explanation: types.FormattedText | None = None,
        explanation_media: types.MessageContent | None = None,
        open_period: int | None = None,
        close_date: datetime | None = None,
        description: types.FormattedText | None = None,
        description_media: types.MessageContent | None = None,
        voter: types.User | None = None,
    ):
        super().__init__(client)

        self.id = id
        self.question = question
        self.options = options
        self.total_voter_count = total_voter_count
        self.is_closed = is_closed
        self.is_anonymous = is_anonymous
        self.type = type
        self.allows_multiple_answers = allows_multiple_answers
        self.allows_revoting = allows_revoting
        self.members_only = members_only
        self.country_codes = country_codes
        self.chosen_option_ids = chosen_option_ids
        self.correct_option_ids = correct_option_ids
        self.explanation = explanation
        self.explanation_media = explanation_media
        self.open_period = open_period
        self.close_date = close_date
        self.description = description
        self.description_media = description_media
        self.voter = voter

    @staticmethod
    async def _parse(
        client,
        media_poll: raw.types.MessageMediaPoll | raw.types.UpdateMessagePoll,
        description: types.FormattedText | None = None,
        users: dict[int, raw.types.User] | None = None,
        chats: dict[int, raw.types.Chat] | None = None,
    ) -> Poll:
        users = users or {}
        chats = chats or {}

        poll: raw.types.Poll = media_poll.poll
        poll_results: raw.types.PollResults = media_poll.results
        results: list[raw.types.PollAnswerVoters] = poll_results.results

        chosen_option_ids = []
        correct_option_ids = []
        options = []

        vote_percentages = Poll.get_vote_percentage(
            [(results[i].voters if results else 0) for i in range(len(poll.answers))],
            media_poll.results.total_voters or 0,
        )

        for i, answer in enumerate(poll.answers):
            voter_count = 0

            result = None

            if results:
                result = results[i]
                voter_count = result.voters

                if result.chosen:
                    chosen_option_ids.append(i)

                if result.correct:
                    correct_option_ids.append(i)

            # User, chat and channel ids overlap, so the peer type picks the map to look in.
            #  https://core.telegram.org/api/peers
            raw_added_by = (
                types.Chat._find_peer_chat(
                    answer.added_by,
                    users=users,
                    chats=chats,
                )
                if answer.added_by is not None
                else None
            )

            options.append(
                types.PollOption(
                    persistent_id=answer.option.decode(),
                    text=await types.FormattedText._parse(client, answer.text),
                    media=await types.MessageContent._parse(
                        client, answer.media, users=users, chats=chats
                    )
                    if answer.media
                    else None,
                    voter_count=voter_count,
                    vote_percentage=vote_percentages[i],
                    recent_voters=types.List(
                        [
                            await types.Chat._parse_chat(client, raw_voter)
                            if raw_voter is not None
                            else None
                            for raw_voter in (
                                types.Chat._find_peer_chat(
                                    voter_peer,
                                    users=users,
                                    chats=chats,
                                )
                                for voter_peer in result.recent_voters
                            )
                        ]
                    )
                    if result and result.recent_voters
                    else None,
                    added_by_user=await types.User._parse(client, raw_added_by)
                    if isinstance(raw_added_by, raw.base.User)
                    else None,
                    added_by_chat=await types.Chat._parse_chat(client, raw_added_by)
                    if isinstance(raw_added_by, raw.base.Chat)
                    else None,
                    addition_date=utils.datetime_to_timestamp(getattr(answer, "date", None)),
                    client=client,
                )
            )

        return Poll(
            id=str(poll.id),
            question=await types.FormattedText._parse(client, poll.question),
            options=options,
            total_voter_count=media_poll.results.total_voters,
            is_closed=poll.closed,
            is_anonymous=not poll.public_voters,
            type=enums.PollType.QUIZ if poll.quiz else enums.PollType.REGULAR,
            allows_multiple_answers=poll.multiple_choice,
            allows_revoting=not poll.revoting_disabled,
            members_only=poll.subscribers_only,
            country_codes=poll.countries_iso2 or None,
            chosen_option_ids=chosen_option_ids or None,
            correct_option_ids=correct_option_ids or None,
            explanation=await types.FormattedText._parse(
                client,
                raw.types.TextWithEntities(
                    text=poll_results.solution, entities=poll_results.solution_entities or []
                ),
            )
            if poll_results.solution
            else None,
            explanation_media=await types.MessageContent._parse(
                client,
                poll_results.solution_media,
                users=users,
                chats=chats,
            )
            if poll_results.solution_media
            else None,
            open_period=poll.close_period,
            close_date=utils.timestamp_to_datetime(poll.close_date),
            description=description,
            description_media=await types.MessageContent._parse(
                client,
                media_poll.attached_media,
                users=users,
                chats=chats,
            )
            if getattr(media_poll, "attached_media", None)
            else None,
            client=client,
        )

    @staticmethod
    async def _parse_update(
        client,
        update: raw.types.UpdateMessagePoll | raw.types.UpdateMessagePollVote,
        users: dict[int, raw.types.User] | None = None,
        chats: dict[int, raw.types.Chat] | None = None,
    ) -> Poll:
        users = users or {}
        chats = chats or {}

        if isinstance(update, raw.types.UpdateMessagePoll):
            if update.poll is not None:
                return await Poll._parse(client, update, users=users, chats=chats)

            results = update.results.results or []
            chosen_option_ids = []
            correct_option_ids = []
            options = []

            for i, result in enumerate(results):
                if result.chosen:
                    chosen_option_ids.append(i)

                if result.correct:
                    correct_option_ids.append(i)

                options.append(
                    types.PollOption(
                        persistent_id=result.option.decode(),
                        voter_count=result.voters,
                        client=client,
                    )
                )

            return Poll(
                id=str(update.poll_id),
                options=options,
                total_voter_count=update.results.total_voters,
                is_closed=False,
                chosen_option_ids=chosen_option_ids or None,
                correct_option_ids=correct_option_ids or None,
                client=client,
            )

        if isinstance(update, raw.types.UpdateMessagePollVote):
            raw_voter = users.get(update.peer.user_id)

            return Poll(
                id=str(update.poll_id),
                options=[
                    types.PollOption(persistent_id=option.decode(), client=client)
                    for option in update.options
                ],
                is_closed=False,
                voter=await types.User._parse(client, raw_voter) if raw_voter is not None else None,
                client=client,
            )

    @staticmethod
    def get_vote_percentage(voter_counts: list[int], total_voter_count: int) -> list[int]:
        total = sum(voter_counts)

        total_voter_count = min(total_voter_count, total)

        result = [0] * len(voter_counts)

        if total_voter_count == 0:
            return result

        if total_voter_count != total:
            for i, vc in enumerate(voter_counts):
                result[i] = (vc * 200 + total_voter_count) // total_voter_count // 2
            return result

        percent_sum = 0
        gap = [0] * len(voter_counts)
        for i, vc in enumerate(voter_counts):
            multiplied = vc * 100
            result[i] = multiplied // total_voter_count
            gap[i] = (result[i] + 1) * total_voter_count - multiplied
            percent_sum += result[i]

        if percent_sum == 100:
            return result

        options: dict[int, dict] = {}
        for i, vc in enumerate(voter_counts):
            key = vc + 1
            if key not in options:
                options[key] = {"pos": i, "count": 0}
            options[key]["count"] += 1

        sorted_options = []
        for opt in options.values():
            pos = opt["pos"]
            vc = voter_counts[pos]
            g = gap[pos]

            if g > total_voter_count / 2:
                continue
            if total_voter_count % 2 == 0 and g == total_voter_count // 2 and result[pos] >= 50:
                continue
            sorted_options.append(opt)

        sorted_options.sort(key=lambda o: (gap[o["pos"]], -o["count"], o["pos"]))

        left_percent = 100 - percent_sum
        for opt in sorted_options:
            if opt["count"] <= left_percent:
                left_percent -= opt["count"]
                pos = opt["pos"]
                target_vc = voter_counts[pos]
                for i, vc in enumerate(voter_counts):
                    if vc == target_vc:
                        result[i] += 1
                if left_percent == 0:
                    break

        return result
