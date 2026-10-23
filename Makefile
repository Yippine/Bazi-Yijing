SITE     ?= bazi-yijing.localhost
ADMIN_PW ?= admin123
DB_PW    ?= admin123
IMAGE    := frappe-bazi-yijing-dev

COMPOSE_CMD := docker compose \
	-p frappe_bazi_yijing \
	-f docker/compose.yaml \
	-f docker/compose.dev.yaml \
	--env-file docker/.env.dev

.PHONY: dev-build dev-up dev-down create-site install-apps setup-i18n sidebar-zh i18n export-i18n migrate restart-backend logs list-apps provision test-engine

## 第一步：打包本地 Docker image（首次或有 Dockerfile/依賴異動時執行）
## 純 frappe：apps-build.json = []，不預裝 erpnext/hrms
dev-build:
	docker build \
		--progress=plain \
		--build-arg APPS_JSON_BASE64=$(shell tr -d '\r' < docker/apps-build.json | base64 -w 0) \
		-t $(IMAGE):latest \
		.

## 第二步：啟動所有服務
dev-up:
	$(COMPOSE_CMD) up -d

## 停止所有服務
dev-down:
	$(COMPOSE_CMD) down

## 第三步：建立 Frappe site（首次執行）
create-site:
	$(COMPOSE_CMD) exec backend \
		bench new-site $(SITE) \
		--mariadb-root-password $(DB_PW) \
		--admin-password $(ADMIN_PW) \
		--no-mariadb-socket

## 第四步：安裝本專案自訂 app（純 frappe，無官方 core apps）
install-apps:
	$(COMPOSE_CMD) exec backend bench --site $(SITE) install-app bazi_yijing

## Layer C：Workspace Sidebar 批次中文化（腳本由 i18n item 提供）
sidebar-zh:
	$(COMPOSE_CMD) exec backend mkdir -p /home/frappe/frappe-bench/sites/$(SITE)/logs
	$(COMPOSE_CMD) exec backend bash -lc \
		'source /home/frappe/frappe-bench/env/bin/activate && cd /home/frappe/frappe-bench/sites && python ../apps/bazi_yijing/scripts/sidebar_zh_tw.py'

## 套用繁體中文翻譯（完整套用：CSV + .mo stub + Redis DEL + Sidebar DB）
i18n: setup-i18n sidebar-zh
	$(COMPOSE_CMD) exec redis-cache redis-cli KEYS "*trans*" | xargs -r $(COMPOSE_CMD) exec -T redis-cache redis-cli DEL
	$(COMPOSE_CMD) exec redis-cache redis-cli KEYS "*lang*" | xargs -r $(COMPOSE_CMD) exec -T redis-cache redis-cli DEL

## 套用繁體中文翻譯（setup_i18n.sh，腳本由 i18n item 提供）
setup-i18n:
	$(COMPOSE_CMD) exec backend bash -lc 'SITE=$(SITE) bash /home/frappe/frappe-bench/apps/bazi_yijing/scripts/setup_i18n.sh'

## 匯出 Translation fixture（DB layer → fixtures/translation.json）
export-i18n:
	$(COMPOSE_CMD) exec backend bench --site $(SITE) export-fixtures --app bazi_yijing

## 修改 Python 程式碼後重啟 backend（讓變更生效）
restart-backend:
	$(COMPOSE_CMD) restart backend queue-short queue-long scheduler frontend

## 查看即時 log
logs:
	$(COMPOSE_CMD) logs -f

## 執行資料庫 migration（修改 DocType schema 後執行）
migrate:
	$(COMPOSE_CMD) exec backend bench --site $(SITE) migrate

## 檢查 app 安裝狀態
list-apps:
	$(COMPOSE_CMD) exec backend bench --site $(SITE) list-apps

## 一鍵還原 seed 資料（64 卦基礎資料 + 象意映射初始集；腳本由 provision item 提供）
provision:
	$(COMPOSE_CMD) exec backend mkdir -p /home/frappe/frappe-bench/sites/$(SITE)/logs
	$(COMPOSE_CMD) exec backend bash -lc \
		'source /home/frappe/frappe-bench/env/bin/activate && cd /home/frappe/frappe-bench/sites && \
		 echo "=== [1/1] 卦象 + 象意基礎資料 ===" && \
		 python ../apps/bazi_yijing/scripts/provision-symbol-mappings.py && \
		 echo "" && echo "✅  make provision 完成"'

## T1 引擎層單元測試（純 Python，無 bench 依賴 — 測試雙軌之快路徑，C4 chain 裁決）
test-engine:
	cd apps/bazi_yijing && python3 -m pytest bazi_yijing/engine/tests/ -v
