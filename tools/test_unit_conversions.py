"""換算値と表示値の区別、範囲内の番号と Issue 検索の対応を確認する。"""

import json
from pathlib import Path
import unittest

from real_digit_notes import build_real_digit_notes

ROOT = Path(__file__).resolve().parents[1]


class UnitConversionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = json.loads((ROOT / "tools/real_constants_v1.json").read_text(encoding="utf-8"))
        cls.constants = [c for c in data["constants"]
                         if c.get("issue") == 38 or 38 in c.get("related_issues", [])]
        index = json.loads((ROOT / "assets/numbers-index.json").read_text(encoding="utf-8"))
        cls.issues = {r["n"]: r.get("issueSnippets", {}) for r in index["numbers"]}

    def test_inventory(self):
        # 76例のうちFAAの基準表示は科学ノート。インチ・ヤードは既存の定義を共有。
        for issue, count in [(45, 26), (46, 32), (47, 17)]:
            group = [c for c in self.constants if issue in c["related_issues"]]
            self.assertEqual(len(group), count)
            for n in build_real_digit_notes(group, 1999):
                self.assertTrue({"38", str(issue)} <= self.issues[int(n)].keys(), n)
        for n, issue in [(254, "43"), (914, "44"), (299, "46"), (112, "46"), (1852, "44")]:
            self.assertTrue({"38", issue} <= self.issues[n].keys())

        self.assertNotIn("46", self.issues[1524])

    def test_independent_rounding(self):
        for raw, three, four, example in [
            ("1013.25", 101, 1013, 1010), ("1016.0469088", 102, 1016, 1020),
            ("1055.05585262", 106, 1055, 1060), ("105.4804", 105, 1055, None),
            ("105.506", 106, 1055, None), ("105.505585262", 106, 1055, None),
            ("1233.48183754752", 123, 1233, None),
        ]:
            with self.subTest(raw=raw):
                c, = [c for c in self.constants if c["decimal"] == raw]
                notes = build_real_digit_notes([c], 1999)
                for n in (three, four):
                    self.assertIn(f"数字列 **{n}**", notes[str(n)][0]["text"])
                if example:
                    for a, b in [(example, four), (four, example)]:
                        self.assertIn(f"[{b}](../{b//100}xx/{b}.md)", notes[str(a)][0]["text"])
                self.assertNotIn("1234", notes)
