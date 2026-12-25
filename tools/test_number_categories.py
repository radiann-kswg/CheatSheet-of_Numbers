"""数字ページとビューアーに掲載する数の分類の回帰検査。"""

import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class NumberCategoriesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        index = json.loads((ROOT / "assets/numbers-index.json").read_text(encoding="utf-8"))
        cls.rows = {row["n"]: row for row in index["numbers"]}
        cls.children = {item["key"] for item in index["filters"]["properties"]
                        if item.get("parent") == "prime"}

    def numbers(self, key):
        return {n for n, row in self.rows.items() if key in row["propertyFilters"]}

    def page(self, n):
        return (ROOT / self.rows[n]["path"]).read_text(encoding="utf-8")

    def test_issue_65(self):
        counts = dict(friedman=27, vampire=5, keith=10, weird=2, giuga=3, amicable=4,
                      betrothed=8, taxicab_two=1, pierpont_prime=21, proth_prime=21, leyland_prime=2)
        self.assertEqual({k: len(self.numbers(k)) for k in counts}, counts)
        matches = {n for n, row in self.rows.items() if "65" in row.get("issueSnippets", {})}
        self.assertEqual(matches, set().union(*(self.numbers(k) for k in counts)))
        self.assertEqual(len(matches), 86)
        self.assertEqual(self.numbers("taxicab_two"), {1729})
        self.assertEqual(self.numbers("giuga"), {30, 858, 1722})
        self.assertEqual(self.numbers("weird"), {70, 836})
        self.assertTrue({2, 3} <= self.numbers("pierpont_prime"))

    def test_every_property_filter_has_a_group(self):
        index = json.loads((ROOT / "assets/numbers-index.json").read_text(encoding="utf-8"))
        defs = index["filters"]["properties"]
        top = [d["key"] for d in defs if "parent" not in d]
        self.assertEqual(top[:5], ["special", "prime", "composite", "even", "odd"])
        self.assertTrue(all(key.startswith("group_") for key in top[5:]), top[5:])
        self.assertLessEqual({d["parent"] for d in defs if "parent" in d}, set(top))

    def test_prime_subsets(self):
        self.assertEqual(len(self.children), 22)
        primes = self.numbers("prime")
        subtypes = set().union(*(self.numbers(k) for k in self.children))
        self.assertLessEqual(subtypes, primes)
        self.assertEqual((len(primes), len(subtypes)), (303, 293))
        self.assertEqual(self.numbers("leyland_prime"), {17, 593})
        self.assertEqual(len(self.numbers("proth_prime") | self.numbers("leyland_prime")), 22)
        self.assertEqual(len(self.numbers("proth_prime") | self.numbers("square")), 66)

    def test_friedman_digits_and_fangs(self):
        self.assertLessEqual(self.numbers("vampire"), self.numbers("friedman"))
        for n in self.numbers("friedman"):
            lines = [line for line in self.page(n).splitlines()
                     if "**フリードマン数**" in line or "**ヴァンパイア数**" in line]
            expressions = re.findall(rf"\${n}=([^$]+)\$", "\n".join(lines))
            self.assertEqual(len(expressions), 1, n)
            expr = expressions[0]
            self.assertEqual(sorted(re.findall(r"\d", expr)), sorted(str(n)))
            self.assertRegex(expr, r"[-+^\\]")
            if n in self.numbers("vampire"):
                a, b = map(int, expr.split(r"\times"))
                self.assertEqual(a * b, n)
                self.assertEqual(len(str(a)), len(str(b)))
                self.assertFalse(a % 10 == b % 10 == 0)

    def test_pair_links(self):
        for key, offset in [("amicable", 0), ("betrothed", 1)]:
            for n in self.numbers(key):
                partner = sum(i for i in range(1, n) if n % i == 0) - offset
                self.assertIn(partner, self.numbers(key))
                self.assertIn(f"相手は [{partner}](../{partner//100}xx/{partner:03d}.md)", self.page(n))

    def test_unique_evidence(self):
        self.assertIn("taxicab number", self.rows[1729]["searchText"])
        self.assertEqual(self.page(1729).count("1729 = 1^{3} + 12^{3}"), 1)
        self.assertIn("0.0014043", self.page(128))
        self.assertIn("1210 = 11^{3} - 11^{2}", self.page(1210))
        for n in (75, 109, 128, 220, 289, 347, 1024, 1184, 1210, 1395, 1925):
            for line in self.page(n).splitlines():
                if line.startswith("- Wikipedia"):
                    self.assertNotRegex(line, r"友愛数|婚約数|フリードマン数|ピアポント素数|1395 = 15")
