# Copyright (c) 2026, Yippine
# For license information, please see license.txt
"""bazi-chart Page 端點（頁面級預設值；排盤 CRUD 在 _chart_api.py）。"""

import frappe


@frappe.whitelist()
def get_defaults():
	frappe.has_permission("BY Settings", throw=True)
	settings = frappe.get_single("BY Settings")
	return {
		"true_solar_default": settings.true_solar_default,
		"epistemic_label_level": settings.epistemic_label_level,
	}
