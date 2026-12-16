"""Build the static statistics index for the repository."""

from __future__ import annotations

import html
import json
import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

import pandas as pd

from .config import (
    ANNOTATION_JSON,
    ARTICLE_JSON,
    COMMENT_PICKLE,
    DATA_DIR,
    ROOT,
    read_version,
)
from .transcripts import load_transcripts

TEMPLATE_PATH = Path(__file__).with_name("templates") / "index.html"
INDEX_FILENAME = "index.html"

_UNRESOLVED_TOKEN = re.compile(r"\{\{[A-Z_]+\}\}")


def collect_stats(data_dir: Path = DATA_DIR) -> dict[str, object]:
    """Return yearly counts of articles, annotations, transcripts, comments,
    and replies."""
    articles = json.loads((data_dir / ARTICLE_JSON).read_text(encoding="utf-8")).get(
        "article", []
    )
    annotations = json.loads(
        (data_dir / ANNOTATION_JSON).read_text(encoding="utf-8")
    ).get("annotation", [])
    comments = pd.read_pickle(data_dir / COMMENT_PICKLE)
    transcripts = load_transcripts(data_dir)

    article_years = Counter(int(str(item["date"])[:4]) for item in articles)
    annotation_years = Counter(int(str(item["date"])[:4]) for item in annotations)
    transcript_years = Counter(int(transcript.date[:4]) for transcript in transcripts)
    comment_years = Counter(comments["comment_date"].dt.year.dropna().astype(int))

    reply_mask = comments["reply"].fillna("").astype(str) != ""
    replies = comments[reply_mask]
    reply_dates = pd.to_datetime(replies["latest_reply_date"])
    # Older replies have no reply date.  Use the comment date in that case so
    # every reply still falls into exactly one year.
    fallback_dates = pd.to_datetime(replies["comment_date"])
    effective_reply_dates = reply_dates.fillna(fallback_dates)
    reply_years = Counter(effective_reply_dates.dt.year.astype(int))
    replies_fallback = int(reply_dates.isna().sum())

    year_set = set(article_years) | set(annotation_years) | set(transcript_years)
    year_set |= set(comment_years) | set(reply_years)
    if not year_set:
        year_set = {pd.Timestamp.today().year}
    years = list(range(min(year_set), max(year_set) + 1))

    totals = {
        "articles": len(articles),
        "annotations": len(annotations),
        "transcripts": len(transcripts),
        "comments": int(len(comments)),
        "replies": int(len(replies)),
    }
    article_ids = {str(item["id"]) for item in articles}
    annotation_ids = {str(item["id"]) for item in annotations}

    latest_dates: list[pd.Timestamp] = []
    if articles:
        latest_dates.append(pd.to_datetime([item["date"] for item in articles]).max())
    if annotations:
        latest_dates.append(
            pd.to_datetime([item["date"] for item in annotations]).max()
        )
    if transcripts:
        latest_dates.append(pd.to_datetime([transcript.date for transcript in transcripts]).max())
    if not comments.empty:
        latest_dates.append(comments["comment_date"].max())
        dated_reply_dates = effective_reply_dates.dropna()
        if not dated_reply_dates.empty:
            latest_dates.append(dated_reply_dates.max())
    latest_date = max(latest_dates).strftime("%Y-%m-%d") if latest_dates else ""

    character_counts = {
        "articles": (
            sum(_character_count(str(item.get("content", ""))) for item in articles)
            + sum(
                _character_count(str(item.get("content", "")))
                for item in annotations
            )
            + sum(_character_count(str(text)) for text in replies["reply"])
        ),
        "transcripts": sum(
            _character_count(transcript.text) for transcript in transcripts
        ),
    }

    return {
        "years": years,
        "series": {
            "articles": [int(article_years.get(year, 0)) for year in years],
            "annotations": [int(annotation_years.get(year, 0)) for year in years],
            "transcripts": [int(transcript_years.get(year, 0)) for year in years],
            "comments": [int(comment_years.get(year, 0)) for year in years],
            "replies": [int(reply_years.get(year, 0)) for year in years],
        },
        "character_counts": character_counts,
        "replies_fallback": replies_fallback,
        "totals": totals,
        "meta": {
            "articles_annotated": len(article_ids & annotation_ids),
            "comments_deleted": int(comments["deleted"].sum()),
            "latest_date": latest_date,
        },
    }


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _character_count(markup: str) -> int:
    """Count visible, non-whitespace characters after stripping HTML tags."""
    parser = _TextExtractor()
    parser.feed(markup)
    parser.close()
    return len(re.sub(r"\s+", "", "".join(parser.parts)))


