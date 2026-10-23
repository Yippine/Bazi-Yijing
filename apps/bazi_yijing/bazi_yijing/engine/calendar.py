"""calendar.py — 干支曆法換算（T1/T2：公曆 → 真太陽時 → 節氣 → 四柱）。

60 甲子 = lcm(10, 12)；月柱以節氣（非朔望月）為界；
大運：陽男陰女順排、陰男陽女逆排，起運歲數 = 至節氣日數 / 3。

T1 純數學：干支循環、遁法、60 甲子索引。
T2 觀察近似：太陽視黃經採 Meeus 低精度式（誤差 << 1 日，derivation 內標注）。
日柱錨點：1949-10-01 = 甲子日（與 1900-01-01 = 甲戌日雙錨互證）。
日界採「晚子時（23:00）起次日」之子平通行約定，derivation 內標注。

零 frappe、零第三方依賴（純 stdlib）。
"""

from datetime import date, datetime, timedelta
from math import cos, floor, pi, radians, sin, tan

from .cycle import BRANCHES, STEMS

# 60 甲子錨點：1949-10-01 = 甲子（index 0）
_DAY_ANCHOR_ORDINAL = date(1949, 10, 1).toordinal()

# 月支序（寅起）：立春→寅、驚蟄→卯、…、小寒→丑；節 = 黃經 315° + 30°k
_MONTH_BRANCH_FROM_YIN = ["寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥", "子", "丑"]

_HOUR_RANGE = {b: f"{(23 + 2 * i) % 24:02d}–{(1 + 2 * i) % 24:02d}" for i, b in enumerate(BRANCHES)}


# ---------------------------------------------------------------- 太陽黃經（T2 近似）

def _julian_day(dt_utc: datetime) -> float:
    """UTC datetime → Julian Day（手算 Fliegel-Van Flandern，避開 naive timestamp() 時區歧義）。"""
    return (_jdn(dt_utc.year, dt_utc.month, dt_utc.day)
            + (dt_utc.hour - 12) / 24 + dt_utc.minute / 1440 + dt_utc.second / 86400)


def _jdn(y: int, m: int, d: int) -> int:
    a = (14 - m) // 12
    y2 = y + 4800 - a
    m2 = m + 12 * a - 3
    return d + (153 * m2 + 2) // 5 + 365 * y2 + y2 // 4 - y2 // 100 + y2 // 400 - 32045


def solar_longitude(jd: float) -> float:
    """太陽視黃經（度，0–360）。Meeus 低精度：誤差 ~0.01°（合時間 ~15 分鐘）。"""
    t = (jd - 2451545.0) / 36525.0
    l0 = 280.46646 + 36000.76983 * t + 0.0003032 * t * t
    m = radians(357.52911 + 35999.05029 * t - 0.0001537 * t * t)
    c = ((1.914602 - 0.004817 * t - 0.000014 * t * t) * sin(m)
         + (0.019993 - 0.000101 * t) * sin(2 * m)
         + 0.000289 * sin(3 * m))
    omega = radians(125.04 - 1934.136 * t)
    apparent = l0 + c - 0.00569 - 0.00478 * sin(omega)
    return apparent % 360.0


