from __future__ import annotations

from .handler import Handler


class UserStatusHandler(Handler):
    """Handler for a user going online or offline; the callback gets a User
    carrying ``status``. Use via ``Client.add_handler`` or
    ``@Client.on_user_status``."""
