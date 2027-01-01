"""個別の Issue から一般化できる数字別の数学ノート。"""

from collections import defaultdict
from collections.abc import Callable
from itertools import combinations_with_replacement
from math import gcd, isqrt, lcm

from number_range import number_folder


def page_link(n: int) -> str:
    return f"[{n}](../{number_folder(n)}/{n:03}.md)"


def add_note(notes: dict[str, list[dict]], n: int, issue: int, title: str, text: str, sources: dict[str, str]) -> None:
    notes.setdefault(str(n), []).append({
        "issue": issue, "title": title, "text": text, "sources": sources,
    })


def square_scaling_notes(limit: int) -> dict[str, list[dict]]:
    """正の平方数を2・3・4個使う順序なしの表現を n と 4n で比較する。"""
    squares = [base * base for base in range(1, isqrt(limit) + 1)]
    counts = {terms: [0] * (limit + 1) for terms in (2, 3, 4)}
    for terms, by_sum in counts.items():
        for powers in combinations_with_replacement(squares, terms):
            total = sum(powers)
            if total <= limit:
                by_sum[total] += 1

    comparisons = defaultdict(list)
    for n in range(1, limit // 4 + 1):
        scaled = 4 * n
        counts_text = "、".join(
            f"{terms}項は{by_sum[n]}→{by_sum[scaled]}通り"
            for terms, by_sum in counts.items()
        )
        odd = counts[4][scaled] - counts[4][n]
        for page in (n, scaled):
            left = str(n) if page == n else page_link(n)
            right = str(scaled) if page == scaled else page_link(scaled)
            comparisons[str(page)].append(
                f"{left} → {right} では{counts_text}。4倍側の底が全て奇数の表現は{odd}通り。"
            )

    source = {
        "平方の剰余と三平方和（Michael Stoll, Introductory Number Theory）":
            "https://mathe2.uni-bayreuth.de/stoll/lecture-notes/IntroductoryNumberTheory.pdf#page=26"
    }
    return {
        n: [{
            "issue": 27,
            "title": "平方和の表現数と4倍",
            "text": "正の整数の平方を使い、順序を区別せず繰り返しを許す。" + "".join(rows)
            + (f"底の偶奇による違いは{page_link(436)}を参照。" if n != "436" and limit >= 436 else ""),
            "sources": source,
        }]
        for n, rows in comparisons.items()
    }


def add_twin_product_notes(notes: dict[str, list[dict]], limit: int, primes: set[int]) -> None:
    sources = {"OEIS A037074（双子素数の積）": "https://oeis.org/A037074"}
    for p in sorted(primes):
        product = p * (p + 2)
        if product < limit and p + 2 in primes:
            add_note(notes, product, 1, "双子素数の積の次に来る平方数",
                     rf"$({p}+1)^2={p}\times{p+2}+1$ なので、{product} の次の整数 "
                     f"{page_link(product + 1)} は二つの素数の中間 ${p+1}$ の平方になる。", sources)


def add_palindrome_notes(notes: dict[str, list[dict]], limit: int,
                         factorization: Callable[[int], list[tuple[int, int]]]) -> None:
    for n in range(limit + 1):
        decimal = str(n)
        if n == 717 or decimal != decimal[::-1]:
            continue
        binary = f"{n:b}"
        if binary == binary[::-1]:
            add_note(notes, n, 6, "2進と10進の両方で回文",
                     f"十進表記の {n} と、先頭に0を補わない二進表記 ${binary}_2$ は左右対称。"
                     f"3桁以下では {page_link(717)} が最大。",
                     {"OEIS A007632（2進・10進の回文数）": "https://oeis.org/A007632"})
        factors = factorization(n)
        if len(factors) == 2 and all(exponent == 1 for _, exponent in factors):
            p, q = (prime for prime, _ in factors)
            total = str(p + q)
            if total == total[::-1]:
                add_note(notes, n, 6, "異なる二つの素因数を足しても回文",
                         rf"${n}={p}\times{q}$ は十進の回文で、素因数の和 ${p}+{q}={total}$ も回文になる。"
                         f"同じ性質を持つ最小の2桁以上の数は {page_link(717)}。",
                         {"OEIS A374331（異なる素因数の和も回文になる半素数）": "https://oeis.org/A374331"})


def _decimal_period(n: int) -> int:
    """n と10が互いに素なときの 1/n の循環節の長さ。"""
    remainder = 10 % n
    length = 1
    while remainder != 1:
        remainder = remainder * 10 % n
        length += 1
    return length


def add_reciprocal_notes(notes: dict[str, list[dict]], limit: int, primes: set[int],
                          factorization: Callable[[int], list[tuple[int, int]]]) -> None:
    periods = {n: _decimal_period(n) for n in range(3, limit + 1) if gcd(n, 10) == 1}
    full_primes = {p for p in primes if periods.get(p) == p - 1}
    sources = {"M. L. Wright「Cycles in Decimal Expansions」": "https://www.mlwright.org/docs/cycles.pdf"}
    twin_details = defaultdict(list)
    for p in sorted(primes):
        q = p + 2
        if q in primes and (p in full_primes or q in full_primes):
            for subject, partner in ((p, q), (q, p)):
                period = periods.get(partner)
                companion = (
                    f"1/{partner} の循環節は {period} 桁"
                    if period is not None else f"1/{partner} は有限小数"
                )
                twin_details[subject].append(f"双子素数の相手 {page_link(partner)} では、{companion}。")

    for n in sorted(full_primes | twin_details.keys()):
        if any(note.get("issue") == 9 for note in notes.get(str(n), [])):
            continue
        if n in full_primes:
            description = f"1/{n} の循環節は {periods[n]} 桁で、分母が素数のときの上限 ${n}-1$ に等しい。"
        elif n in periods:
            description = f"1/{n} の循環節は {periods[n]} 桁。上限は ${n}-1$ 桁である。"
        else:
            description = f"1/{n} は有限小数になる。"
        add_note(notes, n, 9, "素数の逆数と循環節の最長周期",
                 description + "".join(twin_details[n]) + f"両方が上限に達する双子素数の例は {page_link(181)}。",
                 sources)

    for n, period in periods.items():
        if period != 66 or n in primes or n == 851:
            continue
        powers = [p ** exponent for p, exponent in factorization(n)]
        parts = "、".join(f"$1/{power}$ が {periods[power]} 桁" for power in powers)
        explanation = (
            f"分母を互いに素な素数冪に分けると、{parts}。それらの最小公倍数は66になる。"
            if len(powers) > 1 else f"法 {n} で10の累乗が初めて1に戻る指数が66である。"
        )
        add_note(notes, n, 10, "逆数の循環節が66桁になる合成数",
                 f"$1/{n}$ の循環節は {page_link(851)} の逆数と同じ66桁。{explanation}", sources)


def _fibonacci_rank_and_period(modulus: int) -> tuple[int, int]:
    first, second = 0, 1
    rank, period = 0, 0
    while True:
        first, second = second, (first + second) % modulus
        period += 1
        if first == 0 and rank == 0:
            rank = period
        if (first, second) == (0, 1):
            return rank, period


def add_fibonacci_notes(notes: dict[str, list[dict]], limit: int, primes: set[int]) -> None:
    sources = {
        "Fulton・Morris「On arithmetical functions related to the Fibonacci numbers」（1969年）":
            "https://www.impan.pl/en/publishing-house/journals-and-series/acta-arithmetica/all/16/2/96941/"
            "on-arithmetical-functions-related-to-the-fibonacci-numbers",
        "Dishong・Renault「The Fibonacci sequence under a modulus」§§1, 3":
            "https://msp.org/involve/2018/11-5/involve-v11-n5-p04-p.pdf",
    }
    for modulus in range(2, limit + 1):
        rank, period = _fibonacci_rank_and_period(modulus)
        if (modulus in primes and modulus not in {1123, 1187}
                and rank == modulus + 1 and period == 2 * rank and rank <= limit):
            add_note(notes, modulus, 7, "次の添字で初めて割り切れるフィボナッチ数",
                     f"$F_0=0, F_1=1$ と数える。法 {modulus} で最初に0になる正の添字は "
                     f"{page_link(rank)}、余りの組が $(0,1)$ に戻るピサノ周期は {period}。"
                     f"同じ関係は {page_link(1123)} にも現れる。", sources)
            add_note(notes, rank, 7, "フィボナッチ数が前の素数で初めて割り切れる添字",
                     rf"$F_{{{rank}}}$ は {page_link(modulus)} で割り切れる。"
                     f"正の添字で初めて0になり、この素数を法とするピサノ周期は {period}。", sources)
        if modulus != 1176 and modulus % rank == 0:
            add_note(notes, modulus, 7, "自己フィボナッチ約数",
                     rf"最初に $F_k$ が {modulus} で割り切れる正の添字は {rank}。"
                     rf"${rank}$ が ${modulus}$ を割り切るため、$F_{{{modulus}}}$ も {modulus} で割り切れる。"
                     f"三角数でもある例は {page_link(1176)}。", sources)
        doubled = 2 * modulus
        if (modulus != 281 and modulus % 2 == 1 and doubled <= limit
                and rank % 3 != 0 and period % 3 != 0):
            ranks = lcm(rank, 3)
            periods = lcm(period, 3)
            for n, other in ((modulus, doubled), (doubled, modulus)):
                add_note(notes, n, 13, "法を2倍にするとフィボナッチ数の最初の0と周期が3倍",
                         f"法 {modulus} から法 {doubled} へ変えると、最初に0になる正の添字は {rank}→{ranks}、"
                         f"ピサノ周期は {period}→{periods} になる。{modulus} は奇数で法2では両方が3なので、"
                         "元の値と3の最小公倍数で求まる。"
                         f"比較先は {page_link(other)}。", sources)


def add_rotation_notes(notes: dict[str, list[dict]], limit: int) -> None:
    sources = {
        "特殊直交群の次元（アルバータ大学）":
            "https://sites.ualberta.ca/~vbouchar/MAPH464/section-Lie-groups.html",
    }
    for dimension in range(3, (1 + isqrt(1 + 8 * limit)) // 2 + 1):
        n = dimension * (dimension - 1) // 2
        if n != 6:
            add_note(notes, n, 4, f"{dimension}次元空間の回転の自由度",
                     f"{dimension}本の座標軸から2本を選ぶ座標平面は ${dimension}({dimension}-1)/2={n}$ 個。"
                     f"各平面に1つの独立な微小回転が対応する。4次元の例は {page_link(6)}。", sources)


def add_digit_multiple_notes(notes: dict[str, list[dict]], limit: int, max_factor: int = 10) -> None:
    """n から kn までの倍数がすべて数字 d を含む最小の n（k≥2）を調べる。"""
    source = {
        "着想元はErich Friedmanの1183の例（各最小値は独立に計算）":
            "https://erich-friedman.github.io/numbers.html"
    }
    for digit in "123456789":
        spans: dict[int, list[int]] = {}
        n = 1
        for factor in range(2, max_factor + 1):
            while n <= limit and not all(digit in str(n * k) for k in range(1, factor + 1)):
                n += 1
            if n > limit:
                break
            spans.setdefault(n, []).append(factor)
        pages = list(spans)
        for index, n in enumerate(pages):
            last = spans[n][-1]
            products = "・".join(str(n * k) for k in range(1, last + 1))
            text = f"{products} のすべてに数字{digit}が現れる。1倍から{last}倍までがこうなる正の整数のうち最小（1から順に検算）。"
            if last < max_factor and digit not in str(n * (last + 1)):
                text += f"{last + 1}倍の {n * (last + 1)} には{digit}が現れない。"
            if index + 1 < len(pages):
                text += f"{spans[pages[index + 1]][-1]}倍まで続く最小の数は {page_link(pages[index + 1])}。"
            if index:
                text += f"{spans[pages[index - 1]][-1]}倍までなら {page_link(pages[index - 1])} が最小。"
            add_note(notes, n, 62, f"倍数に続けて現れる数字{digit}", text, source)


FRIEDMAN = {"着想元はErich Friedmanの数の一覧（値は独立に計算）": "https://erich-friedman.github.io/numbers.html"}


def add_pandigital_notes(notes: dict[str, list[dict]], limit: int) -> None:
    """十進の全数字が現れる累乗の最小の底（#71）と、倍数を並べて全数字を1回ずつ使う組（#73）。"""
    bases: dict[int, list[int]] = defaultdict(list)
    for power in range(4, 13):
        base = next(n for n in range(2, 1000) if len(set(str(n**power))) == 10)
        bases[base].append(power)
    order = sorted(bases, key=bases.get)
    for base, powers in bases.items():
        values = "、".join(f"${base}^{{{k}}}={base**k}$" for k in powers)
        others = "・".join(f"{page_link(b)}（{'・'.join(map(str, bases[b]))}乗）" for b in order if b != base)
        add_note(notes, base, 71, "0〜9がすべて現れる累乗の最小の底",
                 f"{values} の十進表記には0〜9がすべて1回以上現れる。{'・'.join(map(str, powers))}乗でこうなる最小の正整数が {base}。"
                 f"4〜12乗で比べた他の底は {others}。2乗では32043、3乗では2326（どちらも範囲外）。", FRIEDMAN)

    # 4桁以上の整数では3数の合計が12桁以上になるため、探索は999までで十分。
    for a, b, digits in ((2, 6, "0123456789"), (3, 5, "0123456789"), (3, 9, "0123456789"),
                         (2, 3, "123456789"), (3, 5, "123456789")):
        solutions = [n for n in range(1, 1000) if sorted(f"{n}{a * n}{b * n}") == list(digits)]
        kind = f"{digits[0]}〜9"
        for n in solutions:
            rest = [page_link(m) for m in solutions if m != n]
            for page in (n, a * n, b * n):
                if page > limit:
                    continue
                row = "・".join(str(m) if m == page or m > limit else page_link(m) for m in (n, a * n, b * n))
                add_note(notes, page, 73, f"1・{a}・{b}倍で{kind}を1回ずつ使う組",
                         f"{n} の1倍・{a}倍・{b}倍 {row} を並べると、{kind}がちょうど1回ずつ現れる。"
                         + (f"同じ倍率では {'・'.join(rest)} も条件を満たし、これで全部。" if rest
                            else f"同じ倍率でこうなる正整数は {n} だけ。")
                         + ("他の倍率の例は " + page_link(453) + "。" if n != 453 else "他の倍率の例は " + page_link(192) + "。"),
                         FRIEDMAN)


def add_self_conjugate_notes(notes: dict[str, list[dict]], limit: int) -> None:
    """相異なる奇数への分割数。小さい値は多くの列に現れるため、1000以上だけを載せる。"""
    size = 100
    counts = [1] + [0] * size
    for part in range(1, size + 1, 2):
        for total in range(size, part - 1, -1):
            counts[total] += counts[total - part]
    rows = {n: total for total, n in enumerate(counts) if 1000 <= n <= limit}
    for n, total in rows.items():
        near = "、".join(f"{total + d} なら {page_link(counts[total + d])}" for d in (-1, 1) if counts[total + d] in rows)
        add_note(notes, n, 76, f"{total}マスの自己共役ヤング図形の数",
                 f"{page_link(total)} を相異なる正の奇数の和に分ける方法は、順序を区別せず {n} 通り。"
                 f"対角線で折り返しても変わらない（自己共役な）{total}マスのヤング図形も同数ある。"
                 f"対角線上のマスから右と下へ伸びる鉤形が、互いに異なる奇数個のマスになるため。{near}。",
                 {"ノースウェスタン大学・組合せ論講義ノート":
                  "https://sites.math.northwestern.edu/scg479/courses/notes/lecture-notes-306.pdf#page=44",
                  "OEIS A000700": "https://oeis.org/A000700"})


def add_kaprekar_routine_notes(notes: dict[str, list[dict]]) -> None:
    sources = {"Emy Jones「The Kaprekar Routine」（2008年）":
               "https://digitalcommons.unl.edu/mathmidexppap/22/"}
    add_note(notes, 495, 79, "3桁のカプレカ定数",
             "桁を大きい順に並べた数から小さい順に並べた数を引く操作（カプレカ操作）を繰り返す。"
             "ゾロ目を除く3桁の数は、先頭の0を補って3桁に保てば、6回以内に必ず495へ着く。$954-459=495$ なので、着いた後は動かない。"
             f"4桁でゾロ目を除くと6174（範囲外、7回以内）に着く。2桁でゾロ目を除くと1つの数に止まらず、{page_link(9)} などを巡る。"
             f"平方を分割して足すと元に戻る「カプレカ数」（{page_link(999)} など）は定義の違う別の分類で、495は含まれない。", sources)
    cycle = (9, 81, 63, 27, 45)
    for n in cycle:
        path = " → ".join(f"{m:02}" if m == n else f"[{m:02}](../0xx/{m:03}.md)" for m in (*cycle, 9))
        add_note(notes, n, 79, "2桁のカプレカ操作の循環",
                 f"桁を大きい順に並べた数から小さい順に並べた数を引く操作を、09のように2桁に保って繰り返すと、ゾロ目以外は {path} の循環に入る。"
                 f"3桁でゾロ目を除くと、1つの数 {page_link(495)} に着く。平方を分割して足す「カプレカ数」とは別の概念。", sources)


def add_sqrt3_notes(notes: dict[str, list[dict]]) -> None:
    sources = {
        "Heath『A History of Greek Mathematics』第2巻 p.51": "https://www.ms.uky.edu/~sohum/ma330/files/HeathVolII.pdf#page=69",
        "MathPages「Archimedes and the Square Root of 3」": "https://www.mathpages.com/home/kmath038/kmath038.htm",
    }
    for x, y, archimedes in ((1351, 780, True), (265, 153, True), (362, 209, False), (989, 571, False)):
        difference = x * x - 3 * y * y
        side, ox, oy = ("上", 265, 153) if difference == 1 else ("下", 1351, 780)
        for page in (x, y):
            pair = "/".join(str(m) if m == page else page_link(m) for m in (x, y))
            text = (f"{pair} $={x * 10**8 // y / 10**8:.8f}\\ldots$ は $\\sqrt3=1.7320508\\ldots$ をわずかに{side}回る。"
                    f"${x}^2-3\\times{y}^2={difference}$ と、平方の比較だけで確かめられる。")
            if archimedes:
                text += (f"アルキメデスは『円の計測』命題3で {page_link(ox)}/{page_link(oy)} と組にして√3を挟み、"
                         "正96角形から $3+10/71<\\pi<3+1/7$ を導いた。二つの分数の求め方は本文に説明がない。")
            else:
                text += (f"アルキメデスが使った {page_link(1351 if side == '上' else 265)}/{page_link(780 if side == '上' else 153)} と"
                         f"同じ方程式 $x^2-3y^2={difference}$ の隣の解にあたる。")
            add_note(notes, page, 77, f"√3を挟む分数（{side}界）", text, sources)


def add_perft_notes(notes: dict[str, list[dict]], limit: int) -> None:
    """盤上ゲームの初期配置から n 手先までの合法手順の数（perft）。値は手生成を別に実装して検算済み。"""
    bik = {"Aart Bik「Reversi」（オセロとチェッカーの perft）": "https://www.aartbik.com/MISC/reversi.html"}
    games = (
        ("8×8チェッカー（北米式）", (7, 49, 302, 1469, 7361),
         "取れる駒があれば必ず取り、連続して取る動きは一手と数える。",
         {"Martin Fierz「perft for checkers」（2009年）":
          "https://checker-board.blogspot.com/2009/02/perft-for-checkers.html", **bik}),
        ("オセロ", (4, 12, 56, 244, 1396, 8200),
         "初手の4通りは盤の対称性で互いに移り合うが、別々に数える。", bik),
        ("チェス", (20, 400, 8902),
         "初手はポーンの16通りとナイトの4通り。両者の初手は互いに影響しないため、2手で $20^2=400$ になる。",
         {"Chess Programming Wiki「Perft Results」": "https://chessprogramming.org/Perft_Results"}),
        ("シャンチー（中国象棋）", (44, 1920, 79666),
         "初手の44通りのうち24通りは砲の動き。1手目で相手の応手の数が変わり、2手の合計は $44^2=1936$ より少ない。",
         {"Chess Programming Wiki「Chinese Chess Perft Results」":
          "https://www.chessprogramming.org/Chinese_Chess_Perft_Results"}),
    )
    available = [game for game in games if game[1][0] <= limit]
    for index, (game, counts, rule, sources) in enumerate(available):
        related = ""
        if len(available) > 1:
            other_game, other_counts, _, _ = available[(index + 1) % len(available)]
            related = f"{other_game}の初手は {page_link(other_counts[0])} 通り。"
        for depth, n in enumerate(counts, 1):
            if n > limit:
                continue
            steps = []
            for ply, count in enumerate(counts, 1):
                label = page_link(count) if count != n and count <= limit else str(count)
                suffix = "（範囲外）" if count > limit else ""
                steps.append(f"{ply}手で{label}通り{suffix}")
            add_note(notes, n, 91, f"{game}の初期配置からちょうど{depth}手の合法手順数",
                     f"片方の1回の着手を1手と数える。初期配置から交互に指す合法手順の数（perft）は、{'、'.join(steps)}。"
                     f"{rule}同じ配置に至っても、手順が違えば別々に数える。{related}", sources)


def add_power_anagram_notes(notes: dict[str, list[dict]], limit: int) -> None:
    """異なる指数の累乗で、十進表記の各数字の出現回数まで一致する組。"""
    groups: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for base in range(2, limit + 1):
        if base % 10:
            for power in range(5, 16):
                groups["".join(sorted(str(base**power)))].append((base, power))
    found = [(digits, pairs) for digits, pairs in groups.items()
             if len({power for _, power in pairs}) > 1 and len({b**k for b, k in pairs}) > 1]
    for index, (digits, pairs) in enumerate(found):
        related = ""
        if len(found) > 1:
            _, following = found[(index + 1) % len(found)]
            example = " と ".join(f"{page_link(b)} の{k}乗" for b, k in following)
            related = f"別の例は {example}。"
        same_value = ""
        if (4, 10) in pairs and (16, 5) in pairs:
            same_value = "このうち $4^{10}=16^5$ で、どちらも $7^8$ とは値が異なる。"
        for base, _ in pairs:
            values = "、".join(f"{base if b == base else page_link(b)} の{k}乗（${b**k}$）" for b, k in pairs)
            add_note(notes, base, 94, "累乗の数字を並べ替えると別の累乗になる組",
                     f"{values}は、十進表記の各数字の出現回数が同じ。小さい順に並べるとどれも {digits} になる。{same_value}"
                     f"底が2〜{limit}（10の倍数を除く）、指数が5〜15の範囲で、指数も値も異なる累乗に共通する"
                     f"このような昇順の数字列は{len(found)}種類ある。{related}", FRIEDMAN)
