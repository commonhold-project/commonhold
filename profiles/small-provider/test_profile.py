# SPDX-License-Identifier: Apache-2.0
"""Tests that profile.md and the checks ask for the same: python3 -m unittest"""

import re
import unittest
from pathlib import Path

import check
import check_level_1
import check_level_2

PROFILE = (Path(__file__).parent / "profile.md").read_text("utf-8")
SHARED = {"website", "catalogue", "catalogue-json", "catalogue-version"}
SHARED |= {"entry-identifier", "entry-name", "entry-updated", "entry-queries"}
TOOLS = {**check_level_1.TOOLS, **check_level_2.TOOLS}


def listed(level):
    """The names in the tables of a level, as (must, should)."""
    section = re.search(rf"^## {level}\n(.*?)^## ", PROFILE, re.M | re.S).group(1)
    rows = re.findall(r"^\| `([\w-]+)` \| (Must|Should) \| ", section, re.M)
    assert len(rows) == len(re.findall(r"^\| `(?!usp_)", section, re.M)) == len(set(rows))
    return tuple({name for name, word in rows if word == wanted} for wanted in ("Must", "Should"))


class Profile(unittest.TestCase):
    def test_level_0(self):
        self.assertEqual(listed("Level 0"), (set(check.ERRORS), set(check.WARNINGS)))

    def test_level_1(self):
        self.assertEqual(listed("Level 1"), (set(check_level_1.ERRORS) - SHARED, set(check_level_1.WARNINGS)))
        self.assertLessEqual(SHARED, set(check_level_1.ERRORS) & set(check.ERRORS))

    def test_level_2(self):
        shared = set(check_level_2.SHARED)
        self.assertEqual(listed("Level 2"), (set(check_level_2.ERRORS) - shared, set(check_level_2.WARNINGS)))
        self.assertLessEqual(shared, set(check_level_1.ERRORS))
        named = PROFILE.split("### The way to the booking tools\n")[1].split("\n|")[0]
        self.assertEqual(set(re.findall(r"`([\w-]+)`", named)), shared)

    def test_tools(self):
        rows = re.findall(r"^\| `(usp_\w+)` \| (.*?) \|", PROFILE, re.M)
        self.assertEqual({name: set(re.findall(r"`(\w+)`", needed)) for name, needed in rows}, TOOLS)

    def test_versions(self):
        for version in (check.CATALOGUE_VERSION, check_level_1.REVISION, check_level_1.USP):
            self.assertRegex(PROFILE, rf"(?m)^\| \[.*\| {re.escape(version)}\b")


if __name__ == "__main__":
    unittest.main()
