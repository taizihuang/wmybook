import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from wmybook.corpus import clean_text, load_articles


class CorpusTextTests(unittest.TestCase):
    def test_control_characters_are_removed(self) -> None:
        self.assertEqual(clean_text("长\x00夜\x14"), "长夜")

    def test_normal_text_is_preserved(self) -> None:
        self.assertEqual(clean_text("第一行\n第二行"), "第一行\n第二行")


class ArticleJsonTests(unittest.TestCase):
    def test_article_and_annotations_are_merged_by_note_number(self) -> None:
        article = {
            "article": [
                {
                    "id": "1",
                    "title": "标题",
                    "content": "正文",
                    "date": "2020-01-02 03:04:00",
                }
            ]
        }
        annotations = {
            "annotation": [
                {
                    "id": "1",
                    "title": "标题 | 后注2",
                    "content": "后注二",
                    "date": "2020-01-03",
                    "md5": "1_note2",
                },
                {
                    "id": "1",
                    "title": "标题 | 后注10",
                    "content": "后注十",
                    "date": "2020-01-04",
                    "md5": "1_note10",
                },
                {
                    "id": "1",
                    "title": "标题 | 后注1",
                    "content": "后注一",
                    "date": "2020-01-05",
                    "md5": "1_note1",
                },
            ]
        }
        with tempfile.TemporaryDirectory() as directory:
            article_path = Path(directory) / "article.json"
            annotation_path = Path(directory) / "annotation.json"
            article_path.write_text(json.dumps(article, ensure_ascii=False), encoding="utf-8")
            annotation_path.write_text(
                json.dumps(annotations, ensure_ascii=False), encoding="utf-8"
            )

            articles = load_articles(article_path, annotation_path)

        self.assertEqual(len(articles), 1)
        merged = articles[0]
        self.assertEqual(merged.id, "1")
        self.assertEqual(merged.title, "标题")
        self.assertEqual(merged.date, datetime(2020, 1, 2, 3, 4))
        self.assertEqual(merged.post, "正文后注一后注二后注十")


if __name__ == "__main__":
    unittest.main()
