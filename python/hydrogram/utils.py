"""Drop-in shim: oxigram's helpers under ``hydrogram.utils``."""

from __future__ import annotations

from oxigram.client.base import ainput
from oxigram.utils import (
    MAX_CHANNEL_ID,
    MAX_USER_ID,
    MAX_USER_ID_OLD,
    MIN_CHANNEL_ID,
    MIN_CHAT_ID,
    btoi,
    compute_password_check,
    compute_password_hash,
    datetime_to_timestamp,
    get_channel_id,
    get_peer_id,
    get_peer_type,
    get_raw_peer_id,
    itob,
    pack_inline_message_id,
    sha256,
    timestamp_to_datetime,
    unpack_inline_message_id,
    xor,
    zero_datetime,
)

__all__ = [
    "MAX_CHANNEL_ID",
    "MAX_USER_ID",
    "MAX_USER_ID_OLD",
    "MIN_CHANNEL_ID",
    "MIN_CHAT_ID",
    "ainput",
    "btoi",
    "compute_password_check",
    "compute_password_hash",
    "datetime_to_timestamp",
    "get_channel_id",
    "get_peer_id",
    "get_peer_type",
    "get_raw_peer_id",
    "itob",
    "pack_inline_message_id",
    "sha256",
    "timestamp_to_datetime",
    "unpack_inline_message_id",
    "xor",
    "zero_datetime",
]
