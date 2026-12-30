# SPDX-License-Identifier: Apache-2.0
"""Tests for ed25519.py: python3 -m unittest"""

import unittest

import ed25519

# Section 7.1 of RFC 8032: seed, public key, message, signature.
EXAMPLES = [
    (
        "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
        "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
        "",
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
        "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b",
    ),
    (
        "4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb",
        "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c",
        "72",
        "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da"
        "085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00",
    ),
]


class Signatures(unittest.TestCase):
    def test_examples_of_the_standard(self):
        for example in EXAMPLES:
            seed, key, message, signature = map(bytes.fromhex, example)
            self.assertEqual(ed25519.public(seed), key)
            self.assertEqual(ed25519.sign(seed, message), signature)
            self.assertTrue(ed25519.verify(key, message, signature))

    def test_wrong_signatures(self):
        seed, key, message, signature = map(bytes.fromhex, EXAMPLES[1])
        self.assertFalse(ed25519.verify(key, b"other", signature))
        self.assertFalse(ed25519.verify(ed25519.public(bytes(32)), message, signature))
        for changed in (signature[:-1], signature[:-1] + b"\x80", bytes([signature[0] ^ 1]) + signature[1:]):
            self.assertFalse(ed25519.verify(key, message, changed))


if __name__ == "__main__":
    unittest.main()
