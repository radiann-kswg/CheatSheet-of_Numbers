import re
import unittest

import generate_numbers as gen


class WikipediaQuotePageTests(unittest.TestCase):
    def test_only_the_damaged_cache_entry_uses_the_verified_revision(self):
        damaged = "( ) 625 = 2^−4 × 10^4 625 × 10^−4 = = = 0.0625 = 0.0016 逆数が有限小数になる25番目の数である。"
        fresh = r"$\frac{1}{625}=0.0016$。"
        lines = gen._wikipedia_quote_lines([damaged, fresh], 625, "性質")
        self.assertTrue(any("0.0625" in line and "oldid=" in line for line in lines))
        self.assertTrue(any("0.0016" in line and "oldid=" in line for line in lines))
        self.assertFalse(any("0.0625" in line and "0.0016" in line for line in lines))
        self.assertIn("短い引用・整形", lines[-1])
        self.assertNotIn("oldid=", lines[-1])

    def test_repunit_bit_width_is_not_an_exponent(self):
        damaged = "255 = 2 8 − 1 8ビットの2進数で表すと 11111111 とレピュニットになる。"
        line, = gen._wikipedia_quote_lines([damaged], 255, "性質")
        self.assertIn("$255=2^8-1$。8ビット", line)
        self.assertIn("$11111111_2$", line)
        self.assertIn("oldid=106089773", line)

    def test_all_verified_excerpts_have_usable_text_and_unique_cache_keys(self):
        for n, source in gen._verified_wikipedia_quotes().items():
            self.assertGreater(source["revision"], 0)
            keys = set()
            for repair in source["repairs"]:
                with self.subTest(n=n, match=repair["match"]):
                    self.assertRegex(repair["sha256"], r"^[0-9a-f]{64}$")
                    self.assertNotIn(repair["sha256"], keys)
                    keys.add(repair["sha256"])
                    self.assertTrue(repair["quotes"])
                    limit = 160 if repair.get("section") == "その他" else 140
                    for text in repair["quotes"]:
                        rendered = gen.format_quote(text, limit)
                        self.assertIsNotNone(rendered)
                        for formula in re.findall(r"\$[^$]+\$", text):
                            self.assertIn(formula, rendered[0])

    def test_related_section_heading_is_not_a_quote(self):
        for title in ("その他 1729 に関連すること。", "その他 1332 に関すること。"):
            self.assertEqual(gen._filter_wikipedia_other_excerpts_for_number([title], int(title.split()[1])), [])

    def test_number_list_excerpt_drops_separator_flags_and_factorization(self):
        def excerpt(n, text):
            return gen._number_list_excerpt(text, n, gen.math_flag_details(n, gen.build_info(n)))

        # フラグ（多角数の「該当」の種類を含む）と素因数分解だけの項目は引用しない。
        self.assertIsNone(excerpt(1441, "1441 - 六芒星数"))
        self.assertEqual(excerpt(1649, "1649 = 半素数（17×97）。4^{5} + 5^{4}"), ("4^{5} + 5^{4}", True))
        self.assertIsNone(excerpt(1071, "1071 - 七角数"))
        self.assertIsNone(excerpt(1072, "1072 - 中心つき七角数"))
        self.assertIsNone(excerpt(1086, "1086 - スミス数"))
        self.assertIsNone(excerpt(1014, "1014 - 2 × 3 × 13^{2} 、ハーシャッド数"))
        self.assertIsNone(excerpt(1035, "1035 - 45番目の三角数、六角数"))
        self.assertIsNone(excerpt(1021, "1021 - エマープ(1021 ←→ 1201)"))
        # 区切りのハイフンは本文に残さず、除いた項があれば一部省略として扱う。
        self.assertEqual(excerpt(1104, "1104 - 2^{4} × 3 × 23 、46と48の最小公倍数、キース数"),
                         ("46と48の最小公倍数", True))
        self.assertIsNone(excerpt(1104, "1104 - キース数"))
        self.assertEqual(excerpt(1004, "1004 - 朝鮮語で「天使」と発音が同じ。"),
                         ("朝鮮語で「天使」と発音が同じ。", False))
        # フラグにない情報（何番目の素数か）や、素数でない積は残す。
        self.assertEqual(excerpt(1009, "1009 = 1^{3} + 2^{3} + 10^{3} 、169番目の素数、エマープ（1009 ←→ 9001）"),
                         ("1009 = 1^{3} + 2^{3} + 10^{3} 、169番目の素数", True))
        self.assertEqual(excerpt(1056, "1056 = 32 × 33、矩形数"), ("1056 = 32 × 33", True))
        line = gen._wikipedia_quote_lines(["46と48の最小公倍数"], 1104, "一覧", "https://example.org", omitted=True)
        self.assertIn("一部省略", line[0])
        self.assertNotIn("$", line[0])


if __name__ == "__main__":
    unittest.main()
