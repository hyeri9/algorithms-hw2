"""In-memory URL shortener backed by a selectable project hash table."""

from typing import TypeAlias
from urllib.parse import urlsplit

from src.base62 import decode, encode
from src.hash_table import HashTable
from src.linear_probing import LinearProbing

_MAX_URL_LENGTH = 2048
_SUPPORTED_SCHEMES = ("http", "https")
HashIndex: TypeAlias = HashTable[str] | LinearProbing[str]


class Shortener:
    """Shorten valid HTTP(S) URLs and resolve their base-62 codes."""

    def __init__(self, backend: str = "chaining") -> None:
        if backend == "chaining":
            table_type = HashTable
        elif backend == "linear":
            table_type = LinearProbing
        else:
            raise ValueError("backend must be 'chaining' or 'linear'")

        self.backend = backend
        self._url_to_code: HashIndex = table_type()
        self._code_to_url: HashIndex = table_type()
        self._next_id = 0

    @property
    def url_to_code_table(self) -> HashIndex:
        """Expose the actual URL index for table visualization."""
        return self._url_to_code

    @property
    def code_to_url_table(self) -> HashIndex:
        """Expose the actual reverse index for inspection."""
        return self._code_to_url

    @staticmethod
    def _validate_url(url: str) -> None:
        if not url or any(character.isspace() for character in url):
            raise ValueError("URL must not be empty or contain whitespace")
        if len(url) > _MAX_URL_LENGTH:
            raise ValueError(f"URL must be at most {_MAX_URL_LENGTH} characters")

        try:
            parts = urlsplit(url)
            hostname = parts.hostname
            parts.port
        except ValueError as exc:
            raise ValueError("URL is malformed") from exc

        if parts.scheme.lower() not in _SUPPORTED_SCHEMES or not hostname:
            raise ValueError("URL must be an absolute HTTP or HTTPS URL with a host")

    def shorten(self, url: str) -> str:
        if not isinstance(url, str):
            raise TypeError("url must be a string")
        self._validate_url(url)

        existing_code = self._url_to_code.get(url)
        if existing_code is not None:
            return existing_code

        code = encode(self._next_id)
        self._next_id += 1
        self._url_to_code.put(url, code)
        self._code_to_url.put(code, url)
        return code

    def expand(self, code: str) -> str:
        decode(code)
        url = self._code_to_url.get(code)
        if url is None:
            raise KeyError(code)
        return url
