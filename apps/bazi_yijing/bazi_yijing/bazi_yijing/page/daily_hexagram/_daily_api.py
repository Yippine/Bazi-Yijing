# Copyright (c) 2026, Yippine
# For license information, please see license.txt
"""daily-hexagram 每日卦決定律：以當日日期字串做確定性 hash → n（0–63），全站同卦。

反思框架文案（非運勢斷言）：卦象只是結構隱喻，提問用於引導自我覺察，不裁決吉凶。
"""

import hashlib

import frappe

from bazi_yijing.engine.hexagram import Hexagram

# 八卦意象詞（自然意象 → 反思用形容詞），供上卦/下卦拼裝一句話
TRIGRAM_IMAGE_WORD = {
	"乾": "剛健", "兌": "喜悅", "離": "光明", "震": "躍動",
	"巽": "滲入", "坎": "流動", "艮": "停駐", "坤": "承載",
}

# 通用反思提問模板池（輪替，不含吉凶斷言）
GENERIC_PROMPT_POOL = [
	"今天有沒有一件事，你其實已經知道答案，只是還沒承認？",
	"如果今天只能做一件對得起自己的事，會是什麼？",
	"這一卦的結構，跟你現在手上的某件事，有沒有相似的形狀？",
	"今天有什麼事，你握得太緊，也許可以鬆一點？",
	"有沒有什麼變化正在發生，而你選擇還沒去看？",
	"今天最想被誰理解？那個人知道嗎？",
	"這一刻，你在等待什麼，還是在迴避什麼？",
]


def _day_hash(date_str: str) -> int:
	digest = hashlib.md5(date_str.encode("utf-8")).hexdigest()
	return int(digest, 16)


def _structure_prompt(hexagram: "Hexagram") -> str:
	upper, lower = hexagram.upper, hexagram.lower
	upper_word = TRIGRAM_IMAGE_WORD[upper.name]
	lower_word = TRIGRAM_IMAGE_WORD[lower.name]
	return (
		f"上{upper.symbol}{upper.name}（{upper.nature}）下{lower.symbol}{lower.name}（{lower.nature}）"
		f"——今天有什麼事，表面{upper_word}，底下其實在{lower_word}？"
	)


def _generic_prompt(date_str: str) -> str:
	# 以年內第幾天輪替選取，避免同一句連續出現、也避免逐使用者客製造成套版感
	day_of_year = frappe.utils.getdate(date_str).timetuple().tm_yday
	return GENERIC_PROMPT_POOL[day_of_year % len(GENERIC_PROMPT_POOL)]


@frappe.whitelist()
def get_daily():
	"""回傳今日確定性卦象 + 反思提問（全站同一天同一卦，非個人化占卜）。"""
	if frappe.session.user == "Guest":
		frappe.throw(frappe._("請先登入"), frappe.PermissionError)

	date_str = frappe.utils.today()
	n = _day_hash(date_str) % 64
	hexagram = Hexagram(n)
	upper, lower = hexagram.upper, hexagram.lower

	return {
		"date": date_str,
		"n": hexagram.n,
		"bits": f"{hexagram.n:06b}",
		"name": hexagram.name,
		"upper": {
			"name": upper.name, "symbol": upper.symbol, "nature": upper.nature,
			"word": TRIGRAM_IMAGE_WORD[upper.name],
		},
		"lower": {
			"name": lower.name, "symbol": lower.symbol, "nature": lower.nature,
			"word": TRIGRAM_IMAGE_WORD[lower.name],
		},
		"sancai": hexagram.sancai,
		"reflection_prompts": [
			_structure_prompt(hexagram),
			_generic_prompt(date_str),
		],
	}
