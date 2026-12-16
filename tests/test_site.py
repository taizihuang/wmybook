import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

from wmybook.site import collect_stats, write_index


def transcript_response(name: str, text: str) -> bytes:
    commands = json.dumps([{"s": text}], ensure_ascii=False)
    return (
        f'<meta property="og:title" content="{name}">' + '"commands":' + commands
    ).encode()


class SiteStatsTests(unittest.TestCase):
    def make_data(self, directory: Path) -> None:
        articles = {
            "article": [
                {
                    "id": "1",
                    "date": "2020-01-02 03:04:00",
                    "content": "<p>first article</p>",
                },
                {
                    "id": "2",
                    "date": "2021-02-03 04:05:00",
                    "content": "<p>second</p>",
                },
            ]
        }
        annotations = {
            "annotation": [
                {"id": "1", "date": "2020-03-01", "content": "<p>note</p>"},
                {"id": "2", "date": "2021-04-01", "content": "<p>note</p>"},
                {"id": "2", "date": "2021-05-01", "content": "<p>note</p>"},
            ]
        }
        comments = pd.DataFrame(
            [
                {
                    "comment_date": pd.Timestamp("2020-06-01"),
                    "reply": "a",
                    "latest_reply_date": pd.Timestamp("2020-07-01"),
                    "deleted": False,
                },
                {
                    "comment_date": pd.Timestamp("2020-08-01"),
                    "reply": "",
                    "latest_reply_date": pd.NaT,
                    "deleted": False,
                },
                {
                    "comment_date": pd.Timestamp("2021-01-01"),
                    "reply": "b",
                    "latest_reply_date": pd.NaT,
                    "deleted": False,
                },
                {
                    "comment_date": pd.Timestamp("2021-02-01"),
                    "reply": "c",
                    "latest_reply_date": pd.Timestamp("2021-03-01"),
                    "deleted": True,
                },
            ]
        )
        transcripts = pd.DataFrame(
            {
                "response": [
                    transcript_response("200101[龙行天下]《测试一》", "transcript one"),
                    transcript_response("210101[龙行天下]《测试二》", "two"),
                ]
            }
        )
        (directory / "article.json").write_text(
            json.dumps(articles, ensure_ascii=False), encoding="utf-8"
        )
        (directory / "annotation.json").write_text(
            json.dumps(annotations, ensure_ascii=False), encoding="utf-8"
        )
        comments.to_pickle(directory / "comment.pkl")
        transcripts.to_pickle(directory / "transcript_data.pkl")

    def test_yearly_counts_are_aggregated(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory)
            self.make_data(data_dir)

            stats = collect_stats(data_dir)

        self.assertEqual(stats["years"], [2020, 2021])
        self.assertEqual(stats["series"]["articles"], [1, 1])
        self.assertEqual(stats["series"]["annotations"], [1, 2])
        self.assertEqual(stats["series"]["transcripts"], [1, 1])
        self.assertEqual(stats["series"]["comments"], [2, 2])
        self.assertEqual(stats["series"]["replies"], [1, 2])
        self.assertEqual(stats["replies_fallback"], 1)
        self.assertEqual(stats["totals"]["replies"], 3)
        self.assertEqual(stats["totals"]["transcripts"], 2)
        self.assertEqual(stats["character_counts"], {"articles": 33, "transcripts": 16})
        self.assertEqual(stats["meta"]["articles_annotated"], 2)
        self.assertEqual(stats["meta"]["latest_date"], "2021-05-01")

    def test_index_contains_stats_and_no_placeholders(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data_dir = root / "data"
            data_dir.mkdir()
            self.make_data(data_dir)

            path = write_index(root / "out", version="9.9.9", data_dir=data_dir)

            page = path.read_text(encoding="utf-8")

        self.assertIn("9.9.9", page)
        self.assertIn("2021-05-01", page)
        self.assertIn('"years":[2020,2021]', page)
        self.assertIn('"transcripts":[1,1]', page)
        self.assertIn('"replies_fallback":1', page)
        self.assertIn('"character_counts":{"articles":33,"transcripts":16}', page)
        self.assertIn(
            "https://drive.google.com/drive/folders/1eLq7tAwzfFbfsQbgb4nA7WzRbaSCLOxR",
            page,
        )
        self.assertIn("https://github.com/taizihuang/wmybook/issues", page)
        self.assertIn("中的《勘误说明》", page)
        self.assertNotIn("{{", page)

        soup = BeautifulSoup(page, "html.parser")
        nav_links = soup.select("nav.SITE_NAV a")
        self.assertEqual(
            [link.get_text(strip=True) for link in nav_links],
            ["首页", "最新回复", "最新访谈", "博客搜索", "文集与访谈"],
        )
        self.assertEqual(
            soup.select_one("nav.SITE_NAV a[aria-current='page']")["href"], "./"
        )
        self.assertIsNotNone(
            soup.select_one("main.BODY header.PAGE_HEADER h1.PAGE_TITLE")
        )
        self.assertIsNotNone(soup.select_one("a.BACK_TOP"))


if __name__ == "__main__":
    unittest.main()
