from collections.abc import Sequence
from typing import Final, final
CORE_VERSION: Final[str]
SCHEMA_VERSION: Final[int]

@final
class OxigramError(Exception):
    def __new__(cls, /, payload: str) -> OxigramError: ...
    def __str__(self, /) -> str: ...
    @property
    def payload(self, /) -> str:
        """
        JSON payload; `str(e)` (what the Python layer parses) returns it.
        """

@final
class PyClient:
    def __new__(cls, /, api_id: int, api_hash: str, session_path: str) -> PyClient:
        """
        Open the session file, start the connection pool and connect to Telegram.
        """
    def delete_messages(self, /, chat_id: int, message_ids: Sequence[int]) -> int:
        """
        Delete messages; returns the number actually deleted.
        """
    def edit_message_text(self, /, chat_id: int, message_id: int, text: str, parse_mode: str = "markdown") -> None:
        """
        Edit the text of an existing message.
        """
    def get_me(self, /) -> str:
        """
        User JSON for the logged-in account.
        """
    def is_authorized(self, /) -> bool:
        """
        True if the session's auth key has a signed-in account bound.
        """
    def next_update(self, /) -> str |None:
        """
        Block until the next update arrives.
        Returns its JSON envelope, or None once `stop()` has been called.
        """
    def resolve_username(self, /, username: str) -> str |None:
        """
        Resolve a @username (without the @) into a chat JSON, caching its ref.
        """
    def send_message(self, /, chat_id: int, text: str, parse_mode: str = "markdown", reply_to_message_id: int |None = None, link_preview: bool = True) -> str:
        """
        Send a text message; `parse_mode` is "markdown" | "html" | "none".
        """
    def sign_in_bot(self, /, token: str) -> str |None:
        """
        Sign in as a bot. Returns the bot user JSON, or None if already signed in.
        """
    def start_updates(self, /, catch_up: bool) -> None:
        """
        Begin pumping updates. `catch_up` also processes updates received while offline.
        """
    def stop(self, /) -> None:
        """
        Cancel any in-flight `next_update`, sync update state, close connections.
        """

def build_session(target: str, home_dc_id: int, auth_key: "bytes", self_json: str |None, peers_json: str) -> str:
    """
    Build an oxigram (grammers `SqliteSession`) from Pyrogram session data.
    
    Arguments:
    * `target`     – path of the session file to create (must not exist)
    * `home_dc_id` – Telegram datacenter the auth key belongs to
    * `auth_key`   – 256-byte permanent MTProto auth key
    * `self_json`  – `{"id", "is_bot", "access_hash"}` for the logged-in account
    * `peers_json` – JSON array of `{"id", "access_hash", "type"}` peers,
                      with `id` in Pyrogram's marked (Bot API) form and `type`
                      one of user/bot/group/supergroup/channel
    
    Returns a JSON summary.
    """

def parse_command(text: str, prefixes: Sequence[str], commands: Sequence[str], username: str, case_sensitive: bool) -> tuple[str, list[str]] |None:
    """
    Parse a Pyrogram command out of `text` (DESIGN.md §4.2).
    
    Mirrors `filters.command` exactly: `prefixes` and `commands` are tried in
    the given order; a command matches when the text starts with the prefix,
    then the command, then the bot `username` — with or without its `@`, or
    nothing — followed by whitespace or the end of the text. Arguments are
    then split honoring Pyrogram's quoting rules (quoted runs, escaped quotes
    and `\"` / `\'` unescaping).
    
    Returns `(command, args)` on a match — the *registered* command as
    iterated, not as typed — or `None` when nothing matches.
    """
