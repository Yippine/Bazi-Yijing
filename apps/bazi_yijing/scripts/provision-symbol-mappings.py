#!/usr/bin/env python3
# item 7：BY Symbol Mapping 冪等 seed（frappe-data-provision 位置律：版本化腳本，down -v 可還原）
# 執行（容器內 sites/ 目錄）：python ../apps/bazi_yijing/scripts/provision-symbol-mappings.py
# 認識論分層 SSOT：八卦=T2/Hold、五行=T1/Hold、十神=T3/Weak（象意欠定顯式標注）

import os

import frappe

SITE = os.environ.get("SITE", "bazi-yijing.localhost")

# (entity_type, mapping_key, symbol_meaning, tier, verdict, c1, c2, c3, source_note)
MAPPINGS = [
	# 八卦 ×8 — T2（觀察/典籍取象）/ Hold；C1 同系統、C3 歷史驗證
	("八卦", "乾", "天：剛健、創始、父、首", "T2", "Hold", 1, 0, 1, "說卦傳"),
	("八卦", "兌", "澤：喜悅、口舌、少女、毀折", "T2", "Hold", 1, 0, 1, "說卦傳"),
	("八卦", "離", "火：光明、附麗、中女、目", "T2", "Hold", 1, 0, 1, "說卦傳"),
	("八卦", "震", "雷：動、奮起、長男、足", "T2", "Hold", 1, 0, 1, "說卦傳"),
	("八卦", "巽", "風：入、順遜、長女、股", "T2", "Hold", 1, 0, 1, "說卦傳"),
	("八卦", "坎", "水：險陷、流動、中男、耳", "T2", "Hold", 1, 0, 1, "說卦傳"),
	("八卦", "艮", "山：止、穩定、少男、手", "T2", "Hold", 1, 0, 1, "說卦傳"),
	("八卦", "坤", "地：柔順、承載、母、腹", "T2", "Hold", 1, 0, 1, "說卦傳"),
	# 五行 ×5 — 五相位模型（T1 結構 + T2 取象）/ Hold
	("五行", "木", "生發相位：循環之起、向外擴張（C_5 index 0）", "T1", "Hold", 1, 1, 1, "五相位模型（KC L0.5）"),
	("五行", "火", "極盛相位：能量頂點、光熱externalization（C_5 index 1）", "T1", "Hold", 1, 1, 1, "五相位模型（KC L0.5）"),
	("五行", "土", "轉化相位：樞紐承接、四時之季（C_5 index 2）", "T1", "Hold", 1, 1, 1, "五相位模型（KC L0.5）"),
	("五行", "金", "收斂相位：肅降凝結、由張轉斂（C_5 index 3）", "T1", "Hold", 1, 1, 1, "五相位模型（KC L0.5）"),
	("五行", "水", "蓄積相位：潛藏歸根、待機再生（C_5 index 4）", "T1", "Hold", 1, 1, 1, "五相位模型（KC L0.5）"),
	# 十神 ×10 — T3（系統建構 + 詮釋跳躍）/ Weak：象意欠定，僅供定向參考
	("十神", "比肩", "同我同性：自我、同儕、競爭", "T3", "Weak", 1, 0, 1, "子平法；欠定標注"),
	("十神", "劫財", "同我異性：分奪、合作、破耗", "T3", "Weak", 1, 0, 1, "子平法；欠定標注"),
	("十神", "食神", "我生同性：才藝、口福、溫和輸出", "T3", "Weak", 1, 0, 1, "子平法；欠定標注"),
	("十神", "傷官", "我生異性：鋒芒、叛逆、創造輸出", "T3", "Weak", 1, 0, 1, "子平法；欠定標注"),
	("十神", "偏財", "我剋異性：流動之財、機遇、慷慨", "T3", "Weak", 1, 0, 1, "子平法；欠定標注"),
	("十神", "正財", "我剋同性：穩定之財、勤儉、妻星", "T3", "Weak", 1, 0, 1, "子平法；欠定標注"),
	("十神", "七殺", "剋我異性：壓力、魄力、威權", "T3", "Weak", 1, 0, 1, "子平法；欠定標注"),
	("十神", "正官", "剋我同性：規範、職位、自律", "T3", "Weak", 1, 0, 1, "子平法；欠定標注"),
	("十神", "偏印", "生我異性：偏門之學、孤獨、直覺", "T3", "Weak", 1, 0, 1, "子平法；欠定標注"),
	("十神", "正印", "生我同性：庇蔭、學問、母星", "T3", "Weak", 1, 0, 1, "子平法；欠定標注"),
]


def run():
	frappe.init(site=SITE, sites_path=".")
	frappe.connect()
	created, skipped = 0, 0
	for entity_type, key, meaning, tier, verdict, c1, c2, c3, source in MAPPINGS:
		if frappe.db.exists("BY Symbol Mapping", {"entity_type": entity_type, "mapping_key": key}):
			skipped += 1
			continue
		frappe.get_doc(
			{
				"doctype": "BY Symbol Mapping",
				"entity_type": entity_type,
				"mapping_key": key,
				"symbol_meaning": meaning,
				"epistemic_tier": tier,
				"verdict": verdict,
				"context_c1": c1,
				"context_c2": c2,
				"context_c3": c3,
				"source_note": source,
			}
		).insert(ignore_permissions=True)
		created += 1
	frappe.db.commit()
	print(f"BY Symbol Mapping seed：created={created} skipped={skipped} total={len(MAPPINGS)}")
	frappe.destroy()


if __name__ == "__main__":
	run()
