import unittest

from src.base62 import decode, encode


class Base62Tests(unittest.TestCase):
    def test_encode_zero(self):
        self.assertEqual(encode(0), "0")

    def test_encode_single_digits(self):
        alphabet = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
        for value, character in enumerate(alphabet):
            with self.subTest(value=value):
                self.assertEqual(encode(value), character)

    def test_encode_base_boundaries(self):
        self.assertEqual(encode(62), "10")
        self.assertEqual(encode(62**2 - 1), "ZZ")
        self.assertEqual(encode(62**2), "100")

    def test_round_trip_large_integer(self):
        value = 62**40 + 12345678901234567890
        self.assertEqual(decode(encode(value)), value)

    def test_decode_leading_zeroes(self):
        self.assertEqual(decode("000a"), 10)

    def test_encode_rejects_negative_integer(self):
        with self.assertRaises(ValueError):
            encode(-1)

    def test_encode_rejects_non_integer(self):
        for value in (1.5, "12", True):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    encode(value)

    def test_decode_rejects_empty_string(self):
        with self.assertRaises(ValueError):
            decode("")

    def test_decode_rejects_invalid_character(self):
        for value in ("abc-", "é"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    decode(value)

    def test_decode_rejects_non_string(self):
        with self.assertRaises(TypeError):
            decode(123)


if __name__ == "__main__":
    unittest.main()
