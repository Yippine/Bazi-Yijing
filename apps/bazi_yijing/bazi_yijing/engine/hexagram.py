"""hexagram.py — 卦 = 6-bit int（0–63）狀態機。

對應律（易經 L1 定論）：爻=bit（bit 0 = 初爻，1=陽）、爻變=XOR、錯卦=bitwise NOT、
綜卦=bit reversal、互卦=bit slice、本卦→之卦=漢明距離≥1 的狀態轉移。
三才切法：初二=地（bits 0-1）、三四=人（bits 2-3）、五上=天（bits 4-5）。

T1 純數學層：零 frappe、零第三方依賴；transform 單出口攜帶 derivation 鏈。
"""

# 三爻卦（trigram）value：bit0 = 下爻，1 = 陽
TRIGRAM_NAME = {7: "乾", 3: "兌", 5: "離", 1: "震", 6: "巽", 2: "坎", 4: "艮", 0: "坤"}
TRIGRAM_SYMBOL = {7: "☰", 3: "☱", 5: "☲", 1: "☳", 6: "☴", 2: "☵", 4: "☶", 0: "☷"}
TRIGRAM_XIANTIAN = {7: 1, 3: 2, 5: 3, 1: 4, 6: 5, 2: 6, 4: 7, 0: 8}  # 先天數
TRIGRAM_NATURE = {7: "天", 3: "澤", 5: "火", 1: "雷", 6: "風", 2: "水", 4: "山", 0: "地"}

# 六十四卦名：(上卦 nature, 下卦 nature) → 卦名（上卦×下卦 標準組合表）
_ROWS = {
    "乾": {"乾": "乾為天", "兌": "天澤履", "離": "天火同人", "震": "天雷無妄",
           "巽": "天風姤", "坎": "天水訟", "艮": "天山遯", "坤": "天地否"},
    "兌": {"乾": "澤天夬", "兌": "兌為澤", "離": "澤火革", "震": "澤雷隨",
           "巽": "澤風大過", "坎": "澤水困", "艮": "澤山咸", "坤": "澤地萃"},
    "離": {"乾": "火天大有", "兌": "火澤睽", "離": "離為火", "震": "火雷噬嗑",
           "巽": "火風鼎", "坎": "火水未濟", "艮": "火山旅", "坤": "火地晉"},
    "震": {"乾": "雷天大壯", "兌": "雷澤歸妹", "離": "雷火豐", "震": "震為雷",
           "巽": "雷風恆", "坎": "雷水解", "艮": "雷山小過", "坤": "雷地豫"},
    "巽": {"乾": "風天小畜", "兌": "風澤中孚", "離": "風火家人", "震": "風雷益",
           "巽": "巽為風", "坎": "風水渙", "艮": "風山漸", "坤": "風地觀"},
    "坎": {"乾": "水天需", "兌": "水澤節", "離": "水火既濟", "震": "水雷屯",
           "巽": "水風井", "坎": "坎為水", "艮": "水山蹇", "坤": "水地比"},
    "艮": {"乾": "山天大畜", "兌": "山澤損", "離": "山火賁", "震": "山雷頤",
           "巽": "山風蠱", "坎": "山水蒙", "艮": "艮為山", "坤": "山地剝"},
    "坤": {"乾": "地天泰", "兌": "地澤臨", "離": "地火明夷", "震": "地雷復",
           "巽": "地風升", "坎": "地水師", "艮": "地山謙", "坤": "坤為地"},
}


class Trigram:
    """三爻卦（0–7，bit0 = 下爻）。"""

    def __init__(self, n: int):
        if not 0 <= n <= 7:
            raise ValueError("trigram 值須在 0–7")
        self.n = n

    @property
    def name(self) -> str:
        return TRIGRAM_NAME[self.n]

    @property
    def symbol(self) -> str:
        return TRIGRAM_SYMBOL[self.n]

    @property
    def nature(self) -> str:
        return TRIGRAM_NATURE[self.n]

    @property
    def xiantian(self) -> int:
        return TRIGRAM_XIANTIAN[self.n]

    def __eq__(self, other):
        return isinstance(other, Trigram) and self.n == other.n

    def __repr__(self):
        return f"Trigram({self.n} {self.symbol}{self.name})"


def _reverse6(n: int) -> int:
    """6-bit 反轉（綜卦）。"""
    r = 0
    for i in range(6):
        if n & (1 << i):
            r |= 1 << (5 - i)
    return r


class Hexagram:
    """六爻卦，以 0–63 整數為唯一內部表示（bit 0 = 初爻，1 = 陽）。"""

    def __init__(self, n: int):
        if not 0 <= n <= 63:
            raise ValueError("hexagram 值須在 0–63")
        self.n = n

    # --- 結構切片 ---

    @property
    def lower(self) -> Trigram:
        """下卦（bits 0-2）。"""
        return Trigram(self.n & 0b111)

    @property
    def upper(self) -> Trigram:
        """上卦（bits 3-5）。"""
        return Trigram((self.n >> 3) & 0b111)

    @property
    def mutual(self) -> "Hexagram":
        """互卦：下互 = 爻2-4（bits 1-3），上互 = 爻3-5（bits 2-4）。"""
        lower = (self.n >> 1) & 0b111
        upper = (self.n >> 2) & 0b111
        return Hexagram(lower | (upper << 3))

    @property
    def inverse(self) -> "Hexagram":
        """錯卦（bitwise NOT）。"""
        return Hexagram(~self.n & 0b111111)

    @property
    def reverse(self) -> "Hexagram":
        """綜卦（6-bit reversal）。"""
        return Hexagram(_reverse6(self.n))

    # --- 象名 ---

    @property
    def name(self) -> str:
        return _ROWS[self.upper.name][self.lower.name]

    # --- 三才 / 爻位 ---

    @property
    def sancai(self) -> dict:
        """三才切法：初二=地、三四=人、五上=天（各 2-bit 值）。"""
        return {"地": self.n & 0b11, "人": (self.n >> 2) & 0b11, "天": (self.n >> 4) & 0b11}

    def line(self, position: int) -> dict:
        """爻位屬性（position 1–6）：陰陽、得中（二五）、當位（陽居奇/陰居偶）。"""
        if not 1 <= position <= 6:
            raise ValueError("爻位須在 1–6")
        yang = bool(self.n & (1 << (position - 1)))
        return {
            "position": position,
            "yang": yang,
            "central": position in (2, 5),
            "correct": yang == (position % 2 == 1),
        }

    # --- 狀態轉移 ---

    def transform(self, moving_mask: int) -> tuple:
        """之卦轉移：本卦 XOR moving_mask → (之卦, 漢明距離, derivation 機制引用鏈)。"""
        if not 0 <= moving_mask <= 63:
            raise ValueError("moving_mask 須在 0–63")
        target = Hexagram(self.n ^ moving_mask)
        hamming = bin(moving_mask).count("1")
        derivation = []
        for i in range(6):
            if moving_mask & (1 << i):
                before = "陽" if self.n & (1 << i) else "陰"
                after = "陰" if before == "陽" else "陽"
                derivation.append(f"第{i + 1}爻動：{before}→{after}（XOR bit {i}）")
        derivation.append(
            f"之卦 {target.name}({target.n}) = 本卦 {self.name}({self.n}) XOR "
            f"0b{moving_mask:06b}（漢明距離 {hamming}）"
        )
        return (target, hamming, derivation)

    def __eq__(self, other):
        return isinstance(other, Hexagram) and self.n == other.n

    def __repr__(self):
        return f"Hexagram({self.n} {self.name})"
