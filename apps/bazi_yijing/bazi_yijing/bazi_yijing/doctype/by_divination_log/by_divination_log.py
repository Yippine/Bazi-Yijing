# Copyright (c) 2026, Yippine
# For license information, please see license.txt
"""BY Divination Log controller — thin adapter（C4 chain 裁決）。

卦 = 6-bit int（bit 0 = 初爻）；全部結構運算在 engine.hexagram，本層僅存取。
占斷定位 = 結構化反思工具，非預測斷言（A1 設計公理）。
"""

import json

import frappe
from frappe.model.document import Document

from bazi_yijing.engine.hexagram import Hexagram


class BYDivinationLog(Document):
	def validate(self):
		try:
			hexagram = Hexagram(int(self.original_hex))
			target, hamming, derivation = hexagram.transform(int(self.moving_mask or 0))
		except ValueError as e:
			frappe.throw(str(e))

		self.resulting_hex = target.n
		self.hamming = hamming
		self.mutual_hex = hexagram.mutual.n
		self.inverse_hex = hexagram.inverse.n
		self.reverse_hex = hexagram.reverse.n

		self.derivation = json.dumps({
			"epistemic_note": "卦變結構=T1（6-bit 運算）；象意詮釋=T3（見 BY Symbol Mapping）",
			"本卦": f"{hexagram.name}({hexagram.n}) = 上{hexagram.upper.name}下{hexagram.lower.name}",
			"之卦": f"{target.name}({target.n})",
			"互卦": f"{hexagram.mutual.name}({hexagram.mutual.n})（bits 1-3 | 2-4）",
			"錯卦": f"{hexagram.inverse.name}({hexagram.inverse.n})（bitwise NOT）",
			"綜卦": f"{hexagram.reverse.name}({hexagram.reverse.n})（bit reversal）",
			"三才": hexagram.sancai,
			"transform": derivation,
		}, ensure_ascii=False, indent=1)
