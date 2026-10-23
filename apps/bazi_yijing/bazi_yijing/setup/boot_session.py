"""
boot_session.py — 品牌化三層防禦之動態層（仿 Frappe-MIS boot_session 模式精簡版）

Layer D：過濾 bootinfo.app_data（desk 頂部 App 切換器）
Layer E：Desktop Icon 白名單過濾（「應用」popup 卡片）+ 核心 is_permitted 漏刪 guard
Layer B：Workspace public 雙向同步（白名單升回 1、非白名單降 0）

鐵律：
- System Manager 放行（admin 不鎖死自己），且負責把管理的 Workspace public 還原
- Guest 跳過
- Bazi Yijing 恆在白名單
- 禁改 tabWorkspace.title/name（v16 路由 bug，item 7/10 教訓）
"""

import frappe

# 原生 Frappe Framework 的 popup 子項（turn 007 使用者實見清單）
_FRAPPE_FRAMEWORK_ICONS = {
	"Automation", "Build", "Data", "Email", "Integrations",
	"Printing", "System", "Users", "Website",
}

_WS_WHITELIST = {"Bazi Yijing"}
_ICON_WHITELIST = {"Bazi Yijing"}
_MANAGED_WS = {"Bazi Yijing", "Welcome Workspace", "Website", "Build", "Integrations", "Users"}

_ICON_FIELDS = [
	"name", "label", "app", "icon_type", "parent_icon", "link_to",
	"link_type", "link", "icon", "icon_image", "bg_color", "hidden",
	"idx", "logo_url", "standard", "restrict_removal",
]


def set_login_redirect(login_manager):
	"""on_session_creation hook — 登入成功後直落品牌 workspace。

	注意：這是 Frappe 標準登入導向（response["home_page"]，僅登入當下觸發一次），
	不是 hooks.home_page 屬性（item 7 無限重導向事故的成因），不會參與後續路由。
	"""
	user = frappe.session.user
	if user == "Guest":
		return
	if frappe.db.get_value("User", user, "user_type") == "System User":
		frappe.local.response["home_page"] = "/app/bazi-yijing"


def boot_session(bootinfo):
	"""Frappe boot_session hook — 每次登入時執行。"""
	user = frappe.session.user
	if user == "Guest":
		return

	roles = set(frappe.get_roles(user))

	if "System Manager" in roles:
		# 還原自家 workspace 可見性（防其他角色的 Layer B 降級殘留鎖死 admin 視野）
		changed = 0
		if frappe.db.get_value("Workspace", "Bazi Yijing", "public") == 0:
			frappe.db.set_value("Workspace", "Bazi Yijing", "public", 1, update_modified=False)
			changed += 1
		if changed:
			frappe.db.commit()
		return  # SM 全放行，不做任何過濾

	# ── Layer D：App 切換器只留 bazi_yijing ─────────────────────────────
	if hasattr(bootinfo, "app_data") and bootinfo.app_data:
		bootinfo.app_data = [
			a for a in bootinfo.app_data if a.get("app_name") == "bazi_yijing"
		]

	# ── Layer E：Desktop Icon 白名單 + guard 補回 ───────────────────────
	if not hasattr(bootinfo, "desktop_icons"):
		bootinfo.desktop_icons = []
	bootinfo.desktop_icons = [
		d for d in (bootinfo.desktop_icons or [])
		if d.get("name") in _ICON_WHITELIST
	]
	existing_names = {d.get("name") for d in bootinfo.desktop_icons}
	for icon_name in _ICON_WHITELIST:
		if icon_name in existing_names:
			continue
		icon_doc = frappe.db.get_value("Desktop Icon", icon_name, _ICON_FIELDS, as_dict=True)
		if icon_doc and not icon_doc.get("hidden"):
			bootinfo.desktop_icons.append(icon_doc)

	# ── Layer B：Workspace public 雙向同步 ──────────────────────────────
	changed = 0
	for ws_name in _WS_WHITELIST:
		if frappe.db.get_value("Workspace", ws_name, "public") == 0:
			frappe.db.set_value("Workspace", ws_name, "public", 1, update_modified=False)
			changed += 1

	public_workspaces = frappe.db.get_all(
		"Workspace",
		filters={"public": 1, "name": ["not in", list(_WS_WHITELIST)]},
		fields=["name"],
	)
	for ws in public_workspaces:
		frappe.db.set_value("Workspace", ws["name"], "public", 0, update_modified=False)
		changed += 1

	if changed:
		frappe.db.commit()
