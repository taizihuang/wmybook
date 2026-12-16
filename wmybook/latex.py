"""Shared LaTeX document scaffolding."""

from __future__ import annotations

from pathlib import Path

from .config import NOTICE_DATE
from .layout import Layout

# Common packages in both editions.  The preamble is kept as a list of lines
# rather than an interpolated triple-quoted string so the layout differences
# stay visible.
_COMMON_PACKAGES = (
    r"\usepackage{ctex}",
    r"\usepackage{graphicx}",
    r"\usepackage{titlesec}",
    r"\usepackage[hyphens]{url}",
    r"\usepackage[colorlinks=true, urlcolor=blue, linkcolor=black]{hyperref}",
    r"\usepackage{geometry}",
    r"\usepackage{cancel}",
)

_FONT_SETUP = (
    r"\setCJKmainfont{SimSun}",
    r"\newCJKfontfamily\Kai{STKaiti}",
    r"\newCJKfontfamily\Hei{SimHei}",
    r"\setcounter{secnumdepth}{0}",
    r"\setcounter{tocdepth}{1}",
    r"\titleformat*{\section}{\centering\Large\bfseries }",
    r"\titleformat*{\subsection}{\centering}",
    r"\titlespacing*{\subsection} {0pt}{0pt}{10ex}",
    r"\geometry{a4paper, scale=0.85}",
)


def preamble(
    *,
    title: str,
    version: str,
    notice: str,
    layout: Layout,
    underline_package: bool,
    placeins: bool,
    cover_pdf: Path | None = None,
) -> str:
    """Return the document preamble, title page, TOC, and copyright notice."""
    lines: list[str] = []

    if layout.two_column:
        lines.append(r"\documentclass[twocolumn]{ctexart}")
    else:
        lines.append(r"\documentclass{ctexart}")
        lines.append(r"\pagenumbering{gobble}")

    lines.append(_COMMON_PACKAGES[0])
    if placeins and not layout.two_column:
        lines.append(r"\usepackage[section]{placeins}")
    lines.extend(_COMMON_PACKAGES[1:])
    if cover_pdf is not None:
        lines.append(r"\usepackage{pdfpages}")
    if underline_package:
        lines.append(r"\usepackage{xeCJKfntef}")
    lines.extend(_FONT_SETUP)
    lines.append(r"\begin{document}")
    if cover_pdf is not None:
        lines.append(
            r"\includepdf[pages=1, pagecommand={\thispagestyle{empty}}]{"
            + cover_pdf.as_posix()
            + "}"
        )
    lines.append(
        r"\begin{titlepage}\vspace*{8cm}\begin{center}{\Huge\bfseries\heiti "
        + title
        + "}(v"
        + version
        + r")\end{center}\end{titlepage}\newpage"
    )
    lines.extend((r"\tableofcontents", r"\newpage", r"\pagestyle{plain}"))

    if layout.two_column:
        lines.extend(
            (
                r"\twocolumn[\begin{@twocolumnfalse}",
                r"\section{说明}",
                rf"\subsection{{ \break {NOTICE_DATE}}}",
            )
        )
    else:
        lines.extend((r"\section{说明}", rf"\subsection{{{NOTICE_DATE}}}"))

    lines.append(notice)
    if layout.two_column:
        lines.append(r"\end{@twocolumnfalse}]")

    return "\n".join(lines) + "\n"


def footer() -> str:
    return "\n\\end{document}\n"
