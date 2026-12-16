"""Conversions from the blog's legacy HTML fragments to LaTeX."""

from __future__ import annotations

import html
import re

from bs4 import BeautifulSoup
from bs4.element import Comment as HtmlComment, Doctype, NavigableString, Tag

# The legacy comment text uses a handful of HTML entities and inline math
# symbols.  The substitutions are deliberately ordered: entities are decoded
# before LaTeX characters are escaped.
_ENTITY_REPLACEMENTS = (
    ("&amp;", "&"),
    ("&lt;", "<"),
    ("&gt;", ">"),
    ("&rdquo;", '"'),
    ("&ldquo;", '"'),
    ("&middot;", "·"),
    ("&mdash;", "-"),
)
_PARAGRAPH_REPLACEMENTS = (
    ("<p>", "\n"),
    ("</p>", "\n"),
    ("<br>", "\n"),
    ("<br/>", "\n"),
)
_LATEX_REPLACEMENTS = (
    ("%", "\\%"),
    ("$", "\\$"),
    ("&", "\\&"),
    ("#", "\\#"),
    ("^", "\\^"),
    ("_", "\\_"),
    ("===", "="),
)
_STRIKE_REPLACEMENTS = (
    ("<strike>", ""),
    ("</strike>", ""),
)
_MATH_REPLACEMENTS = (
    ("σ", "$\\sigma$"),
    ("θ", "$\\theta$"),
    ("r\\^2", "$r^2$"),
    ("λ", "$\\lambda$"),
    ("π", "$\\pi$"),
    ("r\\^4", "$r^4$"),
    ("∝", "$\\propto$"),
    ("ρ", "$\\rho$"),
    ("≈", "$\\approx$"),
    ("\\^", "\\^{}"),
)
COMMENT_REPLACEMENTS = (
    _ENTITY_REPLACEMENTS
    + _PARAGRAPH_REPLACEMENTS
    + _LATEX_REPLACEMENTS
    + _STRIKE_REPLACEMENTS
    + _MATH_REPLACEMENTS
)
ARTICLE_TEXT_REPLACEMENTS = _LATEX_REPLACEMENTS + _MATH_REPLACEMENTS

# Transcripts are plain text plus a few inline tags; they do not use the
# essay-specific math/entity substitutions above.
TRANSCRIPT_REPLACEMENTS = (
    ("&lt;", "<"),
    ("&gt;", ">"),
    ("&amp;", "&"),
    ("<p>", "\n"),
    ("</p>", "\n"),
    ("<br>", "\n"),
    ("<br/>", "\n"),
    ("%", "\\%"),
    ("$", "\\$"),
    ("&", "\\&"),
    ("#", "\\#"),
    ("^", "\\^"),
    ("_", "\\_"),
    ("===", "="),
    ("<h2>", "\\section{\\ \\ \\ \\ "),
    ("</h2>", "\\ \\ \\ \\ }"),
    ("≈", "$\\approx$"),
)


def apply_replacements(text: str, replacements: tuple[tuple[str, str], ...]) -> str:
    for old, new in replacements:
        text = text.replace(old, new)
    return text


# --- Essay HTML -------------------------------------------------------------

# These images exist as PNG but older posts refer to the JPEG variant.
_PNG_IMAGES = frozenset(
    {
        "f_26462958_1",
        "f_25350703_1",
        "2f50f0bffaf439ca5adac6dffafb4618",
        "ba77ae1763533d27063da5a3a6da38e0",
        "1255f7d9f3d7178b872880a1ffb96277",
        "1e42c210bafb4887d03c25669817fcd7",
        "14f1704e177d6c3985238567b5a613c0",
        "29e192984e9ce0086e88a98be3705562",
        "ab6f21134e7dcba1cfbf2e494200f9ef",
        "d39156c719714a726b82aae6048a3c41",
        "b314bf52394928e7e7fb213264129366",
        "d400eb09ec690963cfd6d651805ad4f0",
        "c624e9ae06a66f951f3d346c7698e9a3",
    }
)


def escape_article_text(text: str) -> str:
    return apply_replacements(text, ARTICLE_TEXT_REPLACEMENTS)


def _image_path(source: str) -> str:
    filename = source.replace("\r", "").replace("\n", "").split("/")[-1]
    filename = filename.replace(".gif", ".jpg")
    stem = filename.rsplit(".", 1)[0]
    if filename.endswith(".jpg") and stem in _PNG_IMAGES:
        filename = f"{stem}.png"
    return f"./img/{filename}"


