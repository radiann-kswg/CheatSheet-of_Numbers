import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import generate_numbers as gen
import wikipedia_ja as wiki


class WikipediaIssueWeightTests(unittest.TestCase):
    def test_failed_refresh_keeps_both_cached_selections(self):
        cases = [
            ("properties", wiki.load_or_build_wikipedia_property_sentence_sets_for_numbers,
             "extract_property_candidate_sentences_from_title"),
            ("others", wiki.load_or_build_wikipedia_other_item_sets_for_numbers,
             "extract_other_candidate_items_from_title"),
        ]
        for key, load, extract in cases:
            with self.subTest(key=key), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "section.json"
                cached = {key: {"555": ["current"]}, key + "_legacy": {"555": ["legacy"]}}
                path.write_text(json.dumps(cached), encoding="utf-8")
                with patch.object(wiki, extract, side_effect=RuntimeError("fetch failed")):
                    current, legacy = load(path, refresh=True, numbers=[555, 556])
                self.assertEqual(current, {555: ["current"]})
                self.assertEqual(legacy, {555: ["legacy"]})
                self.assertEqual(load(path, refresh=False, numbers=[555, 556], offline=True), (current, legacy))

    def test_specific_topics_need_the_right_number_and_section(self):
        cases = [
            (717, "property", "717は二進法でも回文となる。", True),
            (717, "property", "717の素因数には239がある。", False),
            (109, "property", "逆数をフィボナッチ数の交代和で表す。", True),
            (109, "property", "フィボナッチ多項式の値。", False),
            (62, "other", "62系の非同期sram。", True),
            (62, "other", "テレビ局の62チャネル。", False),
            (555, "other", "仮面ライダー555。", False),
            (555, "property", "NE555", False),
            (554, "other", "NE555", False),
            (666, "other", "ヨハネ黙示録には666が獣の数字として記されている。", True),
            (666, "other", "ジャケットにヨハネ黙示録の一文がある。", False),
            (27, "property", "各位の和が27になるハーシャッド数の最小は999。", False),
            (37, "property", r"\frac{1}{37} = \frac{27}{999}", True),
            (629, "other", "酸素分子が大気中につくるγ吸収帯。", True),
            (629, "other", "629は酸素分子を描いた作品の題名。", False),
            (630, "other", "酸素分子が大気中につくるγ吸収帯。", False),
            (398, "other", "水は約4 °Cで密度が最大になる。", True),
            (392, "other", "392リットルのコンテナを積む。", False),
            (1105, "property", "2番目のカーマイケル数である。", True),
            (1105, "other", "2番目のカーマイケル数である。", False),
            (771, "property", "正771角形は目盛りのない定規とコンパスだけで作図できる。", True),
            (771, "property", "正771角形の内角の和。", False),
            (260, "property", "フランクリンが作った魔方陣の行の和である。", True),
            (260, "other", "フランクリンの伝記は260頁。", False),
            (82, "other", "陽子数82は原子核の魔法数である。", True),
            (82, "other", "チームの魔法数といわれる背番号。", False),
            (436, "property", "4つの平方数の和11通りで表せる。", True),
            (436, "property", "436は平方数である。", False),
            (777, "property", "6進法で表すと3333となり、同じ数字が並ぶ。", True),
            (777, "property", "777は3の倍数である。", False),
            (993, "property", "ブラジル数である。", True),
            (993, "other", "ブラジル数である。", False),
            (232, "property", "立方体を11回の平面で切断したときの最大の分割数である。", True),
            (232, "property", "円を21本の直線で切ったときにできる最大の領域数。", True),
            (175, "property", "空間を10枚の平面で分割したときの領域の数。", True),
            (175, "property", "ケーキの値段が175円。", False),
            (176, "other", "ケーキ数である。", False),
            (191, "property", "191は回文素数である。", False),
            (133, "property", "例外型リー代数 E7 の次元。", True),
            (133, "property", "E7 系新幹線。", False),
            (623, "other", "気体定数の単位。", True),
            (1381, "other", "ボルツマン定数。", True),
            (460, "other", "メタンの臨界圧力。", True),
            (1219, "other", "円形開口の回折像。", True),
            (1016, "other", "円形開口の回折像。", False),
            (170, "other", "ダーツの最大の上がり。", True),
            (170, "other", "ホテルのチェックアウト。", False),
            (1043, "other", "水銀の融点。", False),
            (1043, "other", "硬引き銀線の密度。", True),
            (303, "other", "ウパニシャッドの問答。", True),
            (64, "other", "小惑星のアンジェリーナ。", True),
            (64, "other", "映画の主人公アンジェリーナ。", False),
            (297, "property", "相補的なカプレカ数。", True),
            (162, "property", "連続する素数の間隔の上限。", True),
            (246, "property", "Polymath8b が上限を更新した。", True),
            (600, "property", "Maynard, Small gaps between primes.", True),
            (600, "property", "隣り合う素数の差が600以下。", True),
            (162, "other", "双子素数予想。", False),
            (163, "property", "素数の間隔。", False),
            (20, "other", "チェスの初手は20通りある。", True),
            (20, "other", "初手で20点を取った。", False),
            (1772, "property", "ガウス積分の値は約1.772である。", True),
            (78, "other", "タロットのカードは78枚。", True),
            (78, "other", "タロットを題材にした曲。", False),
            (1265, "property", "5乗の数字を並べ替えると164の7乗になる。", True),
            (1265, "property", "1265は5乗で表せない。", False),
            (1200, "other", "1オクターブは1200セント。", True),
            (1200, "other", "1200セントは12ドル。", False),
            (442, "other", "オーケストラの基準音は442 Hz。", True),
            (442, "other", "ラジオの周波数は442 Hz。", False),
            (424, "other", "プロキシマ・ケンタウリは約4.24光年の距離にある。", True),
            (424, "other", "光年を題名に含む曲。", False),
            (20, "other", "20世紀に工事に着手する手順。", False),
            (177, "other", "1.77 はガウス積分の値の近似値である。", True),
            (78, "other", "タロットカードの枚数に由来。", False),
            (302, "other", "チェッカーの合法手順は302通り。", True),
            (62, "other", "タロッコは62枚組。", True),
            (78, "other", "タロットを題材にした番組。", False),
            (78, "other", "歌手がタロットを題材にしたCDを78枚販売。", False),
            (54, "other", "54枚組のタロック。", True),
            (1265, "property", "25乗の数字を並べ替える。", False),
            (100, "other", "三度の100パーセント達成。", False),
            (442, "other", "442 Hzを基準とするラジオ信号。", False),
            (440, "other", "440ヘルツが標準音である。", True),
            (149, "other", "『天文単位』は149番目の曲。", False),
            (499, "other", "光は1天文単位を約499秒で進む。", True),
            (596, "other", "約5.96光年先にあるバーナード星。", True),
            (246, "property", "Polymath1 は密度版ヘイルズ・ジュエットの定理を証明した。", False),
            (246, "property", "unbounded gaps between composite numbers", False),
            (600, "property", "メイナードの別の研究。", False),
            (162, "property", "有界な間隔で測定した。", False),
            (254, "other", "1インチは2.54 cmである。", True),
            (254, "other", "254系電車の形式番号。", False),
            (255, "other", "1インチは2.54 cmである。", False),
            (635, "other", "カメラの三脚ねじの径。", True),
            (483, "other", "ミルクの生産量。", False),
            (483, "other", "19インチラックの幅。", True),
            (483, "other", "インチキ商法。", False),
            (635, "other", "19インチラックの幅。", False),
            (635, "other", "映画『二人三脚』の主題歌。", False),
            (254, "other", "ジョン・スチュアート・ミルの著作。", False),
            (254, "other", "基板のピッチは100 mil。", True),
            (762, "other", "PDIPのピン列。", True),
            (762, "other", "adiponectin の測定。", False),
            (353, "other", "CSSの1ポイントについて。", True),
            (265, "other", "CSSの色指定。", False),
            (216, "other", "レターサイズの用紙。", True),
            (102, "other", "4×6インチの写真用紙。", True),
            (406, "other", "16インチのリム。", True),
            (381, "other", "2×4材の仕上げ寸法。", True),
            (732, "other", "サッカーのゴールの幅は7.32メートル。", True),
            (732, "other", "サッカー選手の通算出場数。", False),
            (184, "other", "投手板から本塁までの距離。", True),
            (173, "other", "ダーツのボードの高さ。", True),
            (173, "other", "フリースローラインの距離。", False),
            (457, "other", "フリースローラインの距離。", True),
            (422, "other", "マラソンの距離は42.195 km。", True),
            (1852, "other", "1海里は1852メートル。", True),
            (1853, "other", "1海里は1852メートル。", False),
            (958, "other", "陸上男子100メートルの世界記録は9秒58。", True),
            (958, "other", "陸上自衛隊の部隊。", False),
            (966, "other", "ポーランドがキリスト教を受け入れた。", True),
            (966, "other", "ポーランドの都市の人口。", False),
            (40, "other", "検疫の語源。", True),
            (229, "other", "トリウム229の原子核。", True),
            (87, "other", "ストロンチウム87の光格子時計。", True),
            (333, "other", "クロウリーの『嘘の書』。", True),
            (220, "other", "『魔法の書』の頁数。", False),
            (1411, "other", "セント・アンドルーズ大学の創立。", True),
            (1689, "other", "権利の章典が成立。", True),
            (153, "other", "ヨハネ福音書で網にかかった魚の数。", True),
            (153, "other", "魚の品種の数。", False),
            (545, "other", "ポンペイの壁の落書き。", True),
            (545, "other", "ポンペイの遺跡の面積。", False),
            (732, "other", "サッカー選手として732試合で初ゴールを決めた。", False),
            (238, "other", "テニスコートの誓い。", False),
            (1097, "other", "テニスのダブルスコートの幅は10.97メートル。", True),
            (305, "other", "NBAのリングの高さは3.05メートル。", True),
            (173, "other", "フリー・スローラインの距離。", False),
            (958, "other", "競泳女子100メートル平泳ぎの世界記録。", False),
            (988, "other", "ミェシュコ1世はポーランドの君主。", False),
            (87, "other", "トリウム229の原子核。", False),
            (220, "other", "220冊の日本国憲法の書籍。", False),
            (276, "other", "ヨハネによる福音書の著者。", False),
            (801, "other", "『アルファとオメガ』はアニメーション映画。", False),
            (1103, "property", "ラマヌジャンの円周率の級数の係数。", True),
            (34, "property", "4×4の魔方陣の定和。", True),
            (959, "other", "太陽の視直径は約32分角。", True),
            (1223, "property", "左切り捨て可能素数である。", True),
            (917, "other", "氷の密度。", True),
            (917, "other", "氷川町の郵便番号。", False),
            (917, "other", "氷川町の人口密度は1平方キロ当たり約300人。", False),
            (917, "other", "氷Ihの密度は標準気圧の融点で約917 kg/m³。", True),
            (1091, "other", "氷の比体積は密度の逆数である。", True),
            (34, "other", "『メレンコリア』はラース・フォン・トリアー監督の映画。", False),
            (696, "other", "太陽の角半径は約959.2秒角である。", False),
            (869, "other", "ネーパールの観光名所を紹介する。", False),
            (1093, "property", "1093は最小のヴィーフェリッヒ素数である。", True),
            (563, "property", "563はウィルソン素数の一つである。", True),
            (563, "property", "ウィルソンの定理。", False),
            (1616, "other", "プランク長の数値。", True),
            (869, "other", "1ネーパのデシベル値。", True),
            (1514, "other", "『メレンコリアI』は1514年の銅版画。", True),
            (1514, "other", "デューラーが『メレンコリアI』を制作。", True),
            (960, "other", "太陽の季節の歌。", False),
            (1183, "property", "4倍までの倍数がすべて数字3を含む。", True),
            (870, "other", "1ネーパのデシベル値。", False),
            (139, "property", "魔方陣の定和。", False),
            (959, "other", "太陽の半径。", False),
            (696, "other", "太陽の半径は約69.6万キロ。", True),
            (1616, "other", "プランク温度の数値。", False),
            (1259, "other", "1デシベルで電力は約1.26倍。", True),
            (1259, "other", "騒音は60デシベル。", False),
            (1093, "property", "ウィルソン素数である。", False),
            (496, "property", "3番目の完全数である。1つ前は28、次は8128。", True),
            (496, "property", "496の値とみたとき1つ前は360、次は306。", False),
            (495, "property", "3桁での第2定義のカプレカー数（カプレカー定数）である。", True),
            (243, "other", "金星の自転周期は約243日。", True),
            (117, "other", "金星の太陽日は約117地球日。", True),
            (117, "other", "金星の自転周期は5832時間。", False),
            (243, "other", "金星を描いた243番目の切手。", False),
            (296, "other", "旧約聖書の創世記を題材にした作品。", False),
            (395, "other", "ヘブライ語の地名。", False),
            (395, "other", "創世記の「天」の数価。", True),
            (239, "property", "モツキン数で、次は2188。", False),
            (239, "property", "次の項は 9369319。", True),
            (1827, "property", "次は9369319。", False),
            (1210, "property", "次の組は2620と2924。", True),
        ]
        for number, kind, text, matches in cases:
            with self.subTest(number=number, text=text):
                self.assertEqual(wiki.issue_quote_bonus(number, kind, text) >= 30, matches)

    def test_scored_quotes_reach_the_page_with_decimal_or_time_notation(self):
        for n, quote in [(732, "サッカーのゴールの幅は7.32メートル。"),
                         (958, "陸上男子100メートルの世界記録は9秒58。")]:
            with self.subTest(n=n):
                selected = wiki._filter_candidates_relevant_to_number([quote], n, kind="other")
                page = gen.render_number_page(gen.build_info(n), None, None, None, None, {n: selected}, None)
                self.assertIn(quote, page)

    def test_issue_trends_lift_science_and_number_theory_on_every_page(self):
        # 傾向の加点は話題名のない文を閾値30の上へ押し上げ、Issue 個別の加点よりは低い。
        cases = [
            (500, "other", "水素のライマンα線の波長は約121.6 nm。", 15),
            (5, "other", "4ビットCPU。", 15),
            (500, "other", "ビートルズのアルバム。", 0),
            (500, "property", "1/500 の循環節。", 15),
            (555, "other", "NE555は集積回路。", 30),
        ]
        for number, kind, text, bonus in cases:
            with self.subTest(number=number, text=text):
                self.assertEqual(wiki.issue_quote_bonus(number, kind, text), bonus)
        self.assertGreaterEqual(4 * 4 + 15, wiki._IMPORTANCE_THRESHOLD)

    def test_issue_topics_survive_the_number_relevance_filter(self):
        # 記事中の文は数字を書かないことが多い。数字を限定した規則に一致すれば残す。
        reptend = "循環節が n − 1 である巡回数を作る15番目の素数である。"
        self.assertEqual(wiki._filter_candidates_relevant_to_number([reptend], 179, kind="property"), [reptend])
        self.assertEqual(wiki._filter_candidates_relevant_to_number([reptend], 178, kind="property"), [])
        trend_only = "波長の説明。"
        self.assertEqual(wiki._filter_candidates_relevant_to_number([trend_only], 500, kind="other"), [])

    def test_new_candidates_cross_the_cutoff_and_manual_pins_keep_priority(self):
        show = "555を題名に含むテレビ番組・映画・漫画で長く親しまれている。"
        timer = "NE555は時間を計るための集積回路。"
        source = show + "\n" + timer
        extract = wiki.extract_other_candidate_items_from_plain_text
        self.assertEqual(extract(source, max_candidates=1), [show])
        self.assertEqual(extract(source, max_candidates=1, n=555), [timer])
        scoring = dict(term_freq={}, searchhits_cache={}, offline=True, limit=1, threshold=30, kind="other")
        self.assertEqual(wiki._select_by_importance([show, timer], n=555, **scoring), [timer])
        self.assertEqual(wiki._select_by_importance([show, timer], n=555, pinned_substrings=["テレビ番組"], **scoring), [show])

    def test_cached_quotes_keep_their_source_and_stable_order(self):
        first, second = "映画の555。", "鉄道の555。"
        timer, other_timer = "NE555の説明。", "555タイマーの名称。"
        original = [first, second, timer, other_timer]
        self.assertEqual(gen._prioritize_cached_quotes(original, 555, "other", []), [timer, other_timer, first, second])
        self.assertEqual(gen._prioritize_cached_quotes(original, 555, "other", ["鉄道"]), [second, timer, other_timer, first])
        self.assertEqual(gen._prioritize_cached_quotes(original, 554, "other", ["鉄道"]), original)


if __name__ == "__main__":
    unittest.main()
