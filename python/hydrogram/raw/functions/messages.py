from __future__ import annotations


class _UnimplementedTL:
    def __init__(self, *args: object, **kwargs: object) -> None:
        raise NotImplementedError(
            "raw TL functions are not available in oxigram yet "
            "(they live in the native core; see DESIGN.md §9)"
        )


class GetStickerSet(_UnimplementedTL):
    pass


class SendMedia(_UnimplementedTL):
    pass
