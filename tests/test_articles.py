import unittest
from datetime import datetime

from wmybook.articles import ArticleBook
from wmybook.corpus import Article, Comment, Corpus
from wmybook.layout import PRINT


class ArticleBookTests(unittest.TestCase):
    def sample_corpus(self) -> Corpus:
        article = Article(
            id="1",
            title="标题",
            date=datetime(2020, 1, 2, 3, 4),
            post="<p>正文</p>",
        )
        comments = {
            "1": (
                Comment(
                    nickname="读者",
                    text="问题",
                    date=datetime(2018, 1, 1),
                    reply="回答",
                    reply_date=datetime(2018, 1, 2),
                ),
                Comment(
                    nickname="另一位读者",
                    text="另一个问题",
                    date=datetime(2018, 1, 3),
                    reply="",
                    reply_date=None,
                ),
            )
        }
        return Corpus(articles=(article,), comments=comments, errata={})

    def test_comments_are_numbered_and_rendered(self) -> None:
        document = ArticleBook(self.sample_corpus(), "0.0.0", PRINT).render()
        self.assertIn(r"\section{2条问答}", document)
        self.assertIn("[1.]", document)
        self.assertIn("[2.]", document)
        self.assertIn("回答", document)
        self.assertIn("2020-01-02 03:04", document)

    def test_skip_list_removes_articles(self) -> None:
        document = ArticleBook(
            self.sample_corpus(), "0.0.0", PRINT, frozenset({"1"})
        ).render()
        self.assertNotIn("标题", document)


if __name__ == "__main__":
    unittest.main()
