"""Raw TL namespace (stub).

oxigram's native core owns the raw TL layer, so raw functions are not
exposed to Python yet (roadmap: re-export grammers' TL, see DESIGN.md §9).
The module layout exists so imports resolve; constructing any request
raises :class:`NotImplementedError`.
"""

from . import all  # noqa: F401
