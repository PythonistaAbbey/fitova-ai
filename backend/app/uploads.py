"""Upload validation: container sniffing by magic bytes, size limits, content hashing.

Malware scanning is NOT implemented yet (tracked in docs/SECURITY_AND_PRIVACY.md);
production storage uses encrypted S3-compatible buckets with signed URLs.
"""
from __future__ import annotations

import hashlib
import secrets
from pathlib import Path


def sniff_container(head: bytes) -> str | None:
    if len(head) >= 12 and head[4:8] == b"ftyp":
        brand = head[8:12]
        return "mov" if brand == b"qt  " else "mp4"
    if head[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    return None


def store_upload(fileobj, storage_dir: Path, max_bytes: int) -> tuple[str, str, int, str]:
    """Stream to disk under a random key. Returns (storage_key, sha256, size, container)."""
    head = fileobj.read(64)
    container = sniff_container(head)
    if container is None:
        raise ValueError("unsupported file type: only MP4, MOV or WebM video is accepted")
    storage_dir.mkdir(parents=True, exist_ok=True)
    key = secrets.token_hex(16) + "." + container
    path = storage_dir / key
    h = hashlib.sha256(head)
    size = len(head)
    with open(path, "wb") as out:
        out.write(head)
        while chunk := fileobj.read(1024 * 1024):
            size += len(chunk)
            if size > max_bytes:
                out.close()
                path.unlink(missing_ok=True)
                raise ValueError("file too large")
            h.update(chunk)
            out.write(chunk)
    return key, h.hexdigest(), size, container
