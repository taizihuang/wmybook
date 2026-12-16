"""Parse the Google Docs transcript exports and render 王孟源访谈."""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .config import (
    DATA_DIR,
    ROOT,
    TRANSCRIPT_PICKLE,
    TRANSCRIPT_TITLE,
    cover_asset,
)
from .corpus import clean_text
from .latex import footer, preamble
from .layout import Layout
from .markup import transcript_to_latex

TRANSCRIPT_NOTICE = (
    r"本书采用 \href{https://creativecommons.org/licenses/by-nc/4.0/legalcode.zh-Hans}"
    "{CC BY-NC 4.0} 协议开源，供读者免费阅读。\n\n"
    "王孟源博客镜像网址为 https://wmyblog.site 。本书网址为 "
    "https://book.wmyblog.site ，用于发布修订说明。"
)

_COMMANDS = re.compile(r'"commands":\[')
_OG_TITLE = re.compile(r'<meta property="og:title" content="([^"]*)"')
_TITLE_TAG = re.compile(r"<title>(.*?) - Google Docs</title>")


@dataclass(frozen=True)
class Transcript:
    name: str
    title: str
    date: str
    text: str


def _decode(response: bytes | str) -> str:
    return response.decode("utf-8") if isinstance(response, bytes) else response


def extract_document_title(response: bytes | str) -> str:
    document = _decode(response)
    match = _OG_TITLE.search(document)
    if match is None:
        match = _TITLE_TAG.search(document)
    if match is None:
        raise ValueError("cannot find a title in transcript response")
    return html.unescape(match.group(1))


def extract_transcript_text(response: bytes | str) -> str:
    """Join the text chunks embedded in a Google Docs HTML response.

    The response contains JSON command arrays inside JavaScript.  The old
    implementation sliced those arrays by hand and only looked at the first
    three objects.  Decoding each array with ``JSONDecoder`` is both simpler
    and handles every text chunk.
    """
    document = _decode(response)
    decoder = json.JSONDecoder()
    chunks: list[str] = []

    for match in _COMMANDS.finditer(document):
        try:
            commands, _ = decoder.raw_decode(document, match.end() - 1)
        except json.JSONDecodeError:
            continue
        for command in commands:
            if not isinstance(command, dict):
                continue
            text = command.get("s")
            if not isinstance(text, str):
                continue
            cleaned = clean_text(text)
            if cleaned != text and not cleaned.strip():
                continue
            if cleaned:
                chunks.append(cleaned)

    return "".join(chunks)


def transcript_date(name: str) -> str:
    date_part = name.split("[", 1)[0]
    if not re.fullmatch(r"\d{6}", date_part):
        raise ValueError(f"unexpected transcript title: {name!r}")
    return f"20{date_part[:2]}/{date_part[2:4]}/{date_part[4:6]}"


def load_transcripts(data_dir: Path = DATA_DIR) -> tuple[Transcript, ...]:
    frame = pd.read_pickle(data_dir / TRANSCRIPT_PICKLE)
    transcripts: list[Transcript] = []
    for row in frame.itertuples(index=False):
        name = extract_document_title(row.response)
        transcripts.append(
            Transcript(
                name=name,
                title=name.split("]")[-1],
                date=transcript_date(name),
                text=extract_transcript_text(row.response),
            )
        )
    transcripts.sort(key=lambda transcript: (transcript.date, transcript.name))
    return tuple(transcripts)


@dataclass
class TranscriptBook:
    transcripts: tuple[Transcript, ...]
    version: str
    layout: Layout

    def render(self) -> str:
        parts = [
            preamble(
                title=TRANSCRIPT_TITLE,
                version=self.version,
                notice=TRANSCRIPT_NOTICE,
                layout=self.layout,
                underline_package=False,
                placeins=False,
                cover_pdf=(
                    cover_asset("transcripts", "pdf").relative_to(ROOT)
                    if self.layout.two_column
                    else None
                ),
            )
        ]
        for transcript in self.transcripts:
            url = f"https://wmyblog.site/html/{transcript.name[:12]}.html"
            title = f"\\href{{{url}}}{{{transcript.title}}}"
            text = transcript_to_latex(
                transcript.text, link_footnotes=self.layout.link_footnotes
            )
            if self.layout.two_column:
                parts.append(
                    "\\twocolumn[\\begin{@twocolumnfalse}\n"
                    f"\\section{{{title}}}\n"
                    f"\\subsection{{{transcript.date}}}\n"
                    "\\end{@twocolumnfalse}]"
                )
            else:
                parts.append(
                    f"\\pagebreak\n\\section{{{title}}}\n\\subsection{{{transcript.date}}}\n"
                )
            parts.append(text.replace("\n", "\n\n"))
        parts.append(footer())
        return "".join(parts)
