# Copyright (c) 2026, Yippine
# For license information, please see license.txt
"""yijing-cast 頁面私有 API：起卦（隨機屬 I/O 層，非 engine）→ BY Divination Log → 結構 + 象意 + 反思引導。

認識論紅線（A1）：輸出恆為結構化反思引導，非吉凶斷言；象意附 tier/verdict 標籤（BY Symbol Mapping）。
"""

import json
import secrets

import frappe
from frappe.utils import cint

from bazi_yijing.engine.hexagram import Hexagram

# 先天數 → 三爻卦 bits（engine.TRIGRAM_XIANTIAN 之逆映射；左=下爻定案）
XIANTIAN_TO_BITS = {1: 7, 2: 3, 3: 5, 4: 1, 5: 6, 6: 2, 7: 4, 8: 0}

# 蓍草大衍之數簡化機率（/16）：6 老陰 1、7 少陽 5、8 少陰 7、9 老陽 3
YARROW_WEIGHTS = [(6, 1), (7, 5), (8, 7), (9, 3)]


def _line_value_coin():
	"""金錢卦一爻：三枚銅錢，字=2 背=3，和 ∈ {6,7,8,9}。"""
	coins = [2 + secrets.randbelow(2) for _ in range(3)]
	return sum(coins), f"三錢 {coins} → {sum(coins)}"


def _line_value_yarrow():
	"""蓍草一爻：大衍之數簡化抽樣（機率 1/5/7/3 之 16 分）。"""
	roll = secrets.randbelow(16)
	acc = 0
	for value, weight in YARROW_WEIGHTS:
		acc += weight
		if roll < acc:
			return value, f"大衍抽樣 roll={roll}/16 → {value}"
	return 8, "fallback"


def _cast_random(method):
	"""六爻逐擲：回傳 (original_hex, moving_mask, derivation)。6/8=陰、7/9=陽；6/9=動爻。"""
	line_fn = _line_value_coin if method == "金錢" else _line_value_yarrow
	original, moving, derivation = 0, 0, []
	for i in range(6):
		value, note = line_fn()
		if value in (7, 9):
			original |= 1 << i
		if value in (6, 9):
			moving |= 1 << i
		kind = {6: "老陰（動）", 7: "少陽", 8: "少陰", 9: "老陽（動）"}[value]
		derivation.append(f"第{i + 1}爻：{note} = {kind}")
	return original, moving, derivation


def _cast_number(cast_input):
	"""數字起卦（梅花體例）：n1→上卦、n2→下卦（mod 8，0 作 8）、Σ→動爻（mod 6，0 作 6）。"""
	try:
		nums = [int(x) for x in str(cast_input).replace("，", ",").split(",") if x.strip()]
	except ValueError:
		frappe.throw("數字起卦格式：n1,n2[,n3]")
	if len(nums) < 2:
		frappe.throw("數字起卦至少需兩個數字（n1,n2[,n3]）")
	upper_x = nums[0] % 8 or 8
	lower_x = nums[1] % 8 or 8
	line = sum(nums) % 6 or 6
	original = (XIANTIAN_TO_BITS[upper_x] << 3) | XIANTIAN_TO_BITS[lower_x]
	moving = 1 << (line - 1)
	derivation = [
		f"上卦：{nums[0]} mod 8 = {upper_x}（先天數）",
		f"下卦：{nums[1]} mod 8 = {lower_x}（先天數）",
		f"動爻：Σ{nums} mod 6 = {line}",
	]
	return original, moving, derivation


def _hex_info(hexagram):
	return {
		"n": hexagram.n,
		"name": hexagram.name,
		"bits": f"{hexagram.n:06b}",
		"upper": {"name": hexagram.upper.name, "symbol": hexagram.upper.symbol, "nature": hexagram.upper.nature},
		"lower": {"name": hexagram.lower.name, "symbol": hexagram.lower.symbol, "nature": hexagram.lower.nature},
	}


def _symbols_for(names):
	"""BY Symbol Mapping 取象意（含 tier/verdict 標籤；欠定顯式建模）。"""
	if not names:
		return []
	return frappe.get_all(
		"BY Symbol Mapping",
		filters={"entity_type": ("in", ["卦", "八卦"]), "mapping_key": ("in", names)},
		fields=["mapping_key", "symbol_meaning", "epistemic_tier", "verdict",
			"context_c1", "context_c2", "context_c3", "source_note"],
	)


