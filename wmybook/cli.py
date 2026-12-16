"""Command-line interface for generating the books."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import build, site
from .config import DATA_DIR, DEFAULT_SKIP_IDS, ROOT, read_version

_BOOK_HELP = "which book to build: articles (王孟源文集), transcripts (王孟源访谈), or all"
_TARGET_HELP = (
    "tex writes both LaTeX sources without compiling; pdf compiles the print "
    "layout; epub converts the one-column layout with Pandoc; index writes "
    "index.html with yearly statistics"
)
_CLI_TARGETS = (*build.TARGETS, "index")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m wmybook",
        description="Generate LaTeX, PDF, and EPUB editions and the yearly statistics index.",
    )
    parser.add_argument(
        "book",
        nargs="?",
        default="all",
        choices=(*build.BOOKS, "all"),
        help=_BOOK_HELP,
    )
    parser.add_argument(
        "--target",
        nargs="+",
        choices=_CLI_TARGETS,
        default=("pdf", "epub"),
        help=_TARGET_HELP,
    )
    parser.add_argument("--version", default=None, help="override the version in ./version")
    parser.add_argument(
        "--out-dir", type=Path, default=ROOT, help="directory for generated files"
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DATA_DIR,
        help="directory containing the data files",
    )
    parser.add_argument(
        "--skip",
        nargs="*",
        metavar="ARTICLE_ID",
        default=None,
        help="article ids to omit (defaults to the published skip list)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    version = args.version or read_version()
    books = build.BOOKS if args.book == "all" else (args.book,)
    skip_ids = DEFAULT_SKIP_IDS if args.skip is None else frozenset(args.skip)
    build_options = {
        "out_dir": args.out_dir,
        "data_dir": args.data_dir,
        "skip_ids": skip_ids,
    }

    try:
        targets = list(args.target)
        if "index" in targets:
            print("building index...", file=sys.stderr, flush=True)
            print(
                site.write_index(
                    args.out_dir,
                    version=version,
                    data_dir=args.data_dir,
                )
            )
            targets.remove("index")

        for book in books:
            for target in targets:
                print(f"building {book} ({target})...", file=sys.stderr, flush=True)
                if target == "tex":
                    paths = build.write_all_tex(book, version, **build_options)
                elif target == "pdf":
                    paths = (build.build_pdf(book, version, **build_options),)
                else:
                    paths = (build.build_epub(book, version, **build_options),)
                for path in paths:
                    print(path)
    except build.BuildError as exc:
        parser.error(str(exc))
    return 0


def _entry() -> None:
    sys.exit(main())


if __name__ == "__main__":
    _entry()
