import unittest

from wmybook.corpus import parse_errata_rule


class ErrataParsingTests(unittest.TestCase):
    def test_tuple_literal_is_parsed(self) -> None:
        self.assertEqual(
            parse_errata_rule("(r'foo', r'bar')"),
            ("foo", "bar"),
        )

    def test_code_is_not_executed(self) -> None:
        with self.assertRaises(ValueError):
            parse_errata_rule("__import__('os').system('echo pwn')")

    def test_wrong_shape_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            parse_errata_rule("('only-one',)")


if __name__ == "__main__":
    unittest.main()
