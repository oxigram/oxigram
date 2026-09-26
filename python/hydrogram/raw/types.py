from __future__ import annotations


class _UnimplementedTL:
    def __init__(self, *args: object, **kwargs: object) -> None:
        raise NotImplementedError(
            "raw TL types are not available in oxigram yet "
            "(they live in the native core; see DESIGN.md §9)"
        )


class DocumentAttributeFilename(_UnimplementedTL):
    pass


class InputDocument(_UnimplementedTL):
    pass


class InputMediaUploadedDocument(_UnimplementedTL):
    pass


class InputStickerSetItem(_UnimplementedTL):
    pass


class InputStickerSetShortName(_UnimplementedTL):
    pass
