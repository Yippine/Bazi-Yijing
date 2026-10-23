# Copyright (c) 2026, Yippine
# For license information, please see license.txt
"""hexagram-lattice 頁面私有 API：64 卦 = 2^6 bit-lattice 結構資料（全部由 engine 供給）。"""

import frappe

from bazi_yijing.engine.hexagram import TRIGRAM_XIANTIAN, Hexagram

XIANTIAN_TO_BITS = {v: k for k, v in TRIGRAM_XIANTIAN.items()}


def _brief(hexagram):
	return {"n": hexagram.n, "name": hexagram.name, "bits": f"{hexagram.n:06b}"}


@frappe.whitelist()
def get_lattice():
	"""8×8 網格：列=上卦（先天序 1–8）、欄=下卦（先天序 1–8）。"""
	# 64 卦結構為靜態展示資料（engine 常數），登入即可；勿檢查核心 Page doctype 權限（一般角色無此 doctype 讀權）
	if frappe.session.user == "Guest":
		frappe.throw(frappe._("請先登入"), frappe.PermissionError)
	rows = []
	for upper_x in range(1, 9):
		row = []
		for lower_x in range(1, 9):
			hexagram = Hexagram((XIANTIAN_TO_BITS[upper_x] << 3) | XIANTIAN_TO_BITS[lower_x])
			row.append({
				"n": hexagram.n,
				"name": hexagram.name,
				"upper": {"name": hexagram.upper.name, "symbol": hexagram.upper.symbol},
				"lower": {"name": hexagram.lower.name, "symbol": hexagram.lower.symbol},
			})
		rows.append(row)
	return {"rows": rows}


@frappe.whitelist()
def get_detail(n):
	# 64 卦結構為靜態展示資料（engine 常數），登入即可；勿檢查核心 Page doctype 權限（一般角色無此 doctype 讀權）
	if frappe.session.user == "Guest":
		frappe.throw(frappe._("請先登入"), frappe.PermissionError)
	hexagram = Hexagram(int(n))
	target_all = hexagram.transform(0b111111)
	neighbors = []
	for i in range(6):
		flipped = Hexagram(hexagram.n ^ (1 << i))
		neighbors.append({"n": flipped.n, "name": flipped.name, "line": i + 1})
	return {
		"n": hexagram.n,
		"name": hexagram.name,
		"bits": f"{hexagram.n:06b}",
		"upper": {"name": hexagram.upper.name, "symbol": hexagram.upper.symbol,
			"nature": hexagram.upper.nature, "xiantian": hexagram.upper.xiantian},
		"lower": {"name": hexagram.lower.name, "symbol": hexagram.lower.symbol,
			"nature": hexagram.lower.nature, "xiantian": hexagram.lower.xiantian},
		"sancai": hexagram.sancai,
		"lines": [hexagram.line(i) for i in range(1, 7)],
		"mutual": _brief(hexagram.mutual),
		"inverse": _brief(hexagram.inverse),
		"reverse": _brief(hexagram.reverse),
		"all_moving": _brief(target_all[0]),
		"neighbors": neighbors,
		"epistemic_note": "結構關係=T1（bit 運算）；卦名/象意=T3（詮釋層）",
	}
