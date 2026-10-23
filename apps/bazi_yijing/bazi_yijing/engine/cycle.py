"""cycle.py — 通用 C_N(k) 循環圖拆環引擎（五行 = N=5 特例）。

拆環定律：C_N(skip-k) 分解為 gcd(N, k+1) 個長 N/gcd(N, k+1) 的圈。
skip 表（N=5）：skip-0=相生、skip-1=相剋、skip-2=被剋、skip-3=被生。
五行絕對唯一律：⌊N/2⌋=2 ⟺ N∈{4,5}，4 非質數 → N=5 唯一。

T1 純數學層：零 frappe、零第三方依賴；所有公開函式單出口攜帶 citation。
"""

from math import gcd

# 五行 index（相生序）：木生火、火生土、土生金、金生水、水生木
WUXING = ["木", "火", "土", "金", "水"]

# 十天干：element = index // 2；index 偶數 = 陽
STEMS = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
STEM_ELEMENT = {s: WUXING[i // 2] for i, s in enumerate(STEMS)}
STEM_YANG = {s: (i % 2 == 0) for i, s in enumerate(STEMS)}

# 十二地支（子起）
BRANCHES = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
BRANCH_ELEMENT = {
    "子": "水", "丑": "土", "寅": "木", "卯": "木", "辰": "土", "巳": "火",
    "午": "火", "未": "土", "申": "金", "酉": "金", "戌": "土", "亥": "水",
}

# 地支藏干（本氣、中氣、餘氣序，通行子平表）
HIDDEN_STEMS = {
    "子": ["癸"],
    "丑": ["己", "癸", "辛"],
    "寅": ["甲", "丙", "戊"],
    "卯": ["乙"],
    "辰": ["戊", "乙", "癸"],
    "巳": ["丙", "庚", "戊"],
    "午": ["丁", "己"],
    "未": ["己", "丁", "乙"],
    "申": ["庚", "壬", "戊"],
    "酉": ["辛"],
    "戌": ["戊", "辛", "丁"],
    "亥": ["壬", "甲"],
}

# N=5 的 skip → 機制名（a 對 b 的關係，d = (b-a) mod 5 = skip+1）
_MECHANISM_N5 = {0: "生", 1: "剋", 2: "被剋", 3: "被生"}


def get_cycles(n: int, k: int) -> list[list[int]]:
    """回傳 C_n(skip-k) 的圈分解：gcd(n, k+1) 個長 n/gcd(n, k+1) 的圈。

    >>> get_cycles(5, 0)  # 五行相生：單一哈密頓圈
    [[0, 1, 2, 3, 4]]
    """
    if n < 2:
        raise ValueError("n 必須 ≥ 2")
    step = k + 1
    if not 1 <= step <= n - 1:
        raise ValueError(f"skip-k 須滿足 0 ≤ k ≤ n-2，得 k={k}")
    g = gcd(n, step)
    length = n // g
    return [[(start + i * step) % n for i in range(length)] for start in range(g)]


def relation(a: int, b: int, n: int = 5) -> dict:
    """回傳 a 對 b 的機制關係（含 SESE 機制引用）。

    回傳 shape：
        {"skip": int | None, "mechanism": "生|剋|被生|被剋|同",
         "citation": "木(0)生火(1)（C_5(1) skip-0）"}
    n ≠ 5 時 mechanism 為 "skip-{k}"（占斷語意唯 N=5 成立，其餘僅結構關係）。
    """
    if not (0 <= a < n and 0 <= b < n):
        raise ValueError(f"a, b 須在 [0, {n})")
    d = (b - a) % n
    name_a = WUXING[a] if n == 5 else str(a)
    name_b = WUXING[b] if n == 5 else str(b)
    if d == 0:
        return {"skip": None, "mechanism": "同",
                "citation": f"{name_a}({a})同{name_b}({b})（identity）"}
    skip = d - 1
    if n == 5:
        mech = _MECHANISM_N5[skip]
        # 被動機制（被剋/被生）的主動方為 b：引用以主動方視角書寫
        if mech == "生":
            verb = f"{name_a}({a})生{name_b}({b})"
        elif mech == "剋":
            verb = f"{name_a}({a})剋{name_b}({b})"
        elif mech == "被剋":
            verb = f"{name_a}({a})被{name_b}({b})剋"
        else:
            verb = f"{name_a}({a})被{name_b}({b})生"
        citation = f"{verb}（C_5({d}) skip-{skip}）"
    else:
        mech = f"skip-{skip}"
        citation = f"{a}→{b}（C_{n}({d}) skip-{skip}）"
    return {"skip": skip, "mechanism": mech, "citation": citation}


def stem_relation(stem_a: str, stem_b: str) -> dict:
    """十天干關係：映射至五行 index 後走 relation()，並附干名引用。"""
    ea = STEMS.index(stem_a) // 2
    eb = STEMS.index(stem_b) // 2
    rel = relation(ea, eb)
    rel["citation"] = f"{stem_a}{STEM_ELEMENT[stem_a]} vs {stem_b}{STEM_ELEMENT[stem_b]}：{rel['citation']}"
    return rel


def is_hamiltonian_for_all_k(n: int) -> bool:
    """質數判準：每個 skip-k 皆為單一哈密頓圈 ⟺ n 為質數。"""
    return all(len(get_cycles(n, k)) == 1 for k in range(n - 1))