def _format_number(value: int) -> str:
    return f"{value:,}"


def _year_rows(stats: dict[str, object]) -> str:
    years = stats["years"]
    series = stats["series"]
    rows = []
    for index, year in enumerate(years):
        rows.append(
            "<tr>"
            f'<th scope="row">{year}</th>'
            f"<td>{_format_number(series['articles'][index])}</td>"
            f"<td>{_format_number(series['annotations'][index])}</td>"
            f"<td>{_format_number(series['transcripts'][index])}</td>"
            f"<td>{_format_number(series['comments'][index])}</td>"
            f"<td>{_format_number(series['replies'][index])}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def render_index(
    stats: dict[str, object],
    version: str,
    *,
    template_path: Path = TEMPLATE_PATH,
) -> str:
    """Fill the index template with collected statistics."""
    template = template_path.read_text(encoding="utf-8")
    totals = stats["totals"]
    meta = stats["meta"]
    years = stats["years"]
    series = stats["series"]
    character_counts = stats["character_counts"]
    transcript_years = [
        year for year, count in zip(years, series["transcripts"]) if count
    ]
    transcript_year_span = (
        f"{transcript_years[0]}–{transcript_years[-1]}" if transcript_years else "—"
    )
    stats_json = json.dumps(stats, ensure_ascii=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    values = {
        "VERSION": html.escape(version),
        "LATEST_DATE": html.escape(meta["latest_date"]),
        "YEAR_SPAN": f"{years[0]}–{years[-1]}",
        "TOTAL_ARTICLES": _format_number(totals["articles"]),
        "TOTAL_ANNOTATIONS": _format_number(totals["annotations"]),
        "TOTAL_TRANSCRIPTS": _format_number(totals["transcripts"]),
        "TOTAL_COMMENTS": _format_number(totals["comments"]),
        "TOTAL_REPLIES": _format_number(totals["replies"]),
        "TOTAL_COMMENTS_WITH_REPLIES": _format_number(totals["replies"]),
        "ARTICLES_ANNOTATED": _format_number(meta["articles_annotated"]),
        "ARTICLE_CHARACTERS": _format_number(character_counts["articles"]),
        "TRANSCRIPT_CHARACTERS": _format_number(character_counts["transcripts"]),
        "TRANSCRIPT_YEAR_SPAN": transcript_year_span,
        "REPLIES_FALLBACK": _format_number(stats["replies_fallback"]),
        "COMMENTS_DELETED": _format_number(meta["comments_deleted"]),
        "YEAR_ROWS": _year_rows(stats),
        "TOTAL_ROW": (
            "<tr>"
            "<th scope=\"row\">合计</th>"
            f"<td>{_format_number(totals['articles'])}</td>"
            f"<td>{_format_number(totals['annotations'])}</td>"
            f"<td>{_format_number(totals['transcripts'])}</td>"
            f"<td>{_format_number(totals['comments'])}</td>"
            f"<td>{_format_number(totals['replies'])}</td>"
            "</tr>"
        ),
        "STATS_JSON": stats_json,
    }

    for token, value in values.items():
        template = template.replace(f"{{{{{token}}}}}", value)

    unresolved = _UNRESOLVED_TOKEN.findall(template)
    if unresolved:
        raise ValueError(f"unresolved template tokens: {', '.join(sorted(set(unresolved)))}")
    return template


def write_index(
    out_dir: Path = ROOT,
    *,
    version: str | None = None,
    data_dir: Path = DATA_DIR,
    template_path: Path = TEMPLATE_PATH,
) -> Path:
    version = version or read_version()
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / INDEX_FILENAME
    path.write_text(
        render_index(collect_stats(data_dir), version, template_path=template_path),
        encoding="utf-8",
    )
    return path
