# Copyright (c) 2026, Yippine
# For license information, please see license.txt
"""wuxing-engine 頁面私有 API：C_N(k) 循環圖資料（全部由 engine.cycle 供給，JS 僅繪圖）。"""

import frappe

from bazi_yijing.engine.cycle import WUXING, get_cycles, is_hamiltonian_for_all_k, relation

YINYANG = ["陰", "陽"]


def _labels(n):
	if n == 5:
		return WUXING
	if n == 2:
		return YINYANG
	return [str(i) for i in range(n)]


@frappe.whitelist()
def get_graph(n=5, k=0):
	n, k = int(n), int(k)
	if not 2 <= n <= 12:
		frappe.throw("N 須在 2–12")
	labels = _labels(n)
	cycles = get_cycles(n, k)
	edges = []
	for a in range(n):
		b = (a + k + 1) % n
		edges.append({"a": a, "b": b, "citation": relation(a, b, n)["citation"]})
	prime = is_hamiltonian_for_all_k(n)
	return {
		"n": n,
		"k": k,
		"labels": labels,
		"cycles": cycles,
		"edges": edges,
		"cycle_count": len(cycles),
		"is_prime": prime,
		"mechanisms": n // 2,
		"note": (
			f"C_{n}(skip-{k})：gcd({n},{k + 1}) = {len(cycles)} 個圈"
			+ ("（單一哈密頓圈 ✓）" if len(cycles) == 1 else "（拆環 ✗）")
		),
		"epistemic_note": "拆環定律=T1；五行占斷語意（生/剋雙極載體）唯 N=5 成立——"
		"⌊N/2⌋=2 的唯一質數（N∈{4,5} 中 4 非質數）",
	}