# 依動爻位置的開放式反思提問模板（禁止任何吉凶斷言字眼）
_LINE_PROMPTS = {
	1: "初爻動——事情才剛開始，你的起步方式是什麼？",
	2: "二爻動——你在這件事裡扮演的角色、與身邊人的配合方式是什麼？",
	3: "三爻動——正處在轉折的尷尬地帶，你猶豫或卡住的地方是什麼？",
	4: "四爻動——你正靠近一個核心或關鍵人物，你打算怎麼靠近？",
	5: "五爻動——你正站在能主導方向的位置，你想往哪裡帶？",
	6: "上爻動——事情走到了盡頭或極致，接下來你想怎麼收尾或轉向？",
}


def _reflection_prompts(original, target, hamming, moving_mask):
	"""結構化反思引導（依卦象結構生成 2–3 個開放式提問；規則模板，非吉凶斷言）。"""
	prompts = [
		f"本卦「{original.name}」的上下卦是{original.upper.nature}與{original.lower.nature}——"
		f"你的處境中，哪一部分像「{original.upper.nature}」在上、哪一部分像「{original.lower.nature}」在下？",
	]
	if hamming:
		moving_positions = [i + 1 for i in range(6) if moving_mask & (1 << i)]
		for position in moving_positions[:1]:
			prompts.append(_LINE_PROMPTS[position])
		prompts.append(
			f"這次共有 {hamming} 個爻在動，狀態正轉向「{target.name}」——"
			f"若把動爻視為你可以主動改變的變數，它們對應現實中的哪些決定？"
		)
	else:
		prompts.append("這一卦穩定不動——目前的局面你最想維持什麼？")
		prompts.append(
			"寫下你在讀到卦名時第一個聯想到的具體事件——注意：這個選擇是你做的（欠定映射），它反映你的注意力焦點。"
		)
	return prompts


@frappe.whitelist()
def cast(question, cast_method=None, cast_input=None):
	frappe.has_permission("BY Divination Log", ptype="create", throw=True)
	method = cast_method or frappe.get_single("BY Settings").default_cast_method or "金錢"

	if method == "數字":
		original_n, moving, cast_derivation = _cast_number(cast_input)
	else:
		original_n, moving, cast_derivation = _cast_random(method)

	doc = frappe.new_doc("BY Divination Log")
	doc.question = question
	doc.cast_method = method
	doc.cast_input = str(cast_input or "")
	doc.original_hex = original_n
	doc.moving_mask = moving
	doc.insert()

	original = Hexagram(original_n)
	target = Hexagram(doc.resulting_hex)
	names = list({original.name, target.name, original.upper.name, original.lower.name})

	return {
		"name": doc.name,
		"question": doc.question,
		"cast_method": method,
		"cast_derivation": cast_derivation,
		"original": _hex_info(original),
		"resulting": _hex_info(target),
		"mutual": _hex_info(Hexagram(doc.mutual_hex)),
		"inverse": _hex_info(Hexagram(doc.inverse_hex)),
		"reverse": _hex_info(Hexagram(doc.reverse_hex)),
		"moving_mask": moving,
		"hamming": doc.hamming,
		"derivation": json.loads(doc.derivation),
		"symbols": _symbols_for(names),
		"reflection_prompts": _reflection_prompts(original, target, doc.hamming, moving),
	}


@frappe.whitelist()
def save_reflection(name, reflection):
	frappe.has_permission("BY Divination Log", ptype="write", throw=True)
	doc = frappe.get_doc("BY Divination Log", name)
	doc.reflection = reflection
	doc.save()
	return {"name": doc.name}


@frappe.whitelist()
def list_logs(limit=20):
	frappe.has_permission("BY Divination Log", ptype="read", throw=True)
	return frappe.get_list(
		"BY Divination Log",
		fields=["name", "question", "cast_method", "original_hex", "resulting_hex", "creation"],
		order_by="creation desc",
		limit_page_length=cint(limit) or 20,
	)