class _ArticleRenderer:
    """Render a BeautifulSoup tree to LaTeX.

    Rendering at the tree level avoids the old greedy regular expressions,
    which broke when several ``<em>``/``<strong>``/``<span>`` tags appeared in
    one article and could leave unbalanced LaTeX groups.
    """

    def __init__(self, *, link_footnotes: bool) -> None:
        self.link_footnotes = link_footnotes

    def render(self, node: Tag | NavigableString) -> str:
        if isinstance(node, (HtmlComment, Doctype)):
            return ""
        if isinstance(node, NavigableString):
            return escape_article_text(str(node))
        if not isinstance(node, Tag):
            return ""

        name = node.name.lower()
        if name in {"script", "style"}:
            return ""
        if name == "br":
            return "\n"
        if name == "img":
            return self._image(node)
        if name == "a":
            return self._link(node)
        if name == "strong":
            return "{\\centering\\Hei{" + self.children(node) + "}}"
        if name == "em":
            return self.children(node)
        if name == "span":
            return self._span(node)
        if name in {"strike", "s", "font", "code"}:
            return self.children(node)
        if name == "sub":
            return "\\textsubscript{" + self.children(node) + "}"
        if name == "sup":
            return "\\textsuperscript{" + self.children(node) + "}"
        if name == "table":
            # The one table in the archive is replaced by a screenshot through
            # errata.json; keep the raw markup so that rule can still match.
            return str(node)
        if name == "ol":
            return self._list(node, "enumerate")
        if name == "ul":
            return self._list(node, "itemize")
        if name == "li":
            return "\\item " + self.children(node)
        if name in {"p", "div", "h2"}:
            return "\n" + self.children(node) + "\n"
        return self.children(node)

    def children(self, node: Tag) -> str:
        return "".join(self.render(child) for child in node.children)

    def _span(self, node: Tag) -> str:
        rendered = self.children(node)
        style = str(node.get("style", ""))
        if "標楷體" in style:
            rendered = "{\\Kai{" + rendered + "}}"
        if "underline" in style:
            rendered = "\\CJKunderline{" + rendered + "}"
        return rendered

    def _link(self, node: Tag) -> str:
        href = node.get("href")
        if not href:
            return self.children(node)

        label_text = node.get_text().strip()
        label = (
            "链接"
            if label_text.startswith(("http://", "https://"))
            else self.children(node).strip() or "链接"
        )
        url = escape_article_text(str(href))
        if self.link_footnotes:
            return f"\\href{{{url}}}{{{label}\\footnote{{\\url{{{url}}}}}}}"
        return f"\\href{{{url}}}{{{label}}}"

    def _image(self, node: Tag) -> str:
        source = node.get("src")
        if not source:
            return ""
        path = _image_path(str(source))
        if path in {"./img/empty.png", "./img/empty.jpg"}:
            return ""
        return (
            r"\begin{figure}[h]\centering\includegraphics"
            rf"[width = 0.9\linewidth]{{{path}}}\end{{figure}}"
        )

    def _list(self, node: Tag, environment: str) -> str:
        items: list[str] = []
        for child in node.children:
            if isinstance(child, Tag) and child.name.lower() == "li":
                items.append("\\item " + self.children(child) + "\n")
            else:
                rendered = self.render(child)
                if rendered.strip():
                    items.append(rendered)
        return (
            f"\n\\begin{{{environment}}}\n"
            + "".join(items)
            + f"\\end{{{environment}}}\n"
        )


def article_to_latex(article_html: str, *, link_footnotes: bool) -> str:
    """Convert an article body (article plus its addenda) to LaTeX."""
    soup = BeautifulSoup(article_html, features="lxml")
    root = soup.body or soup
    return _ArticleRenderer(link_footnotes=link_footnotes).children(root)


# --- Comment links ----------------------------------------------------------

_URL = re.compile(
    r"(https?:\/\/(www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b"
    r"[-a-zA-Z0-9()@:%_\+.~#?&\/\/=]*)"
)
_LEGACY_COMMENT_ANCHOR = re.compile(r'<a\ +href="(.+?)".*?>(http)?(.+?)<.*?\/a>')


def linkify_urls(text: str, *, link_footnotes: bool) -> str:
    replacement = (
        r"\\href{\1}{链接\\footnote{\\url{\1}}}"
        if link_footnotes
        else r"\\href{\1}{链接}"
    )
    return _URL.sub(replacement, text)


def convert_legacy_comment_links(text: str, *, link_footnotes: bool) -> str:
    replacement = (
        r"\\href{\1}{链接\\footnote{\\url{\1}}}"
        if link_footnotes
        else r"\\href{\1}{链接}"
    )
    return _LEGACY_COMMENT_ANCHOR.sub(replacement, text)


# --- Transcripts ------------------------------------------------------------

_TRANSCRIPT_ANCHOR = re.compile(r"<a href=(.*?) style.*?>(.*?)<\/a>")
_TRANSCRIPT_IMG = re.compile(
    r'<img\s+src=(?:"([^"]*)"|([^\s>]+))(?:\s+[^>]*)?>'
)
_CODECOGS_PREFIX = "https://latex.codecogs.com/svg.image?"


def _transcript_image(match: re.Match[str]) -> str:
    source = match.group(1) or match.group(2)

    # The transcript export turns a math formula into a remote image.  It
    # contains LaTeX (including backslashes) and cannot be fetched while
    # building an offline book, so restore it as inline math.
    if source.startswith(_CODECOGS_PREFIX):
        formula = html.unescape(source[len(_CODECOGS_PREFIX) :])
        formula = formula.replace("\\&", "&").replace("\\^", "^").replace("\\_", "_")
        if formula.startswith("&space;"):
            formula = formula[len("&space;") :]
        return f"${formula}$"

    source = source.replace("\\_", "_")
    return (
        r"\begin{figure}[h]\centering\includegraphics"
        rf"[width = 0.9\linewidth]{{{source}}}\end{{figure}}"
    )


def transcript_to_latex(text: str, *, link_footnotes: bool) -> str:
    text = apply_replacements(text, TRANSCRIPT_REPLACEMENTS)
    replacement = (
        r"\\href{\1}{\2\\footnote{\\url{\1}}}"
        if link_footnotes
        else r"\\href{\1}{\2}"
    )
    text = _TRANSCRIPT_ANCHOR.sub(replacement, text)
    return _TRANSCRIPT_IMG.sub(_transcript_image, text)
