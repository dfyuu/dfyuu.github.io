"""Split the blog index into pages, including an empty first page."""

from dataclasses import dataclass
from pathlib import Path


def index_path(number):
    return Path(".") if number == 1 else Path("page", str(number))


def index_url(number):
    return "/" if number == 1 else f"/{index_path(number).as_posix()}/"


@dataclass
class Page:
    entries: list
    path: Path
    newer: str | None
    older: str | None


def paginate(entries, per_page):
    if per_page < 1:
        raise ValueError("posts_per_page must be positive")
    for start in range(0, max(1, len(entries)), per_page):
        number = start // per_page + 1
        end = start + per_page
        yield Page(
            entries=entries[start:end],
            path=index_path(number),
            newer=index_url(number - 1) if start else None,
            older=index_url(number + 1) if end < len(entries) else None,
        )
