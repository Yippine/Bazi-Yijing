#!/usr/bin/env python3
# item 7 驗證：if_owner 隔離（占卜使用者 A 看不到 B 的 BY Chart）。冪等。
# 執行（容器內 sites/）：python ../apps/bazi_yijing/scripts/verify-if-owner.py

import os

import frappe

SITE = os.environ.get("SITE", "bazi-yijing.localhost")
USERS = ["test-a@bazi-yijing.dev", "test-b@bazi-yijing.dev"]


def ensure_user(email):
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": email.split("@")[0],
				"send_welcome_email": 0,
				"roles": [{"role": "占卜使用者"}],
			}
		).insert(ignore_permissions=True)
	user = frappe.get_doc("User", email)
	if "占卜使用者" not in [r.role for r in user.roles]:
		user.append("roles", {"role": "占卜使用者"})
		user.save(ignore_permissions=True)
	return user


def run():
	frappe.init(site=SITE, sites_path=".")
	frappe.connect()
	a, b = USERS
	for u in USERS:
		ensure_user(u)
	frappe.db.commit()

	# A 建一筆命盤（模擬 owner=A）
	frappe.set_user(a)
	if not frappe.db.exists("BY Chart", {"person_name": "IfOwnerProbe", "owner": a}):
		frappe.get_doc(
			{
				"doctype": "BY Chart",
				"person_name": "IfOwnerProbe",
				"sex": "男",
				"birth_datetime": "1990-05-15 10:30:00",
			}
		).insert()
		frappe.db.commit()

	a_visible = len(frappe.get_list("BY Chart", filters={"person_name": "IfOwnerProbe"}))
	frappe.set_user(b)
	b_visible = len(frappe.get_list("BY Chart", filters={"person_name": "IfOwnerProbe"}))
	frappe.set_user("Administrator")
	admin_visible = len(frappe.get_list("BY Chart", filters={"person_name": "IfOwnerProbe"}))

	ok = a_visible >= 1 and b_visible == 0 and admin_visible >= 1
	print(f"if_owner 驗證：A sees={a_visible}（期望≥1） B sees={b_visible}（期望0） Admin sees={admin_visible}（期望≥1） → {'PASS' if ok else 'FAIL'}")
	frappe.destroy()
	raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
	run()
