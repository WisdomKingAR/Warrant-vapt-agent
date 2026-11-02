import hashlib
from typing import Union

HashInput = Union[str, bytes]


def sha256_hex(data: HashInput) -> str:
    """Return the lowercase hex sha256 of text (utf8) or bytes."""
    raw = data.encode("utf-8") if isinstance(data, str) else data
    return hashlib.sha256(raw).hexdigest()


def sha256_hex_prefix(data: HashInput, length: int = 12) -> str:
    """Return the leading characters of the sha256 hex digest, for display."""
    return sha256_hex(data)[: max(1, length)]
