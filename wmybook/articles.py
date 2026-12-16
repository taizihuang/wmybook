"""Render the essay collection (王孟源文集) as a LaTeX document."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .config import BOOK_TITLE, DEFAULT_SKIP_IDS, ROOT, cover_asset
from .corpus import Article, Corpus
from .latex import footer, preamble
from .layout import Layout
from .markup import (
    COMMENT_REPLACEMENTS,
    apply_replacements,
    article_to_latex,
    convert_legacy_comment_links,
    escape_article_text,
    linkify_urls,
)

ARTICLE_NOTICE = (
    "本书版权归属于王孟源(https://blog.udn.com/MengyuanWang/article)，"
    r"采用 \href{https://creativecommons.org/licenses/by-nc-nd/4.0/legalcode.zh-Hans}"
    "{CC BY-NC-ND 4.0} 协议开源，供读者免费阅读。\n\n"
    "王孟源博客镜像网址为 https://wmyblog.site 。本书网址为 "
    "https://book.wmyblog.site ，用于发布修订说明。"
)

_COMMENT_LINK_DATE = datetime(2017, 12, 1, 0, 0)


@dataclass
class ArticleBook:
    corpus: Corpus
    version: str
    layout: Layout
    skip_ids: frozenset[str] = DEFAULT_SKIP_IDS

    def render(self) -> str:
        parts = [
            preamble(
                title=BOOK_TITLE,
                version=self.version,
                notice=ARTICLE_NOTICE,
                layout=self.layout,
                underline_package=True,
                placeins=True,
                cover_pdf=(
                    cover_asset("articles", "pdf").relative_to(ROOT)
                    if self.layout.two_column
                    else None
                ),
            )
        ]
        for article in reversed(self.corpus.articles):
            if article.id in self.skip_ids:
                continue
            parts.append(self._render_article(article))
            parts.append(self._render_comments(article))
        parts.append(footer())
        return "".join(parts)

    def _render_article(self, article: Article) -> str:
        title = (
            f"\\href{{https://wmyblog.site/html/{article.id}.html}}"
            f"{{{escape_article_text(article.title)}}}"
        )
        date = article.date.strftime("%Y-%m-%d %H:%M")

        if self.layout.two_column:
            heading = (
                "\n\\twocolumn[\\begin{@twocolumnfalse}\n"
                f"\\section{{{title}}}\n"
                f"\\subsection{{ \\break {date}}}\n"
                "\\end{@twocolumnfalse}]"
            )
        else:
            heading = f"\\newpage\n\\section{{{title}}}\n\\subsection{{{date}}}\n"

        post = heading + article_to_latex(
            article.post, link_footnotes=self.layout.link_footnotes
        )

        for pattern, replacement in self.corpus.errata.get(article.id, ()):
            post = pattern.sub(replacement, post)
        return post

    def _render_comments(self, article: Article) -> str:
        comments = self.corpus.comments.get(article.id, ())
        parts = [f"\\section{{{len(comments)}条问答}}\n\n"]

        for number, comment in enumerate(comments, start=1):
            nickname = comment.nickname
            text = comment.text.replace("\n", "\n\n").replace("\\", "//")
            comment_date = comment.date.strftime("%Y/%m/%d %H:%M")
            reply = comment.reply.replace("<br>", "<br><br>")
            reply_date = (
                ""
                if comment.reply_date is None
                else comment.reply_date.strftime("%Y/%m/%d %H:%M")
            )

            if comment.date > _COMMENT_LINK_DATE:
                text = linkify_urls(text, link_footnotes=self.layout.link_footnotes)
                reply = linkify_urls(reply, link_footnotes=self.layout.link_footnotes)
            else:
                text = convert_legacy_comment_links(
                    text, link_footnotes=self.layout.link_footnotes
                )
                reply = convert_legacy_comment_links(
                    reply, link_footnotes=self.layout.link_footnotes
                )

            nickname = apply_replacements(nickname, COMMENT_REPLACEMENTS)
            text = apply_replacements(text, COMMENT_REPLACEMENTS)
            reply = apply_replacements(reply, COMMENT_REPLACEMENTS)

            if reply != "":
                parts.append(
                    "\\textit{\\hfill\\noindent\\small "
                    f"{comment_date} 提问；{reply_date} 回答}}\n\n"
                )
                parts.append(
                    f"{{\\noindent[{number}.]\\ \\ \\ \\ \\Kai {nickname} 问：{text}}}\n\n"
                )
                parts.append(f"{{\\Hei 答}}：{reply}\\\\\n\n")
            else:
                parts.append(
                    "\\textit{\\hfill\\noindent\\small "
                    f"{comment_date} 提问}}\n\n"
                )
                parts.append(
                    f"{{\\noindent[{number}.]\\ \\ \\ \\ \\Kai {nickname} 问：{text}}}\n\n"
                )

        content = "".join(parts)
        content = content.replace("\n\\\\\n", "\n\n")
        content = content.replace("答}：\n\n", "答}：\n")
        content = content.replace("\\(\\^{}o\\^{})/~", "")
        content = content.replace("disagree  : {", "disagree :")
        content = content.replace(
            "/noteshare?id=a21f4c3f44eeea0f3f86e7948512525d&sub=40E2F646692742EB87CDF9103F",
            "",
        )
        return content
