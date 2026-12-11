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

from .get_newsfeed import GetNewsfeed
from .read_newsfeed import ReadNewsfeed
from .get_recommended_newsfeed import GetRecommendedNewsfeed
from .search_recommended_newsfeed import SearchRecommendedNewsfeed
from .get_newsfeed_interest_categories import GetNewsfeedInterestCategories
from .set_newsfeed_interest_categories import SetNewsfeedInterestCategories
from .set_newsfeed_message_interest import SetNewsfeedMessageInterest
from .get_newsfeed_sponsored_messages import GetNewsfeedSponsoredMessages
from .view_newsfeed_sponsored_message import ViewNewsfeedSponsoredMessage
from .click_newsfeed_sponsored_message import ClickNewsfeedSponsoredMessage
from .report_newsfeed_sponsored_message import ReportNewsfeedSponsoredMessage


class Newsfeed(
    GetNewsfeed,
    ReadNewsfeed,
    GetRecommendedNewsfeed,
    SearchRecommendedNewsfeed,
    GetNewsfeedInterestCategories,
    SetNewsfeedInterestCategories,
    SetNewsfeedMessageInterest,
    GetNewsfeedSponsoredMessages,
    ViewNewsfeedSponsoredMessage,
    ClickNewsfeedSponsoredMessage,
    ReportNewsfeedSponsoredMessage,
):
    pass
