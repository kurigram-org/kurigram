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
import os
import re
from typing import TYPE_CHECKING, BinaryIO

import aiofiles.os

import pyrogram
from pyrogram import raw, utils
from pyrogram.file_id import FileType

from .input_media import InputMedia

if TYPE_CHECKING:
    from collections.abc import Callable

    from pyrogram._typing import PathType

    from ... import enums
    from ..messages_and_media import MessageEntity


class InputMediaVideo(InputMedia):
    """A video to be sent inside an album.

    It is intended to be used with :obj:`~pyrogram.Client.send_media_group` or :obj:`~pyrogram.Client.send_paid_media`.

    Parameters:
        media (``str`` | ``os.PathLike`` | ``BinaryIO``):
            Video to send.
            Pass a file_id as string to send a video that exists on the Telegram servers or
            pass a file path as string to upload a new video that exists on your local machine or
            pass a binary file-like object with its attribute “.name” set for in-memory uploads or
            pass an HTTP URL as a string for Telegram to get a video from the Internet.

        thumb (``str``):
            Thumbnail of the video sent.
            The thumbnail should be in JPEG format and less than 200 KB in size.
            A thumbnail's width and height should not exceed 320 pixels.
            Thumbnails can't be reused and can be only uploaded as a new file.

        caption (``str``, *optional*):
            Caption of the video to be sent, 0-1024 characters.
            If not specified, the original caption is kept. Pass "" (empty string) to remove the caption.

        parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
            By default, texts are parsed using both Markdown and HTML styles.
            You can combine both syntaxes together.

        caption_entities (List of :obj:`~pyrogram.types.MessageEntity`):
            List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

        width (``int``, *optional*):
            Video width.

        height (``int``, *optional*):
            Video height.

        duration (``int``, *optional*):
            Video duration.

        file_name (``str``, *optional*):
            File name of the video sent.
            Defaults to file's path basename.

        supports_streaming (``bool``, *optional*):
            Pass True, if the uploaded video is suitable for streaming.

        has_spoiler (``bool``, *optional*):
            Pass True if the photo needs to be covered with a spoiler animation.

        no_sound (``bool``, *optional*):
            Pass True, if the uploaded video is a video message with no sound.
            Doesn't work for external links.

        video_start_timestamp (``int``, *optional*):
            Video startpoint, in seconds.

        video_cover (``str`` | ``os.PathLike`` | ``BinaryIO``, *optional*):
            Video cover.
            Pass a file_id as string to attach a photo that exists on the Telegram servers,
            pass an HTTP URL as a string for Telegram to get a photo from the Internet,
            pass a file path as string to upload a new photo that exists on your local machine, or
            pass a binary file-like object with its attribute ".name" set for in-memory uploads.

    Raises:
        FileNotFoundError: In case a local ``os.PathLike`` doesn't point to an existing file.
        MediaEmpty: In case the uploaded video has no audio and no_sound is not set to True.
    """

    def __init__(
        self,
        media: PathType | BinaryIO,
        thumb: PathType | None = None,
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        width: int = 0,
        height: int = 0,
        duration: int = 0,
        file_name: str | None = None,
        supports_streaming: bool = True,
        has_spoiler: bool | None = None,
        no_sound: bool | None = None,
        video_start_timestamp: int | None = None,
        video_cover: PathType | BinaryIO | None = None,
    ):
        super().__init__(media, caption, parse_mode, caption_entities)

        self.thumb = thumb
        self.width = width
        self.height = height
        self.duration = duration
        self.file_name = file_name
        self.supports_streaming = supports_streaming
        self.has_spoiler = has_spoiler
        self.no_sound = no_sound
        self.video_start_timestamp = video_start_timestamp
        self.video_cover = video_cover

    async def write(
        self,
        *,
        client: pyrogram.Client,
        chat_id: int | str | None = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
        ttl_seconds: int | None = None,
        **kwargs,
    ) -> raw.base.InputMedia:
        if chat_id is None:
            peer = raw.types.InputPeerSelf()
        else:
            peer = await client.resolve_peer(chat_id)

        input_video_cover = None

        if self.video_cover is not None:
            if isinstance(self.video_cover, io.BytesIO) or await aiofiles.os.path.isfile(
                self.video_cover
            ):
                uploaded_media = await client.invoke(
                    raw.functions.messages.UploadMedia(
                        peer=peer,
                        media=raw.types.InputMediaUploadedPhoto(
                            file=await client.save_file(self.video_cover)
                        ),
                    )
                )

                input_video_cover = raw.types.InputPhoto(
                    id=uploaded_media.photo.id,
                    access_hash=uploaded_media.photo.access_hash,
                    file_reference=uploaded_media.photo.file_reference,
                )
            elif isinstance(self.video_cover, os.PathLike):
                raise FileNotFoundError(f"No such file or directory: {self.video_cover}")
            # Only a `str` can name a URL or a file id; anything else was consumed or
            #  rejected above.
            elif not isinstance(self.video_cover, str):
                raise TypeError(
                    f"video_cover must be a path, URL, or file id, got: {self.video_cover!r}"
                )
            elif re.match("^https?://", self.video_cover):
                uploaded_media = await client.invoke(
                    raw.functions.messages.UploadMedia(
                        peer=peer, media=raw.types.InputMediaPhotoExternal(url=self.video_cover)
                    )
                )

                input_video_cover = raw.types.InputPhoto(
                    id=uploaded_media.photo.id,
                    access_hash=uploaded_media.photo.access_hash,
                    file_reference=uploaded_media.photo.file_reference,
                )
            else:
                input_video_cover = utils.get_input_media_from_file_id(
                    self.video_cover, FileType.PHOTO
                ).id

        if isinstance(self.media, io.BytesIO) or await aiofiles.os.path.isfile(self.media):
            uploaded_media = await client.invoke(
                raw.functions.messages.UploadMedia(
                    peer=peer,
                    media=raw.types.InputMediaUploadedDocument(
                        mime_type=client.guess_mime_type(self.media) or "video/mp4",
                        file=await client.save_file(
                            self.media, progress=progress, progress_args=progress_args
                        ),
                        spoiler=self.has_spoiler,
                        thumb=await client.save_file(self.thumb),
                        video_cover=input_video_cover,
                        video_timestamp=self.video_start_timestamp,
                        nosound_video=self.no_sound,
                        attributes=[
                            raw.types.DocumentAttributeVideo(
                                supports_streaming=self.supports_streaming,
                                duration=self.duration,
                                w=self.width,
                                h=self.height,
                            ),
                            raw.types.DocumentAttributeFilename(
                                file_name=utils.get_file_name(self.media, file_name=self.file_name),
                            ),
                        ],
                        ttl_seconds=ttl_seconds,
                    ),
                ),
            )

            return raw.types.InputMediaDocument(
                id=raw.types.InputDocument(
                    id=uploaded_media.document.id,
                    access_hash=uploaded_media.document.access_hash,
                    file_reference=uploaded_media.document.file_reference,
                ),
                spoiler=self.has_spoiler,
                ttl_seconds=ttl_seconds,
                video_cover=input_video_cover,
                video_timestamp=self.video_start_timestamp,
            )

        if isinstance(self.media, os.PathLike):
            raise FileNotFoundError(f"No such file or directory: {self.media}")

        # Only a `str` can name a URL or a file id; anything else was consumed or
        #  rejected above.
        if not isinstance(self.media, str):
            raise TypeError(f"media must be a path, URL, or file id, got: {self.media!r}")

        if re.match("^https?://", self.media):
            return raw.types.InputMediaDocumentExternal(
                url=self.media,
                spoiler=self.has_spoiler,
                ttl_seconds=ttl_seconds,
                video_cover=input_video_cover,
                video_timestamp=self.video_start_timestamp,
            )

        return utils.get_input_media_from_file_id(
            self.media,
            FileType.VIDEO,
            has_spoiler=self.has_spoiler,
            ttl_seconds=ttl_seconds,
            video_cover=input_video_cover,
            video_start_timestamp=self.video_start_timestamp,
        )
