import json
import unittest

from wmybook.transcripts import (
    extract_document_title,
    extract_transcript_text,
    transcript_date,
)


class TranscriptExtractionTests(unittest.TestCase):
    def test_all_text_commands_are_collected(self) -> None:
        commands = json.dumps(
            [
                {"t": "is", "s": "甲\n"},
                {"t": "is", "s": "乙"},
                {"t": "is", "s": "\u0003\n"},
            ]
        )
        document = '"commands":' + commands

        self.assertEqual(extract_transcript_text(document), "甲\n乙")

    def test_whitespace_only_command_is_kept(self) -> None:
        document = '"commands":' + json.dumps([{"s": "\n"}])
        self.assertEqual(extract_transcript_text(document), "\n")

    def test_title_date_and_name_parsing(self) -> None:
        document = (
            '<meta property="og:title" '
            'content="240101[龙行天下]《标题》">'
        )
        name = extract_document_title(document)
        self.assertEqual(name, "240101[龙行天下]《标题》")
        self.assertEqual(transcript_date(name), "2024/01/01")

    def test_date_requires_a_six_digit_prefix(self) -> None:
        with self.assertRaises(ValueError):
            transcript_date("not-a-date[龙行天下]")


if __name__ == "__main__":
    unittest.main()
