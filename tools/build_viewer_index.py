"""assets/numbers-index.json（Numbers Lore Viewer 用の検索インデックス）を生成する。

ビューアー（index.html / assets/app.js）は本 JSON の filters をチップ UI として描画し、
records の loreFilters / propertyFilters / searchText と、任意の issueSnippets で絞り込みを行う。
`generate_numbers.py` の実行後（または単体で）呼び出して、ページ内容と同期させる。

重要: フラグを追加・改名したら **本ファイルの PROPERTY_FILTER_DEFS / FLAG_NAME_TO_KEY**
（および、いわれカテゴリなら LORE_FILTER_DEFS）も必ず更新すること。
更新を忘れるとページには出るのにビューアーで絞り込めない状態になる。
整合は `python tools/check_viewer_filters.py` で検査できる。

使い方:
    python tools/build_viewer_index.py
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import generate_numbers as gen
from number_range import MAX_NUMBER
from progress import ProgressBar

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = ROOT / "assets" / "numbers-index.json"

# ビューアーのチップ表示順（いわれカテゴリ）
LORE_FILTER_DEFS = [
    # 全ページに付くので絞り込みにならない。定義は検索語のために残し、チップは出さない。
    {"key": "numerology", "label": "数秘・エンジェル", "hidden": True},
    {"key": "gematria", "label": "ゲマトリア"},
    {"key": "kikkyo", "label": "吉凶・忌み数"},
    {"key": "folklore", "label": "伝承・神話・名数"},
    {"key": "gogen", "label": "語源・数詞"},
    {"key": "meisu", "label": "番号のいわれ"},
    {"key": "goro", "label": "語呂合わせ・スラング"},
    {"key": "fiction", "label": "創作作品"},
]

# 性質カテゴリの大分類。基本の分類（特殊・素数・合成数・偶数・奇数）以外のチップは、
# 素数の子（"parent": "prime"）か、ここに挙げた大分類のどれかに入れる。
PROPERTY_GROUPS = {
    "group_science": ("科学・技術", list(gen.SCIENCE_FILTER_LABELS)),
    "group_divisor": ("約数・因数", (
        "perfect abundant deficient semiperfect weird amicable betrothed harmonic_divisor "
        "highly_composite superabundant semiprime sphenic powerful achilles perfect_totient "
        "totient_value nontotient twin_prime_product hamming").split()),
    "group_figurate": ("図形数", (
        "square cube triangular polygonal centered_polygonal pronic tetrahedral square_pyramidal "
        "pentagonal_pyramidal pentatope stella_octangula cake").split()),
    "group_sequence": ("数列・数え上げ", (
        "fibonacci lucas pell tribonacci tetranacci jacobsthal perrin catalan bell motzkin "
        "derangement factorial alt_factorial euler_number tangent_number").split()),
    "group_formula": ("式の形", (
        "mersenne fermat proth cullen woodall carol kynea thabit leyland euclid kummer").split()),
    "group_digits": ("桁・並び", (
        "harshad happy palindrome smith narcissistic zuckerman kaprekar factorion brazilian "
        "friedman vampire keith").split()),
    "group_other": ("その他", (
        "lucky ulam carmichael giuga odd_fibonacci_pseudoprime requires_four_squares "
        "constructible_polygon taxicab_two").split()),
}

# ビューアーのチップ表示順（性質カテゴリ）。
# 先頭は分類・偶奇、続いて古典フラグ、その後に拡張フラグ（フラグの解説と対応）。
PROPERTY_FILTER_DEFS = [
    {"key": "special", "label": "特殊（0/1）"},
    {"key": "prime", "label": "素数"},
    {"key": "composite", "label": "合成数"},
    {"key": "even", "label": "偶数"},
    {"key": "odd", "label": "奇数"},
    *({"key": key, "label": label} for key, (label, _) in PROPERTY_GROUPS.items()),
    *({"key": key, "label": label} for key, label in gen.SCIENCE_FILTER_LABELS.items()),
    {"key": "square", "label": "平方数"},
    {"key": "cube", "label": "立方数"},
    {"key": "triangular", "label": "三角数"},
    {"key": "fibonacci", "label": "フィボナッチ数"},
    {"key": "mersenne", "label": "メルセンヌ数"},
    {"key": "perfect", "label": "完全数"},
    {"key": "abundant", "label": "過剰数"},
    {"key": "deficient", "label": "不足数"},
    {"key": "semiprime", "label": "半素数"},
    {"key": "sphenic", "label": "楔数"},
    {"key": "harshad", "label": "ハーシャッド数"},
    {"key": "happy", "label": "ハッピー数"},
    {"key": "palindrome", "label": "回文数"},
    {"key": "palindromic_prime", "parent": "prime", "label": "回文素数"},
    {"key": "emirp", "parent": "prime", "label": "エマープ"},
    {"key": "twin_prime", "parent": "prime", "label": "双子素数"},
    {"key": "sophie_germain", "parent": "prime", "label": "ソフィー・ジェルマン素数"},
    {"key": "safe_prime", "parent": "prime", "label": "安全素数"},
    {"key": "highly_composite", "label": "高度合成数"},
    {"key": "factorial", "label": "階乗数"},
    {"key": "lucas", "label": "リュカ数"},
    {"key": "pell", "label": "ペル数"},
    {"key": "catalan", "label": "カタラン数"},
    # --- 数列への所属（generate_numbers.py の _SEQUENCE_SPECS と対応）---
    {"key": "polygonal", "label": "多角数"},
    {"key": "centered_polygonal", "label": "中心つき多角数"},
    {"key": "pronic", "label": "矩形数"},
    {"key": "tetrahedral", "label": "三角錐数"},
    {"key": "square_pyramidal", "label": "四角錐数"},
    {"key": "pentagonal_pyramidal", "label": "五角錐数"},
    {"key": "pentatope", "label": "五胞体数"},
    {"key": "stella_octangula", "label": "星型八面体数"},
    {"key": "cake", "label": "ケーキ数"},
    {"key": "lucky", "label": "幸運数"},
    {"key": "ulam", "label": "ウラム数"},
    {"key": "smith", "label": "スミス数"},
    {"key": "narcissistic", "label": "ナルシシスト数"},
    {"key": "zuckerman", "label": "ズッカーマン数"},
    {"key": "powerful", "label": "多冪数"},
    {"key": "achilles", "label": "アキレス数"},
    {"key": "proth", "label": "プロス数"},
    {"key": "leyland", "label": "レイランド数"},
    {"key": "hamming", "label": "ハミング数"},
    {"key": "kaprekar", "label": "カプレカ数"},
    {"key": "semiperfect", "label": "疑似完全数"},
    {"key": "perfect_totient", "label": "完全トーシェント数"},
    {"key": "harmonic_divisor", "label": "調和数（オア数）"},
    {"key": "superabundant", "label": "超過剰数"},
    {"key": "totient_value", "label": "トーシェント数"},
    {"key": "factorion", "label": "ファクトリオン"},
    {"key": "alt_factorial", "label": "交互階乗"},
    {"key": "bell", "label": "ベル数"},
    {"key": "motzkin", "label": "モツキン数"},
    {"key": "derangement", "label": "モンモール数"},
    {"key": "euler_number", "label": "オイラー数"},
    {"key": "tangent_number", "label": "タンジェント数"},
    {"key": "fermat", "label": "フェルマー数"},
    {"key": "euclid", "label": "ユークリッド数"},
    {"key": "kummer", "label": "クンマー数"},
    {"key": "cullen", "label": "カレン数"},
    {"key": "woodall", "label": "ウッダル数"},
    {"key": "carol", "label": "キャロル数"},
    {"key": "kynea", "label": "キネア数"},
    {"key": "thabit", "label": "サービット数"},
    {"key": "tribonacci", "label": "トリボナッチ数"},
    {"key": "tetranacci", "label": "テトラナッチ数"},
    {"key": "jacobsthal", "label": "ヤーコプスタール数"},
    {"key": "perrin", "label": "ペラン数"},
    {"key": "pythagorean_prime", "parent": "prime", "label": "ピタゴラス素数"},
    {"key": "balanced_prime", "parent": "prime", "label": "平衡素数"},
    {"key": "super_prime", "parent": "prime", "label": "スーパー素数"},
    {"key": "euler_prime", "parent": "prime", "label": "オイラー素数"},
    {"key": "cuban_prime", "parent": "prime", "label": "キュバン素数"},
    {"key": "chen_prime", "parent": "prime", "label": "陳素数"},
    {"key": "permutable_prime", "parent": "prime", "label": "置換可能素数"},
    {"key": "left_truncatable_prime", "parent": "prime", "label": "左切り捨て可能素数"},
    {"key": "right_truncatable_prime", "parent": "prime", "label": "右切り捨て可能素数"},
    {"key": "mersenne_prime", "parent": "prime", "label": "メルセンヌ素数"},
    {"key": "wagstaff_prime", "parent": "prime", "label": "ワグスタッフ素数"},
    {"key": "nsw_prime", "parent": "prime", "label": "NSW素数"},
    {"key": "brazilian", "label": "ブラジル数"},
    {"key": "odd_fibonacci_pseudoprime", "label": "フィボナッチ擬素数（奇数）"},
    {"key": "nontotient", "label": "ノントーシェント数"},
    {"key": "twin_prime_product", "label": "双子素数の積"},
    {"key": "requires_four_squares", "label": "3平方数の和で表せない数"},
    {"key": "wieferich_prime", "parent": "prime", "label": "ウィーフェリッヒ素数"},
    {"key": "wilson_prime", "parent": "prime", "label": "ウィルソン素数"},
    {"key": "carmichael", "label": "カーマイケル数"},
    {"key": "friedman", "label": "フリードマン数"},
    {"key": "vampire", "label": "ヴァンパイア数"},
    {"key": "keith", "label": "キース数"},
    {"key": "weird", "label": "不思議数"},
    {"key": "giuga", "label": "ジューガ数"},
    {"key": "amicable", "label": "友愛数"},
    {"key": "betrothed", "label": "婚約数（準友愛数）"},
    {"key": "taxicab_two", "label": "タクシー数 Ta(2)"},
    {"key": "pierpont_prime", "parent": "prime", "label": "ピアポント素数"},
    {"key": "proth_prime", "parent": "prime", "label": "プロス素数"},
    {"key": "leyland_prime", "parent": "prime", "label": "レイランド素数"},
    {"key": "constructible_polygon", "label": "作図可能な正多角形の辺数"},
]

_PARENT_OF = {key: group for group, (_, keys) in PROPERTY_GROUPS.items() for key in keys}
for _def in PROPERTY_FILTER_DEFS:
    if _def["key"] in _PARENT_OF:
        _def["parent"] = _PARENT_OF[_def["key"]]

# math_flag_details のフラグ名 → propertyFilters キー
FLAG_NAME_TO_KEY = {
    "平方数": "square",
    "立方数": "cube",
    "三角数": "triangular",
    "フィボナッチ数": "fibonacci",
    "メルセンヌ数": "mersenne",
    "完全数": "perfect",
    "過剰数": "abundant",
    "不足数": "deficient",
    "半素数": "semiprime",
    "楔数": "sphenic",
    "ハーシャッド数": "harshad",
    "ハッピー数": "happy",
    "回文数": "palindrome",
    "回文素数": "palindromic_prime",
    "エマープ": "emirp",
    "双子素数": "twin_prime",
    "ソフィー・ジェルマン素数": "sophie_germain",
    "安全素数": "safe_prime",
    "高度合成数": "highly_composite",
    "階乗数": "factorial",
    "リュカ数": "lucas",
    "ペル数": "pell",
    "カタラン数": "catalan",
    # --- 数列への所属 ---
    "多角数": "polygonal",
    "中心つき多角数": "centered_polygonal",
    "矩形数": "pronic",
    "三角錐数": "tetrahedral",
    "四角錐数": "square_pyramidal",
    "五角錐数": "pentagonal_pyramidal",
    "五胞体数": "pentatope",
    "星型八面体数": "stella_octangula",
    "ケーキ数": "cake",
    "幸運数": "lucky",
    "ウラム数": "ulam",
    "スミス数": "smith",
    "ナルシシスト数": "narcissistic",
    "ズッカーマン数": "zuckerman",
    "多冪数": "powerful",
    "アキレス数": "achilles",
    "プロス数": "proth",
    "レイランド数": "leyland",
    "ハミング数": "hamming",
    "カプレカ数": "kaprekar",
    "疑似完全数": "semiperfect",
    "完全トーシェント数": "perfect_totient",
    "調和数（オア数）": "harmonic_divisor",
    "超過剰数": "superabundant",
    "トーシェント数": "totient_value",
    "ファクトリオン": "factorion",
    "交互階乗": "alt_factorial",
    "ベル数": "bell",
    "モツキン数": "motzkin",
    "モンモール数": "derangement",
    "オイラー数": "euler_number",
    "タンジェント数": "tangent_number",
    "フェルマー数": "fermat",
    "ユークリッド数": "euclid",
    "クンマー数": "kummer",
    "カレン数": "cullen",
    "ウッダル数": "woodall",
    "キャロル数": "carol",
    "キネア数": "kynea",
    "サービット数": "thabit",
    "トリボナッチ数": "tribonacci",
    "テトラナッチ数": "tetranacci",
    "ヤーコプスタール数": "jacobsthal",
    "ペラン数": "perrin",
    "ピタゴラス素数": "pythagorean_prime",
    "平衡素数": "balanced_prime",
    "スーパー素数": "super_prime",
    "オイラー素数": "euler_prime",
    "キュバン素数": "cuban_prime",
    "陳素数": "chen_prime",
    "置換可能素数": "permutable_prime",
    "左切り捨て可能素数": "left_truncatable_prime",
    "右切り捨て可能素数": "right_truncatable_prime",
    "メルセンヌ素数": "mersenne_prime",
    "ワグスタッフ素数": "wagstaff_prime",
    "NSW素数": "nsw_prime",
    "ブラジル数": "brazilian",
    "フィボナッチ擬素数（奇数）": "odd_fibonacci_pseudoprime",
    "ノントーシェント数": "nontotient",
    "双子素数の積": "twin_prime_product",
    "3平方数の和で表せない数": "requires_four_squares",
    "ウィーフェリッヒ素数": "wieferich_prime",
    "ウィルソン素数": "wilson_prime",
    "カーマイケル数": "carmichael",
    "フリードマン数": "friedman",
    "ヴァンパイア数": "vampire",
    "キース数": "keith",
    "不思議数": "weird",
    "ジューガ数": "giuga",
    "友愛数": "amicable",
    "婚約数（準友愛数）": "betrothed",
    "タクシー数 Ta(2)": "taxicab_two",
    "ピアポント素数": "pierpont_prime",
    "プロス素数": "proth_prime",
    "レイランド素数": "leyland_prime",
    "作図可能な正多角形の辺数": "constructible_polygon",
}

_PROP_LABELS = {d["key"]: d["label"] for d in PROPERTY_FILTER_DEFS}
_LORE_LABELS = {d["key"]: d["label"] for d in LORE_FILTER_DEFS}


def _build_record(n: int, lore: dict) -> dict:
    info = gen.build_info(n)

    # --- loreFilters ---
    lore_filters: list[str] = ["numerology"]  # 数秘術・エンジェルナンバーは全ページに収録
    if (lore.get("notable_gematria") or {}).get(str(n)):
        lore_filters.append("gematria")
    entries = (lore.get("entries") or {}).get(str(n)) or []
    for cat in gen.LORE_CATEGORY_ORDER:
        if any(isinstance(e, dict) and e.get("cat") == cat for e in entries):
            lore_filters.append(cat)

    # --- propertyFilters ---
    property_filters: list[str] = []
    if n in (0, 1):
        property_filters.append("special")
    elif info.is_prime:
        property_filters.append("prime")
    else:
        property_filters.append("composite")
    property_filters.append("even" if info.is_even else "odd")
    sequence_issue_flags = []
    flag_names = [name for name, _detail in gen.math_flag_details(n, info)]
    next_terms = gen.next_term_notes(n, flag_names)
    for name in flag_names:
        if name in gen.ISSUE_65_FLAGS:
            sequence_issue_flags.append(name)
        key = FLAG_NAME_TO_KEY.get(name)
        if key and key not in property_filters:
            property_filters.append(key)

    property_filters.extend(gen.science_filter_keys(n))

    # --- snippets ---
    lore_texts = [e["text"] for e in entries if isinstance(e, dict) and e.get("text")]
    snippets = lore_texts[:1]

    # --- searchText ---
    tokens: list[str] = [
        str(n),
        f"{n:03d}",
        info.jp_kanji,
        info.jp_daiji,
        info.jp_reading,
        info.en_words,
    ]
    tokens.extend(_LORE_LABELS[k] for k in lore_filters if k in _LORE_LABELS)
    tokens.extend(_PROP_LABELS[k]
                  for k in property_filters if k in _PROP_LABELS)
    _, reduction = gen.numerology_reduction(n)
    tokens.append(gen.NUMEROLOGY_MEANINGS.get(reduction, ""))
    tokens.extend(lore_texts)
    science_notes = gen.science_notes(n)
    math_notes = gen._load_number_math_notes().get(str(n), [])
    tokens.extend(note["text"] for note in science_notes)
    for note in math_notes:
        tokens.extend((note["title"], note["text"]))
    tokens.extend(text for _, text in next_terms.values())
    search_text = " ".join(tokens).lower()

    record = {
        "n": n,
        "id": f"{n:03d}",
        "title": f"{n}（{n:03d}）",
        "path": gen.number_file_path(n).relative_to(ROOT).as_posix(),
        "loreFilters": lore_filters,
        "propertyFilters": property_filters,
        "snippets": snippets,
        "searchText": search_text,
    }
    # Issue 検索の一覧には、その Issue に由来する見出しまたは最初の一文を出す。
    issue_snippets: dict[str, str] = {}
    for note in [*math_notes, *science_notes, *entries]:
        if isinstance(note, dict) and "issue" in note:
            summary = note.get("title") or note["text"].split("。", 1)[0]
            for issue in [note["issue"], *note.get("related_issues", [])]:
                issue_snippets.setdefault(str(issue), summary)
    if sequence_issue_flags:
        issue_snippets["65"] = "・".join(sequence_issue_flags)
    for name, (issues, text) in next_terms.items():
        for issue in issues:
            summary = f"{name}: {text.split('。', 1)[0]}"
            key = str(issue)
            # 1729 は立方和とカーマイケル数の両方で #80 の対象。
            if key in issue_snippets:
                issue_snippets[key] += " / " + summary
            else:
                issue_snippets[key] = summary
    if issue_snippets:
        record["issueSnippets"] = issue_snippets
    return record


def build_viewer_index() -> dict:
    lore = gen._load_number_lore()
    records = []
    with ProgressBar(MAX_NUMBER + 1, "viewer index") as progress:
        for n in range(MAX_NUMBER + 1):
            records.append(_build_record(n, lore))
            progress.update(n + 1, detail=f"{n:03d}")
    return {
        "generatedAt": datetime.now().isoformat(timespec="seconds"),
        "filters": {
            "lore": LORE_FILTER_DEFS,
            "properties": PROPERTY_FILTER_DEFS,
        },
        "numbers": records,
    }


def write_viewer_index(output_path: Path = OUTPUT_PATH) -> Path:
    data = build_viewer_index()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return output_path


if __name__ == "__main__":
    path = write_viewer_index()
    print(f"wrote {path}")
