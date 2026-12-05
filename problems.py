"""Benchmark: 20 Python function-synthesis problems with HIDDEN unit tests.

Each spec deliberately contains edge cases that are easy to miss.
Agents only ever see `prompt`. `hidden_tests` are used ONLY for final scoring.
`reference` is a known-correct solution used to validate the hidden tests
(python validate_benchmark.py) - it is never shown to any agent.
"""

PROBLEMS = [
    {
        "id": "P01", "entry_point": "int_to_roman",
        "prompt": '''def int_to_roman(n: int) -> str:
    """Convert an integer 1 <= n <= 3999 to a Roman numeral string (uppercase),
    using subtractive notation (4 -> "IV", 9 -> "IX", 40 -> "XL", 90 -> "XC",
    400 -> "CD", 900 -> "CM"). Raise ValueError if n is outside 1..3999."""''',
        "reference": '''def int_to_roman(n):
    if not isinstance(n, int) or n < 1 or n > 3999:
        raise ValueError("out of range")
    vals = [(1000,"M"),(900,"CM"),(500,"D"),(400,"CD"),(100,"C"),(90,"XC"),
            (50,"L"),(40,"XL"),(10,"X"),(9,"IX"),(5,"V"),(4,"IV"),(1,"I")]
    out = []
    for v, s in vals:
        while n >= v:
            out.append(s); n -= v
    return "".join(out)''',
        "hidden_tests": [
            'assert int_to_roman(1) == "I"',
            'assert int_to_roman(4) == "IV"',
            'assert int_to_roman(9) == "IX"',
            'assert int_to_roman(14) == "XIV"',
            'assert int_to_roman(40) == "XL"',
            'assert int_to_roman(1994) == "MCMXCIV"',
            'assert int_to_roman(3999) == "MMMCMXCIX"',
            'assert int_to_roman(444) == "CDXLIV"',
            '''try:
    int_to_roman(0); assert False
except ValueError:
    pass''',
            '''try:
    int_to_roman(4000); assert False
except ValueError:
    pass''',
        ],
    },
    {
        "id": "P02", "entry_point": "parse_duration",
        "prompt": '''def parse_duration(s: str) -> int:
    """Parse a duration string like "1h30m15s" into total seconds.
    Components appear in the order h, m, s; each is optional but at least one
    must be present; each number is a non-negative integer (may have several
    digits). Examples: "45s" -> 45, "2h" -> 7200, "1h5s" -> 3605, "90m" -> 5400.
    Raise ValueError for empty strings, components out of order ("5m1h"),
    repeated components ("1h2h"), unknown units, or missing numbers ("h")."""''',
        "reference": '''import re
def parse_duration(s):
    m = re.fullmatch(r"(?:(\\d+)h)?(?:(\\d+)m)?(?:(\\d+)s)?", s or "")
    if not s or not m or not any(m.groups()):
        raise ValueError("bad duration")
    h, mi, se = (int(g) if g else 0 for g in m.groups())
    return h*3600 + mi*60 + se''',
        "hidden_tests": [
            'assert parse_duration("1h30m15s") == 5415',
            'assert parse_duration("45s") == 45',
            'assert parse_duration("2h") == 7200',
            'assert parse_duration("1h5s") == 3605',
            'assert parse_duration("90m") == 5400',
            'assert parse_duration("0s") == 0',
            'assert parse_duration("10h120m") == 43200',
            '''for bad in ["", "5m1h", "1h2h", "3d", "h", "1x"]:
    try:
        parse_duration(bad); assert False, bad
    except ValueError:
        pass''',
        ],
    },
    {
        "id": "P03", "entry_point": "merge_intervals",
        "prompt": '''def merge_intervals(intervals: list[list[int]]) -> list[list[int]]:
    """Merge overlapping closed intervals [start, end] (start <= end).
    Intervals that merely touch (e.g. [1,2] and [2,3]) must also be merged.
    Input may be unsorted and may be empty. Return merged intervals sorted by
    start. Do not modify the input list."""''',
        "reference": '''def merge_intervals(intervals):
    out = []
    for s, e in sorted([list(x) for x in intervals]):
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out''',
        "hidden_tests": [
            'assert merge_intervals([]) == []',
            'assert merge_intervals([[1,3],[2,6],[8,10],[15,18]]) == [[1,6],[8,10],[15,18]]',
            'assert merge_intervals([[1,2],[2,3]]) == [[1,3]]',
            'assert merge_intervals([[5,7],[1,2]]) == [[1,2],[5,7]]',
            'assert merge_intervals([[1,10],[2,3],[4,5]]) == [[1,10]]',
            'assert merge_intervals([[3,3]]) == [[3,3]]',
            '''x = [[2,4],[1,3]]
merge_intervals(x)
assert x == [[2,4],[1,3]]''',
        ],
    },
    {
        "id": "P04", "entry_point": "rle_decode",
        "prompt": '''def rle_decode(s: str) -> str:
    """Decode a run-length encoded string. Each run is an optional positive
    decimal count (possibly several digits) followed by a single non-digit
    character; a missing count means 1. Examples: "3ab2c" -> "aaabcc",
    "12x" -> "xxxxxxxxxxxx", "" -> "". Raise ValueError if the string ends with
    digits that are not followed by a character (e.g. "3a4")."""''',
        "reference": '''def rle_decode(s):
    out, num = [], ""
    for ch in s:
        if ch.isdigit():
            num += ch
        else:
            out.append(ch * (int(num) if num else 1)); num = ""
    if num:
        raise ValueError("dangling count")
    return "".join(out)''',
        "hidden_tests": [
            'assert rle_decode("3ab2c") == "aaabcc"',
            'assert rle_decode("12x") == "x" * 12',
            'assert rle_decode("") == ""',
            'assert rle_decode("abc") == "abc"',
            'assert rle_decode("2 3-") == "  ---"',
            'assert rle_decode("10a1b") == "aaaaaaaaaab"',
            '''try:
    rle_decode("3a4"); assert False
except ValueError:
    pass''',
        ],
    },
    {
        "id": "P05", "entry_point": "word_wrap",
        "prompt": '''def word_wrap(text: str, width: int) -> list[str]:
    """Greedily wrap text into lines of at most `width` characters.
    Words are separated by any whitespace (collapse runs of whitespace); words
    in a line are joined by a single space. A word longer than `width` is placed
    alone on its own line, unbroken. Empty or all-whitespace text returns []."""''',
        "reference": '''def word_wrap(text, width):
    lines, cur = [], ""
    for w in text.split():
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= width:
            cur += " " + w
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines''',
        "hidden_tests": [
            'assert word_wrap("the quick brown fox", 10) == ["the quick", "brown fox"]',
            'assert word_wrap("", 5) == []',
            'assert word_wrap("   ", 5) == []',
            'assert word_wrap("a  b\\n c", 3) == ["a b", "c"]',
            'assert word_wrap("hi supercalifragilistic yo", 5) == ["hi", "supercalifragilistic", "yo"]',
            'assert word_wrap("abc def", 7) == ["abc def"]',
            'assert word_wrap("abc def", 6) == ["abc", "def"]',
        ],
    },
    {
        "id": "P06", "entry_point": "compare_versions",
        "prompt": '''def compare_versions(a: str, b: str) -> int:
    """Compare dotted version strings made of non-negative integers.
    Return 1 if a > b, -1 if a < b, 0 if equal. Components compare numerically
    ("1.10" > "1.9"), leading zeros are ignored ("1.01" == "1.1"), and missing
    trailing components count as 0 ("1.0.0" == "1")."""''',
        "reference": '''def compare_versions(a, b):
    x = [int(p) for p in a.split(".")]
    y = [int(p) for p in b.split(".")]
    n = max(len(x), len(y))
    x += [0]*(n-len(x)); y += [0]*(n-len(y))
    return (x > y) - (x < y)''',
        "hidden_tests": [
            'assert compare_versions("1.10", "1.9") == 1',
            'assert compare_versions("1.9", "1.10") == -1',
            'assert compare_versions("1.0.0", "1") == 0',
            'assert compare_versions("1.01", "1.1") == 0',
            'assert compare_versions("2", "1.99.99") == 1',
            'assert compare_versions("1.0.1", "1") == 1',
            'assert compare_versions("0.0", "0") == 0',
        ],
    },
    {
        "id": "P07", "entry_point": "spiral_order",
        "prompt": '''def spiral_order(matrix: list[list[int]]) -> list[int]:
    """Return the elements of a rectangular matrix in clockwise spiral order,
    starting at the top-left corner. The matrix may be empty ([] or [[]]) or
    have a single row or single column."""''',
        "reference": '''def spiral_order(matrix):
    res = []
    if not matrix or not matrix[0]:
        return res
    top, bot, left, right = 0, len(matrix)-1, 0, len(matrix[0])-1
    while top <= bot and left <= right:
        for j in range(left, right+1): res.append(matrix[top][j])
        top += 1
        for i in range(top, bot+1): res.append(matrix[i][right])
        right -= 1
        if top <= bot:
            for j in range(right, left-1, -1): res.append(matrix[bot][j])
            bot -= 1
        if left <= right:
            for i in range(bot, top-1, -1): res.append(matrix[i][left])
            left += 1
    return res''',
        "hidden_tests": [
            'assert spiral_order([]) == []',
            'assert spiral_order([[]]) == []',
            'assert spiral_order([[1,2,3],[4,5,6],[7,8,9]]) == [1,2,3,6,9,8,7,4,5]',
            'assert spiral_order([[1,2,3,4]]) == [1,2,3,4]',
            'assert spiral_order([[1],[2],[3]]) == [1,2,3]',
            'assert spiral_order([[1,2,3,4],[5,6,7,8],[9,10,11,12]]) == [1,2,3,4,8,12,11,10,9,5,6,7]',
            'assert spiral_order([[1,2],[3,4],[5,6]]) == [1,2,4,6,5,3]',
        ],
    },
    {
        "id": "P08", "entry_point": "is_valid_ipv4",
        "prompt": '''def is_valid_ipv4(s: str) -> bool:
    """Return True iff s is a valid dotted-decimal IPv4 address: exactly four
    parts separated by single dots, each part consisting only of ASCII digits
    with value 0..255, and no leading zeros (so "0" is fine but "01" is not).
    No surrounding whitespace, signs, or empty parts are allowed."""''',
        "reference": '''def is_valid_ipv4(s):
    parts = s.split(".")
    if len(parts) != 4:
        return False
    for p in parts:
        if not p or not all(c in "0123456789" for c in p):
            return False
        if len(p) > 1 and p[0] == "0":
            return False
        if int(p) > 255:
            return False
    return True''',
        "hidden_tests": [
            'assert is_valid_ipv4("192.168.0.1") is True',
            'assert is_valid_ipv4("0.0.0.0") is True',
            'assert is_valid_ipv4("255.255.255.255") is True',
            'assert is_valid_ipv4("256.1.1.1") is False',
            'assert is_valid_ipv4("01.2.3.4") is False',
            'assert is_valid_ipv4("1.2.3") is False',
            'assert is_valid_ipv4("1.2.3.4.5") is False',
            'assert is_valid_ipv4("1..2.3") is False',
            'assert is_valid_ipv4(" 1.2.3.4") is False',
            'assert is_valid_ipv4("1.2.3.+4") is False',
            'assert is_valid_ipv4("1.2.3.٤") is False',
        ],
    },
    {
        "id": "P09", "entry_point": "next_business_day",
        "prompt": '''def next_business_day(date_str: str, holidays: list[str]) -> str:
    """Given a date "YYYY-MM-DD", return the first date STRICTLY AFTER it that is
    a Monday-Friday and not in `holidays` (a list of "YYYY-MM-DD" strings).
    Return it in the same "YYYY-MM-DD" format. Handle month/year boundaries
    and leap years."""''',
        "reference": '''import datetime
def next_business_day(date_str, holidays):
    d = datetime.date.fromisoformat(date_str)
    hs = set(holidays)
    while True:
        d += datetime.timedelta(days=1)
        if d.weekday() < 5 and d.isoformat() not in hs:
            return d.isoformat()''',
        "hidden_tests": [
            'assert next_business_day("2026-12-03", []) == "2026-12-04"',
            'assert next_business_day("2026-12-04", []) == "2026-12-07"',
            'assert next_business_day("2026-12-05", []) == "2026-12-07"',
            'assert next_business_day("2026-12-24", ["2026-12-25"]) == "2026-12-28"',
            'assert next_business_day("2026-12-31", ["2027-01-01"]) == "2027-01-04"',
            'assert next_business_day("2028-02-28", []) == "2028-02-29"',
            'assert next_business_day("2026-12-03", ["2026-12-04", "2026-12-07"]) == "2026-12-08"',
        ],
    },
    {
        "id": "P10", "entry_point": "top_k_words",
        "prompt": '''def top_k_words(text: str, k: int) -> list[str]:
    """Return the k most frequent words in text. Words are maximal runs of ASCII
    letters and apostrophes, compared case-insensitively and returned in
    lowercase. Sort by descending frequency, breaking ties alphabetically.
    If there are fewer than k distinct words, return all of them."""''',
        "reference": '''import re
from collections import Counter
def top_k_words(text, k):
    c = Counter(w.lower() for w in re.findall(r"[A-Za-z']+", text))
    return [w for w, _ in sorted(c.items(), key=lambda t: (-t[1], t[0]))][:k]''',
        "hidden_tests": [
            'assert top_k_words("the cat and the hat", 1) == ["the"]',
            'assert top_k_words("b a c b a", 2) == ["a", "b"]',
            'assert top_k_words("Dog dog DOG cat", 2) == ["dog", "cat"]',
            'assert top_k_words("Hello, world! Hello.", 5) == ["hello", "world"]',
            'assert top_k_words("", 3) == []',
            'assert top_k_words("don\'t stop, don\'t", 1) == ["don\'t"]',
            'assert top_k_words("x1y x y", 3) == ["x", "y"]',
        ],
    },
    {
        "id": "P11", "entry_point": "is_balanced",
        "prompt": '''def is_balanced(s: str) -> bool:
    """Return True iff the brackets (), [] and {} in s are balanced and properly
    nested. All other characters are ignored, EXCEPT that anything between a
    pair of double quotes (") is treated as a string literal and its brackets
    are ignored. An unterminated string literal makes the input unbalanced
    (return False)."""''',
        "reference": '''def is_balanced(s):
    pairs = {")": "(", "]": "[", "}": "{"}
    stack, in_str = [], False
    for ch in s:
        if ch == '"':
            in_str = not in_str
        elif in_str:
            continue
        elif ch in "([{":
            stack.append(ch)
        elif ch in pairs:
            if not stack or stack.pop() != pairs[ch]:
                return False
    return not stack and not in_str''',
        "hidden_tests": [
            'assert is_balanced("") is True',
            'assert is_balanced("([]{})") is True',
            'assert is_balanced("([)]") is False',
            'assert is_balanced("f(x[1], {a: 2})") is True',
            'assert is_balanced(\'print("(")\') is True',
            'assert is_balanced(\'("]")\') is True',
            'assert is_balanced(\'(")\') is False',
            'assert is_balanced("((") is False',
            'assert is_balanced("}") is False',
        ],
    },
    {
        "id": "P12", "entry_point": "flatten_dict",
        "prompt": '''def flatten_dict(d: dict, sep: str = ".") -> dict:
    """Flatten a nested dict by joining keys with `sep`.
    {"a": {"b": 1, "c": {"d": 2}}, "e": 3} -> {"a.b": 1, "a.c.d": 2, "e": 3}.
    Only dict values are recursed into (lists etc. are kept as values).
    An EMPTY nested dict is kept as a value, e.g. {"a": {}} -> {"a": {}}.
    All keys are strings. The input must not be modified."""''',
        "reference": '''def flatten_dict(d, sep="."):
    out = {}
    def go(prefix, cur):
        for k, v in cur.items():
            key = prefix + sep + k if prefix else k
            if isinstance(v, dict) and v:
                go(key, v)
            else:
                out[key] = v
    go("", d)
    return out''',
        "hidden_tests": [
            'assert flatten_dict({"a": {"b": 1, "c": {"d": 2}}, "e": 3}) == {"a.b": 1, "a.c.d": 2, "e": 3}',
            'assert flatten_dict({}) == {}',
            'assert flatten_dict({"a": {}}) == {"a": {}}',
            'assert flatten_dict({"a": {"b": {}}}) == {"a.b": {}}',
            'assert flatten_dict({"a": [1, {"b": 2}]}) == {"a": [1, {"b": 2}]}',
            'assert flatten_dict({"a": {"b": 1}}, sep="/") == {"a/b": 1}',
            '''x = {"a": {"b": 1}}
flatten_dict(x)
assert x == {"a": {"b": 1}}''',
        ],
    },
    {
        "id": "P13", "entry_point": "evaluate",
        "prompt": '''def evaluate(expr: str) -> int:
    """Evaluate an integer arithmetic expression containing non-negative integer
    literals, + - * /, parentheses, unary minus, and arbitrary spaces.
    Usual precedence: * and / bind tighter than + and -, all left-associative.
    Division is integer division that TRUNCATES TOWARD ZERO (so 7/-2 == -3 and
    -7/2 == -3). Do not use eval()."""''',
        "reference": '''def evaluate(expr):
    toks, i = [], 0
    while i < len(expr):
        c = expr[i]
        if c.isspace(): i += 1; continue
        if c.isdigit():
            j = i
            while j < len(expr) and expr[j].isdigit(): j += 1
            toks.append(int(expr[i:j])); i = j; continue
        toks.append(c); i += 1
    pos = 0
    def peek():
        return toks[pos] if pos < len(toks) else None
    def take():
        nonlocal pos; t = toks[pos]; pos += 1; return t
    def expr_():
        v = term()
        while peek() in ("+", "-"):
            v = v + term() if take() == "+" else v - term()
        return v
    def term():
        v = factor()
        while peek() in ("*", "/"):
            op = take(); r = factor()
            if op == "*": v *= r
            else:
                q = abs(v) // abs(r)
                v = q if (v >= 0) == (r > 0) else -q
        return v
    def factor():
        t = take()
        if t == "-": return -factor()
        if t == "(":
            v = expr_(); take(); return v
        return t
    return expr_()''',
        "hidden_tests": [
            'assert evaluate("1 + 2 * 3") == 7',
            'assert evaluate("(1 + 2) * 3") == 9',
            'assert evaluate("10 - 4 - 3") == 3',
            'assert evaluate("7 / 2") == 3',
            'assert evaluate("7 / -2") == -3',
            'assert evaluate("-7 / 2") == -3',
            'assert evaluate("-(2 + 3) * 2") == -10',
            'assert evaluate("2 * (3 + 4) - 10 / 3") == 11',
            'assert evaluate("  42 ") == 42',
            'assert evaluate("100 / 10 / 5") == 2',
        ],
    },
    {
        "id": "P14", "entry_point": "human_bytes",
        "prompt": '''def human_bytes(n: int) -> str:
    """Format a non-negative byte count using 1024-based units B, KB, MB, GB, TB.
    Use the largest unit for which the value is >= 1 (TB is the largest unit,
    so huge values stay in TB). Round to one decimal place and drop a trailing
    ".0". Separate number and unit with a space.
    Examples: 0 -> "0 B", 1023 -> "1023 B", 1024 -> "1 KB", 1536 -> "1.5 KB",
    1048576 -> "1 MB"."""''',
        "reference": '''def human_bytes(n):
    units = ["B", "KB", "MB", "GB", "TB"]
    v, i = float(n), 0
    while v >= 1024 and i < len(units) - 1:
        v /= 1024; i += 1
    s = f"{v:.1f}"
    if s.endswith(".0"): s = s[:-2]
    return f"{s} {units[i]}"''',
        "hidden_tests": [
            'assert human_bytes(0) == "0 B"',
            'assert human_bytes(1023) == "1023 B"',
            'assert human_bytes(1024) == "1 KB"',
            'assert human_bytes(1536) == "1.5 KB"',
            'assert human_bytes(1048576) == "1 MB"',
            'assert human_bytes(3 * 1024**3) == "3 GB"',
            'assert human_bytes(2048 * 1024**4) == "2048 TB"',
            'assert human_bytes(1126) == "1.1 KB"',
        ],
    },
    {
        "id": "P15", "entry_point": "split_csv_line",
        "prompt": '''def split_csv_line(line: str) -> list[str]:
    """Split one CSV line into fields (without using the csv module).
    Fields are separated by commas. A field may be enclosed in double quotes,
    in which case it may contain commas, and a doubled quote ("") inside it
    stands for one literal quote character; the enclosing quotes are removed.
    Unquoted fields are returned as-is (no stripping). An empty line returns
    [""]; a trailing comma produces a final empty field."""''',
        "reference": '''def split_csv_line(line):
    fields, cur, i, inq = [], [], 0, False
    while i < len(line):
        c = line[i]
        if inq:
            if c == '"':
                if i + 1 < len(line) and line[i+1] == '"':
                    cur.append('"'); i += 1
                else:
                    inq = False
            else:
                cur.append(c)
        elif c == '"':
            inq = True
        elif c == ",":
            fields.append("".join(cur)); cur = []
        else:
            cur.append(c)
        i += 1
    fields.append("".join(cur))
    return fields''',
        "hidden_tests": [
            'assert split_csv_line("a,b,c") == ["a", "b", "c"]',
            'assert split_csv_line("") == [""]',
            'assert split_csv_line("a,") == ["a", ""]',
            'assert split_csv_line(\'"x,y",z\') == ["x,y", "z"]',
            'assert split_csv_line(\'"say ""hi""",2\') == [\'say "hi"\', "2"]',
            'assert split_csv_line(" a , b") == [" a ", " b"]',
            'assert split_csv_line(\'"",""\') == ["", ""]',
            'assert split_csv_line(",,") == ["", "", ""]',
        ],
    },
    {
        "id": "P16", "entry_point": "min_coins",
        "prompt": '''def min_coins(coins: list[int], amount: int) -> int:
    """Return the minimum number of coins (unlimited supply of each positive
    denomination in `coins`) that sum exactly to `amount`, or -1 if impossible.
    min_coins(anything, 0) == 0. Note a greedy strategy is NOT always optimal."""''',
        "reference": '''def min_coins(coins, amount):
    INF = float("inf")
    dp = [0] + [INF] * amount
    for a in range(1, amount + 1):
        for c in coins:
            if c <= a and dp[a-c] + 1 < dp[a]:
                dp[a] = dp[a-c] + 1
    return dp[amount] if dp[amount] != INF else -1''',
        "hidden_tests": [
            'assert min_coins([1, 2, 5], 11) == 3',
            'assert min_coins([2], 3) == -1',
            'assert min_coins([1], 0) == 0',
            'assert min_coins([], 0) == 0',
            'assert min_coins([], 5) == -1',
            'assert min_coins([1, 3, 4], 6) == 2',
            'assert min_coins([186, 419, 83, 408], 6249) == 20',
        ],
    },
    {
        "id": "P17", "entry_point": "group_anagrams",
        "prompt": '''def group_anagrams(words: list[str]) -> list[list[str]]:
    """Group words that are anagrams of each other (case-sensitive; duplicates
    are kept). Each group is sorted alphabetically, and the list of groups is
    sorted by each group's first element."""''',
        "reference": '''def group_anagrams(words):
    g = {}
    for w in words:
        g.setdefault("".join(sorted(w)), []).append(w)
    return sorted((sorted(v) for v in g.values()), key=lambda grp: grp[0])''',
        "hidden_tests": [
            'assert group_anagrams(["eat","tea","tan","ate","nat","bat"]) == [["ate","eat","tea"],["bat"],["nat","tan"]]',
            'assert group_anagrams([]) == []',
            'assert group_anagrams(["a","a"]) == [["a","a"]]',
            'assert group_anagrams(["ab","Ba","ba"]) == [["Ba"],["ab","ba"]]',
            'assert group_anagrams([""]) == [[""]]',
            'assert group_anagrams(["zz","b","a"]) == [["a"],["b"],["zz"]]',
        ],
    },
    {
        "id": "P18", "entry_point": "add_minutes",
        "prompt": '''def add_minutes(t: str, minutes: int) -> str:
    """Add `minutes` (may be negative or larger than a day) to a 24-hour clock
    time "HH:MM" and return the new time as "HH:MM" with zero padding,
    wrapping around midnight."""''',
        "reference": '''def add_minutes(t, minutes):
    h, m = map(int, t.split(":"))
    tot = (h*60 + m + minutes) % 1440
    return f"{tot//60:02d}:{tot%60:02d}"''',
        "hidden_tests": [
            'assert add_minutes("10:00", 30) == "10:30"',
            'assert add_minutes("23:45", 30) == "00:15"',
            'assert add_minutes("00:10", -20) == "23:50"',
            'assert add_minutes("12:00", 1440) == "12:00"',
            'assert add_minutes("01:00", -1501) == "23:59"',
            'assert add_minutes("09:05", 0) == "09:05"',
            'assert add_minutes("00:00", 3000) == "02:00"',
        ],
    },
    {
        "id": "P19", "entry_point": "vigenere_encrypt",
        "prompt": '''def vigenere_encrypt(text: str, key: str) -> str:
    """Vigenere-encrypt `text` with alphabetic `key` (case of key letters is
    irrelevant; 'a'/'A' = shift 0). Letters are shifted forward and keep their
    case; non-letters are copied unchanged and do NOT consume a key letter.
    Example: vigenere_encrypt("Hello, World!", "key") == "Rijvs, Uyvjn!"."""''',
        "reference": '''def vigenere_encrypt(text, key):
    shifts = [ord(c.lower()) - 97 for c in key]
    out, j = [], 0
    for ch in text:
        if "a" <= ch <= "z" or "A" <= ch <= "Z":
            base = 65 if ch.isupper() else 97
            out.append(chr((ord(ch) - base + shifts[j % len(shifts)]) % 26 + base))
            j += 1
        else:
            out.append(ch)
    return "".join(out)''',
        "hidden_tests": [
            'assert vigenere_encrypt("Hello, World!", "key") == "Rijvs, Uyvjn!"',
            'assert vigenere_encrypt("abc", "a") == "abc"',
            'assert vigenere_encrypt("xyz", "B") == "yza"',
            'assert vigenere_encrypt("ATTACK AT DAWN", "lemon") == "LXFOPV EF RNHR"',
            'assert vigenere_encrypt("", "key") == ""',
            'assert vigenere_encrypt("a-b c", "bc") == "b-d d"',
        ],
    },
    {
        "id": "P20", "entry_point": "longest_unique_substring",
        "prompt": '''def longest_unique_substring(s: str) -> str:
    """Return the longest contiguous substring of s with no repeated characters.
    If several have the same maximum length, return the one that starts
    earliest. Empty input returns ""."""''',
        "reference": '''def longest_unique_substring(s):
    last, start, best = {}, 0, (0, 0)
    for i, c in enumerate(s):
        if c in last and last[c] >= start:
            start = last[c] + 1
        last[c] = i
        if i + 1 - start > best[1] - best[0]:
            best = (start, i + 1)
    return s[best[0]:best[1]]''',
        "hidden_tests": [
            'assert longest_unique_substring("abcabcbb") == "abc"',
            'assert longest_unique_substring("bbbbb") == "b"',
            'assert longest_unique_substring("pwwkew") == "wke"',
            'assert longest_unique_substring("") == ""',
            'assert longest_unique_substring("abba") == "ab"',
            'assert longest_unique_substring("dvdf") == "vdf"',
            'assert longest_unique_substring("tmmzuxt") == "mzuxt"',
        ],
    },
]

BY_ID = {p["id"]: p for p in PROBLEMS}
