# Copyright (c) 2026, Yippine
# For license information, please see license.txt
"""bazi-chart 白話轉譯層（P1 核心閱讀體驗）。

規則模板拼裝：日主比喻 / 個性傾向（日主五行×最旺五行 2 層模板）/
十神互動白話 / 大運階段白話。禁吉凶斷言，語氣溫和正向。
純函式、零 frappe 依賴，供 _chart_api.py 呼叫組裝回應。
"""

from __future__ import annotations

import re

# --- ① 日主比喻（十天干白話） ---
STEM_METAPHOR = {
	"甲": "像一棵向上生長的大樹——正直、有主幹，習慣朝一個方向穩穩前進",
	"乙": "像藤蔓花草——柔韌、懂得繞行，遇到阻礙也能找到路",
	"丙": "像太陽——外放、照亮別人，情緒和熱情都藏不住",
	"丁": "像燭火燈光——溫暖細膩，照顧近旁的人與細節",
	"戊": "像高山厚土——穩重可靠，是別人願意依靠的存在",
	"己": "像田園沃土——包容滋養，默默把事情做成",
	"庚": "像礦石鋼鐵——原則分明，該斷則斷，不拖泥帶水",
	"辛": "像珠玉細金——講究細緻，重視品質與分寸",
	"壬": "像江河大海——見多識廣，思路開闊、能容納各種可能",
	"癸": "像雨露細流——細膩敏感，善於在無聲處滋潤他人",
}

# --- ② 個性傾向：日主五行（基底）× 最旺五行（修飾）兩層模板 ---
_PERSONALITY_TITLE = {
	"木": "你重視方向感，喜歡穩健成長",
	"火": "你熱情直接，樂於表達自己",
	"土": "你踏實可靠，重視承諾與穩定",
	"金": "你原則分明，做事講求效率",
	"水": "你思路靈活，善於隨機應變",
}
_PERSONALITY_BASE = {
	"木": "喜歡生長與突破，重視方向感與長期累積",
	"火": "熱情外放，樂於表達與帶動氣氛",
	"土": "重視穩定與承諾，做事講求踏實",
	"金": "重視原則與效率，做事俐落分明",
	"水": "思路靈活，善於變通與察言觀色",
}
_PERSONALITY_MODIFIER = {
	"木": "行動上會多帶一點往外擴展、想嘗試新方向的推力",
	"火": "情緒與表達會更外顯、更容易熱起來",
	"土": "整體性格會被拉往更穩定、更保守的一端",
	"金": "做事風格會更講求秩序、條理與效率",
	"水": "應變與彈性會被放大，適應環境的能力更強",
}

# --- ③ 十神互動白話（10 條，溫和描述傾向，非斷言） ---
TEN_GOD_TRAIT = {
	"比肩": "在關係中重視平等，習慣靠自己解決問題",
	"劫財": "重情重義、樂於分享，同時也在意公平",
	"食神": "喜歡用溫和、帶點創作性的方式表達自己",
	"傷官": "有話直說，欣賞與眾不同的表現方式",
	"偏財": "對機會很敏銳，人際手腕靈活",
	"正財": "務實顧家，重視穩定的付出與回報",
	"七殺": "行動力強，敢於面對挑戰與壓力",
	"正官": "在關係中重視規則與承諾",
	"偏印": "喜歡獨立思考，對特別、小眾的領域有興趣",
	"正印": "重視被理解與被照顧，也樂於照顧他人",
}

# --- ④ 大運階段白話（依五行主題） ---
_STAGE_THEME = {
	"木": "成長與開展，適合嘗試還沒踏出的新方向",
	"火": "表達與人際能見度，適合多讓別人看見你的努力",
	"土": "累積與穩固，適合把手上的事情紮實做完",
	"金": "整理與斷捨離，適合重新檢視哪些該留、哪些該放",
	"水": "學習與調整，適合放慢腳步、重新蒐集資訊再出發",
}
_STAGE_QUESTION = {
	"木": "最近有沒有一件想嘗試、但還沒踏出第一步的事？",
	"火": "最近有沒有想被更多人看見、卻還沒說出口的想法？",
	"土": "手上正在累積的事，值不值得再多投入一點時間？",
	"金": "有沒有一件事，其實可以放手、不用再勉強自己？",
	"水": "最近的步調是不是有點快，需要停下來重新盤點？",
}

STEM_ELEMENT = {
	"甲": "木", "乙": "木",
	"丙": "火", "丁": "火",
	"戊": "土", "己": "土",
	"庚": "金", "辛": "金",
	"壬": "水", "癸": "水",
}


def day_master_summary(day_stem: str) -> str:
	"""① 一句話摘要：「你的日主是{干}{五行}——{比喻}」。"""
	element = STEM_ELEMENT.get(day_stem, "")
	metaphor = STEM_METAPHOR.get(day_stem, "")
	return f"你的日主是{day_stem}{element}——{metaphor}。"


