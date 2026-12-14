import unittest
from transforms import transform


class TransformTests(unittest.TestCase):
    def test_known_vectors(self):
        examples = (
            ("Caesar", "Hello, 123!", "3", "Khoor, 123!"),
            ("ROT13", "Hello!", "", "Uryyb!"),
            ("Vigenère", "ATTACK AT DAWN", "LEMON", "LXFOPV EF RNHR"),
            ("XOR", "AB", "2A", "6B68"),
            ("Base64", "Hello", "", "SGVsbG8="),
            ("Base32", "Hello", "", "JBSWY3DP"),
            ("Hex", "AB", "", "4142"),
            ("ASCII", "HI", "", "72 73"),
            ("URL", "hello world & Python", "", "hello%20world%20%26%20Python"),
        )
        for mode, source, key, expected in examples:
            with self.subTest(tool=mode):
                self.assertEqual(transform(mode, source, key), expected)
                self.assertEqual(transform(mode, expected, key, True), source)

    def test_caesar_directions(self):
        self.assertEqual(transform("Caesar", "KHOOR", "3"), "NKRRU")
        self.assertEqual(transform("Caesar", "KHOOR", "3", True), "HELLO")
        self.assertEqual(transform("Caesar", "XYZ", "3"), "ABC")
        self.assertEqual(transform("Caesar", "ABC", "3", True), "XYZ")
        for shift in ("-3", "26", "3.5"):
            with self.assertRaisesRegex(ValueError, "0 to 25"):
                transform("Caesar", "KHOOR", shift)

    def test_crypto_hack_ascii_format(self):
        self.assertEqual(transform("ASCII", "[72, 73]", reverse=True), "HI")

    def test_unicode(self):
        for mode, key in (("Base64", ""), ("Base32", ""), ("Hex", ""), ("URL", ""), ("XOR", "2A")):
            with self.subTest(tool=mode):
                text = "Hello, المغرب 🐈"
                self.assertEqual(transform(mode, transform(mode, text, key), key, True), text)

    def test_aes(self):
        key = "12" * 32
        cipher = transform("AES-GCM", "Secret", key)
        self.assertNotEqual(cipher, transform("AES-GCM", "Secret", key))
        self.assertEqual(transform("AES-GCM", cipher, key, True), "Secret")
        with self.assertRaisesRegex(ValueError, "Wrong key"):
            transform("AES-GCM", cipher, "AB" * 32, True)

    def test_invalid_input(self):
        for mode, value, key in (
            ("ASCII", "128", ""), ("Base32", "!", ""), ("Base64", "!", ""),
            ("Hex", "GG", ""), ("Vigenère", "text", "k3y"), ("Caesar", "text", "!"),
            ("XOR", "text", "ABC"), ("URL", "%zz", ""), ("AES-GCM", "text", "AA"),
        ):
            with self.subTest(tool=mode):
                with self.assertRaises(ValueError):
                    transform(mode, value, key, True)


if __name__ == "__main__":
    unittest.main()

