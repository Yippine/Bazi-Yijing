# Copyright (c) 2026, Yippine
# For license information, please see license.txt
"""bazi-chart 頁面私有 API：BY Chart 預覽 / 建立 / 讀取（thin adapter，演算恆在 engine + controller）。"""

import json

import frappe
from frappe.utils import cint, flt


def _set_inputs(doc, person_name, sex, birth_datetime, tz_offset, true_solar, longitude):
	doc.person_name = person_name
	doc.sex = sex
	doc.birth_datetime = birth_datetime
	doc.tz_offset = flt(tz_offset) if tz_offset not in (None, "") else 8
	doc.true_solar = cint(true_solar)
	doc.longitude = flt(longitude) if longitude not in (None, "") else None


def _payload(doc):
	return {
		"name": doc.name,
		"person_name": doc.person_name,
		"sex": doc.sex,
		"birth_datetime": str(doc.birth_datetime),
		"pillars": json.loads(doc.pillars),
		"hidden_stems": json.loads(doc.hidden_stems),
		"ten_gods": json.loads(doc.ten_gods),
		"wuxing_distribution": json.loads(doc.wuxing_distribution),
		"luck_cycles": json.loads(doc.luck_cycles),
		"derivation_chain": json.loads(doc.derivation_chain),
	}


@frappe.whitelist()
def preview_chart(person_name, sex, birth_datetime, tz_offset=8, true_solar=0, longitude=None):
	"""不落庫預覽：new_doc + validate（controller 呼叫 engine 計算）。"""
	frappe.has_permission("BY Chart", ptype="create", throw=True)
	doc = frappe.new_doc("BY Chart")
	_set_inputs(doc, person_name, sex, birth_datetime, tz_offset, true_solar, longitude)
	doc.run_method("validate")
	return _payload(doc)


@frappe.whitelist()
def create_chart(person_name, sex, birth_datetime, tz_offset=8, true_solar=0, longitude=None):
	frappe.has_permission("BY Chart", ptype="create", throw=True)
	doc = frappe.new_doc("BY Chart")
	_set_inputs(doc, person_name, sex, birth_datetime, tz_offset, true_solar, longitude)
	doc.insert()
	return _payload(doc)


@frappe.whitelist()
def get_chart(name):
	frappe.has_permission("BY Chart", ptype="read", throw=True)
	return _payload(frappe.get_doc("BY Chart", name))


@frappe.whitelist()
def list_charts(limit=20):
	frappe.has_permission("BY Chart", ptype="read", throw=True)
	return frappe.get_list(
		"BY Chart",
		fields=["name", "person_name", "sex", "birth_datetime"],
		order_by="creation desc",
		limit_page_length=cint(limit) or 20,
	)
