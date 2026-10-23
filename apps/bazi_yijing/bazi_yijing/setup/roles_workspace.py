# Copyright (c) 2026, Yippine
# item 7：角色 + Workspace 冪等建立（frappe-permission-setup / frappe-workspace-customize）
# 冪等：可重複執行；bench execute bazi_yijing.setup.roles_workspace.ensure

import json

import frappe

ROLES = [
	{"role_name": "命理師", "desk_access": 1, "is_custom": 1},
	{"role_name": "占卜使用者", "desk_access": 1, "is_custom": 1},
]

WORKSPACE_TITLE = "Bazi Yijing"  # title READONLY（v16 路由律）；zh-TW label 由 Translation 層處理（item 8）

# 白名單律 S3：Bazi Yijing 唯一入口；原生 workspace 隱藏（隱 ≠ 刪，public=1 保路由）
NATIVE_HIDE = ["Welcome Workspace", "Website", "Build", "Integrations", "Users"]

PAGE_LINKS = [
	("八字排盤", "bazi-chart"),
	("易經起卦", "yijing-cast"),
	("六十四卦導航", "hexagram-lattice"),
	("五行生剋引擎", "wuxing-engine"),
]

DOCTYPE_LINKS = [
	("命盤", "BY Chart"),
	("占卦記錄", "BY Divination Log"),
	("象意映射", "BY Symbol Mapping"),
	("設定", "BY Settings"),
]


def _content():
	blocks = [
		{"id": "byhd1", "type": "header", "data": {"text": '<span class="h4"><b>排盤占卜</b></span>', "col": 12}},
		{"id": "bycd1", "type": "card", "data": {"card_name": "排盤占卜", "col": 4}},
		{"id": "byhd2", "type": "header", "data": {"text": '<span class="h4"><b>資料</b></span>', "col": 12}},
		{"id": "bycd2", "type": "card", "data": {"card_name": "資料", "col": 4}},
	]
	return json.dumps(blocks)


def ensure():
	# 1. 角色
	for r in ROLES:
		if not frappe.db.exists("Role", r["role_name"]):
			frappe.get_doc({"doctype": "Role", **r}).insert(ignore_permissions=True)
			print(f"Role created: {r['role_name']}")
		else:
			print(f"Role exists: {r['role_name']}")

	# 2. Workspace（存在則重建 links/content，維持冪等收斂）
	if frappe.db.exists("Workspace", WORKSPACE_TITLE):
		ws = frappe.get_doc("Workspace", WORKSPACE_TITLE)
		ws.links = []
	else:
		ws = frappe.get_doc({"doctype": "Workspace", "title": WORKSPACE_TITLE, "label": WORKSPACE_TITLE})
	ws.public = 1
	ws.is_hidden = 0
	ws.icon = "star"
	ws.sequence_id = 1.0
	ws.content = _content()
	ws.append("links", {"type": "Card Break", "label": "排盤占卜", "link_count": len(PAGE_LINKS)})
	for label, page in PAGE_LINKS:
		ws.append("links", {"type": "Link", "link_type": "Page", "link_to": page, "label": label})
	ws.append("links", {"type": "Card Break", "label": "資料", "link_count": len(DOCTYPE_LINKS)})
	for label, dt in DOCTYPE_LINKS:
		ws.append("links", {"type": "Link", "link_type": "DocType", "link_to": dt, "label": label})
	ws.save(ignore_permissions=True)
	print(f"Workspace ensured: {WORKSPACE_TITLE}")

	# 3. 原生 workspace 漸隱（fixture 首選；set_value 後由 export-fixtures 持久化）
	for name in NATIVE_HIDE:
		if frappe.db.exists("Workspace", name):
			frappe.db.set_value("Workspace", name, "is_hidden", 1)
			print(f"Workspace hidden: {name}")

	frappe.db.commit()
	frappe.clear_cache()
	print("ensure() done")
