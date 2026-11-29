import unittest

from src.shortener import Shortener
from test_shortener import ShortenerTests


class HashBackendContractTests(unittest.TestCase):
    def test_shortener_contract_for_each_backend(self):
        url = "https://example.com/a?query=value#fragment"
        for backend in ("chaining", "linear"):
            with self.subTest(backend=backend):
                shortener = Shortener(backend=backend)
                first_code = shortener.shorten(url)

                self.assertEqual(first_code, "0")
                self.assertEqual(shortener.shorten(url), first_code)
                self.assertEqual(shortener.expand(first_code), url)
                self.assertEqual(
                    shortener.shorten("https://example.com/i"),
                    "1",
                )

    def test_linear_backend_rejects_unknown_backend_name(self):
        with self.assertRaises(ValueError):
            Shortener(backend="unknown")


class LinearShortenerExistingContractTests(ShortenerTests):
    """Run every unchanged shortener contract against the linear backend."""

    def setUp(self):
        self.shortener = Shortener(backend="linear")


if __name__ == "__main__":
    unittest.main()
