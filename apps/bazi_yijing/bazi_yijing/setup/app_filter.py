"""
app_filter.py — 覆寫 frappe.apps.get_apps
非 System Manager 用戶在 /apps 頁只看到八字易經。
System Manager 全放行（鐵律：admin 不鎖死自己）。
仿 Frappe-MIS smart_management/setup/app_filter.py 模式。
"""

import frappe
from frappe.apps import get_apps as _original_get_apps

_ROLE_APP_WHITELIST = {
	"命理師": {"bazi_yijing"},
	"占卜使用者": {"bazi_yijing"},
}
_DEFAULT_ALLOWED = {"bazi_yijing"}


@frappe.whitelist(allow_guest=False)
def get_apps():
	"""Frappe /apps 頁面的 app 清單，依角色白名單過濾。"""
	roles = set(frappe.get_roles())

	if "System Manager" in roles:
		return _original_get_apps()

	allowed = set(_DEFAULT_ALLOWED)
	for role in roles:
		if role in _ROLE_APP_WHITELIST:
			allowed |= _ROLE_APP_WHITELIST[role]
	allowed.add("bazi_yijing")

	all_apps = _original_get_apps()
	return [a for a in all_apps if a.get("name") in allowed]
