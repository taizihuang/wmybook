"""Project paths and shared publication metadata."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
VERSION_FILE = ROOT / "version"
ERRATA_FILE = ROOT / "errata.json"
COVER_DIR = ROOT / "covers"
COVER_STEMS = {
    "articles": "truth-and-logic_essays",
    "transcripts": "truth-and-logic_interviews",
}

ARTICLE_JSON = "article.json"
ANNOTATION_JSON = "annotation.json"
COMMENT_PICKLE = "comment.pkl"
TRANSCRIPT_PICKLE = "transcript_data.pkl"

BOOK_TITLE = "王孟源文集"
TRANSCRIPT_TITLE = "王孟源访谈"
NOTICE_DATE = "2024-12-21"

# Posts that are announcements rather than part of the collected essays.
DEFAULT_SKIP_IDS = frozenset(
    {
        "191959809",
        "180085085",
        "178109529",
        "177490083",
        "177276403",
        "168244348",
    }
)


def read_version(path: Path = VERSION_FILE) -> str:
    """Return the version string, rejecting an empty version file."""
    version = path.read_text(encoding="utf-8").strip()
    if not version:
        raise ValueError(f"empty version file: {path}")
    return version


def cover_asset(book: str, suffix: str) -> Path:
    """Return the cover asset for a book, e.g. ``cover_asset("articles", "pdf")``."""
    return COVER_DIR / f"{COVER_STEMS[book]}.{suffix}"