def _find_term_jd(target_lon: float, jd_lo: float, jd_hi: float) -> float:
    """在 [jd_lo, jd_hi] 內二分求黃經到達 target_lon 的時刻（假設區間內單調跨越）。"""
    def diff(jd):
        return (solar_longitude(jd) - target_lon + 180.0) % 360.0 - 180.0

    lo, hi = jd_lo, jd_hi
    for _ in range(60):
        mid = (lo + hi) / 2
        if diff(mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def _lichun_jd(year: int) -> float:
    """該公曆年立春（黃經 315°）時刻 JD。"""
    return _find_term_jd(315.0, _jdn(year, 1, 20) - 0.5, _jdn(year, 2, 20) - 0.5)


def _equation_of_time_minutes(jd: float) -> float:
    """均時差（分鐘）。Meeus 28.3 簡式。"""
    t = (jd - 2451545.0) / 36525.0
    eps = radians(23.4393 - 0.0130 * t)
    l0 = radians((280.46646 + 36000.76983 * t) % 360.0)
    e = 0.016709 - 0.000042 * t
    m = radians((357.52911 + 35999.05029 * t) % 360.0)
    y = tan(eps / 2) ** 2
    eot = (y * sin(2 * l0) - 2 * e * sin(m) + 4 * e * y * sin(m) * cos(2 * l0)
           - y * y / 2 * sin(4 * l0) - 1.25 * e * e * sin(2 * m))
    return eot * 4 * 180 / pi


# ---------------------------------------------------------------- 干支基元

def _sexagenary(index: int) -> tuple:
    return (STEMS[index % 10], BRANCHES[index % 12])


def _sexagenary_index(stem: str, branch: str) -> int:
    s, b = STEMS.index(stem), BRANCHES.index(branch)
    if (s - b) % 2 != 0:
        raise ValueError(f"非法干支組合：{stem}{branch}")
    for i in range(s, 60, 10):
        if i % 12 == b:
            return i
    raise ValueError(f"非法干支組合：{stem}{branch}")


def _parse_tz_hours(tz) -> float:
    """tz："+08:00" | "-05:30" | 數值小時 → 小時數。"""
    if isinstance(tz, (int, float)):
        return float(tz)
    s = tz.strip()
    sign = -1.0 if s.startswith("-") else 1.0
    s = s.lstrip("+-")
    if ":" in s:
        h, m = s.split(":")
        return sign * (int(h) + int(m) / 60)
    return sign * float(s)


# ---------------------------------------------------------------- 四柱

def four_pillars(dt, tz: str, true_solar: bool = True, longitude: float | None = None) -> dict:
    """公曆時刻 → 四柱干支。

    回傳 shape：
        {"year": (干, 支), "month": (干, 支), "day": (干, 支), "hour": (干, 支),
         "derivation": [...機制引用鏈...], "solar_dt": datetime 用於推算的當地時刻}
    """
    tz_hours = _parse_tz_hours(tz)
    derivation = []
    local = dt

    # 真太陽時修正（T2 近似：均時差 Meeus 簡式 ±1 分）
    if true_solar:
        if longitude is None:
            raise ValueError("true_solar=True 需提供 longitude（東經為正）")
        jd0 = _julian_day(local - timedelta(hours=tz_hours))
        lon_corr = 4.0 * (longitude - 15.0 * tz_hours)  # 每度 4 分鐘
        eot = _equation_of_time_minutes(jd0)
        local = local + timedelta(minutes=lon_corr + eot)
        derivation.append(
            f"真太陽時修正 {lon_corr + eot:+.1f} 分（經度差 {lon_corr:+.1f} 分 + 均時差 {eot:+.1f} 分；"
            f"T2 近似：Meeus 簡式）"
        )
    else:
        derivation.append("未啟用真太陽時（依鐘表時 T1 直算）")

    jd = _julian_day(local - timedelta(hours=tz_hours))
    lon = solar_longitude(jd)

    # 年柱：立春界
    lichun = _lichun_jd(local.year)
    pillar_year = local.year if jd >= lichun else local.year - 1
    year_idx = (pillar_year - 4) % 60
    year_p = _sexagenary(year_idx)
    derivation.append(
        f"年柱 {''.join(year_p)}：立春界（黃經 315°，T2 近似誤差 <15 分）"
        f"{'後' if jd >= lichun else '前'} → 干支年 {pillar_year}"
    )

    # 月柱：節氣黃經直判 + 五虎遁
    month_idx = int(floor(((lon - 315.0) % 360.0) / 30.0))  # 0=寅 … 11=丑
    month_branch = _MONTH_BRANCH_FROM_YIN[month_idx]
    year_stem_i = STEMS.index(year_p[0])
    month_stem_i = (year_stem_i % 5 * 2 + 2 + month_idx) % 10
    month_p = (STEMS[month_stem_i], month_branch)
    derivation.append(
        f"月柱 {''.join(month_p)}：太陽黃經 {lon:.2f}° → {month_branch}月（節氣界）；"
        f"月干由五虎遁（{year_p[0]}年 → {STEMS[(year_stem_i % 5 * 2 + 2) % 10]}寅起）"
    )

    # 日柱：錨點 1949-10-01 甲子；晚子時（≥23:00）歸次日
    civil_date = local.date()
    if local.hour >= 23:
        civil_date = civil_date + timedelta(days=1)
        derivation.append("日界：晚子時（23:00 起）歸次日（子平通行約定）")
    day_idx = (civil_date.toordinal() - _DAY_ANCHOR_ORDINAL) % 60
    day_p = _sexagenary(day_idx)
    derivation.append(
        f"日柱 {''.join(day_p)}：60 甲子 = lcm(10,12)，錨點 1949-10-01 = 甲子"
        f"（與 1900-01-01 = 甲戌 雙錨互證）"
    )

    # 時柱：支由時段、干由五鼠遁
    hour_branch_i = ((local.hour + 1) // 2) % 12
    day_stem_i = STEMS.index(day_p[0])
    hour_stem_i = (day_stem_i % 5 * 2 + hour_branch_i) % 10
    hour_p = (STEMS[hour_stem_i], BRANCHES[hour_branch_i])
    derivation.append(
        f"時柱 {''.join(hour_p)}：{BRANCHES[hour_branch_i]}時（{_HOUR_RANGE[BRANCHES[hour_branch_i]]}）；"
        f"時干由五鼠遁（{day_p[0]}日 → {STEMS[day_stem_i % 5 * 2 % 10]}子起）"
    )

    return {"year": year_p, "month": month_p, "day": day_p, "hour": hour_p,
            "derivation": derivation, "solar_dt": local}


# ---------------------------------------------------------------- 大運

def luck_cycles(pillars: dict, sex: str, n_cycles: int = 8) -> list[dict]:
    """四柱 + 性別 → 大運序列（每步含 derivation 機制引用）。

    需要 pillars 含 four_pillars() 回傳的 "year"/"month"/"solar_dt" 與推算時區脈絡；
    起運歲數 = 出生至（順排）下一節／（逆排）上一節的日數 / 3。

    回傳 shape（存入 BY Chart.luck_cycles JSON 欄位，C1 chain 裁決）：
        [{"start_age": float, "pillar": (干, 支), "derivation": [...]}, ...]
    """
    if sex not in ("male", "female"):
        raise ValueError('sex 須為 "male" | "female"')
    year_stem_i = STEMS.index(pillars["year"][0])
    yang_year = year_stem_i % 2 == 0
    forward = yang_year == (sex == "male")  # 陽男陰女順排
    rule = f"{'陽' if yang_year else '陰'}{'男' if sex == 'male' else '女'}{'順' if forward else '逆'}排"

    solar_dt = pillars["solar_dt"]
    jd_birth = _julian_day(solar_dt)  # 節氣距離為差值，時區常數項相消
    lon = solar_longitude(jd_birth)

    # 至節（黃經 315°+30°k 為「節」）距離
    if forward:
        target = (floor((lon - 315.0) % 360.0 / 30.0) + 1) * 30.0 + 315.0
        jd_term = _find_term_jd(target % 360.0, jd_birth, jd_birth + 40.0)
        days = jd_term - jd_birth
    else:
        target = floor((lon - 315.0) % 360.0 / 30.0) * 30.0 + 315.0
        jd_term = _find_term_jd(target % 360.0, jd_birth - 40.0, jd_birth)
        days = jd_birth - jd_term
    start_age = days / 3.0  # 3 日 = 1 年

    month_idx60 = _sexagenary_index(*pillars["month"])
    cycles = []
    for step in range(1, n_cycles + 1):
        idx = (month_idx60 + step) % 60 if forward else (month_idx60 - step) % 60
        pillar = _sexagenary(idx)
        cycles.append({
            "start_age": round(start_age + (step - 1) * 10, 2),
            "pillar": pillar,
            "derivation": [
                rule,
                f"起運 {start_age:.2f} 歲 ← 至節 {days:.2f} 日 / 3（3 日 = 1 年；節氣 T2 近似）",
                f"第 {step} 步：月柱 {''.join(pillars['month'])}"
                f"{'順' if forward else '逆'}行 {step} 位 → {''.join(pillar)}（60 甲子環）",
            ],
        })
    return cycles
