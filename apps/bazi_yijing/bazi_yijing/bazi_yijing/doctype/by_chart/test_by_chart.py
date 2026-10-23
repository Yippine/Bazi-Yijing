# Copyright (c) 2026, Yippine
"""BY Chart 整合測試（thin adapter 對照 engine 直接輸出；向量 V1 = engine tests 已驗證）。"""

import json

import frappe
from frappe.tests.utils import FrappeTestCase


class TestBYChart(FrappeTestCase):
	def test_chart_computes_pillars_via_engine(self):
		doc = frappe.get_doc({
			"doctype": "BY Chart",
			"person_name": "測試向量 V1",
			"sex": "男",
			"birth_datetime": "1893-12-26 08:00:00",
			"tz_offset": 8,
			"true_solar": 0,
		}).insert(ignore_permissions=True)

		pillars = json.loads(doc.pillars)
		self.assertEqual(pillars["year"], "癸巳")
		self.assertEqual(pillars["month"], "甲子")
		self.assertEqual(pillars["day"], "丁酉")
		self.assertEqual(pillars["hour"], "甲辰")

		# 十神：日主丁 vs 年干癸 → 剋我+陰陽同 → 七殺
		ten_gods = json.loads(doc.ten_gods)
		self.assertEqual(ten_gods["年干癸"], "七殺")

		# DerivationChain 攜帶機制引用（SESE）
		chain = json.loads(doc.derivation_chain)
		self.assertTrue(any("C_5" in c for c in chain["ten_gods"]))

		# 大運非空且含 derivation
		cycles = json.loads(doc.luck_cycles)
		self.assertEqual(len(cycles), 8)
		self.assertTrue(cycles[0]["derivation"])

		doc.delete(ignore_permissions=True)
