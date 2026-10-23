"""
Layer C — Workspace Sidebar 批次中文化（bazi_yijing / 純 frappe 部署）

目標：
  tabWorkspace Sidebar Item.label（Vue {{ item.label }} 直接渲染，無 __()，
  CSV / tabTranslation 皆無效，僅能直改 DB）

【重要】tabWorkspace.title 不可修改：
  Frappe v16 workspace URL 路由以 title 生成 href，改中文會 404。
  工作區顯示名稱走 zh-TW.csv 的 __() 機制（Build/Integrations 等已在 corpus）。

使用方式（Makefile i18n target 已整合）：
  make sidebar-zh

注意：禁止用 bench mariadb 執行 UPDATE（WSL2 charset bug 會亂碼）。
"""

import frappe  # pyright: ignore[reportMissingImports]

SITE = "bazi-yijing.localhost"

# === Link 項目標籤（2026-07-03 DB 全量掃描所得之原生 frappe 英文殘留全集）===
LINK_MAP = {
    # Build
    "Client Script": "客戶端腳本",
    "Server Script": "伺服器腳本",
    "Custom Field": "自訂欄位",
    "Customize Form": "自訂表單",
    "DocType": "文件類型",
    "Dashboard": "儀表板",
    "Page": "頁面",
    "Report": "報表",
    "Workspace": "工作區",
    "Workflow": "工作流",
    "Module Def": "模組定義",
    "Property Setter": "屬性設定器",
    # Users
    "User": "使用者",
    "Role": "角色",
    "User Permission": "使用者權限",
    "Permission Manager": "權限管理器",
    "Permission Inspector": "權限檢查器",
    "Permission Log": "權限日誌",
    "Activity Log": "活動日誌",
    "Access Log": "存取日誌",
    "Home": "首頁",
    # Website
    "Web Form": "網頁表單",
    "Web Page": "網頁",
    "Website Theme": "網站主題",
    "Website Script": "網站腳本",
    "Portal Settings": "入口網站設定",
    "Settings": "設定",
    # Integrations
    "Webhook": "Webhook",
    "OAuth Client": "OAuth 客戶端",
    "OAuth Provider": "OAuth 提供者",
    "Connected App": "已連接應用",
    "Social Login Key": "社群登入金鑰",
    "LDAP Settings": "LDAP 設定",
    "Google Settings": "Google 設定",
    "Google Contacts": "Google 通訊錄",
    "Google Calender": "Google 日曆",
    "Push Notification": "推播通知",
    # Email
    "Email Account": "電子郵件帳號",
    "Email Domain": "電子郵件網域",
    "Email Template": "電子郵件範本",
    "Email Queue": "郵件佇列",
    "Communication": "通訊記錄",
    "Unhandled Email": "未處理郵件",
    # System
    "Error Log": "錯誤日誌",
    "Patch Log": "修補日誌",
    "View Log": "檢視日誌",
    "Scheduled Job Type": "排程工作類型",
    "Scheduled Job Log": "排程工作日誌",
    "Scheduler Event": "排程器事件",
    "RQ Job": "RQ 工作",
    "RQ Worker": "RQ 工作者",
    "API Request Log": "API 請求日誌",
    "Health Report": "健康報告",
    "Recorder": "效能記錄器",
    "System Console": "系統主控台",
    "Notification": "通知",
    "Notification Settings": "通知設定",
    "Log Settings": "日誌設定",
    # Data
    "Data Import": "資料匯入",
    "Data Export": "資料匯出",
    "Bulk Update": "批次更新",
    "Backups": "備份",
    "Deleted Document": "已刪除文件",
    # Automation
    "Assignment Rule": "指派規則",
    "Auto Repeat": "自動重複",
    "Auto Email Report": "自動郵件報表",
    "Milestone": "里程碑",
    "Reminder": "提醒",
    # Printing
    "Print Format": "列印格式",
    "Print Format Builder": "列印格式建立器",
    "Print Settings": "列印設定",
    "Print Heading": "列印標題",
}

# === Section Break 分區標題 ===
SECTION_MAP = {
    "Customization": "客製化",
    "Customize": "個人化",
    "Permissions": "權限設定",
    "Audits": "稽核",
    "Authentication": "驗證設定",
    "Google": "Google 整合",
    "Notifications": "通知",
    "Background Job": "背景工作",
    "Logs": "系統日誌",
    "Tools": "工具",
    "Settings": "設定",
}


def translate_links():
    updated = 0
    for en, zh in LINK_MAP.items():
        rows = frappe.db.get_all(
            "Workspace Sidebar Item",
            filters={"label": en, "type": "Link"},
            fields=["name"],
        )
        for row in rows:
            frappe.db.set_value(
                "Workspace Sidebar Item", row.name, "label", zh, update_modified=False
            )
            updated += 1
    return updated


def translate_sections():
    updated = 0
    for en, zh in SECTION_MAP.items():
        rows = frappe.db.get_all(
            "Workspace Sidebar Item",
            filters={"label": en, "type": "Section Break"},
            fields=["name"],
        )
        for row in rows:
            frappe.db.set_value(
                "Workspace Sidebar Item", row.name, "label", zh, update_modified=False
            )
            updated += 1
    return updated


if __name__ == "__main__":
    # cwd 必須是 sites/（Makefile sidebar-zh 已 cd）：frappe.init 以 cwd 解析 site path
    frappe.init(site=SITE)
    frappe.connect()

    sec_count = translate_sections()
    link_count = translate_links()
    frappe.db.commit()

    print(f"[sidebar_zh_tw] 分區標題：{sec_count} 筆 / Link 標籤：{link_count} 筆 → 完成")
