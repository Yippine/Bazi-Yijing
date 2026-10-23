"""hexagram.py 測試：錯綜互之位元性質（全 64 卦）+ 已知卦驗證。"""

import pytest

from bazi_yijing.engine.hexagram import Hexagram, Trigram


# ---------------------------------------------------------------- 全 64 卦結構性質

@pytest.mark.parametrize("n", range(64))
def test_inverse_involution(n):
    """錯卦 = NOT：NOT² = id。"""
    assert Hexagram(n).inverse.inverse.n == n


@pytest.mark.parametrize("n", range(64))
def test_reverse_involution(n):
    """綜卦 = bit reversal：reverse² = id。"""
    assert Hexagram(n).reverse.reverse.n == n


@pytest.mark.parametrize("n", range(64))
def test_upper_lower_recompose(n):
    """上卦 × 下卦切片可無損重組（bit slice MECE）。"""
    h = Hexagram(n)
    assert (h.upper.n << 3) | h.lower.n == n


@pytest.mark.parametrize("n", range(64))
def test_transform_xor_hamming(n):
    """之卦 = XOR；漢明距離 = popcount(mask)；mask=0 為不動。"""
    h = Hexagram(n)
    for mask in (0b000001, 0b100001, 0b111111):
        target, hamming, derivation = h.transform(mask)
        assert target.n == n ^ mask
        assert hamming == bin(mask).count("1")
        assert len(derivation) == hamming + 1  # 每動爻一條 + 總結一條


def test_all_64_names_unique():
    names = {Hexagram(n).name for n in range(64)}
    assert len(names) == 64


# ---------------------------------------------------------------- 已知卦驗證

def test_qian_kun():
    assert Hexagram(63).name == "乾為天"
    assert Hexagram(0).name == "坤為地"
    assert Hexagram(63).inverse == Hexagram(0)  # 乾錯坤


def test_jiji_weiji():
    """既濟 = 坎上離下 = 0b010101 = 21；未濟 = 離上坎下 = 42；互為錯綜。"""
    jiji = Hexagram(0b010101)
    weiji = Hexagram(0b101010)
    assert jiji.name == "水火既濟"
    assert weiji.name == "火水未濟"
    assert jiji.inverse == weiji
    assert jiji.reverse == weiji


def test_tai_pi():
    """泰 = 坤上乾下 = 7；否 = 乾上坤下 = 56；泰綜否、泰錯否。"""
    tai = Hexagram(7)
    assert tai.name == "地天泰"
    assert Hexagram(56).name == "天地否"
    assert tai.reverse.n == 56
    assert tai.inverse.n == 56


def test_tai_mutual_is_guimei():
    """泰之互卦 = 雷澤歸妹（易學已知事實）。"""
    assert Hexagram(7).mutual.name == "雷澤歸妹"


def test_qian_mutual_fixed_point():
    """乾坤為互卦不動點。"""
    assert Hexagram(63).mutual == Hexagram(63)
    assert Hexagram(0).mutual == Hexagram(0)


# ---------------------------------------------------------------- 八卦（trigram）

def test_trigram_table():
    """先天八卦定版：值（bit0=下爻）× 名 × 先天數。"""
    expect = {7: ("乾", 1), 3: ("兌", 2), 5: ("離", 3), 1: ("震", 4),
              6: ("巽", 5), 2: ("坎", 6), 4: ("艮", 7), 0: ("坤", 8)}
    for value, (name, xiantian) in expect.items():
        t = Trigram(value)
        assert t.name == name
        assert t.xiantian == xiantian


def test_xiantian_complement_symmetry():
    """先天補數對稱（使用者自行發現）：對角卦值互補 ⟺ 先天數相加 = 9。"""
    for v in range(8):
        assert Trigram(v).xiantian + Trigram(~v & 0b111).xiantian == 9


# ---------------------------------------------------------------- 三才 / 爻位

def test_sancai_slices():
    h = Hexagram(0b110100)
    assert h.sancai == {"地": 0b00, "人": 0b01, "天": 0b11}


def test_line_attributes():
    qian = Hexagram(63)
    assert qian.line(2)["central"] and qian.line(5)["central"]
    assert not qian.line(3)["central"]
    assert qian.line(5)["correct"]      # 陽居五（奇位）當位 = 九五
    assert not qian.line(2)["correct"]  # 陽居二（偶位）不當位
    kun = Hexagram(0)
    assert kun.line(2)["correct"]       # 陰居二當位 = 六二


def test_invalid():
    with pytest.raises(ValueError):
        Hexagram(64)
    with pytest.raises(ValueError):
        Hexagram(0).line(7)
    with pytest.raises(ValueError):
        Hexagram(0).transform(64)
