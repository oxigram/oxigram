"""Telegram Passport, past Pyrogram 2.0.106: the data a user shares with the
bot (`PassportData` and its parts) and the errors the bot reports back about
it (the ``PassportElementError*`` classes, for
:meth:`~oxigram.Client.set_passport_data_errors`).

The data arrives encrypted, as the Bot API gives it: decrypt it with the
bot's private key (see Telegram's Passport docs). Bytes are standard base64
strings throughout, as in the Bot API.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any, ClassVar

from ..utils import timestamp_to_datetime
from .object import Object

if TYPE_CHECKING:
    from ..client import Client


class PassportFile(Object):
    """A file of a Telegram Passport element, such as a scan of a document.

    The file is encrypted: download it with :meth:`Client.download_media`,
    then decrypt it with the file's credentials. New in oxigram, past
    Pyrogram 2.0.106.

    Attributes:
        file_id (str): An id for the file, to download it. It can't be used
            to send the file.
        file_unique_id (str): An id that stays the same for this file across
            accounts and over time, to tell files apart. It can't be used to
            download or send the file.
        file_size (int): The size of the file, in bytes.
        file_date (datetime): When the file was uploaded, in local time.
    """

    def __init__(
        self,
        *,
        file_id: str,
        file_unique_id: str,
        file_size: int,
        file_date: datetime | None,
    ) -> None:
        self.file_id = file_id
        self.file_unique_id = file_unique_id
        self.file_size = file_size
        self.file_date = file_date

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> PassportFile | None:
        if not data:
            return None
        return cls(
            file_id=data["file_id"],
            file_unique_id=data["file_unique_id"],
            file_size=data.get("file_size") or 0,
            file_date=timestamp_to_datetime(data.get("file_date")),
        )


def _files(items: list[dict[str, Any] | None] | None) -> list[PassportFile] | None:
    if items is None:
        return None
    return [f for f in map(PassportFile._from_dict, items) if f is not None]


class EncryptedPassportElement(Object):
    """One element of the Telegram Passport data a user shared, such as their
    passport, address or phone number.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): The element's type: ``"personal_details"``,
            ``"passport"``, ``"driver_license"``, ``"identity_card"``,
            ``"internal_passport"``, ``"address"``, ``"utility_bill"``,
            ``"bank_statement"``, ``"rental_agreement"``,
            ``"passport_registration"``, ``"temporary_registration"``,
            ``"phone_number"`` or ``"email"``.
        hash (str): The element's hash, in base64, for a
            :class:`PassportElementErrorUnspecified`.
        data (str): The element's encrypted data, in base64, for
            ``"personal_details"``, ``"passport"``, ``"driver_license"``,
            ``"identity_card"``, ``"internal_passport"`` and ``"address"``.
            ``None`` for the other types.
        phone_number (str): The user's verified phone number, for
            ``"phone_number"``. ``None`` for the other types.
        email (str): The user's verified email address, for ``"email"``.
            ``None`` for the other types.
        files (list[PassportFile]): The scans of the documents, for
            ``"utility_bill"``, ``"bank_statement"``, ``"rental_agreement"``,
            ``"passport_registration"`` and ``"temporary_registration"``.
            ``None`` for the other types.
        front_side (PassportFile): The front side of the document, for
            ``"passport"``, ``"driver_license"``, ``"identity_card"`` and
            ``"internal_passport"``. ``None`` otherwise.
        reverse_side (PassportFile): The reverse side of the document, for
            ``"driver_license"`` and ``"identity_card"``. ``None`` otherwise.
        selfie (PassportFile): A selfie of the user holding the document,
            when the bot asked for one. ``None`` otherwise.
        translation (list[PassportFile]): The translations of the document,
            when the bot asked for them. ``None`` otherwise.
    """

    def __init__(
        self,
        *,
        type: str,
        hash: str,
        data: str | None = None,
        phone_number: str | None = None,
        email: str | None = None,
        files: list[PassportFile] | None = None,
        front_side: PassportFile | None = None,
        reverse_side: PassportFile | None = None,
        selfie: PassportFile | None = None,
        translation: list[PassportFile] | None = None,
    ) -> None:
        self.type = type
        self.hash = hash
        self.data = data
        self.phone_number = phone_number
        self.email = email
        self.files = files
        self.front_side = front_side
        self.reverse_side = reverse_side
        self.selfie = selfie
        self.translation = translation

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> EncryptedPassportElement:
        return cls(
            type=data["type"],
            hash=data.get("hash") or "",
            data=data.get("data"),
            phone_number=data.get("phone_number"),
            email=data.get("email"),
            files=_files(data.get("files")),
            front_side=PassportFile._from_dict(data.get("front_side")),
            reverse_side=PassportFile._from_dict(data.get("reverse_side")),
            selfie=PassportFile._from_dict(data.get("selfie")),
            translation=_files(data.get("translation")),
        )


class EncryptedCredentials(Object):
    """The encrypted key material to decrypt a user's Telegram Passport data.

    Decrypt ``secret`` with the bot's private RSA key, then ``data`` with
    that secret; the result holds the keys of every element and file. New
    in oxigram, past Pyrogram 2.0.106.

    Attributes:
        data (str): The encrypted credentials, in base64: JSON with the
            elements' and files' hashes and secrets, and the request's nonce.
        hash (str): The hash of the credentials, in base64, to check them by.
        secret (str): The secret that encrypts the credentials, itself
            encrypted with the bot's public RSA key, in base64.
    """

    def __init__(self, *, data: str, hash: str, secret: str) -> None:
        self.data = data
        self.hash = hash
        self.secret = secret


class PassportData(Object):
    """The Telegram Passport data a user shared with the bot
    (``Message.passport_data``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        data (list[EncryptedPassportElement]): The elements shared.
        credentials (EncryptedCredentials): The encrypted key material to
            decrypt them.
    """

    def __init__(
        self, *, data: list[EncryptedPassportElement], credentials: EncryptedCredentials
    ) -> None:
        self.data = data
        self.credentials = credentials

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> PassportData:
        credentials = data.get("credentials") or {}
        return cls(
            data=[EncryptedPassportElement._from_dict(item) for item in data.get("data") or []],
            credentials=EncryptedCredentials(
                data=credentials.get("data") or "",
                hash=credentials.get("hash") or "",
                secret=credentials.get("secret") or "",
            ),
        )


class PassportElementError(Object):
    """An error in the Telegram Passport data a user shared, for
    :meth:`Client.set_passport_data_errors`.

    The base of the ``PassportElementError*`` classes, one for each place an
    error can be in. New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        source (str): Where the error is: ``"data"``, ``"front_side"``,
            ``"reverse_side"``, ``"selfie"``, ``"file"``, ``"files"``,
            ``"translation_file"``, ``"translation_files"`` or
            ``"unspecified"``.
        type (str): The type of the element with the error, as
            :attr:`EncryptedPassportElement.type` names it.
        message (str): The error message shown to the user.
    """

    source: ClassVar[str]

    def __init__(self, type: str, message: str) -> None:
        self.type = type
        self.message = message

    def _hashes(self) -> list[str]:
        raise NotImplementedError

    def _write(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "type": self.type,
            "hashes": self._hashes(),
            "field_name": getattr(self, "field_name", ""),
            "message": self.message,
        }


class PassportElementErrorDataField(PassportElementError):
    """An error in one field of an element's data, for
    :meth:`Client.set_passport_data_errors`. The error goes away when the
    user changes the field.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        source (str): Always ``"data"``.
        type (str): The element's type: ``"personal_details"``,
            ``"passport"``, ``"driver_license"``, ``"identity_card"``,
            ``"internal_passport"`` or ``"address"``.
        field_name (str): The name of the field with the error, as the
            decrypted data names it.
        data_hash (str): The hash of the element's data, in base64, from its
            decrypted credentials.
        message (str): The error message shown to the user.
    """

    source: ClassVar[str] = "data"

    def __init__(self, type: str, field_name: str, data_hash: str, message: str) -> None:
        super().__init__(type, message)
        self.field_name = field_name
        self.data_hash = data_hash

    def _hashes(self) -> list[str]:
        return [self.data_hash]


class _FileHashError(PassportElementError):
    """An error about one file of an element."""

    def __init__(self, type: str, file_hash: str, message: str) -> None:
        super().__init__(type, message)
        self.file_hash = file_hash

    def _hashes(self) -> list[str]:
        return [self.file_hash]


class _FileHashesError(PassportElementError):
    """An error about a list of files of an element."""

    def __init__(self, type: str, file_hashes: list[str], message: str) -> None:
        super().__init__(type, message)
        self.file_hashes = file_hashes

    def _hashes(self) -> list[str]:
        return list(self.file_hashes)


class PassportElementErrorFrontSide(_FileHashError):
    """An error in the front side of a document, for
    :meth:`Client.set_passport_data_errors`. The error goes away when the
    user uploads a new one.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        source (str): Always ``"front_side"``.
        type (str): The element's type: ``"passport"``,
            ``"driver_license"``, ``"identity_card"`` or
            ``"internal_passport"``.
        file_hash (str): The hash of the file with the front side, in base64,
            from its decrypted credentials.
        message (str): The error message shown to the user.
    """

    source: ClassVar[str] = "front_side"


class PassportElementErrorReverseSide(_FileHashError):
    """An error in the reverse side of a document, for
    :meth:`Client.set_passport_data_errors`. The error goes away when the
    user uploads a new one.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        source (str): Always ``"reverse_side"``.
        type (str): The element's type: ``"driver_license"`` or
            ``"identity_card"``.
        file_hash (str): The hash of the file with the reverse side, in
            base64, from its decrypted credentials.
        message (str): The error message shown to the user.
    """

    source: ClassVar[str] = "reverse_side"


class PassportElementErrorSelfie(_FileHashError):
    """An error in the selfie with a document, for
    :meth:`Client.set_passport_data_errors`. The error goes away when the
    user uploads a new one.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        source (str): Always ``"selfie"``.
        type (str): The element's type: ``"passport"``,
            ``"driver_license"``, ``"identity_card"`` or
            ``"internal_passport"``.
        file_hash (str): The hash of the file with the selfie, in base64, from
            its decrypted credentials.
        message (str): The error message shown to the user.
    """

    source: ClassVar[str] = "selfie"


class PassportElementErrorFile(_FileHashError):
    """An error in one scan of a document, for
    :meth:`Client.set_passport_data_errors`. The error goes away when the
    user changes the file.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        source (str): Always ``"file"``.
        type (str): The element's type: ``"utility_bill"``,
            ``"bank_statement"``, ``"rental_agreement"``,
            ``"passport_registration"`` or ``"temporary_registration"``.
        file_hash (str): The hash of the file, in base64, from its decrypted
            credentials.
        message (str): The error message shown to the user.
    """

    source: ClassVar[str] = "file"


class PassportElementErrorFiles(_FileHashesError):
    """An error in the list of scans of a document, for
    :meth:`Client.set_passport_data_errors`. The error goes away when the
    user changes the list.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        source (str): Always ``"files"``.
        type (str): The element's type: ``"utility_bill"``,
            ``"bank_statement"``, ``"rental_agreement"``,
            ``"passport_registration"`` or ``"temporary_registration"``.
        file_hashes (list[str]): The hashes of the files, in base64, from
            their decrypted credentials.
        message (str): The error message shown to the user.
    """

    source: ClassVar[str] = "files"


class PassportElementErrorTranslationFile(_FileHashError):
    """An error in one file of a document's translation, for
    :meth:`Client.set_passport_data_errors`. The error goes away when the
    user changes the file.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        source (str): Always ``"translation_file"``.
        type (str): The element's type: ``"passport"``,
            ``"driver_license"``, ``"identity_card"``,
            ``"internal_passport"``, ``"utility_bill"``,
            ``"bank_statement"``, ``"rental_agreement"``,
            ``"passport_registration"`` or ``"temporary_registration"``.
        file_hash (str): The hash of the file, in base64, from its decrypted
            credentials.
        message (str): The error message shown to the user.
    """

    source: ClassVar[str] = "translation_file"


class PassportElementErrorTranslationFiles(_FileHashesError):
    """An error in the list of files of a document's translation, for
    :meth:`Client.set_passport_data_errors`. The error goes away when the
    user changes the list.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        source (str): Always ``"translation_files"``.
        type (str): The element's type: ``"passport"``,
            ``"driver_license"``, ``"identity_card"``,
            ``"internal_passport"``, ``"utility_bill"``,
            ``"bank_statement"``, ``"rental_agreement"``,
            ``"passport_registration"`` or ``"temporary_registration"``.
        file_hashes (list[str]): The hashes of the files, in base64, from
            their decrypted credentials.
        message (str): The error message shown to the user.
    """

    source: ClassVar[str] = "translation_files"


class PassportElementErrorUnspecified(PassportElementError):
    """An error somewhere in an element, for
    :meth:`Client.set_passport_data_errors`. The error goes away when the
    user changes the element.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        source (str): Always ``"unspecified"``.
        type (str): The element's type, as :attr:`EncryptedPassportElement.type`
            names it.
        element_hash (str): The element's hash, its
            :attr:`EncryptedPassportElement.hash`.
        message (str): The error message shown to the user.
    """

    source: ClassVar[str] = "unspecified"

    def __init__(self, type: str, element_hash: str, message: str) -> None:
        super().__init__(type, message)
        self.element_hash = element_hash

    def _hashes(self) -> list[str]:
        return [self.element_hash]
