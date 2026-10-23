# Copyright (c) 2026, Yippine
"""BY Symbol Mapping 測試：一鍵多象意（欠定顯式建模）可共存。"""

import frappe
from frappe.tests.utils import FrappeTestCase


class TestBYSymbolMapping(FrappeTestCase):
	def test_one_key_many_meanings(self):
		docs = []
		for meaning in ("天、剛健", "父、君"):
			docs.append(frappe.get_doc({
				"doctype": "BY Symbol Mapping",
				"entity_type": "八卦",
				"mapping_key": "乾",
				"symbol_meaning": meaning,
				"epistemic_tier": "T3",
				"verdict": "Hold",
				"context_c3": 1,
			}).insert(ignore_permissions=True))

		names = frappe.get_all("BY Symbol Mapping", filters={"mapping_key": "乾"})
		self.assertGreaterEqual(len(names), 2)

		for d in docs:
			d.delete(ignore_permissions=True)
