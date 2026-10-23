# Copyright (c) 2026, Yippine
# For license information, please see license.txt
"""bazi-chart 頁面私有 API：BY Chart 預覽 / 建立 / 讀取（thin adapter，演算恆在 engine + controller）。"""

import json

import frappe
from frappe.utils import cint, flt, get_datetime, now_datetime

from bazi_yijing.bazi_yijing.page.bazi_chart._humanize import build_topic_cards, summary_card


def _set_inputs(doc, person_name, sex, birth_datetime, tz_offset, true_solar, longitude):
	doc.person_name = person_name
	doc.sex = sex
	doc.birth_datetime = birth_datetime
	doc.tz_offset = flt(tz_offset) if tz_offset not in (None, "") else 8
	doc.true_solar = cint(true_solar)
	doc.longitude = flt(longitude) if longitude not in (None, "") else None


def _age_years(birth_datetime):
	try:
		delta = now_datetime() - get_datetime(birth_datetime)
		return max(delta.days / 365.25, 0)
	except Exception:
		return 0


def _payload(doc):
	pillars = json.loads(doc.pillars)
	ten_gods = json.loads(doc.ten_gods)
	wuxing_distribution = json.loads(doc.wuxing_distribution)
	luck_cycles = json.loads(doc.luck_cycles)
	derivation_chain = json.loads(doc.derivation_chain)
	day_stem = pillars["day"][0]
	age = _age_years(doc.birth_datetime)

	return {
		"name": doc.name,
		"person_name": doc.person_name,
		"sex": doc.sex,
		"birth_datetime": str(doc.birth_datetime),
		"pillars": pillars,
		"hidden_stems": json.loads(doc.hidden_stems),
		"ten_gods": ten_gods,
		"wuxing_distribution": wuxing_distribution,
		"luck_cycles": luck_cycles,
		"derivation_chain": derivation_chain,
		"age": round(age, 1),
		"summary_card": summary_card(day_stem, doc.person_name, str(doc.birth_datetime)),
		"topic_cards": build_topic_cards(
			day_stem,
			wuxing_distribution,
			ten_gods,
			derivation_chain.get("ten_gods", []),
			luck_cycles,
			age,
		),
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
	doc = frappe.get_doc("BY Chart", name)
	frappe.has_permission(doc=doc, ptype="read", throw=True)
	return _payload(doc)


@frappe.whitelist()
def list_charts(limit=20):
	frappe.has_permission("BY Chart", ptype="read", throw=True)
	return frappe.get_list(
		"BY Chart",
		fields=["name", "person_name", "sex", "birth_datetime"],
		order_by="creation desc",
		limit_page_length=cint(limit) or 20,
	)
