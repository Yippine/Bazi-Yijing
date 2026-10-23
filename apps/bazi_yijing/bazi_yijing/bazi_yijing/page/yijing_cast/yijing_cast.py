# Copyright (c) 2026, Yippine
# For license information, please see license.txt
"""yijing-cast Page 端點（頁面級預設值；起卦/取象 API 在 _cast_api.py）。"""

import frappe


@frappe.whitelist()
def get_defaults():
	frappe.has_permission("BY Settings", throw=True)
	settings = frappe.get_single("BY Settings")
	return {
		"default_cast_method": settings.default_cast_method,
		"epistemic_label_level": settings.epistemic_label_level,
	}
