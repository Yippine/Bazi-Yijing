app_name = "bazi_yijing"
app_title = "Bazi Yijing"
app_publisher = "Yippine"
app_description = "八字排盤與易經占卜 — 排盤計算器 + 結構化反思工具（結構真 ∧ 預測偽）"
app_email = "Olange.stone@gmail.com"
app_license = "MIT"
app_version = "0.0.1"

# 純 frappe：不依賴 erpnext/hrms（C2 chain 裁決；未來收費需求可 bench install-app erpnext 後裝）
required_apps = ["frappe"]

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
