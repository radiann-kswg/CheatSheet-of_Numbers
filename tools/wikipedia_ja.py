from __future__ import annotations

import gzip
import html
import json
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from number_range import MAX_NUMBER
from progress import ProgressBar


WIKIPEDIA_JA_API_ENDPOINT = "https://ja.wikipedia.org/w/api.php"


_RE_GENERIC_NUMBER_DEFINITION_SENTENCE = re.compile(
    r"は\s*[、,]?\s*自然数(?:\s*[、,]?\s*(?:または|また)\s*整数において|\s*[、,]?\s*また\s*整数において|\s*[、,]?\s*または\s*整数において|\s*である)"
)
_RE_GENERIC_NEXT_PREV_SENTENCE = re.compile(r"\d+\s*の次\s*で\s*\d+\s*の前")
_RE_GENERIC_POPE = re.compile(r"第\s*\d+\s*代\s*ローマ教皇")
_RE_GENERIC_QURAN_SURA = re.compile(
    r"(?:クルアーン|コーラン).{0,40}スーラ|スーラ.{0,40}(?:クルアーン|コーラン)")
_RE_GENERIC_OTHER_RELATED_STUB = re.compile(
    r"^その他\s*(?:\d+|[零〇一二三四五六七八九十百千]+)\s*に関連すること。?$"
)


def _is_generic_low_demand_topic(text: str, *, kind: str) -> bool:
    """Return True for excerpts that are broadly repeated / low-value across many numbers.

    Policy:
    - Exclude from importance threshold selection (but allow explicit pins).
    - Keep this conservative; add patterns only when they're clearly generic.
    """

    s = _clean_text(text)
    if not s:
        return True

    # Generic numeric definition (common to almost every number article).
    if _RE_GENERIC_NUMBER_DEFINITION_SENTENCE.search(s) or _RE_GENERIC_NEXT_PREV_SENTENCE.search(s):
        return True

    if kind == "other":
        # Highly repeated across many numbers in Wikipedia's "その他".
        if _RE_GENERIC_POPE.search(s):
            return True
        if _RE_GENERIC_QURAN_SURA.search(s):
            return True
        # Content-less stub lines that add no information.
        if _RE_GENERIC_OTHER_RELATED_STUB.search(s):
            return True

    return False


_KANJI_DIGITS: dict[int, str] = {
    0: "零",
    1: "一",
    2: "二",
    3: "三",
    4: "四",
    5: "五",
    6: "六",
    7: "七",
    8: "八",
    9: "九",
}


def to_japanese_kanji(
    n: int,
    *,
    digits: dict[int, str] = _KANJI_DIGITS,
    ten: str = "十",
    hundred: str = "百",
    thousand: str = "千",
) -> str:
    if not (0 <= n <= 9999):
        raise ValueError("Supported range is 0..9999")
    if n == 0:
        return digits[0]

    parts: list[str] = []
    for place, unit in ((1000, thousand), (100, hundred), (10, ten)):
        digit, n = divmod(n, place)
        if digit:
            parts.append(unit if digit == 1 else digits[digit] + unit)
    if n:
        parts.append(digits[n])
    return "".join(parts)


def _number_relevance_tokens(n: int) -> set[str]:
    # Tokens to ensure the excerpt is about the target number.
    # We intentionally keep this conservative to avoid pulling in unrelated fragments.
    kanji = to_japanese_kanji(n)
    tokens: set[str] = {str(n), f"{n:03d}", kanji, f"第{n}", f"第{kanji}"}
    if n < 100:
        tokens.add(f"{n:02d}")
    return {t for t in tokens if isinstance(t, str) and t}


def _filter_candidates_relevant_to_number(
    candidates: list[str],
    n: int,
    *,
    kind: str,
    pinned_substrings: list[str] | None = None,
) -> list[str]:
    tokens = _number_relevance_tokens(n)
    pins: list[str] = []
    if pinned_substrings:
        pins = [_clean_text(p) for p in pinned_substrings if isinstance(p, str)]
        pins = [p for p in pins if p]
    out: list[str] = []
    for s in candidates:
        s2 = _clean_text(s)
        if not s2:
            continue
        # Always keep pinned candidates, even if they don't contain number tokens.
        # 数字を限定した Issue の加点規則に一致する文も、その数字の記事の話題として残す。
        if (pins and any(p in s2 for p in pins)) or matches_number_issue(n, kind, s2):
            out.append(s2)
            continue
        # Ignore leading ordinal/parenthetical markers like "(603) ...".
        # These often appear in list items and are not evidence that the excerpt is about the number.
        s_match = re.sub(r"^\(\s*\)\s*", "", s2)
        s_match = re.sub(r"^[（(]\s*[0-9一二三四五六七八九十]*\s*[)）]\s*", "", s_match)

        if any(tok in s_match for tok in tokens):
            out.append(s2)
            continue
        # Fallback phrases that still clearly refer to the number within the article context.
        # Guardrail: don't accept fallback lines that contain other multi-digit numbers
        # (e.g., 603-page excerpt that only talks about 600) unless the target token matches.
        has_other_large_number = bool(re.search(r"\d{3,}|[一二三四五六七八九]百|千", s_match))
        if ("この数" in s_match or "この数字" in s_match) and not has_other_large_number:
            out.append(s2)
            continue
        if kind == "property" and ("その数" in s_match or "当該" in s_match) and not has_other_large_number:
            out.append(s2)
            continue
    return out


@dataclass(frozen=True)
class WikipediaSection:
    index: str
    line: str


@dataclass(frozen=True)
class WikipediaIntro:
    title: str
    extract: str


