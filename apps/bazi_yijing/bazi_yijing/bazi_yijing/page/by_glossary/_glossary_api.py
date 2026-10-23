# Copyright (c) 2026, Yippine
# For license information, please see license.txt
"""by-glossary 頁面私有 API：BY Glossary Card 分類/關鍵字查詢；Guest 擋。

同時供排盤/占卦頁行內 tooltip（get_term）呼叫，僅回唯讀投影，不暴露完整 doc。
"""

import frappe

CATEGORIES = ["基礎概念", "五行", "天干", "地支", "十神", "卦名"]

_FIELDS = ["name", "term", "category", "one_liner", "icon_hint"]


def _guard():
	if frappe.session.user == "Guest":
		frappe.throw(frappe._("請先登入"), frappe.PermissionError)


@frappe.whitelist()
def get_categories():
	_guard()
	return {"categories": CATEGORIES}


@frappe.whitelist()
def list_cards(category=None, keyword=None):
	_guard()
	filters = {}
	if category and category in CATEGORIES:
		filters["category"] = category
	or_filters = None
	if keyword:
		or_filters = [
			["term", "like", f"%{keyword}%"],
			["one_liner", "like", f"%{keyword}%"],
		]
	cards = frappe.get_list(
		"BY Glossary Card",
		filters=filters,
		or_filters=or_filters,
		fields=_FIELDS,
		order_by="category asc, term asc",
		limit_page_length=0,
	)
	return {"cards": cards}


@frappe.whitelist()
def get_term_card(term):
	"""行內 tooltip 專用：查無詞條回傳 None（前端靜默不綁定）。"""
	_guard()
	name = frappe.db.exists("BY Glossary Card", {"term": term})
	if not name:
		return None
	doc = frappe.get_doc("BY Glossary Card", name)
	return {
		"term": doc.term,
		"category": doc.category,
		"one_liner": doc.one_liner,
		"detail": doc.detail,
		"icon_hint": doc.icon_hint,
	}


@frappe.whitelist()
def get_detail(term):
	_guard()
	name = frappe.db.exists("BY Glossary Card", {"term": term})
	if not name:
		frappe.throw(frappe._("查無此詞條"), frappe.DoesNotExistError)
	doc = frappe.get_doc("BY Glossary Card", name)
	return {
		"term": doc.term,
		"category": doc.category,
		"one_liner": doc.one_liner,
		"detail": doc.detail,
		"icon_hint": doc.icon_hint,
		"related_terms": doc.related_terms,
		"source_note": doc.source_note,
	}
