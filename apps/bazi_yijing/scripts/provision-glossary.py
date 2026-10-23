#!/usr/bin/env python3
# item 12（P2a）：BY Glossary Card 冪等 seed（frappe-data-provision 位置律：版本化腳本）
# 執行（容器內 sites/ 目錄）：python ../apps/bazi_yijing/scripts/provision-glossary.py
# 涵蓋：五行×5、十天干×10、十二地支×12、十神×10、六十四卦×64、基礎概念×10 ≈ 110 張
# 文案原則：一句白話+生活比喻、溫和中性、禁吉凶斷言。冪等：term 存在則 update。

import os

import frappe

SITE = os.environ.get("SITE", "bazi-yijing.localhost")


def _build_cards():
	from bazi_yijing.bazi_yijing.page.bazi_chart._humanize import STEM_ELEMENT, STEM_METAPHOR
	from bazi_yijing.engine.hexagram import TRIGRAM_NATURE, TRIGRAM_XIANTIAN, Hexagram

	cards = []

	# --- 基礎概念 ×10 ---
	cards += [
		("陰陽", "基礎概念", "萬事萬物都有一體兩面，陰陽是描述這種對照關係的基本語彙",
			"就像白天與黑夜、動與靜——陰陽不是對立分裂，而是互相依存、互相轉化的兩端。", "", ""),
		("五行", "基礎概念", "木火土金水，是傳統用來描述變化階段與相互關係的一套模型",
			"可以想成一年四季的循環：木是萌芽、火是旺盛、土是轉換、金是收斂、水是蓄藏，週而復始。", "", ""),
		("天干", "基礎概念", "十個符號（甲乙丙丁戊己庚辛壬癸），用來紀年紀日，各自對應五行屬性",
			"就像一組編號系統，每十年一輪，古人用它來標記時間與描述人的特質傾向。", "", ""),
		("地支", "基礎概念", "十二個符號（子丑寅卯…），對應十二生肖與時辰，也用來紀年紀月紀日紀時",
			"就像時鐘的十二個刻度，每個地支還藏著幾個天干（藏干），資訊比表面豐富。", "", ""),
		("四柱", "基礎概念", "出生的年、月、日、時各配一組干支，合稱四柱，是八字排盤的骨架",
			"四柱就像四張時間快照，疊在一起就構成一張命盤的基礎座標。", "", ""),
		("日主", "基礎概念", "四柱中「日柱」的天干，代表命盤裡的「自己」，是八字解讀的核心參照點",
			"其他所有干支的關係，都是相對於日主而言——像是站在自己的位置去看周遭的環境。", "", ""),
		("十神", "基礎概念", "以日主為基準，描述其他干支與日主之間關係的十種類型（如正官、食神等）",
			"可以理解為「日主與其他元素的互動角色」，用來描述人際傾向、行為模式等面向。", "", ""),
		("大運", "基礎概念", "人生依固定週期推進的「運程階段」，每一階段配一組干支，反映階段性主題",
			"就像人生的分章節——大運不是命運判決，而是提示「這個階段適合關注什麼」。", "", ""),
		("卦", "基礎概念", "由六條爻（陰爻或陽爻）由下而上組成的符號，六十四卦是易經的基本符號系統",
			"每一卦都像一個情境縮影，用六條線的組合去描摹一種處境的樣態。", "", ""),
		("爻", "基礎概念", "組成卦的最小單位，分陽爻（一整條）與陰爻（斷成兩段），一卦有六爻",
			"爻由下往上數，代表事情從起始到終局的六個階段；若某爻「動」，代表這個階段正在變化。", "", ""),
	]

	# --- 五行 ×5 ---
	_WUXING_ONE_LINER = {
		"木": "生發相位：像春天的枝芽，向外生長、講求方向與突破",
		"火": "極盛相位：像夏天的驕陽，能量外放、熱情直接",
		"土": "轉化相位：像四季之間的樞紐，承接與轉換，講求穩定",
		"金": "收斂相位：像秋天的肅殺，收斂凝結、講求原則與效率",
		"水": "蓄積相位：像冬天的潛藏，蓄勢待發、講求彈性與應變",
	}
	_WUXING_DETAIL = {
		"木": "五行相生序中木生火，象徵事物剛開始生長、還在向外擴張的階段。",
		"火": "五行相生序中火生土，象徵能量到達頂點、向外釋放光與熱的階段。",
		"土": "五行相生序中土生金，象徵四時轉換之際承上啟下的樞紐階段。",
		"金": "五行相生序中金生水，象徵由張轉斂、開始收攏聚合的階段。",
		"水": "五行相生序中水生木，象徵潛藏蓄積、準備下一輪生發的階段。",
	}
	for w in ["木", "火", "土", "金", "水"]:
		cards.append((w, "五行", _WUXING_ONE_LINER[w], _WUXING_DETAIL[w], "", "陰陽,天干,地支"))

	# --- 十天干 ×10（改寫自 P1 _humanize.py 的 STEM_METAPHOR） ---
	for stem, metaphor in STEM_METAPHOR.items():
		element = STEM_ELEMENT.get(stem, "")
		one_liner = f"天干之一，五行屬{element}——{metaphor.split('——')[0]}"
		detail = f"{stem}{element}，{metaphor}。天干共十個，兩兩一組對應五行，用來描述特質傾向而非吉凶判定。"
		cards.append((stem, "天干", one_liner, detail, "", f"天干,{element}"))

	# --- 十二地支 ×12 ---
	_BRANCH_ZODIAC = {
		"子": "鼠", "丑": "牛", "寅": "虎", "卯": "兔", "辰": "龍", "巳": "蛇",
		"午": "馬", "未": "羊", "申": "猴", "酉": "雞", "戌": "狗", "亥": "豬",
	}
	_BRANCH_HOUR = {
		"子": "23–1時", "丑": "1–3時", "寅": "3–5時", "卯": "5–7時", "辰": "7–9時", "巳": "9–11時",
		"午": "11–13時", "未": "13–15時", "申": "15–17時", "酉": "17–19時", "戌": "19–21時", "亥": "21–23時",
	}
	from bazi_yijing.engine.cycle import BRANCH_ELEMENT
	for branch in ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]:
		element = BRANCH_ELEMENT.get(branch, "")
		zodiac = _BRANCH_ZODIAC[branch]
		hour = _BRANCH_HOUR[branch]
		one_liner = f"地支之一，生肖屬{zodiac}、五行屬{element}，對應時辰{hour}"
		detail = f"{branch}（{zodiac}），五行屬{element}，古代時辰{hour}。地支除了本身五行外，內部還藏有其他天干（藏干），資訊比表面更豐富。"
		cards.append((branch, "地支", one_liner, detail, "", f"地支,{element}"))

	# --- 十神 ×10 ---
	_TEN_GOD_ONE_LINER = {
		"比肩": "同我同性：重視平等，習慣靠自己解決問題",
		"劫財": "同我異性：重情重義、樂於分享，也在意公平",
		"食神": "我生同性：喜歡用溫和、帶點創作性的方式表達自己",
		"傷官": "我生異性：有話直說，欣賞與眾不同的表現方式",
		"偏財": "我剋異性：對機會敏銳，人際手腕靈活",
		"正財": "我剋同性：務實顧家，重視穩定的付出與回報",
		"七殺": "剋我異性：行動力強，敢於面對挑戰與壓力",
		"正官": "剋我同性：重視規則與承諾",
		"偏印": "生我異性：喜歡獨立思考，對小眾領域有興趣",
		"正印": "生我同性：重視被理解與被照顧，也樂於照顧他人",
	}
	for god, one_liner in _TEN_GOD_ONE_LINER.items():
		detail = f"十神是以日主為基準推導出的關係分類，「{god}」描述的是一種傾向性的互動模式，非吉凶判定，僅供定向參考。"
		cards.append((god, "十神", one_liner, detail, "", "十神,日主"))

	# --- 六十四卦 ×64 ---
	for n in range(64):
		hexagram = Hexagram(n)
		upper_nature = TRIGRAM_NATURE[hexagram.upper.n]
		lower_nature = TRIGRAM_NATURE[hexagram.lower.n]
		one_liner = f"上卦{hexagram.upper.name}（{upper_nature}）下卦{hexagram.lower.name}（{lower_nature}）——{upper_nature}與{lower_nature}兩象相疊的組合"
		detail = (
			f"{hexagram.name}，先天序：上卦{hexagram.upper.name}（第{TRIGRAM_XIANTIAN[hexagram.upper.n]}）、"
			f"下卦{hexagram.lower.name}（第{TRIGRAM_XIANTIAN[hexagram.lower.n]}）。六十四卦以六爻（0/1）窮盡 2⁶=64 種組合，"
			f"是結構完備的分類系統，卦名與象意屬詮釋層，供定向參考而非吉凶斷言。"
		)
		cards.append((hexagram.name, "卦名", one_liner, detail, str(n), ""))

	return cards


def run():
	frappe.init(site=SITE, sites_path=".")
	frappe.connect()
	cards = _build_cards()
	created, updated = 0, 0
	for term, category, one_liner, detail, icon_hint, related in cards:
		payload = {
			"category": category,
			"one_liner": one_liner,
			"detail": detail,
			"icon_hint": icon_hint,
			"related_terms": related,
			"source_note": "provision-glossary.py",
		}
		existing = frappe.db.exists("BY Glossary Card", {"term": term})
		if existing:
			doc = frappe.get_doc("BY Glossary Card", existing)
			doc.update(payload)
			doc.save(ignore_permissions=True)
			updated += 1
		else:
			doc = frappe.get_doc({"doctype": "BY Glossary Card", "term": term, **payload})
			doc.insert(ignore_permissions=True)
			created += 1
	frappe.db.commit()
	print(f"BY Glossary Card seed：created={created} updated={updated} total={len(cards)}")
	frappe.destroy()


if __name__ == "__main__":
	run()