def _http_get_json(
    url: str,
    params: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
    timeout_sec: float = 20.0,
    max_retries: int = 3,
    base_sleep_sec: float = 1.0,
) -> dict:
    if params:
        q = urllib.parse.urlencode(params)
        full_url = f"{url}?{q}"
    else:
        full_url = url

    req_headers = {
        "Accept": "application/json",
        "Accept-Encoding": "gzip, deflate",
        "User-Agent": "CheatSheet-of-Numbers/1.0 (Wikipedia intro fetch; contact: none)",
    }
    if headers:
        req_headers.update(headers)

    last_err: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            req = urllib.request.Request(full_url, headers=req_headers)
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                raw = resp.read()
                content_encoding = (resp.headers.get(
                    "Content-Encoding") or "").lower()

            if content_encoding == "gzip":
                raw = gzip.decompress(raw)

            return json.loads(raw.decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            last_err = e
            if attempt >= max_retries:
                break

            sleep_sec = base_sleep_sec * (2**attempt)
            if isinstance(e, urllib.error.HTTPError):
                if e.code == 429:
                    retry_after = None
                    try:
                        retry_after = e.headers.get("Retry-After")
                    except Exception:  # noqa: BLE001
                        retry_after = None

                    if retry_after and str(retry_after).strip().isdigit():
                        sleep_sec = max(sleep_sec, float(
                            str(retry_after).strip()))
                    else:
                        sleep_sec = max(sleep_sec, 30.0)
                elif e.code in (502, 503, 504):
                    sleep_sec = max(sleep_sec, 5.0)

            time.sleep(sleep_sec)

    raise RuntimeError(
        f"HTTP GET failed: {full_url} ({last_err})") from last_err


def _clean_text(text: str) -> str:
    # Normalize whitespace/newlines without changing meaning.
    text = text.replace("\u00a0", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _clean_text_preserve_newlines(text: str) -> str:
    text = text.replace("\u00a0", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[\t ]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    lines = [ln.strip() for ln in text.split("\n")]
    lines = [ln for ln in lines if ln]
    return "\n".join(lines)


def _first_sentence_ja(text: str) -> str | None:
    text = _clean_text(text)
    if not text:
        return None

    # Prefer first sentence ending with '。'.
    if "。" in text:
        first = text.split("。", 1)[0].strip()
        if first:
            return first + "。"

    # Fallback: use first 100 chars.
    return text[:100].rstrip() + ("…" if len(text) > 100 else "")


def fetch_intros_by_titles(titles: list[str]) -> dict[str, WikipediaIntro]:
    # MediaWiki API: up to ~50 titles per request.
    out: dict[str, WikipediaIntro] = {}
    chunk_size = 50

    for i in range(0, len(titles), chunk_size):
        chunk = titles[i: i + chunk_size]
        titles_param = "|".join(chunk)

        data = _http_get_json(
            WIKIPEDIA_JA_API_ENDPOINT,
            params={
                "action": "query",
                "format": "json",
                "formatversion": "2",
                "prop": "extracts",
                "exintro": "1",
                "explaintext": "1",
                "exsectionformat": "plain",
                "redirects": "1",
                "titles": titles_param,
            },
            timeout_sec=30.0,
        )

        pages = data.get("query", {}).get("pages", [])
        if isinstance(pages, list):
            for p in pages:
                if not isinstance(p, dict):
                    continue
                title = p.get("title")
                if not isinstance(title, str) or not title:
                    continue
                extract = p.get("extract")
                if not isinstance(extract, str):
                    extract = ""
                extract = _clean_text(extract)
                out[title] = WikipediaIntro(title=title, extract=extract)

        time.sleep(0.2)

    return out


def fetch_sections(title: str) -> list[WikipediaSection]:
    data = _http_get_json(
        WIKIPEDIA_JA_API_ENDPOINT,
        params={
            "action": "parse",
            "format": "json",
            "formatversion": "2",
            "prop": "sections",
            "redirects": "1",
            "page": title,
        },
        timeout_sec=30.0,
    )
    parse = data.get("parse")
    if not isinstance(parse, dict):
        return []
    sections = parse.get("sections")
    if not isinstance(sections, list):
        return []

    out: list[WikipediaSection] = []
    for s in sections:
        if not isinstance(s, dict):
            continue
        index = s.get("index")
        line = s.get("line")
        if isinstance(index, str) and isinstance(line, str):
            out.append(WikipediaSection(index=index, line=line))
    return out


def fetch_section_wikitext(title: str, section_index: str) -> str:
    data = _http_get_json(
        WIKIPEDIA_JA_API_ENDPOINT,
        params={
            "action": "parse",
            "format": "json",
            "formatversion": "2",
            "prop": "wikitext",
            "redirects": "1",
            "page": title,
            "section": section_index,
        },
        timeout_sec=30.0,
    )
    parse = data.get("parse")
    if not isinstance(parse, dict):
        return ""
    wt = parse.get("wikitext")
    if isinstance(wt, str):
        return wt
    return ""


_WIKI_ATOM = re.compile("\ue000([0-9]+)\ue001")
_WIKI_MATH = re.compile("\ue002([0-9]+)\ue003")
_UNKNOWN_TEMPLATE = "\ufffc"
_LOST_MATH = "\ufffd"


def wikitext_to_plain_text_keep_newlines(wikitext: str) -> str:
    """引用をリスト項目ごとに残し、MediaWiki の数式を本文の処理から保護する。"""
    atoms: list[str] = []
    formulas: list[str] = []

    def save(value: str) -> str:
        atoms.append(value)
        return f"\ue000{len(atoms) - 1}\ue001"

    def restore(value: str) -> str:
        return _WIKI_ATOM.sub(lambda m: atoms[int(m[1])], value)

    def math_span(match: re.Match) -> str:
        # 改行は TeX の空白。\\（行列などの改行指定）とグループはそのまま保持する。
        formula = _clean_text(html.unescape(html.unescape(match[1])))
        if not formula or "$" in formula:
            return _LOST_MATH
        formulas.append(formula)
        return f"\ue002{len(formulas) - 1}\ue003"

    def template(match: re.Match) -> str:
        name, *args = (s.strip() for s in match[1].split("|"))
        name = name.casefold()
        args = [_WIKI_MATH.sub(lambda m: formulas[int(m[1])], restore(s)) for s in args]
        if name in ("oeis", "oeis2", "see", "see also", "seealso"):
            return " "
        if name in ("π", "pi") and not args:
            return save("π")
        if name == "仮リンク" and args and args[0]:
            return save(args[0])
        if len(args) == 1 and args[0]:
            if name in ("math", "mvar"):
                return save(args[0].removeprefix("1="))
            if name in ("sup", "sub"):
                return save(("^" if name == "sup" else "_") + "{" + args[0] + "}")
            if name in ("overline", "underline"):
                return save("\\" + name + "{" + args[0] + "}")
        if name in ("sfrac", "frac", "分数") and 1 <= len(args) <= 3 and all(args):
            if len(args) == 1:
                args.insert(0, "1")
            fraction = rf"\frac{{{args[-2]}}}{{{args[-1]}}}"
            return save((args[0] if len(args) == 3 else "") + fraction)
        if name in ("math", "mvar", "sup", "sub", "overline", "underline", "sfrac", "frac", "分数"):
            return _LOST_MATH
        return _UNKNOWN_TEMPLATE

    def html_notation(match: re.Match) -> str:
        tag, attributes, body = match.groups()
        if tag.lower() == "span" and not re.search(
            r"""\bstyle\s*=\s*["']?[^"'<>]*?\btext-decoration(?:-line)?\s*:[^;"'<>]*\bunderline\b""",
            attributes, re.I,
        ):
            return body
        mark = {"sup": "^", "sub": "_", "u": r"\underline", "span": r"\underline"}[tag.lower()]
        content = _WIKI_MATH.sub(lambda m: formulas[int(m[1])], body).strip()
        return mark + "{" + content + "}" if content else _LOST_MATH

    # 不正な入力の私用領域文字が保存した数式と取り違えられないようにする。
    text = re.sub("[\ue000-\ue003]", "", wikitext)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
    text = re.sub(r"<ref\b[^>]*?/\s*>|<ref\b[^>]*>.*?</ref\s*>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<math\b[^>]*>((?:(?!</?math\b).)*?)</math\s*>", math_span, text, flags=re.I | re.S)
    # 閉じていないタグの行から不完全な数式を取り出さない。
    text = re.sub(r"^[^\n]*</?math\b.*?(?=\n[ \t]*[*#;:=]|\Z)", "", text, flags=re.I | re.S | re.M)
    # 読点直後の行内改行は文の続き。ここで切ると「…であり、。」が引用候補になる。
    # タグ直後のソース改行も続きとして除く。ただし次の行が箇条書き・見出しなら境界を残す。
    text = re.sub(r"、[ \t]*<br\s*/?>[ \t]*(?:\r?\n(?![ \t]*[*#;:=]))?", "、 ", text, flags=re.I)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    # [[項目|表示名]] の区切りは、外側の分数テンプレートの引数に数えない。
    text = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"\2", text)
    text = re.sub(r"\[\[([^\]]+)\]\]", r"\1", text)
    # Wiki構文を先に解く。退避した入れ子の結果（TeXの波括弧）は再解釈しない。
    for _ in range(10):
        text, count = re.subn(r"\{\{([^{}]*)\}\}", template, text)
        if not count:
            break
    text = re.sub(r"^.*\{\{.*$", "", text, flags=re.M)
    text = restore(text)
    text = re.sub(r"\[(https?://\S+)\s+([^\]]+)\]", r"\2", text)
    text = re.sub(r"\[https?://\S+\]", " ", text)
    text = text.replace("'''''", "").replace("'''", "").replace("''", "")
    text = re.sub(r"^[ \t]*=+[ \t]*(.*?)[ \t]*=+[ \t]*$", r"\1", text, flags=re.M)
    text = re.sub(r"^[*#;:]+[ \t]*", "", text, flags=re.M)
    # 数字や式に付いた表示上の意味を、入れ子の内側から残す。
    for _ in range(10):
        text, count = re.subn(r"<(sup|sub|u|span)\b([^>\n]*)>([^<>\n]*)</\1\s*>", html_notation, text, flags=re.I)
        if not count:
            break
    text = re.sub(r"</?(?:sup|sub|u)\b[^>]*>", _LOST_MATH, text, flags=re.I)
    text = re.sub(r"</?[A-Za-z][\w:-]*(?:\s[^<>\n]*)?\s*/?>", " ", text)
    text = html.unescape(html.unescape(text))
    lines: list[str] = []
    for line in text.splitlines():
        # 未対応テンプレートで数式の項を落とすと、原文にない等式を作ってしまう。
        if _LOST_MATH in line:
            continue
        if _UNKNOWN_TEMPLATE in line and re.search(r"[=+×÷^_√\ue002]|\\(?:frac|overline|underline)", line):
            continue
        lines.append(line.replace(_UNKNOWN_TEMPLATE, " "))
    text = _clean_text_preserve_newlines("\n".join(lines))
    return _WIKI_MATH.sub(lambda m: "$" + formulas[int(m[1])] + "$", text)


def wikitext_to_plain_text(wikitext: str) -> str:
    return _clean_text(wikitext_to_plain_text_keep_newlines(wikitext))


# 単独の記事がない数（1021 など）は「1000」の記事の一覧節にリダイレクトされる。
NUMBER_LIST_TITLE = "1000"
_NUMBER_LIST_SECTION = re.compile(r"^(\d+)\s*から\s*(\d+)\s*までの数$")
_NUMBER_LIST_ITEM = re.compile(r"^\*\s*'''(?:\[\[)?(\d+)(?:\]\])?'''")


def extract_number_list_items_from_wikitext(wikitext: str) -> dict[int, str]:
    """「* '''1021''' - 説明」の一覧から、数ごとの1行を引用用の平文にする。"""
    out: dict[int, str] = {}
    for line in wikitext.splitlines():
        m = _NUMBER_LIST_ITEM.match(line)
        text = wikitext_to_plain_text(line) if m else ""
        if text:
            out.setdefault(int(m[1]), text)
    return out


def load_or_build_wikipedia_number_list_items(
    cache_path: Path,
    refresh: bool = False,
    offline: bool = False,
) -> dict[int, dict[str, str]]:
    """Return {n: {"section": 節名, "text": 一覧の1行}}。収録上限が広がったら再取得する。

    `--only` の部分生成で一部だけを保存すると、以後の全数生成で欠けたままになる。
    このため要求された数に関係なく、収録範囲（0〜MAX_NUMBER）の項目をすべて取得・保存する。
    """
    cached: dict = {}
    if cache_path.exists():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception:
            cached = {}
    if offline or (not refresh and cached.get("meta", {}).get("max_number", 0) >= MAX_NUMBER):
        return {int(k): v for k, v in cached.get("items", {}).items()}

    wanted = set(range(MAX_NUMBER + 1))
    ranges = [(s, int(m[1]), int(m[2])) for s in fetch_sections(NUMBER_LIST_TITLE)
              if (m := _NUMBER_LIST_SECTION.match(s.line))]
    items: dict[str, dict[str, str]] = {}
    for section, lo, hi in ranges:
        # 「1001 から 1999 までの数」のような親節は小節を含むので、最も細かい節だけ読む。
        if any(o is not section and lo <= olo and ohi <= hi for o, olo, ohi in ranges):
            continue
        if not wanted & set(range(lo, hi + 1)):
            continue
        wikitext = fetch_section_wikitext(NUMBER_LIST_TITLE, section.index)
        for n, text in extract_number_list_items_from_wikitext(wikitext).items():
            if lo <= n <= hi and n in wanted:
                items[str(n)] = {"section": section.line, "text": text}
        time.sleep(0.2)
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(
        {"meta": {"version": 1, "source": f"ja.wikipedia.org/wiki/{NUMBER_LIST_TITLE}",
                  "max_number": MAX_NUMBER}, "items": items},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {int(k): v for k, v in items.items()}


_IMPORTANCE_THRESHOLD = 30
_MAX_SEARCH_QUERIES_PER_NUMBER = 6


@cache
def _issue_quote_rules() -> dict[tuple[int, str], list[tuple[re.Pattern[str], int]]]:
    path = Path(__file__).with_name("wikipedia_ja_importance_overrides_v1.json")
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    rules: dict[tuple[int, str], list[tuple[re.Pattern[str], int]]] = {}
    for rule in config.get("issue_weights", []):
        bonus = rule["bonus"]
        if not 1 <= bonus <= 100:
            raise ValueError(f"Issue #{rule['issue']} の引用加点は1〜100で指定してください")
        pattern = re.compile(rule["pattern"], re.IGNORECASE)
        # numbers を省いた規則は、Issue 全体の傾向として全ての数字に効く。
        for n in rule.get("numbers", [None]):
            rules.setdefault((n, rule["kind"]), []).append((pattern, bonus))
    return rules


def matches_number_issue(n: int, kind: str, text: str) -> bool:
    """番号を限定した規則だけを対象にし、全ページ共通の加点は含めない。"""
    return any(pattern.search(text) for pattern, _ in _issue_quote_rules().get((n, kind), ()))


def issue_quote_bonus(n: int | None, kind: str, text: str) -> int:
    """この数字・節の話題に一致したルールのうち最大の加点を返す。"""
    if n is None:
        return 0
    rules = _issue_quote_rules()
    candidates = [*rules.get((n, kind), ()), *rules.get((None, kind), ())]
    return max((bonus for pattern, bonus in candidates if pattern.search(text)), default=0)


def _load_pins_config(pins_path: Path) -> dict[int, dict[str, list[str]]]:
    """Load per-number pinned substrings for forced selection.

    File format (JSON):
    {
      "meta": {"version": 1},
      "pins": {
        "42": {"property": ["..."], "other": ["..."]}
      }
    }
    """

    if not pins_path.exists():
        return {}
    try:
        raw = json.loads(pins_path.read_text(encoding="utf-8"))
    except Exception:
        return {}

    pins = raw.get("pins", {})
    if not isinstance(pins, dict):
        return {}

    out: dict[int, dict[str, list[str]]] = {}
    for k, v in pins.items():
        try:
            n = int(k)
        except Exception:
            continue
        if not isinstance(v, dict):
            continue
        per: dict[str, list[str]] = {}
        for kind in ("property", "other"):
            items = v.get(kind, [])
            if not isinstance(items, list):
                continue
            cleaned: list[str] = []
            seen: set[str] = set()
            for s in items:
                if not isinstance(s, str):
                    continue
                s2 = _clean_text(s)
                if not s2 or s2 in seen:
                    continue
                seen.add(s2)
                cleaned.append(s2)
            if cleaned:
                per[kind] = cleaned
        if per:
            out[n] = per
    return out


def _load_threshold_overrides_config(overrides_path: Path) -> dict[int, dict[str, int]]:
    """Load per-number threshold overrides for importance selection.

    File format (JSON):
    {
      "meta": {"version": 1},
      "thresholds": {
        "57": {"property": 20, "other": 20}
      }
    }
    """

    if not overrides_path.exists():
        return {}
    try:
        raw = json.loads(overrides_path.read_text(encoding="utf-8"))
    except Exception:
        return {}

    thresholds = raw.get("thresholds", {})
    if not isinstance(thresholds, dict):
        return {}

    out: dict[int, dict[str, int]] = {}
    for k, v in thresholds.items():
        try:
            n = int(k)
        except Exception:
            continue
        if not isinstance(v, dict):
            continue
        per: dict[str, int] = {}
        for kind in ("property", "other"):
            val = v.get(kind)
            if isinstance(val, int):
                per[kind] = max(1, min(100, val))
        if per:
            out[n] = per
    return out


def _extract_scoring_term(text: str) -> str | None:
    """Extract a short term to estimate (fame, uniqueness).

    We prefer quoted titles (『...』/「...」) or a Katakana chunk.
    """

    s = _clean_text(text)
    if not s:
        return None

    m = re.search(r"[『「]([^『「』」]{2,40})[』」]", s)
    if m:
        term = m.group(1).strip()
        if 2 <= len(term) <= 40:
            return term

    # Katakana word/phrase often indicates a named entity.
    m = re.search(r"([ァ-ヴー]{4,30})", s)
    if m:
        term = m.group(1).strip()
        if 4 <= len(term) <= 30:
            return term

    # Common patterns for standards/codes.
    m = re.search(r"(ISO\s*\d{3,6}(?:-\d+)*)", s)
    if m:
        return m.group(1).replace(" ", "")
    m = re.search(r"(JIS\s*[A-Z]\s*\d{3,6})", s)
    if m:
        return _clean_text(m.group(1))

    return None


def _heuristic_property_score(s: str) -> int:
    sc = 0
    for kw in _PROPERTY_KEYWORDS:
        if kw in s:
            sc += 3
    if "だけ" in s or "のみ" in s or "ただ" in s:
        sc += 2
    if any(ch in s for ch in ("÷", "/", "×", "^", "=", "√", "π")):
        sc += 2
    if len(s) >= 60:
        sc += 1
    return sc


def _heuristic_other_score(s: str) -> int:
    sc = 0
    for kw in _OTHER_KEYWORDS:
        if kw in s:
            sc += 3
    if any(ch in s for ch in (":", "：")):
        sc += 2
    if re.search(r"[0-9]", s):
        sc += 1
    if re.search(r"[ァ-ヴー]{4,}", s):
        sc += 1
    return sc


def _load_searchhits_cache(cache_path: Path) -> dict[str, int]:
    if not cache_path.exists():
        return {}
    try:
        raw = json.loads(cache_path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    items = raw.get("searchhits", {})
    if not isinstance(items, dict):
        return {}
    out: dict[str, int] = {}
    for k, v in items.items():
        if isinstance(k, str) and isinstance(v, int) and v >= 0:
            out[k] = v
    return out


def _save_searchhits_cache(cache_path: Path, cache: dict[str, int]) -> None:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps(
            {
                "meta": {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
                "searchhits": dict(sorted(cache.items())),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def _fetch_wikipedia_search_totalhits(query: str) -> int:
    q = _clean_text(query)
    if not q:
        return 0
    data = _http_get_json(
        WIKIPEDIA_JA_API_ENDPOINT,
        params={
            "action": "query",
            "format": "json",
            "formatversion": "2",
            "list": "search",
            "srsearch": q,
            "srnamespace": "0",
            "srlimit": "1",
            "srinfo": "totalhits",
        },
        timeout_sec=30.0,
    )
    qi = data.get("query", {})
    if not isinstance(qi, dict):
        return 0
    si = qi.get("searchinfo", {})
    if not isinstance(si, dict):
        return 0
    th = si.get("totalhits")
    return int(th) if isinstance(th, int) and th >= 0 else 0


def _totalhits_to_fame_score(totalhits: int) -> int:
    # Map Wikipedia search total hits -> 1..10.
    # 1e5 hits roughly saturates at 10.
    if totalhits <= 0:
        return 1
    x = math.log10(totalhits + 1)
    score = 1 + int(round(min(1.0, x / 5.0) * 9))
    return max(1, min(10, score))


def _estimate_fame_score(
    term: str | None,
    *,
    offline: bool,
    searchhits_cache: dict[str, int],
    allow_fetch: bool,
) -> int:
    if term is None:
        return 4
    t = _clean_text(term)
    if not t:
        return 4
    if offline or not allow_fetch:
        # Offline fallback: titles/katakana tend to be notable.
        if re.search(r"[ァ-ヴー]{4,}", t):
            return 6
        if re.search(r"(ISO|JIS)", t):
            return 6
        return 5

    if t in searchhits_cache:
        return _totalhits_to_fame_score(searchhits_cache[t])

    try:
        totalhits = _fetch_wikipedia_search_totalhits(t)
    except Exception:
        totalhits = 0
    searchhits_cache[t] = totalhits
    time.sleep(0.1)
    return _totalhits_to_fame_score(totalhits)


def _estimate_uniqueness_score(term: str | None, term_freq: dict[str, int]) -> int:
    if term is None:
        return 4
    t = _clean_text(term)
    if not t:
        return 4
    freq = term_freq.get(t, 0)
    # freq=1 -> 10, freq~10 -> 7, freq~100 -> 5, freq~1000 -> 2
    v = math.log10(freq + 1)
    score = 11 - int(math.ceil(v * 3))
    return max(1, min(10, score))


def _build_term_frequency_from_items(items: dict[int, list[str]]) -> dict[str, int]:
    freq: dict[str, int] = {}
    for lines in items.values():
        for s in lines:
            if not isinstance(s, str):
                continue
            term = _extract_scoring_term(s)
            if not term:
                continue
            term = _clean_text(term)
            if not term:
                continue
            freq[term] = freq.get(term, 0) + 1
    return freq


def _char_bigrams(s: str) -> set[str]:
    # Japanese texts have no spaces; use character bigrams for a simple similarity proxy.
    s2 = _clean_text(s)
    s2 = re.sub(r"\s+", "", s2)
    if len(s2) < 2:
        return set()
    return {s2[i: i + 2] for i in range(len(s2) - 1)}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    if inter == 0:
        return 0.0
    uni = len(a | b)
    return inter / uni if uni else 0.0


def _prune_near_duplicates(items: list[str], *, similarity_threshold: float = 0.88) -> list[str]:
    out: list[str] = []
    grams_cache: list[set[str]] = []
    for s in items:
        s2 = _clean_text(s)
        if not s2:
            continue
        g = _char_bigrams(s2)
        redundant = False
        for og in grams_cache:
            if _jaccard(g, og) >= similarity_threshold:
                redundant = True
                break
        if redundant:
            continue
        out.append(s2)
        grams_cache.append(g)
    return out


def _select_by_importance(
    candidates: list[str],
    *,
    term_freq: dict[str, int],
    searchhits_cache: dict[str, int],
    offline: bool,
    limit: int | None,
    threshold: int,
    kind: str,
    pinned_substrings: list[str] | None = None,
    n: int | None = None,
) -> list[str]:
    # NOTE:
    # Precision-first selection.
    # - Keep only items meeting `threshold` (plus explicit pins).
    # - Optionally cap with `limit` when provided; `None` means unlimited.
    # - Prune near-duplicate sentences to avoid repetition.
    if not candidates:
        return []

    cleaned: list[str] = []
    seen: set[str] = set()
    for s in candidates:
        if not isinstance(s, str):
            continue
        s2 = _clean_text(s)
        if not s2 or s2 in seen:
            continue
        seen.add(s2)
        cleaned.append(s2)

    if not cleaned:
        return []

    pinned_selected: list[str] = []
    if pinned_substrings:
        pins = [_clean_text(p)
                for p in pinned_substrings if isinstance(p, str)]
        pins = [p for p in pins if p]
        if pins:
            used: set[str] = set()
            for pin in pins:
                for s in cleaned:
                    if s in used:
                        continue
                    if pin in s:
                        used.add(s)
                        pinned_selected.append(s)
                        # 1 pin -> at most 1 selected line
                        break

    if limit is not None and len(pinned_selected) >= limit:
        return pinned_selected[:limit]

    if pinned_selected:
        pinned_set = set(pinned_selected)
        cleaned = [s for s in cleaned if s not in pinned_set]

    # Drop content-less stubs when other options exist.
    contentless = [s for s in cleaned if _RE_GENERIC_OTHER_RELATED_STUB.search(_clean_text(s))]
    cleaned = [s for s in cleaned if not _RE_GENERIC_OTHER_RELATED_STUB.search(_clean_text(s))]
    if not cleaned and contentless:
        cleaned = contentless

    # Exclude broadly repeated / low-demand topics from threshold selection.
    # But keep them as *last-resort* fillers to avoid shrinking page content too much.
    non_generic = [s for s in cleaned if not _is_generic_low_demand_topic(s, kind=kind)]
    generic = [s for s in cleaned if _is_generic_low_demand_topic(s, kind=kind)]
    cleaned_for_scoring = non_generic if non_generic else cleaned
    if not cleaned_for_scoring:
        return pinned_selected[:limit] if limit is not None else pinned_selected

    if kind == "property":
        heur = _heuristic_property_score
    else:
        heur = _heuristic_other_score

    # Limit expensive search queries per number.
    bonuses = {s: issue_quote_bonus(n, kind, s) for s in cleaned_for_scoring}
    ranked_for_search = sorted(
        cleaned_for_scoring, key=lambda s: (heur(s) + bonuses[s], len(s)), reverse=True)
    search_terms: set[str] = set()
    for s in ranked_for_search[:_MAX_SEARCH_QUERIES_PER_NUMBER]:
        term = _extract_scoring_term(s)
        if term:
            search_terms.add(_clean_text(term))

    scored: list[tuple[int, int, int, int, str]] = []
    for s in cleaned_for_scoring:
        term = _extract_scoring_term(s)
        fame = _estimate_fame_score(
            term,
            offline=offline,
            searchhits_cache=searchhits_cache,
            allow_fetch=(term is not None and _clean_text(
                term) in search_terms),
        )
        uniq = _estimate_uniqueness_score(term, term_freq)
        importance = max(1, min(100, fame * uniq + bonuses[s]))
        scored.append((importance, fame, uniq, len(s), s))

    scored.sort(key=lambda x: (x[0], x[1], x[2], x[3]), reverse=True)

    preferred = [s for importance, _, _, _, s in scored if importance >= threshold]

    # Keep pins + above-threshold items first.
    preferred = [s for s in preferred if s not in set(pinned_selected)]
    preferred = _prune_near_duplicates(preferred)

    selected = pinned_selected + preferred
    selected = _prune_near_duplicates(selected)

    if limit is not None and len(selected) >= limit:
        return selected[:limit]

    # Fallback:
    # Some numbers end up with very few above-threshold items, which makes pages feel
    # unnaturally sparse. To keep the cheat-sheet useful, fill up to a small
    # minimum count with the next best candidates (even if below threshold).
    # This keeps "all above-threshold" while improving recall.
    fallback_min = 0
    if kind == "other":
        fallback_min = 10
    elif kind == "property":
        fallback_min = 6

    if fallback_min and len(selected) < fallback_min:
        selected_set = set(selected)
        # `scored` is already sorted best-first.
        fallback_candidates = [s for _, _, _, _, s in scored if s not in selected_set]
        fallback_candidates = _prune_near_duplicates(fallback_candidates)
        need = fallback_min - len(selected)
        if limit is not None:
            need = min(need, max(0, limit - len(selected)))
        if need > 0:
            selected.extend(fallback_candidates[:need])

    # Last resort: if we still have too few, allow generic fillers.
    if fallback_min and len(selected) < fallback_min and generic:
        selected_set = set(selected)
        generic_fill = [s for s in _prune_near_duplicates(generic) if s not in selected_set]
        need = fallback_min - len(selected)
        if limit is not None:
            need = min(need, max(0, limit - len(selected)))
        if need > 0:
            selected.extend(generic_fill[:need])

    # Drop content-less stubs when any real content exists.
    # Keep them only as a last resort when the number has nothing else.
    if kind == "other" and selected:
        non_stub = [s for s in selected if not _RE_GENERIC_OTHER_RELATED_STUB.search(_clean_text(s))]
        if non_stub:
            selected = non_stub

    if limit is None:
        return selected
    return selected[:limit]


def _select_by_importance_legacy(
    candidates: list[str],
    *,
    term_freq: dict[str, int],
    searchhits_cache: dict[str, int],
    offline: bool,
    limit: int,
    threshold: int,
    kind: str,
    pinned_substrings: list[str] | None = None,
) -> list[str]:
    """Legacy selection behavior (cap at `limit`).

    - `limit` acts as a hard maximum.
    - Pins are also capped by `limit`.

    This is kept to allow side-by-side comparison in generated pages.
    """
    if not candidates:
        return []

    cleaned: list[str] = []
    seen: set[str] = set()
    for s in candidates:
        if not isinstance(s, str):
            continue
        s2 = _clean_text(s)
        if not s2 or s2 in seen:
            continue
        seen.add(s2)
        cleaned.append(s2)

    if not cleaned:
        return []

    pinned_selected: list[str] = []
    if pinned_substrings:
        pins = [_clean_text(p)
                for p in pinned_substrings if isinstance(p, str)]
        pins = [p for p in pins if p]
        if pins:
            used: set[str] = set()
            for pin in pins:
                for s in cleaned:
                    if s in used:
                        continue
                    if pin in s:
                        used.add(s)
                        pinned_selected.append(s)
                        if len(pinned_selected) >= limit:
                            break
                if len(pinned_selected) >= limit:
                    break

    if len(pinned_selected) >= limit:
        return pinned_selected[:limit]

    if pinned_selected:
        pinned_set = set(pinned_selected)
        cleaned = [s for s in cleaned if s not in pinned_set]

    # Drop content-less stubs when other options exist.
    contentless = [s for s in cleaned if _RE_GENERIC_OTHER_RELATED_STUB.search(_clean_text(s))]
    cleaned = [s for s in cleaned if not _RE_GENERIC_OTHER_RELATED_STUB.search(_clean_text(s))]
    if not cleaned and contentless:
        cleaned = contentless

    # Exclude broadly repeated / low-demand topics from threshold selection.
    # But keep them as *last-resort* fillers so merged output doesn't shrink.
    non_generic = [s for s in cleaned if not _is_generic_low_demand_topic(s, kind=kind)]
    generic = [s for s in cleaned if _is_generic_low_demand_topic(s, kind=kind)]
    cleaned_for_scoring = non_generic if non_generic else cleaned
    if not cleaned_for_scoring:
        return pinned_selected[:limit]

    if kind == "property":
        heur = _heuristic_property_score
    else:
        heur = _heuristic_other_score

    ranked_for_search = sorted(
        cleaned_for_scoring, key=lambda s: (heur(s), len(s)), reverse=True)
    search_terms: set[str] = set()
    for s in ranked_for_search[:_MAX_SEARCH_QUERIES_PER_NUMBER]:
        term = _extract_scoring_term(s)
        if term:
            search_terms.add(_clean_text(term))

    scored: list[tuple[int, int, int, int, str]] = []
    for s in cleaned_for_scoring:
        term = _extract_scoring_term(s)
        fame = _estimate_fame_score(
            term,
            offline=offline,
            searchhits_cache=searchhits_cache,
            allow_fetch=(term is not None and _clean_text(
                term) in search_terms),
        )
        uniq = _estimate_uniqueness_score(term, term_freq)
        importance = max(1, min(100, fame * uniq))
        scored.append((importance, fame, uniq, len(s), s))

    scored.sort(key=lambda x: (x[0], x[1], x[2], x[3]), reverse=True)

    preferred = [s for importance, _, _, _,
                 s in scored if importance >= threshold]
    if len(preferred) >= limit:
        return pinned_selected + preferred[: (limit - len(pinned_selected))]

    out: list[str] = []
    used: set[str] = set()
    for s in preferred:
        if s not in used:
            used.add(s)
            out.append(s)
    for _, _, _, _, s in scored:
        if s in used:
            continue
        used.add(s)
        out.append(s)
        if len(out) >= limit:
            break

    return pinned_selected + out[: (limit - len(pinned_selected))]


def load_or_build_wikipedia_property_sentence_sets_for_numbers(
    cache_path: Path,
    refresh: bool,
    numbers: list[int],
    offline: bool = False,
) -> tuple[dict[int, list[str]], dict[int, list[str]]]:
    """Return (current, legacy) selections for Wikipedia '性質' essences."""
    cached_all: dict[int, list[str]] = {}
    cached_legacy: dict[int, list[str]] = {}
    if cache_path.exists():
        try:
            raw = json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception:
            raw = {}
        items = raw.get("properties", {})
        if isinstance(items, dict):
            for k, v in items.items():
                try:
                    n = int(k)
                except ValueError:
                    continue
                if not isinstance(v, list):
                    continue
                lines = [s for s in v if isinstance(s, str) and s.strip()]
                cached_all[n] = lines

        legacy_items = raw.get("properties_legacy", {})
        if isinstance(legacy_items, dict):
            for k, v in legacy_items.items():
                try:
                    n = int(k)
                except ValueError:
                    continue
                if not isinstance(v, list):
                    continue
                lines = [s for s in v if isinstance(s, str) and s.strip()]
                cached_legacy[n] = lines

    requested_set = set(numbers)
    to_fetch: list[int]
    if offline:
        to_fetch = []
    elif refresh:
        to_fetch = list(requested_set)
    else:
        missing_any = [n for n in requested_set if (
            n not in cached_all) or (n not in cached_legacy)]
        to_fetch = missing_any

    if to_fetch:
        searchhits_cache_path = cache_path.parent / "wikipedia_ja_searchhits_v1.json"
        searchhits_cache = _load_searchhits_cache(searchhits_cache_path)

        pins_path = cache_path.parent.parent / "wikipedia_ja_pins_v1.json"
        pins_config = _load_pins_config(pins_path)

        overrides_path = cache_path.parent.parent / \
            "wikipedia_ja_importance_overrides_v1.json"
        threshold_overrides = _load_threshold_overrides_config(overrides_path)

        term_freq = _build_term_frequency_from_items(cached_all)
        fetched_candidates: dict[int, list[str]] = {}

        sorted_to_fetch = sorted(to_fetch)
        with ProgressBar(len(sorted_to_fetch), "Wikipedia properties") as progress:
            for completed, n in enumerate(sorted_to_fetch, start=1):
                title = str(n)
                try:
                    candidates = extract_property_candidate_sentences_from_title(
                        title, pinned_substrings=pins_config.get(n, {}).get("property"))
                except Exception as error:
                    print(f"[warn] Wikipedia 性質 {n}: {error}")
                    progress.update(completed, detail=title)
                    continue
                if candidates:
                    candidates = _filter_candidates_relevant_to_number(
                        candidates, n, kind="property")
                fetched_candidates[n] = candidates
                for s in candidates:
                    term = _extract_scoring_term(s)
                    if term:
                        t = _clean_text(term)
                        if t:
                            term_freq[t] = term_freq.get(t, 0) + 1
                time.sleep(0.2)
                progress.update(completed, detail=title)

        for n, candidates in fetched_candidates.items():
            pinned = pins_config.get(n, {}).get("property")
            threshold = threshold_overrides.get(n, {}).get(
                "property", _IMPORTANCE_THRESHOLD)

            selected_current = _select_by_importance(
                candidates,
                term_freq=term_freq,
                searchhits_cache=searchhits_cache,
                offline=offline,
                limit=None,
                threshold=threshold,
                kind="property",
                pinned_substrings=pinned,
                n=n,
            )
            cached_all[n] = selected_current

            selected_legacy = _select_by_importance_legacy(
                candidates,
                term_freq=term_freq,
                searchhits_cache=searchhits_cache,
                offline=offline,
                limit=3,
                threshold=threshold,
                kind="property",
                pinned_substrings=pinned,
            )
            cached_legacy[n] = selected_legacy

        if not offline:
            _save_searchhits_cache(searchhits_cache_path, searchhits_cache)

        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(
            json.dumps(
                {
                    "meta": {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
                    "properties": {str(k): v for k, v in sorted(cached_all.items())},
                    "properties_legacy": {str(k): v for k, v in sorted(cached_legacy.items())},
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    cur = {n: cached_all[n] for n in numbers if n in cached_all}
    legacy = {n: cached_legacy[n] for n in numbers if n in cached_legacy}
    return cur, legacy


def load_or_build_wikipedia_other_item_sets_for_numbers(
    cache_path: Path,
    refresh: bool,
    numbers: list[int],
    offline: bool = False,
) -> tuple[dict[int, list[str]], dict[int, list[str]]]:
    """Return (current, legacy) selections for Wikipedia 'その他' essences."""
    cached_all: dict[int, list[str]] = {}
    cached_legacy: dict[int, list[str]] = {}

    if cache_path.exists():
        try:
            raw = json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception:
            raw = {}

        items = raw.get("others", {})
        if isinstance(items, dict):
            for k, v in items.items():
                try:
                    n = int(k)
                except ValueError:
                    continue
                if not isinstance(v, list):
                    continue
                lines = [s for s in v if isinstance(s, str) and s.strip()]
                cached_all[n] = lines

        legacy_items = raw.get("others_legacy", {})
        if isinstance(legacy_items, dict):
            for k, v in legacy_items.items():
                try:
                    n = int(k)
                except ValueError:
                    continue
                if not isinstance(v, list):
                    continue
                lines = [s for s in v if isinstance(s, str) and s.strip()]
                cached_legacy[n] = lines

    requested_set = set(numbers)
    to_fetch: list[int]
    if offline:
        to_fetch = []
    elif refresh:
        to_fetch = list(requested_set)
    else:
        to_fetch = [n for n in requested_set if (n not in cached_all) or (n not in cached_legacy)]

    if to_fetch:
        searchhits_cache_path = cache_path.parent / "wikipedia_ja_searchhits_v1.json"
        searchhits_cache = _load_searchhits_cache(searchhits_cache_path)

        pins_path = cache_path.parent.parent / "wikipedia_ja_pins_v1.json"
        pins_config = _load_pins_config(pins_path)

        overrides_path = cache_path.parent.parent / "wikipedia_ja_importance_overrides_v1.json"
        threshold_overrides = _load_threshold_overrides_config(overrides_path)

        term_freq = _build_term_frequency_from_items(cached_all)
        fetched_candidates: dict[int, list[str]] = {}

        sorted_to_fetch = sorted(to_fetch)
        with ProgressBar(len(sorted_to_fetch), "Wikipedia other items") as progress:
            for completed, n in enumerate(sorted_to_fetch, start=1):
                title = str(n)
                try:
                    candidates = extract_other_candidate_items_from_title(
                        title, pinned_substrings=pins_config.get(n, {}).get("other"))
                except Exception as error:
                    print(f"[warn] Wikipedia その他 {n}: {error}")
                    progress.update(completed, detail=title)
                    continue
                if candidates:
                    pinned_for_n = pins_config.get(n, {}).get("other")
                    candidates = _filter_candidates_relevant_to_number(
                        candidates, n, kind="other", pinned_substrings=pinned_for_n)

                fetched_candidates[n] = candidates
                for s in candidates:
                    term = _extract_scoring_term(s)
                    if term:
                        t = _clean_text(term)
                        if t:
                            term_freq[t] = term_freq.get(t, 0) + 1
                time.sleep(0.2)
                progress.update(completed, detail=title)

        for n, candidates in fetched_candidates.items():
            pinned = pins_config.get(n, {}).get("other")
            threshold = threshold_overrides.get(n, {}).get(
                "other", _IMPORTANCE_THRESHOLD)

            selected_current = _select_by_importance(
                candidates,
                term_freq=term_freq,
                searchhits_cache=searchhits_cache,
                offline=offline,
                limit=None,
                threshold=threshold,
                kind="other",
                pinned_substrings=pinned,
                n=n,
            )
            cached_all[n] = selected_current

            selected_legacy = _select_by_importance_legacy(
                candidates,
                term_freq=term_freq,
                searchhits_cache=searchhits_cache,
                offline=offline,
                limit=3,
                threshold=threshold,
                kind="other",
                pinned_substrings=pinned,
            )
            cached_legacy[n] = selected_legacy

        if not offline:
            _save_searchhits_cache(searchhits_cache_path, searchhits_cache)

        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(
            json.dumps(
                {
                    "meta": {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
                    "others": {str(k): v for k, v in sorted(cached_all.items())},
                    "others_legacy": {str(k): v for k, v in sorted(cached_legacy.items())},
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    cur = {n: cached_all[n] for n in numbers if n in cached_all}
    legacy = {n: cached_legacy[n] for n in numbers if n in cached_legacy}
    return cur, legacy


_PROPERTY_KEYWORDS = [
    "平方数",
    "立方数",
    "円周率",
    "近似",
    "誤差",
    "π",
    "√",
    "平方根",
    "円周",
    "点",
    "領域",
    "下",
    "末尾",
    "桁",
    "ゾロ目",
    "唯一",
    "ただ一つ",
    "のみ",
    "だけ",
    "合同",
    "剰余",
    "mod",
    "互いに",
]


def _quote_sentences(text: str) -> list[str]:
    """箇条書きや文の区切りを残す。明示的な数式内の句点は数式に属する。"""
    sentences: list[str] = []
    start = 0
    for match in re.finditer(r"\$[^\n$]*\$|[。\n]", text):
        if match[0].startswith("$"):
            continue
        part = _clean_text(text[start:match.start()])
        if part:
            sentences.append(part + "。")
        start = match.end()
    part = _clean_text(text[start:])
    if part:
        sentences.append(part + "。")
    return sentences


def _is_short_equation(text: str) -> bool:
    return "=" in text and bool(re.search(r"\d", text))


def extract_property_sentences_from_plain_text(text: str, limit: int = 3) -> list[str]:
    sentences: list[str] = []
    for s in _quote_sentences(text):
        # Drop only definitional lines about the number itself, not general math claims.
        if re.search(r"は\s*自然数(、また\s*整数において|また\s*整数において|または\s*整数において|である)", s):
            continue
        if len(s) < 18 and not _is_short_equation(s):
            continue
        sentences.append(s)

    def score(s: str) -> int:
        sc = 0
        for kw in _PROPERTY_KEYWORDS:
            if kw in s:
                sc += 3
        if "だけ" in s or "のみ" in s or "ただ" in s:
            sc += 2
        if any(ch in s for ch in ("÷", "/", "×", "^", "=", "√", "π")):
            sc += 2
        if len(s) >= 60:
            sc += 1
        return sc

    ranked = sorted(sentences, key=lambda s: (score(s), len(s)), reverse=True)
    out: list[str] = []
    seen: set[str] = set()
    for s in ranked:
        if s in seen:
            continue
        seen.add(s)
        out.append(s)
        if len(out) >= limit:
            break
    return out


def _candidate_sort_key(
    text: str, n: int | None, kind: str, pinned_substrings: list[str] | None,
) -> tuple[bool, int, int]:
    if kind == "property":
        score, length_key = _heuristic_property_score(text), len(text)
    else:
        score, length_key = _heuristic_other_score(text), -len(text)
    rules = _issue_quote_rules()
    if n is None or ((n, kind) not in rules and (None, kind) not in rules):
        return False, score, length_key

    # 取得件数の上限で明示的なピンが加点候補に押し出されるのを防ぐ。
    pinned = any(pin in text for pin in (pinned_substrings or ()))
    return pinned, min(100, score + issue_quote_bonus(n, kind, text)), length_key


def extract_property_candidate_sentences_from_plain_text(
    text: str, max_candidates: int = 12, *, n: int | None = None,
    pinned_substrings: list[str] | None = None,
) -> list[str]:
    sentences: list[str] = []
    for s in _quote_sentences(text):
        if re.search(r"は\s*自然数(、また\s*整数において|また\s*整数において|または\s*整数において|である)", s):
            continue
        if len(s) < 18 and not _is_short_equation(s):
            continue
        if len(s) > 280:
            continue
        sentences.append(s)

    ranked = sorted(
        sentences, key=lambda s: _candidate_sort_key(s, n, "property", pinned_substrings), reverse=True)
    out: list[str] = []
    seen: set[str] = set()
    for s in ranked:
        s2 = _clean_text(s)
        if not s2 or s2 in seen:
            continue
        seen.add(s2)
        out.append(s2)
        if len(out) >= max_candidates:
            break
    return out


def extract_property_candidate_sentences_from_title(
    title: str, section_name_hint: str = "性質", *, pinned_substrings: list[str] | None = None,
) -> list[str]:
    sections = fetch_sections(title)
    if not sections:
        return []

    target: WikipediaSection | None = None
    for s in sections:
        if s.line == section_name_hint or s.line.startswith(section_name_hint):
            target = s
            break
    if target is None:
        for s in sections:
            if section_name_hint in s.line:
                target = s
                break
    if target is None:
        return []

    wikitext = fetch_section_wikitext(title, target.index)
    if not wikitext:
        return []

    plain = wikitext_to_plain_text_keep_newlines(wikitext)
    return extract_property_candidate_sentences_from_plain_text(
        plain, n=int(title) if title.isdecimal() else None, pinned_substrings=pinned_substrings)


def extract_property_sentences_from_title(title: str, section_name_hint: str = "性質") -> list[str]:
    sections = fetch_sections(title)
    if not sections:
        return []

    target: WikipediaSection | None = None
    for s in sections:
        if s.line == section_name_hint or s.line.startswith(section_name_hint):
            target = s
            break
    if target is None:
        for s in sections:
            if section_name_hint in s.line:
                target = s
                break
    if target is None:
        return []

    wikitext = fetch_section_wikitext(title, target.index)
    if not wikitext:
        return []

    plain = wikitext_to_plain_text_keep_newlines(wikitext)
    return extract_property_sentences_from_plain_text(plain)


_OTHER_KEYWORDS = [
    "原子番号",
    "元素",
    "作品",
    "小説",
    "映画",
    "アニメ",
    "ゲーム",
    "漫画",
    "曲",
    "アルバム",
    "誕生",
    "事件",
    "事故",
    "条約",
    "規格",
    "コード",
]


def extract_other_items_from_plain_text(text: str, limit: int = 3) -> list[str]:
    text = _clean_text_preserve_newlines(text)
    if not text:
        return []

    cleaned: list[str] = []
    for s in _quote_sentences(text):
        s = _clean_text(s)
        if not s:
            continue
        if re.search(r"は\s*自然数(、また\s*整数において|また\s*整数において|または\s*整数において|である)", s):
            continue
        if len(s) < 14:
            continue
        if len(s) > 220:
            continue
        cleaned.append(s)

    def score(s: str) -> int:
        sc = 0
        for kw in _OTHER_KEYWORDS:
            if kw in s:
                sc += 3
        if any(ch in s for ch in (":", "：")):
            sc += 2
        if re.search(r"[0-9]", s):
            sc += 1
        if re.search(r"[ァ-ヴー]{4,}", s):
            sc += 1
        return sc

    ranked = sorted(cleaned, key=lambda s: (score(s), -len(s)), reverse=True)
    out: list[str] = []
    seen: set[str] = set()
    for s in ranked:
        if s in seen:
            continue
        seen.add(s)
        out.append(s)
        if len(out) >= limit:
            break
    return out


def extract_other_candidate_items_from_plain_text(
    text: str, max_candidates: int = 16, *, n: int | None = None,
    pinned_substrings: list[str] | None = None,
) -> list[str]:
    text = _clean_text_preserve_newlines(text)
    if not text:
        return []

    cleaned: list[str] = []
    for s in _quote_sentences(text):
        s = _clean_text(s)
        if not s:
            continue
        if re.search(r"は\s*自然数(、また\s*整数において|また\s*整数において|または\s*整数において|である)", s):
            continue
        if len(s) < 14:
            continue
        if len(s) > 220:
            continue
        cleaned.append(s)

    ranked = sorted(
        cleaned, key=lambda s: _candidate_sort_key(s, n, "other", pinned_substrings), reverse=True)
    out: list[str] = []
    seen: set[str] = set()
    for s in ranked:
        if s in seen:
            continue
        seen.add(s)
        out.append(s)
        if len(out) >= max_candidates:
            break
    return out


def extract_other_candidate_items_from_title(
    title: str, section_name_hint: str = "その他", *, pinned_substrings: list[str] | None = None,
) -> list[str]:
    sections = fetch_sections(title)
    if not sections:
        return []

    target: WikipediaSection | None = None
    for s in sections:
        if s.line == section_name_hint or s.line.startswith(section_name_hint):
            target = s
            break
    if target is None:
        for s in sections:
            if section_name_hint in s.line:
                target = s
                break
    if target is None:
        return []

    wikitext = fetch_section_wikitext(title, target.index)
    if not wikitext:
        return []

    plain = wikitext_to_plain_text_keep_newlines(wikitext)
    return extract_other_candidate_items_from_plain_text(
        plain, n=int(title) if title.isdecimal() else None, pinned_substrings=pinned_substrings)


def extract_other_items_from_title(title: str, section_name_hint: str = "その他") -> list[str]:
    sections = fetch_sections(title)
    if not sections:
        return []

    target: WikipediaSection | None = None
    for s in sections:
        if s.line == section_name_hint or s.line.startswith(section_name_hint):
            target = s
            break
    if target is None:
        for s in sections:
            if section_name_hint in s.line:
                target = s
                break
    if target is None:
        return []

    wikitext = fetch_section_wikitext(title, target.index)
    if not wikitext:
        return []

    plain = wikitext_to_plain_text_keep_newlines(wikitext)
    return extract_other_items_from_plain_text(plain)


_FACT_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("prime_index", re.compile(r"(\d+)番目の素数")),
    ("fibonacci_index", re.compile(r"(\d+)番目のフィボナッチ数")),
    ("triangular_index", re.compile(r"(\d+)番目の三角数")),
    ("perfect_index", re.compile(r"(\d+)番目の完全数")),
]

_KEY_TERMS = [
    # 数論・整数論でよく見かける分類語（Wikipedia冒頭での言及を手がかりとして扱う）
    "メルセンヌ素数",
    "双子素数",
    "ソフィー・ジェルマン素数",
    "安全素数",
    "回文素数",
    "素数",
    "合成数",
    "平方数",
    "立方数",
    "三角数",
    "フィボナッチ数",
    "完全数",
    "過剰数",
    "不足数",
    "カプレカ数",
    "ナルシシスト数",
    "ハーシャッド数",
    "自己記述数",
]


def extract_wikipedia_facts(intro_extract: str) -> dict[str, object]:
    text = _clean_text(intro_extract)
    facts: dict[str, object] = {}

    for key, pattern in _FACT_PATTERNS:
        m = pattern.search(text)
        if m:
            try:
                facts[key] = int(m.group(1))
            except ValueError:
                pass

    found_terms = [term for term in _KEY_TERMS if term in text]
    if found_terms:
        facts["terms"] = found_terms

    # Prefer a non-generic sentence for quoting.
    # Many number pages start with a boilerplate definition.
    parts = [p.strip() for p in text.split("。") if p.strip()]
    chosen: str | None = None
    for p in parts[:3]:
        s = p + "。"
        if _is_generic_low_demand_topic(s, kind="other"):
            continue
        chosen = s
        break
    if chosen:
        facts["first_sentence"] = chosen
    elif parts:
        # Fallback to the very first sentence to avoid losing the intro excerpt entirely.
        facts["first_sentence"] = parts[0] + "。"

    return facts


def load_or_build_wikipedia_intros_for_numbers(
    cache_path: Path,
    refresh: bool,
    numbers: list[int] | None = None,
    offline: bool = False,
) -> dict[int, str]:
    if numbers is None:
        numbers = list(range(MAX_NUMBER + 1))

    cached_all: dict[int, str] = {}
    if cache_path.exists():
        try:
            raw = json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception:
            raw = {}
        items = raw.get("intros", {})
        if isinstance(items, dict):
            for k, v in items.items():
                try:
                    n = int(k)
                except ValueError:
                    continue
                if not isinstance(v, str):
                    continue
                cached_all[n] = v

    requested_set = set(numbers)
    to_fetch: list[int]
    if offline:
        to_fetch = []
    elif refresh:
        to_fetch = list(requested_set)
    else:
        to_fetch = [n for n in requested_set if n not in cached_all]

    if to_fetch:
        titles = [str(n) for n in sorted(to_fetch)]
        intros_by_title = fetch_intros_by_titles(titles)
        for n in to_fetch:
            title = str(n)
            intro = intros_by_title.get(title)
            if intro and intro.extract:
                cached_all[n] = intro.extract

        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(
            json.dumps(
                {
                    "meta": {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
                    "intros": {str(k): v for k, v in sorted(cached_all.items())},
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    return {n: cached_all[n] for n in numbers if n in cached_all}


def load_or_build_wikipedia_property_sentences_for_numbers(
    cache_path: Path,
    refresh: bool,
    numbers: list[int],
    offline: bool = False,
) -> dict[int, list[str]]:
    cur, _legacy = load_or_build_wikipedia_property_sentence_sets_for_numbers(
        cache_path=cache_path,
        refresh=refresh,
        numbers=numbers,
        offline=offline,
    )
    return cur


def load_or_build_wikipedia_other_items_for_numbers(
    cache_path: Path,
    refresh: bool,
    numbers: list[int],
    offline: bool = False,
) -> dict[int, list[str]]:
    cur, _legacy = load_or_build_wikipedia_other_item_sets_for_numbers(
        cache_path=cache_path,
        refresh=refresh,
        numbers=numbers,
        offline=offline,
    )
    return cur
