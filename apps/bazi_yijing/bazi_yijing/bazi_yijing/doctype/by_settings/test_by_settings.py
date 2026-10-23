# Copyright (c) 2026, Yippine
"""BY Settings（Single）測試：預設值讀寫。"""

import frappe
from frappe.tests.utils import FrappeTestCase


class TestBYSettings(FrappeTestCase):
	def test_singleton_defaults(self):
		settings = frappe.get_single("BY Settings")
		settings.epistemic_label_level = "全顯示"
		settings.save(ignore_permissions=True)
		self.assertEqual(frappe.db.get_single_value("BY Settings", "epistemic_label_level"), "全顯示")
