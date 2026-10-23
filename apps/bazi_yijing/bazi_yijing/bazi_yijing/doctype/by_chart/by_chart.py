# Copyright (c) 2026, Yippine
# For license information, please see license.txt
"""BY Chart controller — thin adapter（C4 chain 裁決）。

演算法恆在 engine/（T1 純邏輯層）；本層僅：I/O 轉換 → 呼叫 engine → 存結果 + DerivationChain。
十神為 T3 系統建構：機制來自 engine.cycle.relation（skip-k），命名映射為本層資料表（非演算法）。
"""

import json

import frappe
from frappe.model.document import Document
from frappe.utils import get_datetime

from bazi_yijing.engine.calendar import four_pillars, luck_cycles
from bazi_yijing.engine.cycle import (
	BRANCH_ELEMENT,
	HIDDEN_STEMS,
	STEM_ELEMENT,
	STEM_YANG,
	WUXING,
	stem_relation,
)

# 十神命名表（T3）：(engine 機制, 陰陽同異) → 名。機制以日主為 a：生=我生、剋=我剋、被剋=剋我、被生=生我
TEN_GODS = {
	("同", True): "比肩", ("同", False): "劫財",
	("生", True): "食神", ("生", False): "傷官",
	("剋", True): "偏財", ("剋", False): "正財",
	("被剋", True): "七殺", ("被剋", False): "正官",
	("被生", True): "偏印", ("被生", False): "正印",
}

_POSITIONS = ("year", "month", "day", "hour")
_POSITION_ZH = {"year": "年", "month": "月", "day": "日", "hour": "時"}


def _dumps(obj):
	return json.dumps(obj, ensure_ascii=False, indent=1)


class BYChart(Document):
	def validate(self):
		self._compute_chart()

	def _compute_chart(self):
		try:
			pillars = four_pillars(
				get_datetime(self.birth_datetime),
				tz=float(self.tz_offset or 8),
				true_solar=bool(self.true_solar),
				longitude=float(self.longitude) if self.true_solar else None,
			)
		except ValueError as e:
			frappe.throw(str(e))

		sex = "male" if self.sex == "男" else "female"
		cycles = luck_cycles(pillars, sex)

		# 四柱（干支字串）
		self.pillars = _dumps({p: "".join(pillars[p]) for p in _POSITIONS})

		# 藏干（各柱地支 → 本氣/中氣/餘氣）
		self.hidden_stems = _dumps(
			{f"{_POSITION_ZH[p]}支{pillars[p][1]}": HIDDEN_STEMS[pillars[p][1]] for p in _POSITIONS}
		)

		# 十神（日主 vs 各干 + 各支藏干；機制引用進 derivation）
		day_stem = pillars["day"][0]
		ten_gods, citations = {}, []
		for p in _POSITIONS:
			stem = pillars[p][0]
			if p != "day":
				ten_gods[f"{_POSITION_ZH[p]}干{stem}"] = self._ten_god(day_stem, stem, citations)
			for hs in HIDDEN_STEMS[pillars[p][1]]:
				ten_gods[f"{_POSITION_ZH[p]}支{pillars[p][1]}藏{hs}"] = self._ten_god(day_stem, hs, citations)
		self.ten_gods = _dumps(ten_gods)

		# 五行分布（4 干 + 4 支本氣）
		dist = {w: 0 for w in WUXING}
		for p in _POSITIONS:
			dist[STEM_ELEMENT[pillars[p][0]]] += 1
			dist[BRANCH_ELEMENT[pillars[p][1]]] += 1
		self.wuxing_distribution = _dumps(dist)

		# 大運（C1 chain 裁決：JSON 欄位，巢狀 derivation 原生保留）
		self.luck_cycles = _dumps(
			[{"start_age": c["start_age"], "pillar": "".join(c["pillar"]), "derivation": c["derivation"]}
			 for c in cycles]
		)

		# DerivationChain（SESE 單出口機制引用彙整）
		self.derivation_chain = _dumps({
			"epistemic_note": "四柱/大運=T1 演算 + T2 節氣近似；十神=T3 系統建構（結構真 ∧ 預測偽）",
			"four_pillars": pillars["derivation"],
			"ten_gods": citations,
		})

	@staticmethod
	def _ten_god(day_stem, other_stem, citations):
		rel = stem_relation(day_stem, other_stem)
		same_parity = STEM_YANG[day_stem] == STEM_YANG[other_stem]
		god = TEN_GODS[(rel["mechanism"], same_parity)]
		citations.append(f"{god} ← {rel['citation']}；陰陽{'同' if same_parity else '異'}")
		return god
