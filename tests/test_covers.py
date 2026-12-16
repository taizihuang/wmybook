import unittest
from pathlib import Path

from wmybook.articles import ArticleBook
from wmybook.build import _epub_command
from wmybook.config import cover_asset
from wmybook.corpus import Corpus
from wmybook.layout import EPUB, PRINT
from wmybook.transcripts import TranscriptBook


class CoverTests(unittest.TestCase):
    def test_pdf_renders_include_the_matching_vector_cover(self) -> None:
        articles = ArticleBook(
            Corpus(articles=(), comments={}, errata={}), "0.0.0", PRINT
        ).render()
        transcripts = TranscriptBook((), "0.0.0", PRINT).render()

        self.assertIn(r"\usepackage{pdfpages}", articles)
        self.assertIn(
            r"\includepdf[pages=1, pagecommand={\thispagestyle{empty}}]"
            r"{covers/truth-and-logic_essays.pdf}",
            articles,
        )
        self.assertIn(
            r"\includepdf[pages=1, pagecommand={\thispagestyle{empty}}]"
            r"{covers/truth-and-logic_interviews.pdf}",
            transcripts,
        )

    def test_epub_tex_leaves_cover_insertion_to_pandoc(self) -> None:
        articles = ArticleBook(
            Corpus(articles=(), comments={}, errata={}), "0.0.0", EPUB
        ).render()
        transcripts = TranscriptBook((), "0.0.0", EPUB).render()

        self.assertNotIn(r"\includepdf", articles)
        self.assertNotIn(r"\includepdf", transcripts)

    def test_epub_command_uses_the_matching_cover_image(self) -> None:
        out_dir = Path("/tmp/wmybook-test")
        for book in ("articles", "transcripts"):
            command = _epub_command(
                book, out_dir / "book_epub.tex", out_dir / "book.epub"
            )
            self.assertIn(
                f"--epub-cover-image={cover_asset(book, 'png').resolve()}", command
            )


if __name__ == "__main__":
    unittest.main()