def personality_theme(day_stem: str, wuxing_distribution: dict) -> dict:
	"""「個性傾向」主題卡：日主五行（基底）× 最旺五行（修飾）。"""
	day_element = STEM_ELEMENT.get(day_stem, "木")
	dominant_element = max(wuxing_distribution, key=lambda w: wuxing_distribution[w]) if wuxing_distribution else day_element

	title = _PERSONALITY_TITLE.get(day_element, "")
	base = _PERSONALITY_BASE.get(day_element, "")
	if dominant_element == day_element:
		body = f"你的日主五行是{day_element}，{base}。命盤中{day_element}氣本身也最旺，性格傾向會更純粹、更集中在這個基調上。"
	else:
		modifier = _PERSONALITY_MODIFIER.get(dominant_element, "")
		body = f"你的日主五行是{day_element}，{base}；不過命盤中{dominant_element}氣最旺，{modifier}。兩股力量會互相調和，形成你的性格底色。"

	return {
		"title": title,
		"body": body,
		"derivation": [
			f"日主五行 = {day_stem} → {day_element}（T1 天干五行對照）",
			f"最旺五行 = 五行分布計數最大者 = {dominant_element}（T1 統計事實）",
			"個性傾向敘述為 T3 傳統詮釋模板拼裝，非吉凶斷言",
		],
		"tier": "T3",
	}


def social_theme(ten_gods: dict, derivation_citations: list) -> dict:
	"""「你和他人的互動」主題卡：十神頻次最高者 → 白話模板。"""
	counts: dict[str, int] = {}
	for god in ten_gods.values():
		if god:
			counts[god] = counts.get(god, 0) + 1

	if not counts:
		return {
			"title": "命盤中十神分布尚不明顯",
			"body": "目前排出的四柱裡沒有偵測到明確的十神組合，暫時無法生成互動傾向摘要。",
			"derivation": [],
			"tier": "T3",
		}

	top_god = max(counts, key=lambda g: counts[g])
	trait = TEN_GOD_TRAIT.get(top_god, "")
	title = f"你和他人互動時，{trait}"
	body = (
		f"命盤中「{top_god}」出現最多次（{counts[top_god]} 處），這是傳統十神系統裡對應人際傾向的其中一種說法：{trait}。"
		"這只是傾向性的描述，實際互動方式仍會受成長環境與當下情境影響。"
	)

	related = [c for c in (derivation_citations or []) if str(c).startswith(top_god)]
	return {
		"title": title,
		"body": body,
		"derivation": [f"十神統計：{g}={n}" for g, n in sorted(counts.items(), key=lambda kv: -kv[1])] + related,
		"tier": "T3",
	}


def _current_stage(luck_cycles: list, age: float) -> dict | None:
	if not luck_cycles:
		return None
	sorted_cycles = sorted(luck_cycles, key=lambda c: c.get("start_age", 0))
	current = sorted_cycles[0]
	for cycle in sorted_cycles:
		if cycle.get("start_age", 0) <= age:
			current = cycle
		else:
			break
	return current


def recent_theme(luck_cycles: list, age: float) -> dict:
	"""「近期值得留意」主題卡：依年齡落在哪個大運柱 → 白話主題 + 反思提問。"""
	stage = _current_stage(luck_cycles, age)
	if not stage:
		return {
			"title": "尚未有可對應的大運資料",
			"body": "目前命盤未計算出大運區間，無法生成近期階段摘要。",
			"derivation": [],
			"tier": "T3",
		}

	pillar = stage.get("pillar", "")
	stem = pillar[0] if pillar else ""
	element = STEM_ELEMENT.get(stem, "木")
	theme = _STAGE_THEME.get(element, "")
	question = _STAGE_QUESTION.get(element, "")

	title = f"你目前走到「{pillar}」階段"
	body = f"這個階段的主題偏向{theme}。值得留意的反思問題：{question}"

	return {
		"title": title,
		"body": body,
		"derivation": [
			f"目前年齡 ≈ {round(age, 1)} 歲 → 對應大運起運年齡 {stage.get('start_age')} 歲的區間",
			f"大運柱 = {pillar} → 天干 {stem} → 五行 {element}（T1 對照）",
			*[str(x) for x in (stage.get("derivation") or [])],
		],
		"tier": "T3",
	}


def build_topic_cards(day_stem: str, wuxing_distribution: dict, ten_gods: dict, derivation_citations: list, luck_cycles: list, age: float) -> list:
	"""組裝三張白話主題卡。"""
	return [
		personality_theme(day_stem, wuxing_distribution),
		social_theme(ten_gods, derivation_citations),
		recent_theme(luck_cycles, age),
	]


def summary_card(day_stem: str, person_name: str | None, birth_datetime: str) -> dict:
	"""① 一句話摘要卡內容。"""
	headline = day_master_summary(day_stem)
	subline_name = person_name if person_name and person_name != "未命名" else "此命盤"
	subline = f"{subline_name}｜生辰：{birth_datetime}"
	return {"headline": headline, "subline": subline}


_ILLEGAL_TAG_RE = re.compile(r"<[^>]+>")


def strip_html(text: str) -> str:
	"""保守清洗：主題卡文案皆為內部模板拼裝，但仍防呆去除意外標籤。"""
	return _ILLEGAL_TAG_RE.sub("", text or "")
