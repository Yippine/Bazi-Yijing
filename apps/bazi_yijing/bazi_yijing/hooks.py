app_name = "bazi_yijing"
app_title = "Bazi Yijing"
app_publisher = "Yippine"
app_description = "八字排盤與易經占卜 — 排盤計算器 + 結構化反思工具（結構真 ∧ 預測偽）"
app_email = "Olange.stone@gmail.com"
app_license = "MIT"
app_version = "0.0.1"

# 純 frappe：不依賴 erpnext/hrms（C2 chain 裁決；未來收費需求可 bench install-app erpnext 後裝）
required_apps = ["frappe"]

# ── 品牌化（item12 P0-B，設計 5.1）────────────────────────────────────────
# 鐵律：不設 home_page（item 7 無限重導向事故）；登入導流只走 app_home + workspace sequence
app_home = "/desk/bazi-yijing"
app_logo_url = "/assets/bazi_yijing/images/by-logo.svg"

app_include_css = ["/assets/bazi_yijing/css/by_brand.css"]
app_include_js = ["/assets/bazi_yijing/js/by_style_utils.js"]

boot_session = "bazi_yijing.setup.boot_session.boot_session"
# 登入後導向（Frappe 標準 on_session_creation → response["home_page"]，非 home_page 屬性）
on_session_creation = "bazi_yijing.setup.boot_session.set_login_redirect"

add_to_apps_screen = [
	{
		"name": "bazi_yijing",
		"logo": "/assets/bazi_yijing/images/by-logo.svg",
		"title": "八字易經",
		"route": "/desk/bazi-yijing",
	}
]

# App 切換器三層防禦之靜態層：/apps 頁清單過濾（動態層見 boot_session Layer D/E/B）
override_whitelisted_methods = {
	"frappe.apps.get_apps": "bazi_yijing.setup.app_filter.get_apps",
}

# Fixtures 白名單律（frappe-fixture-export L5：filters 必帶，防匯出他 app 資料）
fixtures = [
	{"dt": "Role", "filters": [["name", "in", ["命理師", "占卜使用者"]]]},
	{"dt": "Custom DocPerm", "filters": [["parent", "like", "BY %"]]},
	{
		"dt": "Workspace",
		"filters": [
			["name", "in", ["Bazi Yijing", "Welcome Workspace", "Website", "Build", "Integrations", "Users"]]
		],
	},
	{"dt": "BY Settings"},
	{"dt": "Translation", "filters": [["language", "=", "zh-TW"]]},
]

# Document Events（客製化掛點，初始為空）
# doc_events = {}

# Scheduled Tasks（排程任務，初始為空）
# scheduler_events = {}
