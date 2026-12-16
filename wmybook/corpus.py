"""Load the blog data and normalize it into small immutable records."""

from __future__ import annotations

import ast
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Pattern

import pandas as pd

from .config import (
    ANNOTATION_JSON,
    ARTICLE_JSON,
    COMMENT_PICKLE,
    DATA_DIR,
    ERRATA_FILE,
)

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_NOTE_NUMBER = re.compile(r"_note(\d+)$")
_TITLE_NOTE_NUMBER = re.compile(r"后[注註](\d+)$")


def clean_text(value: object) -> str:
    """Convert a field to text and drop characters LaTeX cannot typeset."""
    return _CONTROL_CHARS.sub("", str(value))


@dataclass(frozen=True)
class Article:
    id: str
    title: str
    date: datetime
    post: str


@dataclass(frozen=True)
class Comment:
    nickname: str
    text: str
    date: datetime
    reply: str
    reply_date: datetime | None


@dataclass(frozen=True)
class Corpus:
    articles: tuple[Article, ...]
    comments: Mapping[str, tuple[Comment, ...]]
    errata: Mapping[str, tuple[tuple[Pattern[str], str], ...]]


def _note_order(annotation: dict[str, object], index: int) -> tuple[int, int, int]:
    """Sort annotations by their 后注 number, falling back to file order."""
    for field, pattern in (
        ("md5", _NOTE_NUMBER),
        ("title", _TITLE_NOTE_NUMBER),
    ):
        match = pattern.search(str(annotation.get(field, "")))
        if match is not None:
            return (0, int(match.group(1)), index)
    return (1, 0, index)


def load_articles(
    article_path: Path = DATA_DIR / ARTICLE_JSON,
    annotation_path: Path = DATA_DIR / ANNOTATION_JSON,
) -> tuple[Article, ...]:
    """Load articles and append their annotations in 后注 order.

    ``article.pkl`` used to contain the already-merged article body.  The JSON
    sources keep the original article and its addenda separately, so the
    annotation contents are concatenated after the article body here.
    """
    article_document = json.loads(article_path.read_text(encoding="utf-8"))
    annotation_document = json.loads(annotation_path.read_text(encoding="utf-8"))

    annotations: dict[str, list[tuple[tuple[int, int, int], str]]] = {}
    for index, annotation in enumerate(annotation_document.get("annotation", [])):
        article_id = str(annotation["id"])
        annotations.setdefault(article_id, []).append(
            (_note_order(annotation, index), clean_text(annotation["content"]))
        )

    articles: list[Article] = []
    for article in article_document.get("article", []):
        article_id = str(article["id"])
        addenda = annotations.get(article_id, [])
        addenda.sort(key=lambda item: item[0])
        content = clean_text(article["content"]) + "".join(
            annotation for _, annotation in addenda
        )
        articles.append(
            Article(
                id=article_id,
                title=clean_text(article["title"]),
                date=datetime.fromisoformat(article["date"]),
                post=content,
            )
        )
    return tuple(articles)


def _load_comments(path: Path) -> Mapping[str, tuple[Comment, ...]]:
    frame = pd.read_pickle(path)

    # Drop deleted comments that have no reply, and struck-through comments
    # that were withdrawn without a response.
    frame = frame[~((frame["reply"] == "") & frame["deleted"])]
    frame = frame[
        ~(frame["comment"].str.contains("<strike", regex=False) & (frame["reply"] == ""))
    ]

    grouped: dict[str, tuple[Comment, ...]] = {}
    for article_id, group in frame.groupby("id", sort=False):
        ordered = group.sort_values("comment_date", ascending=True)
        grouped[str(article_id)] = tuple(
            Comment(
                nickname=clean_text(row.nickname),
                text=clean_text(row.comment),
                date=row.comment_date,
                reply=clean_text(row.reply),
                reply_date=(
                    None
                    if pd.isna(row.latest_reply_date)
                    else row.latest_reply_date
                ),
            )
            for row in ordered.itertuples(index=False)
        )
    return grouped


def parse_errata_rule(rule: str) -> tuple[str, str]:
    """Parse one errata entry without executing arbitrary Python code.

    The entries in ``errata.json`` are Python tuple literals (using raw string
    syntax), for example ``(r'foo', r'bar')``.  They used to be evaluated with
    ``eval``; ``ast.literal_eval`` accepts the same literal syntax while
    rejecting calls and attribute access.
    """
    try:
        value = ast.literal_eval(rule)
    except (SyntaxError, ValueError) as exc:
        raise ValueError(f"invalid errata rule: {rule!r}") from exc
    if (
        not isinstance(value, tuple)
        or len(value) != 2
        or not all(isinstance(item, str) for item in value)
    ):
        raise ValueError(f"errata rule must be a (pattern, replacement) pair: {rule!r}")
    return value


def _load_errata(path: Path) -> Mapping[str, tuple[tuple[Pattern[str], str], ...]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    rules: dict[str, tuple[tuple[Pattern[str], str], ...]] = {}
    for article_id, entries in raw.get("post", {}).items():
        compiled = []
        for entry in entries:
            pattern, replacement = parse_errata_rule(entry)
            compiled.append((re.compile(pattern), replacement))
        rules[str(article_id)] = tuple(compiled)
    return rules


def load_corpus(
    data_dir: Path = DATA_DIR,
    errata_path: Path = ERRATA_FILE,
) -> Corpus:
    return Corpus(
        articles=load_articles(
            data_dir / ARTICLE_JSON,
            data_dir / ANNOTATION_JSON,
        ),
        comments=_load_comments(data_dir / COMMENT_PICKLE),
        errata=_load_errata(errata_path),
    )
