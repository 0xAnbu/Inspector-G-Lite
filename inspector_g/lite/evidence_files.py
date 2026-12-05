"""Private evidence originals. File names supplied by a browser never form paths."""

import hashlib
import os
import re
import stat
from pathlib import Path
from typing import BinaryIO

from starlette.exceptions import HTTPException
from starlette.requests import Request

CHUNK_SIZE = 64 * 1024
FILE_LIMIT = 16 * 1024 * 1024
TOTAL_LIMIT = 48 * 1024 * 1024
FILE_COUNT = 10
_ID = re.compile(r"[0-9a-f]{32}")
SAFE_RASTER = frozenset({"image/png", "image/jpeg", "image/gif", "image/webp"})


def bounded_request(request: Request, limit: int = TOTAL_LIMIT + 512 * 1024) -> Request:
    """Apply a request bound before parsing multipart files or JSON."""
    content_length = request.headers.get("content-length", "")
    if content_length.isascii() and content_length.isdecimal() and (
        len(content_length) > 16 or int(content_length) > limit
    ):
        raise HTTPException(413, "La solicitud supera el límite de tamaño")
    receive = request.receive
    size = 0

    async def limited_receive():
        nonlocal size
        message = await receive()
        size += len(message.get("body", b""))
        if size > limit:
            raise HTTPException(413, "La solicitud supera el límite de tamaño")
        return message

    return Request(request.scope, receive=limited_receive)


def _directory(root: Path, *, create: bool = False) -> int:
    path = root / "attachments"
    if create:
        path.mkdir(mode=0o700, exist_ok=True)
    directory = os.open(path, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        if os.fstat(directory).st_mode & 0o077:
            raise ValueError("El directorio de adjuntos no es privado")
        return directory
    except BaseException:
        os.close(directory)
        raise


def _check_id(attachment_id: str) -> None:
    if not _ID.fullmatch(attachment_id):
        raise ValueError("Identificador de adjunto inválido")


def _media_type(filename: str, prefix: bytes) -> str:
    if prefix.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if prefix.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if prefix.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if prefix.startswith(b"RIFF") and prefix[8:12] == b"WEBP":
        return "image/webp"
    if prefix.startswith(b"%PDF-"):
        return "application/pdf"
    extension = Path(filename).suffix.lower()
    if extension in {".txt", ".md", ".csv", ".rtf"} and b"\x00" not in prefix:
        return "application/octet-stream"
    if extension in {".docx", ".xlsx", ".pptx", ".odt", ".ods", ".odp"} and prefix.startswith(b"PK\x03\x04"):
        return "application/octet-stream"
    if extension in {".doc", ".xls", ".ppt"} and prefix.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        return "application/octet-stream"
    if prefix.startswith((b"II*\x00", b"MM\x00*")) or extension == ".bmp" and prefix.startswith(b"BM"):
        return "application/octet-stream"
    raise ValueError("Formato de imagen o documento no admitido")


def store_original(root: Path, attachment_id: str, name: str, incoming: BinaryIO, limit: int) -> tuple[int, str, str]:
    _check_id(attachment_id)
    if (not name or name in {".", ".."} or len(name.encode()) > 240 or "/" in name or "\\" in name
            or any(ord(char) < 32 or ord(char) == 127 for char in name)):
        raise ValueError("Nombre de archivo inválido")
    first = incoming.read(CHUNK_SIZE)
    if not first:
        raise ValueError("El archivo está vacío")
    media_type = _media_type(name, first)
    directory = _directory(root, create=True)
    try:
        fd = os.open(attachment_id, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=directory)
        try:
            size = 0
            digest = hashlib.sha256()
            with os.fdopen(fd, "wb") as stored:
                chunk = first
                while chunk:
                    size += len(chunk)
                    if size > min(limit, FILE_LIMIT):
                        raise ValueError("El adjunto supera el límite de tamaño")
                    stored.write(chunk)
                    digest.update(chunk)
                    chunk = incoming.read(CHUNK_SIZE)
                stored.flush()
                os.fsync(stored.fileno())
            return size, digest.hexdigest(), media_type
        except BaseException:
            os.unlink(attachment_id, dir_fd=directory)
            raise
    finally:
        os.close(directory)


def remove_attachment_files(root: Path, attachment_ids) -> None:
    """Remove known IDs, never paths loaded from user input."""
    if not attachment_ids:
        return
    try:
        directory = _directory(root)
    except FileNotFoundError:
        return
    try:
        for attachment_id in attachment_ids:
            _check_id(attachment_id)
            try:
                os.unlink(attachment_id, dir_fd=directory)
            except FileNotFoundError:
                pass
    finally:
        os.close(directory)


def open_verified_attachment(root: Path, attachment) -> BinaryIO:
    attachment_id = attachment["id"]
    _check_id(attachment_id)
    try:
        directory = _directory(root)
        try:
            fd = os.open(attachment_id, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        finally:
            os.close(directory)
        stream = os.fdopen(fd, "rb")
        try:
            info = os.fstat(stream.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_mode & 0o077
                    or info.st_size != attachment["size"] or not 0 < info.st_size <= FILE_LIMIT):
                raise ValueError("Tamaño o permisos del original inválidos")
            if hashlib.file_digest(stream, "sha256").hexdigest() != attachment["sha256"]:
                raise ValueError("SHA-256 del original no coincide")
            stream.seek(0)
            return stream
        except BaseException:
            stream.close()
            raise
    except OSError as exc:
        raise ValueError("El archivo original no está disponible") from exc


def verified_attachment(root: Path, attachment) -> Path:
    """Check storage and digest under the caller's database transaction before reading."""
    with open_verified_attachment(root, attachment):
        return root / "attachments" / attachment["id"]
