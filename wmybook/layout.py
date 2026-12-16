"""Output layouts used by the LaTeX renderers."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Layout:
    """A LaTeX layout and the files it produces.

    ``print`` is the two-column book layout that is compiled to PDF.  The
    ``epub`` layout is the one-column variant that is converted with Pandoc.
    """

    key: str
    suffix: str
    two_column: bool
    link_footnotes: bool


PRINT = Layout(key="print", suffix="", two_column=True, link_footnotes=True)
EPUB = Layout(key="epub", suffix="_epub", two_column=False, link_footnotes=False)
LAYOUTS = {layout.key: layout for layout in (PRINT, EPUB)}
