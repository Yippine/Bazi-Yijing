"""cycle.py 測試：gcd 拆環定律、五行生剋全對照、質數判準。"""

from math import gcd

import pytest

from bazi_yijing.engine.cycle import (
    HIDDEN_STEMS, STEMS, WUXING, get_cycles, is_hamiltonian_for_all_k, relation, stem_relation,
)


# ---------------------------------------------------------------- gcd 拆環定律

@pytest.mark.parametrize("n", range(2, 8))
def test_gcd_decomposition_law(n):
    """C_N(skip-k) = gcd(N, k+1) 個長 N/gcd 的圈（N=2..7 全 k）。"""
    for k in range(n - 1):
        cycles = get_cycles(n, k)
        g = gcd(n, k + 1)
        assert len(cycles) == g
        assert all(len(c) == n // g for c in cycles)
        # 圈覆蓋恰為 {0..n-1}（分解無重疊無遺漏 = MECE）
        flat = [x for c in cycles for x in c]
        assert sorted(flat) == list(range(n))


def test_wuxing_sheng_is_hamiltonian():
    assert get_cycles(5, 0) == [[0, 1, 2, 3, 4]]


def test_wuxing_ke_is_hamiltonian():
    assert get_cycles(5, 1) == [[0, 2, 4, 1, 3]]


def test_prime_criterion():
    """N 質數 ⟺ 每 skip-k 單一哈密頓圈。"""
    for n in range(2, 12):
        is_prime = all(n % d for d in range(2, n))
        assert is_hamiltonian_for_all_k(n) == is_prime


# ---------------------------------------------------------------- 五行生剋全 25 對照

_EXPECTED = {}  # (a, b) -> mechanism
for _i in range(5):
    _EXPECTED[(_i, _i)] = "同"
    _EXPECTED[(_i, (_i + 1) % 5)] = "生"
    _EXPECTED[(_i, (_i + 2) % 5)] = "剋"
    _EXPECTED[(_i, (_i + 3) % 5)] = "被剋"
    _EXPECTED[(_i, (_i + 4) % 5)] = "被生"


@pytest.mark.parametrize("a", range(5))
@pytest.mark.parametrize("b", range(5))
def test_wuxing_all_25_pairs(a, b):
    assert relation(a, b)["mechanism"] == _EXPECTED[(a, b)]


def test_citation_format():
    r = relation(0, 1)
    assert r == {"skip": 0, "mechanism": "生", "citation": "木(0)生火(1)（C_5(1) skip-0）"}
    assert relation(0, 2)["citation"] == "木(0)剋土(2)（C_5(2) skip-1）"
    assert relation(0, 3)["citation"] == "木(0)被金(3)剋（C_5(3) skip-2）"
    assert relation(0, 4)["citation"] == "木(0)被水(4)生（C_5(4) skip-3）"


def test_known_wuxing_semantics():
    """語意抽查：木生火、水剋火、火被水剋、木被水生。"""
    idx = {e: i for i, e in enumerate(WUXING)}
    assert relation(idx["木"], idx["火"])["mechanism"] == "生"
    assert relation(idx["水"], idx["火"])["mechanism"] == "剋"
    assert relation(idx["火"], idx["水"])["mechanism"] == "被剋"
    assert relation(idx["木"], idx["水"])["mechanism"] == "被生"


def test_generic_n_no_valence_naming():
    """n≠5 僅結構關係（占斷語意唯 N=5，L0.5 大一統結論）。"""
    r = relation(0, 1, n=7)
    assert r["mechanism"] == "skip-0"
    assert "C_7(1)" in r["citation"]


def test_stem_relation():
    r = stem_relation("甲", "丙")  # 甲木生丙火
    assert r["mechanism"] == "生"
    assert r["citation"].startswith("甲木 vs 丙火")


# ---------------------------------------------------------------- 表完整性

def test_tables_complete():
    assert len(STEMS) == 10 and len(WUXING) == 5
    assert set(HIDDEN_STEMS) == {"子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"}
    for stems in HIDDEN_STEMS.values():
        assert 1 <= len(stems) <= 3
        assert all(s in STEMS for s in stems)


def test_invalid_inputs():
    with pytest.raises(ValueError):
        get_cycles(5, 4)  # k 超界
    with pytest.raises(ValueError):
        relation(5, 0)
