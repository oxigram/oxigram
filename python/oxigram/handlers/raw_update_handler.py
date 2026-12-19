from __future__ import annotations

from .handler import Handler


class RawUpdateHandler(Handler):
    """Handler that receives every update as raw TL.

    The callback is invoked as ``callback(client, update, users, chats)``:
    the ``raw.types.Update*`` object, and the users and chats it arrived
    with as dicts keyed by their bare ids.
    """
