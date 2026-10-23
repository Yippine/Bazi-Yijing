"""engine/ — T1 純數學層（零 frappe import，C4 chain 裁決）。

MECE 三層之 L_engine：本套件所有模組禁止 import frappe，
可於無 bench/無 DB 環境以 pytest 獨立驗證（make test-engine）。
每個公開函式的回傳物 MUST 攜帶 derivation/citation 欄位（SESE 單出口機制引用）。

模組：
    cycle     — 通用 C_N(k) 循環圖拆環（五行 = N=5 特例）
    hexagram  — 卦 = 6-bit int 狀態機（錯綜互之 = 位元運算）
    calendar  — 干支曆法換算（四柱 + 大運，節氣 T2 近似標注）
"""

from .cycle import BRANCHES, HIDDEN_STEMS, STEMS, WUXING, get_cycles, relation, stem_relation
from .hexagram import Hexagram, Trigram
from .calendar import four_pillars, luck_cycles

__all__ = [
    "WUXING", "STEMS", "BRANCHES", "HIDDEN_STEMS",
    "get_cycles", "relation", "stem_relation",
    "Hexagram", "Trigram",
    "four_pillars", "luck_cycles",
]
