"""Type stubs for the compiled native core (oxigram._oxigram).

Signatures mirror the PyO3 surface in src/client.rs and src/migration.rs.
The docstring of each method documents its contract; see DESIGN.md §2.3.
"""

from typing import List, Optional

CORE_VERSION: str
SCHEMA_VERSION: int

class OxigramError(Exception):
    """Raised by native calls; ``str(e)`` is a JSON payload mapped by oxigram.errors."""

class PyClient:
    def __init__(self, api_id: int, api_hash: str, session_path: str) -> None:
        """Open the session file, start the connection pool, connect to Telegram."""
    def is_authorized(self) -> bool:
        """True if the session's auth key has a signed-in account bound."""
    def sign_in_bot(self, token: str) -> Optional[str]:
        """Sign in as a bot; returns its user JSON, or None if already signed in."""
    def start_updates(self, catch_up: bool) -> None:
        """Begin pumping updates; also processes updates received while offline."""
    def next_update(self) -> Optional[str]:
        """Block until the next update; JSON envelope, or None once stopped."""
    def get_me(self) -> str:
        """User JSON for the logged-in account."""
    def send_message(
        self,
        chat_id: int,
        text: str,
        parse_mode: str = "markdown",
        reply_to_message_id: Optional[int] = None,
        link_preview: bool = True,
    ) -> str:
        """Send a text message; parse_mode is "markdown" | "html" | "none"."""
    def edit_message_text(
        self,
        chat_id: int,
        message_id: int,
        text: str,
        parse_mode: str = "markdown",
    ) -> None:
        """Edit the text of an existing message."""
    def delete_messages(self, chat_id: int, message_ids: List[int]) -> int:
        """Delete messages; returns the number actually deleted."""
    def resolve_username(self, username: str) -> Optional[str]:
        """Resolve a username (no "@") into a chat JSON envelope."""
    def stop(self) -> None:
        """Cancel next_update, sync update state, close connections."""

def build_session(
    target: str,
    home_dc_id: int,
    auth_key: bytes,
    self_json: Optional[str],
    peers_json: str,
) -> str:
    """Write an oxigram session from Pyrogram session data; returns a JSON summary."""
