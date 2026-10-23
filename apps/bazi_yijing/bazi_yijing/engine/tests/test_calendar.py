"""calendar.py 測試：已知生辰四柱對照 + 節氣界 + 大運順逆。

測試向量來源（報告 item4-engines.md 詳列）：
  V1 毛澤東 1893-12-26 辰時 → 癸巳 甲子 丁酉 甲辰（命理文獻通例）
  V2 蔣介石 1887-10-31 午時 → 丁亥 庚戌 己巳 庚午（命理文獻通例）
  V3 1949-10-01 = 甲子日（廣為引用之錨點；與 1900-01-01 = 甲戌 雙錨互證）
  V4 2000-01-01 12:00 → 己卯 丙子 戊午 戊午（由雙錨 + 遁法推導）
  V5 立春界 1984：界前癸亥年、界後甲子年（1984 = 甲子年為曆法常識）
  V6 晚子時日界：23:30 日柱進位次日
"""

from datetime import datetime

import pytest

from bazi_yijing.engine.calendar import (
    _lichun_jd, _jdn, four_pillars, luck_cycles, solar_longitude,
)


def _p(result):
    return tuple("".join(result[key]) for key in ("year", "month", "day", "hour"))


# ---------------------------------------------------------------- 已知生辰

def test_mao_1893():
    r = four_pillars(datetime(1893, 12, 26, 8, 0), "+08:00", true_solar=False)
    assert _p(r) == ("癸巳", "甲子", "丁酉", "甲辰")


def test_chiang_1887():
    r = four_pillars(datetime(1887, 10, 31, 12, 0), "+08:00", true_solar=False)
    assert _p(r) == ("丁亥", "庚戌", "己巳", "庚午")


def test_day_anchor_1949():
    r = four_pillars(datetime(1949, 10, 1, 12, 0), "+08:00", true_solar=False)
    assert "".join(r["day"]) == "甲子"


def test_millennium():
    r = four_pillars(datetime(2000, 1, 1, 12, 0), "+08:00", true_solar=False)
    assert _p(r) == ("己卯", "丙子", "戊午", "戊午")


# ---------------------------------------------------------------- 節氣界

def test_lichun_boundary_1984():
    """立春界前 = 癸亥年丑月；界後 = 甲子年寅月（1984 甲子年）。"""
    before = four_pillars(datetime(1984, 2, 4, 6, 0), "+08:00", true_solar=False)
    after = four_pillars(datetime(1984, 2, 6, 12, 0), "+08:00", true_solar=False)
    assert "".join(before["year"]) == "癸亥"
    assert before["month"][1] == "丑"
    assert "".join(after["year"]) == "甲子"
    assert after["month"][1] == "寅"


def test_lichun_time_sanity():
    """1984 立春應落在 2/4–2/5（T2 近似容忍 <1 日）。"""
    jd = _lichun_jd(1984)
    assert _jdn(1984, 2, 3) - 0.5 < jd < _jdn(1984, 2, 6) - 0.5


def test_solar_longitude_solstice():
    """2000-06-21 夏至前後黃經 ≈ 90°。"""
    lon = solar_longitude(2451716.5)  # 2000-06-21 00:00 UTC
    assert abs(lon - 90.0) < 1.5


# ---------------------------------------------------------------- 日界 / 真太陽時

def test_late_zi_hour_advances_day():
    r_before = four_pillars(datetime(2000, 1, 1, 22, 30), "+08:00", true_solar=False)
    r_after = four_pillars(datetime(2000, 1, 1, 23, 30), "+08:00", true_solar=False)
    d_before = "".join(r_before["day"])
    d_after = "".join(r_after["day"])
    assert d_before == "戊午" and d_after == "己未"  # 60 甲子 +1
    assert r_after["hour"][1] == "子"


def test_true_solar_requires_longitude():
    with pytest.raises(ValueError):
        four_pillars(datetime(2000, 1, 1, 12, 0), "+08:00", true_solar=True)


def test_true_solar_shifts_minutes():
    """台北（東經 121.5°）修正量應在 ±30 分內且 derivation 標注 T2。"""
    r = four_pillars(datetime(2000, 1, 1, 12, 0), "+08:00", true_solar=True, longitude=121.5)
    delta = abs((r["solar_dt"] - datetime(2000, 1, 1, 12, 0)).total_seconds())
    assert delta < 30 * 60
    assert any("T2 近似" in d for d in r["derivation"])


# ---------------------------------------------------------------- 大運

def test_luck_direction_yin_year_male_backward():
    """V1 毛：癸（陰）年男 → 逆排；首步 = 甲子逆行一位 = 癸亥。"""
    r = four_pillars(datetime(1893, 12, 26, 8, 0), "+08:00", true_solar=False)
    cycles = luck_cycles(r, "male")
    assert "".join(cycles[0]["pillar"]) == "癸亥"
    assert any("逆排" in d for d in cycles[0]["derivation"])


def test_luck_direction_yang_year_male_forward():
    """甲（陽）年男 → 順排；首步 = 月柱順行一位。"""
    r = four_pillars(datetime(1984, 3, 15, 12, 0), "+08:00", true_solar=False)  # 甲子年丁卯月
    assert _p(r)[:2] == ("甲子", "丁卯")
    cycles = luck_cycles(r, "male")
    assert "".join(cycles[0]["pillar"]) == "戊辰"
    assert any("順排" in d for d in cycles[0]["derivation"])


def test_luck_start_age_bounds():
    """起運歲數 ∈ (0, 10]（至節最多一個月 ≈ 30 日 / 3 = 10 歲）。"""
    r = four_pillars(datetime(2000, 1, 1, 12, 0), "+08:00", true_solar=False)
    for sex in ("male", "female"):
        cycles = luck_cycles(r, sex)
        assert 0 < cycles[0]["start_age"] <= 10.5
        assert len(cycles) == 8
        # 每步間隔 10 年
        assert cycles[1]["start_age"] - cycles[0]["start_age"] == pytest.approx(10)


def test_luck_invalid_sex():
    r = four_pillars(datetime(2000, 1, 1, 12, 0), "+08:00", true_solar=False)
    with pytest.raises(ValueError):
        luck_cycles(r, "other")


# ---------------------------------------------------------------- derivation 完備性

def test_derivation_chain_present():
    """SESE：四柱輸出恆帶 derivation，每柱皆有機制引用。"""
    r = four_pillars(datetime(2000, 1, 1, 12, 0), "+08:00", true_solar=False)
    joined = "\n".join(r["derivation"])
    for key in ("年柱", "月柱", "日柱", "時柱"):
        assert key in joined
    assert "五虎遁" in joined and "五鼠遁" in joined and "甲子" in joined
