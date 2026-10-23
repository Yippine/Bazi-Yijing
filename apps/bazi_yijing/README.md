# Bazi Yijing

八字排盤與易經占卜 Frappe custom app — 排盤計算器 + 結構化反思工具（結構真 ∧ 預測偽）。

- `bazi_yijing/engine/` — T1 純數學層：C_N(k) 生剋引擎、6-bit 卦變引擎、干支曆法（零 frappe import，`make test-engine`）
- `bazi_yijing/bazi_yijing/` — Frappe Module（DocType 前綴 `BY`、Desk Page 主力）
- 部署：repo 根目錄 `make dev-build && make dev-up && make create-site && make install-apps`（site: bazi-yijing.localhost:8089）
