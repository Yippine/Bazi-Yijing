# Copyright (c) 2026, Yippine
"""BY Divination Log 整合測試：乾(63) 初爻動 → 姤；錯卦=坤(0)、綜卦=乾(63)。"""

import json

import frappe
from frappe.tests.utils import FrappeTestCase


class TestBYDivinationLog(FrappeTestCase):
	def test_qian_first_line_moving(self):
		doc = frappe.get_doc({
			"doctype": "BY Divination Log",
			"question": "整合測試：乾卦初爻動",
			"cast_method": "數字",
			"original_hex": 63,
			"moving_mask": 1,
		}).insert(ignore_permissions=True)

		self.assertEqual(doc.resulting_hex, 62)  # 乾 XOR 1 = 天風姤
		self.assertEqual(doc.hamming, 1)
		self.assertEqual(doc.inverse_hex, 0)     # 錯卦：NOT 乾 = 坤
		self.assertEqual(doc.reverse_hex, 63)    # 綜卦：乾對稱自身
		self.assertEqual(doc.mutual_hex, 63)     # 互卦：乾之互仍乾

		derivation = json.loads(doc.derivation)
		self.assertIn("XOR", derivation["transform"][-1])

		doc.delete(ignore_permissions=True)

	def test_invalid_hex_rejected(self):
		with self.assertRaises(frappe.exceptions.ValidationError):
			frappe.get_doc({
				"doctype": "BY Divination Log",
				"question": "越界測試",
				"original_hex": 64,
			}).insert(ignore_permissions=True)
