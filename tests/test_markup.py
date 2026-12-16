import unittest

from wmybook.markup import article_to_latex, transcript_to_latex


class ArticleMarkupTests(unittest.TestCase):
    def test_headings_links_and_inline_markup(self) -> None:
        source = (
            '<p>Hello <span style="font-family:標楷體">楷</span> '
            "<strong>bold</strong> &amp; 50% "
            '<a href="https://example.com/a_b">link</a></p>'
        )

        result = article_to_latex(source, link_footnotes=True)

        self.assertIn(r"{\Kai{楷}}", result)
        self.assertIn(r"{\centering\Hei{bold}}", result)
        self.assertIn(r"50\%", result)
        self.assertIn(
            r"\href{https://example.com/a\_b}"
            r"{link\footnote{\url{https://example.com/a\_b}}}",
            result,
        )
        self.assertNotIn("<p>", result)

    def test_url_labels_are_replaced_but_keep_the_footnote(self) -> None:
        result = article_to_latex(
            '<p><a href="https://example.com">https://example.com</a></p>',
            link_footnotes=True,
        )
        self.assertIn(
            r"\href{https://example.com}{链接\footnote{\url{https://example.com}}}",
            result,
        )

    def test_image_paths_are_localized(self) -> None:
        result = article_to_latex(
            '<p><img src="https://example.com/images/a.jpg"/></p>',
            link_footnotes=True,
        )
        self.assertIn(
            r"\includegraphics[width = 0.9\linewidth]{./img/a.jpg}",
            result,
        )

    def test_multiple_inline_tags_keep_all_text_and_balance_braces(self) -> None:
        source = (
            "<p><em><strong>one</strong></em> middle "
            "<em><strong>two</strong></em></p>"
        )
        result = article_to_latex(source, link_footnotes=True)
        self.assertIn("one", result)
        self.assertIn("two", result)
        self.assertEqual(result.count("{"), result.count("}"))

    def test_epub_links_have_no_footnotes(self) -> None:
        result = article_to_latex(
            '<p><a href="https://example.com">text</a></p>',
            link_footnotes=False,
        )
        self.assertIn(r"\href{https://example.com}{text}", result)
        self.assertNotIn("footnote", result)


class TranscriptMarkupTests(unittest.TestCase):
    def test_transcript_links_and_images(self) -> None:
        source = (
            "<p>看<a href=https://wmyblog.site/html/123.html style=color:blue>博客</a> "
            "<img src=./img/a_b.png></p>"
        )
        result = transcript_to_latex(source, link_footnotes=True)

        self.assertIn(
            r"\href{https://wmyblog.site/html/123.html}"
            r"{博客\footnote{\url{https://wmyblog.site/html/123.html}}}",
            result,
        )
        self.assertIn(r"includegraphics[width = 0.9\linewidth]{./img/a_b.png}", result)

    def test_remote_math_image_becomes_inline_math(self) -> None:
        source = (
            "<p><img src=https://latex.codecogs.com/svg.image?"
            r"&space;\frac{\pi^3}{32} style=display:math></p>"
        )
        result = transcript_to_latex(source, link_footnotes=True)
        self.assertIn(r"$\frac{\pi^3}{32}$", result)
        self.assertNotIn("codecogs", result)


if __name__ == "__main__":
    unittest.main()
