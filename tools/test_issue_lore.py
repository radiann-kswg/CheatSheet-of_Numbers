import json
from decimal import Decimal
import unicodedata
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, pi, prod, sqrt
import unittest
from unittest.mock import patch

import build_viewer_index as viewer
import generate_numbers as gen
from number_issue_notes import (
    add_digit_multiple_notes, add_perft_notes, add_power_anagram_notes, square_scaling_notes,
)


class IssueLoreTests(unittest.TestCase):
    def test_published_issue_and_ic_filters_select_the_relevant_pages(self):
        index = json.loads(viewer.OUTPUT_PATH.read_text(encoding="utf-8"))
        records = index["numbers"]
        expected = {
            "6": {0, 1, 3, 5, 6, 7, 9, 33, 99, 313, 585, 717, 989},
            "8": {0, 5, 8, 12, 15, 20, 24, 25, 27, 28, 33, 46, 54, 56, 62, 64,
                  66, 74, 76, 78, 79, 86, 93, 128, 256, 555, 556, 804, 831, 832, 834, 838},
            "10": {23, 27, 37, 161, 299, 469, 483, 621, 737, 847, 851, 871, 897, 1407, 1449, 1541, 1573, 1771},
            "11": {159, 282, 289, 290, 366, 367, 392, 496, 497, 587, 588, 816, 817, 1593, 1594},
            "14": {105, 106, 129, 177, 178, 187, 188, 280, 281, 372, 373, 510, 511, 938, 939, 940, 1056, 1057,
                   1293, 1776, 1777, 1875, 1876},
            "16": {102, 103, 121, 122, 911, 912, 926, 930, 931, 937, 938, 949, 950, 972, 973, 1025, 1026, 1215, 1216},
            "20": {106, 127, 580, 629, 688, 762},
            "21": {4, 100, 277, 391, 392, 398, 999, 1000},
            "22": {561, 1105, 1729},
            "25": {8, 16, 130, 260, 1028},
            "26": {2, 4, 8, 16, 20, 28, 40, 48, 50, 56, 78, 82, 100, 126, 132, 208},
            "27": set(range(1, gen.MAX_NUMBER // 4 + 1)) | set(range(4, gen.MAX_NUMBER + 1, 4)),
            "39": {162, 246, 600},
            "43": {102, 127, 152, 159, 216, 254, 264, 265, 279, 352, 353, 356, 381, 406, 445, 483, 635, 762, 889,
                   953, 1016, 1270, 1524, 1588},
            "44": {102, 108, 110, 152, 165, 173, 183, 184, 201, 237, 238, 244, 259, 274, 287, 305, 422, 427, 457, 488,
                   549, 610, 724, 732, 914, 915, 1097, 1372, 1402, 1524, 1727, 1829, 1852},
            "50": {958, 969, 984, 1049, 1919},
            "51": {966, 988},
            "52": {30, 40, 1377},
            "53": {87, 148, 229, 429, 698},
            "54": {93, 220, 333},
            "55": {1411, 1412, 1413, 1600, 1688, 1689},
            "57": {17, 153, 276},
            "59": {545, 731, 801, 1308},
            "56": {314, 396, 882, 1103, 1123},
            "58": {34, 139, 1222, 1514},
            "60": {136, 191, 192, 695, 696, 959, 960, 1361, 1918},
            "61": {797, 1223},
            "62": {12, 24, 25, 37, 47, 49, 51, 63, 84, 97, 98, 99, 124, 125, 153, 237, 284, 471, 487, 531, 563,
                   624, 625, 642, 1153, 1183, 1248, 1249, 1563, 1632, 1789},
            "63": {109, 333, 916, 917, 941, 942, 1090, 1091},
            "64": {5, 13, 563, 1093},
            "66": {122, 141, 142, 161, 162, 217, 218, 539, 1220, 1221, 1416, 1417, 1616},
            "67": {112, 115, 125, 126, 868, 869, 1122, 1151, 1258, 1259},
            "71": {15, 25, 36, 49, 56, 104, 159, 309, 763},
            "72": {127, 317, 381, 382, 518, 582, 583, 786, 1272},
            "73": {129, 192, 219, 269, 273, 306, 327, 384, 387, 438, 453, 546, 576, 645, 654, 657, 807, 819, 906,
                  918, 981, 1345},
            "74": {4, 12, 56, 147, 288, 564, 576},
            "75": {59, 88, 117, 176, 225, 243, 584},
            "76": {1004, 1065, 1126, 1199, 1279, 1355, 1433, 1523, 1621, 1717, 1814, 1925},
            "77": {153, 209, 265, 362, 571, 780, 989, 1351},
            "78": {203, 296, 395, 401, 407, 913},
            "79": {9, 27, 45, 63, 81, 495, 999},
            "80": {row[0] for row in gen.NEXT_TERMS.values()},
            "91": {4, 7, 12, 20, 44, 49, 56, 244, 302, 400, 1396, 1469, 1920},
            "92": {112, 113, 132, 133, 177, 250, 251, 398, 399, 564, 886, 1128, 1329, 1772},
            "93": {14, 21, 22, 54, 56, 62, 63, 78, 97},
            "94": {4, 7, 16, 33, 45, 77, 164, 198, 216, 244, 257, 322, 477, 604, 838, 1075, 1122, 1265,
                  1819, 1836, 1956},
            "96": {100, 300, 386, 400, 415, 435, 440, 442, 498, 500, 700, 701, 702, 1200},
            "97": {149, 150, 326, 424, 437, 499, 596, 632, 946, 1495, 1496},
            **{str(i): {n} for i, n in zip(range(81, 90), (496, 127, 1729, 1634, 836, 1597, 999, 1537, 720))},
        }
        required = {
            "7": {8, 23, 24, 89, 109, 112, 144, 377, 1094, 1123, 1124, 1154, 1176, 1187, 1188},
            "9": {5, 7, 17, 19, 59, 61, 179, 181, 821, 823, 1019, 1021},
            "13": {112, 113, 123, 246, 281, 562, 563, 577, 707, 1125},
        }
        for issue, numbers in required.items():
            with self.subTest(issue=issue):
                matches = {r["n"] for r in records if r.get("issueSnippets", {}).get(issue)}
                self.assertLessEqual(numbers, matches)
        for issue, numbers in expected.items():
            with self.subTest(issue=issue):
                matches = {r["n"] for r in records if r.get("issueSnippets", {}).get(issue)}
                self.assertEqual(matches, numbers)
        ic_pages = {r["n"] for r in records if "ic_part_numbers" in r["propertyFilters"]}
        self.assertEqual(ic_pages, expected["8"])

    def test_inch_dimension_coverage(self):
        records = json.loads(viewer.OUTPUT_PATH.read_text(encoding="utf-8"))["numbers"]
        pages = {r["n"] for r in records if "43" in r.get("issueSnippets", {})}
        flags = {r["n"] for r in records if "inch_dimension" in r["propertyFilters"]}
        # pt・px だけの4ページには数学の実数ノートだけが載る。
        self.assertEqual(flags, pages - {264, 265, 352, 353})
        path = gen.ROOT / "tools" / "wikipedia_ja_importance_overrides_v1.json"
        rules = json.loads(path.read_text(encoding="utf-8"))["issue_weights"]
        weighted = {n for rule in rules if rule["issue"] == 43 for n in rule["numbers"]}
        self.assertEqual(weighted, pages)
        for n in (152, 1524):
            texts = [note["text"] for note in gen.science_notes(n) if note.get("issue") == 43]
            self.assertTrue(any("PDIP" in text and "15.24 mm" in text for text in texts))
            self.assertTrue(any("写真用紙" in text and "152.4 mm" in text for text in texts))

    def test_sports_dimensions_and_new_weights_cover_their_pages(self):
        records = json.loads(viewer.OUTPUT_PATH.read_text(encoding="utf-8"))["numbers"]
        snippets = {r["n"]: r.get("issueSnippets", {}) for r in records}
        sports = {r["n"] for r in records if "sports_dimension" in r["propertyFilters"]}
        # 1852（海里）は競技の寸法ではなく、距離の単位として載せる。
        self.assertEqual(sports, {n for n, issues in snippets.items() if "44" in issues} - {1852})
        self.assertEqual({r["n"] for r in records if "distance_unit" in r["propertyFilters"]}, {1524, 1852})
        path = gen.ROOT / "tools" / "wikipedia_ja_importance_overrides_v1.json"
        rules = json.loads(path.read_text(encoding="utf-8"))["issue_weights"]
        for issue in (44, *range(50, 65), 66, 67, *range(71, 80), *range(81, 90), *range(91, 95), 96, 97):
            with self.subTest(issue=issue):
                weighted = {n for rule in rules if rule["issue"] == issue for n in rule["numbers"]}
                self.assertEqual(weighted, {n for n, issues in snippets.items() if str(issue) in issues})

    def test_wieferich_and_wilson_prime_flags(self):
        records = json.loads(viewer.OUTPUT_PATH.read_text(encoding="utf-8"))["numbers"]
        flags = {key: {r["n"] for r in records if key in r["propertyFilters"]} for key in ("wieferich_prime", "wilson_prime")}
        self.assertEqual(flags, {"wieferich_prime": {1093}, "wilson_prime": {5, 13, 563}})
        for n in (5, 13, 563):  # 定義と根拠はフラグの解説だけに置く。
            details = dict(gen.math_flag_details(n, gen.build_info(n)))["ウィルソン素数"]
            self.assertIn(f"${n - 1}!+1$ は ${n}^2={n * n}$ で割り切れる", details)
            note, = [row for row in gen._load_number_math_notes()[str(n)] if row.get("issue") == 64]
            self.assertNotIn("equiv", note["text"])
        primes = [p for p in range(2, gen.MAX_NUMBER + 1) if gen.is_prime(p)]
        self.assertEqual({p for p in primes if (2 ** (p - 1) - 1) % p**2 == 0}, {1093})
        self.assertEqual({p for p in primes if (factorial(p - 1) + 1) % p**2 == 0}, {5, 13, 563})

    def test_power_digit_anagrams(self):
        for (a, j), (b, k) in (((1265, 5), (164, 7)), ((1819, 7), (322, 9))):
            self.assertEqual(sorted(str(a**j)), sorted(str(b**k)))
        notes = {}
        add_power_anagram_notes(notes, gen.MAX_NUMBER)
        self.assertEqual(len(notes), 21)
        for n in ("4", "7", "16"):
            self.assertIn("10種類", notes[n][0]["text"])
            self.assertIn("4^{10}=16^5", notes[n][0]["text"])
        small = {}
        add_power_anagram_notes(small, 7)
        self.assertNotIn("別の例", small["4"][0]["text"])

    def test_perft_sequences_and_links(self):
        notes = {}
        add_perft_notes(notes, gen.MAX_NUMBER)
        for counts in [(7, 49, 302, 1469, 7361), (4, 12, 56, 244, 1396, 8200),
                       (20, 400, 8902), (44, 1920, 79666)]:
            for depth, number in enumerate(counts[:-1], 1):
                text = notes[str(number)][0]["text"]
                self.assertIn(f"{depth}手で{number}通り", text)
                self.assertIn(f"{counts[-1]}通り（範囲外）", text)
        small = {}
        add_perft_notes(small, 7)
        self.assertNotIn("020.md", str(small))

    def test_science_keywords_and_filters(self):
        records = json.loads(viewer.OUTPUT_PATH.read_text(encoding="utf-8"))["numbers"]
        intervals = {r["n"] for r in records if "musical_interval" in r["propertyFilters"]}
        self.assertEqual(intervals, {100, 300, 386, 400, 498, 500, 700, 701, 702, 1200})
        for n, term, category in [(415, "バロック", "tuning_pitch"), (440, "標準音", "tuning_pitch"),
                                  (700, "完全五度", "musical_interval"), (424, "プロキシマ", "star_distance")]:
            with self.subTest(n=n):
                self.assertIn(term, records[n]["searchText"])
                self.assertIn(category, records[n]["propertyFilters"])

    def test_gaussian_cents_and_distance_decimal_prefixes(self):
        constants = json.loads((gen.ROOT / "tools" / "real_constants_v1.json").read_text(encoding="utf-8"))["constants"]
        prefixes = {c["symbol"]: c["decimal"] for c in constants if c.get("issue") in (92, 96, 97)}
        p = Decimal("3.1415926535897932384626433832795")
        au = Decimal(149597870700)
        light_year = 299792458 * 86400 * Decimal("365.25")
        expected = {
            "√π": p.sqrt(), "√π/2": p.sqrt() / 2, "1/√π": 1 / p.sqrt(), "2/√π": 2 / p.sqrt(),
            "Γ(5/2)=3√π/4": 3 * p.sqrt() / 4, "√(2π)": (2 * p).sqrt(), "1/√(2π)": 1 / (2 * p).sqrt(),
            "1 au/c": au / 299792458, "au": au / 10**11, "ly": light_year / 10**15,
            "ly/au": light_year / au, "pc/ly": 648000 * au / (p * light_year),
        }
        for a, b in ((3, 2), (4, 3), (5, 4)):
            expected[f"1200 log₂({a}/{b})"] = 1200 * (Decimal(a) / b).ln() / Decimal(2).ln()
        self.assertEqual(prefixes.keys(), expected.keys())
        for symbol, value in expected.items():
            with self.subTest(symbol=symbol):
                self.assertTrue(str(value).startswith(prefixes[symbol]), symbol)

    def test_magic_squares_and_ramanujan_series(self):
        birthday = ((22, 12, 18, 87), (88, 17, 9, 25), (10, 24, 89, 16), (19, 86, 23, 11))
        durer = ((16, 3, 2, 13), (5, 10, 11, 8), (9, 6, 7, 12), (4, 15, 14, 1))
        for square, total in ((birthday, 139), (durer, 34)):
            lines = [*square, *zip(*square), [square[i][i] for i in range(4)], [square[i][3 - i] for i in range(4)]]
            lines += [[square[r + i][c + j] for i in (0, 1) for j in (0, 1)] for r, c in
                      ((0, 0), (0, 2), (2, 0), (2, 2), (1, 1))]
            lines.append([square[r][c] for r in (0, 3) for c in (0, 3)])
            self.assertEqual({sum(line) for line in lines}, {total})
        page = gen.render_number_page(gen.build_info(139), None, None, None, None, None, None)
        self.assertIn(" / ".join("・".join(map(str, row)) for row in birthday), page)
        self.assertAlmostEqual(9801 / (2 * sqrt(2) * 1103) - pi, 7.64e-8, delta=1e-10)
        self.assertAlmostEqual(4 * 882 / 1123 - pi, -7.614e-6, delta=1e-9)

    def test_next_terms_are_the_first_outside_the_range(self):
        # 上限だけを広げて同じ判定をかけ、範囲内の最後と範囲外の最初を求め直す。
        with patch.object(gen, "_SEQ_LIMIT", 9000):
            specs = {name: builder for name, builder, _ in gen._SEQUENCE_SPECS}
            for name in ("ナルシシスト数", "カプレカ数", "調和数（オア数）", "カーマイケル数", "ワグスタッフ素数",
                         "ベル数", "モツキン数"):
                with self.subTest(name=name):
                    last, following, _, _ = gen.NEXT_TERMS[name]
                    terms = specs[name]()
                    self.assertEqual(max(t for t in terms if t <= gen.MAX_NUMBER), last)
                    self.assertEqual(min(t for t in terms if t > gen.MAX_NUMBER), following)
        for name, (last, following, _, _) in gen.NEXT_TERMS.items():
            with self.subTest(name=name):
                detail = dict(gen.math_flag_details(last, gen.build_info(last)))[name]
                self.assertIn("範囲外", detail)
                later = range(last + 1, gen.MAX_NUMBER + 1)
                self.assertFalse([n for n in later if name in dict(gen.math_flag_details(n, gen.build_info(n)))])
        self.assertEqual(gen._seq_sigma(8128), 2 * 8128)
        self.assertTrue(gen.is_prime(8191))
        self.assertEqual({2**3 + 16**3, 9**3 + 15**3}, {4104})

    def test_outside_terms_and_search_descriptions(self):
        def recurrence(a, b, factor=1):
            while b <= gen.MAX_NUMBER:
                a, b = b, a + factor * b
            return a, b

        for name, pair in [
            ("フィボナッチ数", recurrence(0, 1)),
            ("リュカ数", recurrence(2, 1)),
            ("ペル数", recurrence(0, 1, 2)),
            ("階乗数", (factorial(6), factorial(7))),
            ("カタラン数", tuple(comb(2*n, n) // (n+1) for n in (8, 9))),
        ]:
            self.assertEqual(gen.NEXT_TERMS[name][:2], pair)

        # 二つの列を同時に説明するページでも、次の項の検索結果に双方の説明を残す。
        record = json.loads(viewer.OUTPUT_PATH.read_text(encoding="utf-8"))["numbers"][1729]
        for term in ("4104", "2465"):
            self.assertIn(term, record["issueSnippets"]["80"])
            self.assertIn(term, record["searchText"])
        self.assertNotIn("2465", record["issueSnippets"]["83"])
        for name, (last, _, _, _) in gen.NEXT_TERMS.items():
            self.assertIn("https://oeis.org/A", dict(gen.math_flag_details(last, gen.build_info(last)))[name])

    def test_pandigital_and_partition_counts(self):
        for k in range(4, 13):
            base = next(n for n in range(1, 1000) if set("0123456789") <= set(str(n**k)))
            self.assertTrue(any(f"={base**k}$" in note["text"]
                                for note in gen._load_number_math_notes()[str(base)] if note.get("issue") == 71))
        # 最大の奇数を使うか使わないかで場合分けし、生成側の配列更新と照合。
        from functools import cache

        @cache
        def ways(total, part):
            if not total:
                return 1
            if total < 0 or part <= 0:
                return 0
            return ways(total, part - 2) + ways(total - part, part - 2)

        for size in range(84, 96):
            n = ways(size, 99)
            titles = [note["title"] for note in gen._load_number_math_notes()[str(n)] if note.get("issue") == 76]
            self.assertEqual(titles, [f"{size}マスの自己共役ヤング図形の数"])

    def test_kaprekar_routine_latin_squares_and_genesis(self):
        def step(n: int, width: int) -> int:
            digits = sorted(f"{n:0{width}}")
            return int("".join(digits[::-1])) - int("".join(digits))
        for width, count, ends in ((2, 9, {9, 27, 45, 63, 81}), (3, 6, {495}), (4, 7, {6174})):
            values = {n for n in range(10**width) if len(set(f"{n:0{width}}")) > 1}
            for _ in range(count):
                values = {step(n, width) for n in values}
            self.assertEqual(values, ends)
        rows = list(permutations(range(4)))
        latin = [s for s in product(rows, repeat=4) if all(len(set(c)) == 4 for c in zip(*s))]
        self.assertEqual(len(latin), 576)
        self.assertEqual(sum(s[0] == rows[0] and [r[0] for r in s] == [0, 1, 2, 3] for s in latin), 4)
        self.assertEqual(sum(all(len({*s[r][c:c + 2], *s[r + 1][c:c + 2]}) == 4 for r in (0, 2) for c in (0, 2))
                             for s in latin), 288)
        self.assertEqual(913 + 203 + 86 + 401 + 395 + 407 + 296, 37 * 73)

    def test_digit_multiples_are_minimal(self):
        expected = {}
        for digit in "123456789":
            for count in range(2, 11):
                # 探索開始位置を引き継がず、各条件で独立に最小値を求める。
                least = next((n for n in range(1, gen.MAX_NUMBER + 1)
                              if all(digit in str(n * k) for k in range(1, count + 1))), None)
                if least is not None:
                    expected[least, digit] = count
        notes = {}
        add_digit_multiple_notes(notes, gen.MAX_NUMBER)
        self.assertEqual(sum(map(len, notes.values())), len(expected))
        for (n, digit), count in expected.items():
            with self.subTest(n=n, digit=digit):
                products = "・".join(str(n * k) for k in range(1, count + 1))
                page = gen.render_number_page(gen.build_info(n), None, None, None, None, None, None)
                self.assertIn(f"{products} のすべてに数字{digit}が現れる。1倍から{count}倍", page)

    def test_decibel_decimal_prefixes(self):
        constants = json.loads((gen.ROOT / "tools/real_constants_v1.json").read_text(encoding="utf-8"))
        ten = Decimal(10)
        values = {"Np": 20 / ten.ln(), "dB": ten.ln() / 20,
                  "$10^{1/20}$": ten ** (Decimal(1) / 20), "$10^{1/10}$": ten ** (Decimal(1) / 10)}
        prefixes = {c["symbol"]: c["decimal"] for c in constants["constants"] if c.get("issue") == 67}
        self.assertEqual(values.keys(), prefixes.keys())
        for symbol, value in values.items():
            self.assertTrue(str(value).startswith(prefixes[symbol]), symbol)

    def test_letter_values_and_triangular_numbers_in_lore(self):
        greek = dict(zip("αβγδεϛζηθικλμνξοπϟρστυφχψωϡ", [*range(1, 10), *range(10, 100, 10), *range(100, 1000, 100)]))
        entries = gen._load_number_lore()["entries"]
        for word, total in (("ΦΜΕ", 545), ("Ἄνθουσα", 731), ("Τύχη", 1308), ("περιστερά", 801)):
            with self.subTest(word=word):
                note, = [row for row in entries[str(total)] if row.get("issue") == 59]
                self.assertIn(word, note["text"])
                letters = [c for c in unicodedata.normalize("NFD", word.lower()) if not unicodedata.combining(c)]
                values = [greek[c] for c in letters]
                self.assertEqual(sum(values), total)
                self.assertIn("＋".join(map(str, values)) + f"＝{total}", note["text"])
        self.assertEqual(greek["α"] + greek["ω"], 801)
        for k in (17, 23):
            total = sum(range(1, k + 1))
            note, = [row for row in entries[str(total)] if row.get("issue") == 57]
            self.assertIn(f"1から{k}まで", note["text"])

    def test_yard_conversion_and_sports_measurements(self):
        constants = json.loads((gen.ROOT / "tools/real_constants_v1.json").read_text(encoding="utf-8"))
        yard = next(Decimal(c["decimal"]) for c in constants["constants"] if c.get("issue") == 44 and c["symbol"] == "yd")
        self.assertEqual(yard, Decimal("0.9144"))
        inch = yard / 36
        for n, inches in [(914, 360), (184, 726), (287, 1128), (183, 720), (237, Decimal("93.25"))]:
            with self.subTest(n=n):
                texts = [a["text"] for a in gen.science_notes(n) if a.get("issue") == 44]
                self.assertIn(format((inch * inches).normalize(), "f") + " m", " ".join(texts))
        rules = " ".join(a["text"] for a in gen.science_notes(915) if a.get("issue") == 44)
        self.assertIn("9.15 m", rules)
        self.assertIn("9.144 m", rules)

    def test_carmichael_and_constructible_polygon_flags(self):
        records = json.loads(viewer.OUTPUT_PATH.read_text(encoding="utf-8"))["numbers"]
        carmichael = {r["n"] for r in records if "carmichael" in r["propertyFilters"]}
        by_congruence = {
            n for n in range(4, gen.MAX_NUMBER + 1)
            if not gen.is_prime(n) and all(
                pow(base, n - 1, n) == 1 for base in range(2, n) if gcd(base, n) == 1
            )
        }
        self.assertEqual(carmichael, by_congruence)
        self.assertEqual(carmichael, {561, 1105, 1729})

        sides = {r["n"] for r in records if "constructible_polygon" in r["propertyFilters"]}
        fermat_primes = (3, 5, 17, 257)
        products = {prod(factors) for k in range(5) for factors in combinations(fermat_primes, k)}
        self.assertEqual(sides, {
            odd_part * 2 ** exponent
            for odd_part in products
            for exponent in range(gen.MAX_NUMBER.bit_length())
            if 3 <= odd_part * 2 ** exponent <= gen.MAX_NUMBER
        })
        self.assertEqual(len(sides), 63)
        self.assertEqual({r["n"] for r in records if "23" in r.get("issueSnippets", {})}, sides | {119})

    def test_extended_catalog_paths_and_properties(self):
        records = json.loads(viewer.OUTPUT_PATH.read_text(encoding="utf-8"))["numbers"]
        self.assertEqual([r["n"] for r in records], list(range(2000)))
        for n, record in enumerate(records):
            self.assertEqual(record["path"], f"numbers/{n // 100}xx/{n:03d}.md")
        self.assertEqual(gen.parse_only_numbers("1188-1189,1998-2000"), [1188, 1189, 1998, 1999])
        for number, flag in [(1260, "高度合成数"), (1364, "リュカ数"), (1430, "カタラン数"),
                             (1640, "矩形数"), (1680, "高度合成数"), (1891, "フィボナッチ擬素数（奇数）"),
                             (1980, "矩形数"), (1999, "素数")]:
            with self.subTest(number=number):
                self.assertIn(flag, records[number]["searchText"])

    def test_astronomy_catalog_and_ngc_list_boundaries(self):
        data = gen._load_wolfram_enrichment()
        keys = {str(n) for n in range(1, gen.MAX_NUMBER + 1)}
        self.assertEqual(set(data["minor_planets"]), keys)
        self.assertEqual(set(data["minor_planet_discovery_years"]), keys)
        self.assertEqual(data["ngc"]["range"], [1, gen.MAX_NUMBER])
        self.assertFalse(set(data["ngc_constellations"].values()) - gen.CONSTELLATION_JA.keys())
        for n, interval in [(1000, "1%E2%80%931000"), (1001, "1001%E2%80%932000")]:
            page = gen.render_number_page(gen.build_info(n), None, None, None, None, None, None)
            self.assertIn(f"List_of_NGC_objects_({interval})", page)
        page = gen.render_number_page(gen.build_info(1999), None, None, None, None, None, None)
        self.assertIn("1999 Hirayama", page)
        self.assertIn("NGC 1999 はオリオン座にある星雲", page)

    def test_ramanujan_taxicab_number_without_wikipedia(self):
        title = "ラマヌジャンのタクシー数"
        records = json.loads(viewer.OUTPUT_PATH.read_text(encoding="utf-8"))["numbers"]
        self.assertEqual([r["n"] for r in records if title in r["searchText"]], [1729])
        page = gen.render_number_page(gen.build_info(1729), None, None, None, None, None, None)
        self.assertIn(title, page)
        self.assertIn("1729 = 1^{3} + 12^{3} = 9^{3} + 10^{3}", page)
        sums = {}
        for b in range(1, 13):  # 13³ は1729を超える。
            for a in range(1, b + 1):
                sums.setdefault(a**3 + b**3, []).append((a, b))
        self.assertEqual(min(n for n, pairs in sums.items() if len(pairs) >= 2), 1729)
        self.assertCountEqual(sums[1729], [(1, 12), (9, 10)])

    def test_square_scaling_includes_both_directions_and_odd_counts(self):
        notes = square_scaling_notes(gen.MAX_NUMBER)
        for base, scaled, counts, odd in (
            (1, 4, "2項は0→0通り、3項は0→0通り、4項は0→1通り", 1),
            (7, 28, "2項は0→0通り、3項は0→0通り、4項は1→3通り", 2),
            (109, 436, "2項は1→1通り、3項は1→1通り、4項は3→11通り", 8),
            (110, 440, "2項は0→0通り、3項は3→3通り、4項は3→3通り", 0),
            (297, 1188, "2項は0→0通り、3項は6→6通り、4項は11→39通り", 28),
        ):
            with self.subTest(base=base, scaled=scaled):
                for n in (base, scaled):
                    text = notes[str(n)][0]["text"]
                    self.assertIn(counts, text)
                    self.assertIn(f"底が全て奇数の表現は{odd}通り", text)
        self.assertIn("[7](../0xx/007.md) → 28", notes["28"][0]["text"])
        self.assertIn("28 → [112](../1xx/112.md)", notes["28"][0]["text"])
        self.assertNotIn("0", notes)

    def test_issue_notes_appear_in_generated_pages_and_search_text(self):
        lore = gen._load_number_lore()
        cases = [
            (717, "6", ("1011001101", "3+239=242")),
            (112, "7", ("89の逆数", "桁上がり")),
            (1123, "7", ("フィボナッチの日", "11月23日")),
            (62, "8", ("CY62128EV30", "AS6C6264", "128 KiB")),
            (181, "9", ("180桁", "ミディの定理", "18回ずつ")),
            (851, "10", ("$12P=(333,537)$", "lcm", "Aitken")),
            (392, "11", ("対数帯域", "**392**", "4(1-e^{-x})")),
            (707, "13", ("実効値", r"1/\sqrt{2}", "-3.0103")),
            (562, "13", ("最小公倍数", "168", "5.62°", "**562**")),
            (940, "14", ("2022 CODATA", r"9.40 \times 10^{2}", "**940**")),
            (1026, "16", ("ライマンβ線", "1025.7222", "**1026**")),
            (950, "16", ("ライマンδ線", r"9.50 \times 10^{2}", "**950**")),
            (629, "20", ("酸素分子", "γ吸収帯", "629 nm")),
            (398, "21", ("101,325 Pa", "3.983035", "標準平均海水")),
            (561, "22", ("カーマイケル数", "コルセルト")),
            (771, "23", ("正771角形", r"\varphi(771)")),
            (1028, "25", ("16×16方陣", "半行・半列")),
            (208, "26", ("二重魔法核", "207.976652")),
            (436, "27", ("平方和", "4項は3→11通り")),
            (1103, "56", ("1103+26390k", "396^{4k}", "9801")),
            (1123, "56", ("1123+21460k", "882^{2k}", "(-1)^k")),
            (34, "58", ("4・15・14・1", "1514")),
            (960, "60", ("959.634", "959.645", r"\arctan", r"\arcsin")),
            (1223, "61", ("0を含まない", "1223 → 223 → 23 → 3")),
            (1153, "62", ("153", "1183")),
            (1091, "63", ("273.152519", "101,325", "L/kg")),
            (1093, "64", ("16843", "2124679", "全素数")),
            (1616, "66", ("1.616255(18)", "プランク時間")),
            (869, "67", ("電力比", "基準量")),
            (763, "71", ("338920744561", "32043")),
            (518, "72", ("ケプラー三角形", "**518**")),
            (453, "73", ("2718", "453 だけ")),
            (243, "75", ("243.0226", "日面通過")),
            (1199, "76", ("自己共役", "87")),
            (1351, "77", ("アルキメデス", "1.73205128")),
            (395, "78", ("השמים", "恩寵")),
            (495, "79", ("6174", "カプレカ数")),
            (1469, "91", ("チェッカー", "perft", "7361")),
            (1920, "91", ("シャンチー", "79666")),
            (564, "92", ("標準正規分布", "0.5642")),
            (78, "93", ("小アルカナ", "遊戯用")),
            (322, "94", ("37213699403613156884992", "01112233334456667889999")),
            (442, "96", ("7.85", "2 Hz")),
            (1496, "97", ("149,597,870.7 km", "**1496**")),
        ]
        for number, issue, terms in cases:
            with self.subTest(number=number):
                record = viewer._build_record(number, lore)
                self.assertTrue(record["issueSnippets"][issue])
                page = gen.render_number_page(gen.build_info(number), None, None, None, None, None, None)
                for term in terms:
                    self.assertIn(term, page)
                    self.assertIn(term.lower(), record["searchText"])


if __name__ == "__main__":
    unittest.main()
