"""Render TeX sources and convert them to PDF and EPUB files."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .articles import ArticleBook
from .config import (
    DATA_DIR,
    DEFAULT_SKIP_IDS,
    ERRATA_FILE,
    ROOT,
    cover_asset,
    read_version,
)
from .corpus import load_corpus
from .layout import EPUB, PRINT, Layout
from .transcripts import TranscriptBook, load_transcripts

BOOKS = ("articles", "transcripts")
TARGETS = ("tex", "pdf", "epub")
_PREFIX = {"articles": "wmybook", "transcripts": "transcript"}
_TEX_AUXILIARIES = (".aux", ".log", ".toc", ".out")
_TEX_REFERENCES = (".aux", ".toc", ".out")
_MAX_LATEX_PASSES = 5


class BuildError(RuntimeError):
    pass


def tex_filename(book: str, layout: Layout, version: str) -> str:
    return f"{_PREFIX[book]}_{version}{layout.suffix}.tex"


def output_filename(book: str, target: str, version: str) -> str:
    return f"{_PREFIX[book]}_{version}.{target}"


def render_book(
    book: str,
    layout: Layout,
    version: str,
    *,
    data_dir: Path = DATA_DIR,
    errata_path: Path = ERRATA_FILE,
    skip_ids: frozenset[str] = DEFAULT_SKIP_IDS,
) -> str:
    if book == "articles":
        return ArticleBook(
            load_corpus(data_dir, errata_path),
            version,
            layout,
            skip_ids,
        ).render()
    if book == "transcripts":
        return TranscriptBook(load_transcripts(data_dir), version, layout).render()
    raise ValueError(f"unknown book: {book}")


def write_tex(
    book: str,
    layout: Layout,
    version: str | None = None,
    *,
    out_dir: Path = ROOT,
    data_dir: Path = DATA_DIR,
    errata_path: Path = ERRATA_FILE,
    skip_ids: frozenset[str] = DEFAULT_SKIP_IDS,
) -> Path:
    version = version or read_version()
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / tex_filename(book, layout, version)
    path.write_text(
        render_book(
            book,
            layout,
            version,
            data_dir=data_dir,
            errata_path=errata_path,
            skip_ids=skip_ids,
        ),
        encoding="utf-8",
    )
    return path


def _last_lines(text: str, count: int = 40) -> str:
    return "\n".join(text.splitlines()[-count:])


def _reference_state(tex_path: Path, out_dir: Path) -> tuple[tuple[str, bytes], ...]:
    """Capture the auxiliary files that determine TOC and PDF bookmarks."""
    return tuple(
        (
            suffix,
            (out_dir / f"{tex_path.stem}{suffix}").read_bytes()
            if (out_dir / f"{tex_path.stem}{suffix}").exists()
            else b"",
        )
        for suffix in _TEX_REFERENCES
    )


def _run(command: list[str], *, cwd: Path) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(command, cwd=cwd, capture_output=True)
    except FileNotFoundError as exc:
        raise BuildError(f"required executable not found: {command[0]}") from exc


def build_pdf(
    book: str,
    version: str | None = None,
    *,
    out_dir: Path = ROOT,
    data_dir: Path = DATA_DIR,
    errata_path: Path = ERRATA_FILE,
    skip_ids: frozenset[str] | None = None,
) -> Path:
    """Render the print layout and compile it with XeLaTeX.

    XeLaTeX resolves ``./img/...`` paths against the repository root, so it is
    always started there; ``-output-directory`` places the build products in
    ``out_dir``.
    """
    version = version or read_version()
    out_dir = out_dir.resolve()
    if skip_ids is None:
        skip_ids = DEFAULT_SKIP_IDS
    tex_path = write_tex(
        book,
        PRINT,
        version,
        out_dir=out_dir,
        data_dir=data_dir,
        errata_path=errata_path,
        skip_ids=skip_ids,
    )

    command = [
        "xelatex",
        "-interaction=nonstopmode",
        "-halt-on-error",
        f"-output-directory={out_dir}",
        str(tex_path.resolve()),
    ]
    for suffix in _TEX_REFERENCES:
        (out_dir / f"{tex_path.stem}{suffix}").unlink(missing_ok=True)

    # Recompile until the table of contents and PDF bookmarks stop changing.
    # A single pass writes the references that the *next* pass displays, so at
    # least two passes are required and a large TOC can need a third.
    state = _reference_state(tex_path, out_dir)
    for _ in range(_MAX_LATEX_PASSES):
        result = _run(command, cwd=ROOT)
        if result.returncode != 0:
            log_path = out_dir / f"{tex_path.stem}.log"
            detail = (
                log_path.read_text(encoding="utf-8", errors="replace")
                if log_path.exists()
                else (result.stdout + result.stderr).decode("utf-8", errors="replace")
            )
            raise BuildError(
                f"xelatex failed for {tex_path.name}:\n{_last_lines(detail)}"
            )
        updated = _reference_state(tex_path, out_dir)
        if updated == state:
            break
        state = updated
    else:
        raise BuildError(
            f"xelatex references did not stabilize after {_MAX_LATEX_PASSES} passes"
        )

    for suffix in _TEX_AUXILIARIES:
        (out_dir / f"{tex_path.stem}{suffix}").unlink(missing_ok=True)

    pdf_path = out_dir / output_filename(book, "pdf", version)
    if not pdf_path.exists():
        raise BuildError(f"xelatex did not create {pdf_path}")
    return pdf_path


def _epub_command(book: str, tex_path: Path, epub_path: Path) -> list[str]:
    cover = cover_asset(book, "png")
    if not cover.exists():
        raise BuildError(f"cover image not found: {cover}")
    return [
        "pandoc",
        str(tex_path.resolve()),
        "--resource-path",
        os.pathsep.join((str(ROOT), str(tex_path.parent))),
        f"--epub-cover-image={cover.resolve()}",
        "-o",
        str(epub_path.resolve()),
    ]


def build_epub(
    book: str,
    version: str | None = None,
    *,
    out_dir: Path = ROOT,
    data_dir: Path = DATA_DIR,
    errata_path: Path = ERRATA_FILE,
    skip_ids: frozenset[str] | None = None,
) -> Path:
    """Render the one-column layout and convert it to EPUB with Pandoc."""
    version = version or read_version()
    out_dir = out_dir.resolve()
    if skip_ids is None:
        skip_ids = DEFAULT_SKIP_IDS
    tex_path = write_tex(
        book,
        EPUB,
        version,
        out_dir=out_dir,
        data_dir=data_dir,
        errata_path=errata_path,
        skip_ids=skip_ids,
    )
    epub_path = out_dir / output_filename(book, "epub", version)
    command = _epub_command(book, tex_path, epub_path)
    result = _run(command, cwd=ROOT)
    if result.returncode != 0:
        detail = (result.stdout + result.stderr).decode("utf-8", errors="replace")
        raise BuildError(f"pandoc failed for {tex_path.name}:\n{_last_lines(detail)}")
    if not epub_path.exists():
        raise BuildError(f"pandoc did not create {epub_path}")
    return epub_path


def write_all_tex(
    book: str,
    version: str | None = None,
    *,
    out_dir: Path = ROOT,
    data_dir: Path = DATA_DIR,
    errata_path: Path = ERRATA_FILE,
    skip_ids: frozenset[str] | None = None,
) -> tuple[Path, Path]:
    version = version or read_version()
    if skip_ids is None:
        skip_ids = DEFAULT_SKIP_IDS
    return (
        write_tex(
            book,
            PRINT,
            version,
            out_dir=out_dir,
            data_dir=data_dir,
            errata_path=errata_path,
            skip_ids=skip_ids,
        ),
        write_tex(
            book,
            EPUB,
            version,
            out_dir=out_dir,
            data_dir=data_dir,
            errata_path=errata_path,
            skip_ids=skip_ids,
        ),
    )
