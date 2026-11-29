import unittest

from src.shortener import Shortener


class ShortenerTests(unittest.TestCase):
    def setUp(self):
        self.shortener = Shortener()

    def test_first_url_receives_code_zero(self):
        code = self.shortener.shorten("https://example.com/first")

        self.assertEqual(code, "0")
        self.assertEqual(
            self.shortener.expand(code), "https://example.com/first"
        )

    def test_repeated_url_returns_existing_code(self):
        url = "https://example.com/path?query=value#section"

        first_code = self.shortener.shorten(url)
        repeated_code = self.shortener.shorten(url)

        self.assertEqual(repeated_code, first_code)

    def test_distinct_urls_receive_distinct_codes(self):
        first_code = self.shortener.shorten("https://example.com/first")
        second_code = self.shortener.shorten("https://example.com/second")

        self.assertNotEqual(first_code, second_code)

    def test_urls_with_same_initial_hash_remain_distinct(self):
        first_url = "https://example.com/a"
        second_url = "https://example.com/i"

        first_code = self.shortener.shorten(first_url)
        second_code = self.shortener.shorten(second_url)

        self.assertNotEqual(first_code, second_code)
        self.assertEqual(self.shortener.expand(first_code), first_url)
        self.assertEqual(self.shortener.expand(second_code), second_url)

    def test_query_and_fragment_are_preserved_exactly(self):
        url = "https://example.com/path?query=value#section"

        code = self.shortener.shorten(url)

        self.assertEqual(self.shortener.expand(code), url)

    def test_rejects_empty_or_whitespace_urls(self):
        for url in ("", " ", "https://example.com/path with space"):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    self.shortener.shorten(url)

    def test_rejects_unsupported_scheme_and_missing_host(self):
        for url in (
            "ftp://example.com/file",
            "http:///missing-host",
            "http:/missing-host",
            "/relative/path",
        ):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    self.shortener.shorten(url)

    def test_accepts_url_at_maximum_length(self):
        prefix = "https://example.com/"
        url = prefix + "a" * (2048 - len(prefix))

        code = self.shortener.shorten(url)

        self.assertEqual(self.shortener.expand(code), url)

    def test_rejects_url_longer_than_maximum_length(self):
        prefix = "https://example.com/"
        url = prefix + "a" * (2049 - len(prefix))

        with self.assertRaises(ValueError):
            self.shortener.shorten(url)

    def test_rejects_non_string_url(self):
        for url in (None, 42):
            with self.subTest(url=url):
                with self.assertRaises(TypeError):
                    self.shortener.shorten(url)

    def test_rejects_invalid_code(self):
        with self.assertRaises(ValueError):
            self.shortener.expand("abc-")

    def test_unknown_code_raises_key_error(self):
        with self.assertRaises(KeyError):
            self.shortener.expand("abc")


if __name__ == "__main__":
    unittest.main()
