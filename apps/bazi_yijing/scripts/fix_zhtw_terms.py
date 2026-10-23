#!/usr/bin/env python3
"""Frappe zh-TW fix: OpenCC s2twp + TERM_MAP + zh.po + zh_TW.po backfill + pangu spacing.

Five-layer correction:
  1. Apply TERM_MAP to existing zh-TW.csv entries
  2. Backfill from zh_TW.po (official traditional .po, TERM_MAP only)
  3. Backfill from zh.po (simplified) using OpenCC s2twp + TERM_MAP
  4. zh_TW.po entries take priority over zh.po for same key
  5. Pangu spacing: add one space between half-width (ASCII) and full-width (CJK) characters
"""
import csv
import os
import re
import sys

BENCH = "/home/frappe/frappe-bench"

APP_CONFIGS = [
    {
        "name": "frappe",
        "zh_po": f"{BENCH}/apps/frappe/frappe/locale/zh.po",
        "zhtw_po": f"{BENCH}/apps/frappe/frappe/locale/zh_TW.po",
        "zhtw_csv": f"{BENCH}/apps/frappe/frappe/translations/zh-TW.csv",
    },
]

# OpenCC covers most s→tw conversions; TERM_MAP handles semantic/register differences
TERM_MAP = {
    # --- ordering matters: longer phrases before their substrings ---
    # Party 系列誤譯修正（OpenCC 誤判為政黨義）
    "黨的科目幣種": "交易對象科目幣種",
    "黨的類型是強制性": "交易對象類型為必填",
    "黨的型別": "交易對象類型",
    "黨的類型": "交易對象類型",
    "黨平衡": "交易對象餘額",
    "黨詳細": "交易對象明細",
    # UI 動詞修正
    "構建": "建立",
    # 繁簡字形修正（賬→帳）
    "開賬與關賬": "開帳與結帳",
    "開賬": "開帳",
    "關賬": "關帳",
    "賬齡": "帳齡",
    "賬款": "帳款",
    "賬戶": "帳戶",
    "臺賬": "分類帳",
    "賬": "帳",
    # 其他
    "設置項": "設定項",
    "設置": "設定",
    "數據庫": "資料庫",
    "數據": "資料",
    "界面": "介面",
    "郵箱": "信箱",
    "應用程序": "應用程式",
    "退出系統": "登出",
    "質量": "品質",
    "信息": "資訊",
    "模塊": "模組",
    "打印格式": "列印格式",
    "打印": "列印",
    "后台作業": "後台作業",
    "后台": "後台",
    "后端": "後端",
    "帳戶": "帳戶",
    "用戶": "使用者",
    "圖表": "圖表",
    "文件": "文件",
    # --- new entries ---
    "許可權": "權限",
    "添加": "加入",
    "補丁日誌": "修補程式日誌",
    "補丁": "修補程式",
    "系統控制檯": "系統控制台",
    "谷歌日曆": "Google 日曆",
    "谷歌聯絡人": "Google 聯絡人",
    "谷歌雲端硬碟": "Google 雲端硬碟",
    "谷歌表格": "Google 試算表",
    "領英": "LinkedIn",
    "YouTube的": "YouTube",
    "後臺任務": "背景作業",
    "後台任務": "背景作業",
    "推送通知": "推播通知",
    # --- batch 2 ---
    "創建": "建立",
    "新建": "建立",
    "社交": "社群",
    "登陸": "登入",
    "密鑰": "金鑰",
    "最新修訂了": "最近修改了",
    "本單據": "本文件",
    "此單據": "此文件",
    "該單據": "該文件",
    "單據型別": "文件類型",
    "單據": "文件",
    "基本的": "基本",
    "門戶網站": "入口網站",
    "門戶": "入口網站",
    "禁用": "停用",
    "工作臺": "工作台",
    # --- 後臺（臺 U+81FA）→ 後台（台 U+53F0）---
    "後臺工作程序總數": "後台工作程序總數",
    "後臺作業佇列": "後台作業佇列",
    "後臺作業檢查": "後台作業檢查",
    "後臺工作程序": "後台工作程序",
    "後臺列印": "後台列印",
    "後臺匯出": "後台匯出",
    "後臺佇列": "後台佇列",
    "後臺": "後台",
    # --- 佇列狀態 → 工作佇列狀態 ---
    "佇列狀態": "工作佇列狀態",
}

try:
    import opencc as _opencc
    _converter = _opencc.OpenCC("s2twp")

    def _opencc_convert(text: str) -> str:
        return _converter.convert(text)

    HAS_OPENCC = True
    print("[fix_zhtw] OpenCC s2twp available")
except ImportError:
    HAS_OPENCC = False
    print("[fix_zhtw] OpenCC not available — TERM_MAP only (run: pip install opencc-python-reimplemented)")

    def _opencc_convert(text: str) -> str:
        return text


def apply_term_map(text: str) -> str:
    for src, dst in TERM_MAP.items():
        text = text.replace(src, dst)
    return text


def convert(text: str) -> str:
    return apply_term_map(_opencc_convert(text))


_CJK = re.compile(
    r"[⺀-⻿⼀-⿟぀-ゟ゠-ヿ"
    r"㄀-ㄯ㈀-㋿㐀-䶿一-鿿"
    r"豈-﫿︰-﹏]"
)
_ASCII_AN = re.compile(r"[A-Za-z0-9]")
_CJK_C = r"[一-鿿㐀-䶿⺀-⻿]"
_CJK_CTX = (r"[一-鿿㐀-䶿⺀-⻿"
            r"＀-￯　-〿]")


def pangu_spacing(text: str) -> str:
    if not _CJK.search(text):
        return text
    if not _ASCII_AN.search(text):
        return text
    text = re.sub(r"([A-Za-z0-9])([⺀-⻿⼀-⿟぀-ゟ゠-ヿ"
                  r"㄀-ㄯ㈀-㋿㐀-䶿一-鿿豈-﫿︰-﹏])",
                  r"\1 \2", text)
    text = re.sub(r"([⺀-⻿⼀-⿟぀-ゟ゠-ヿ"
                  r"㄀-ㄯ㈀-㋿㐀-䶿一-鿿豈-﫿︰-﹏])"
                  r"([A-Za-z0-9])", r"\1 \2", text)
    return text


def fix_halfwidth_punct(text: str) -> str:
    if not re.search(r"[一-鿿]", text):
        return text
    text = re.sub(rf"({_CJK_CTX})\(", r"\1（", text)
    text = re.sub(rf"\(({_CJK_C})", r"（\1", text)
    text = re.sub(rf"({_CJK_CTX})\)", r"\1）", text)
    text = re.sub(rf"\)({_CJK_C})", r"）\1", text)
    text = re.sub(rf"({_CJK_CTX})!", r"\1！", text)
    text = re.sub(rf"({_CJK_CTX})\?", r"\1？", text)
    text = re.sub(rf"({_CJK_C})-({_CJK_C})", r"\1－\2", text)
    text = re.sub(rf"({_CJK_C})/({_CJK_C})", r"\1／\2", text)
    text = re.sub(r"（([^（）]*)\)", r"（\1）", text)
    text = re.sub(r"\(([^（）]*)）", r"（\1）", text)
    return text


def parse_po(po_path: str) -> dict:
    if not os.path.exists(po_path):
        print(f"  [warn] .po not found: {po_path}")
        return {}
    with open(po_path, encoding="utf-8") as f:
        content = f.read()

    def extract_str(raw: str) -> str:
        parts = re.findall(r'"((?:[^"\\]|\\.)*)"', raw)
        joined = "".join(parts)
        return joined.replace("\\n", "\n").replace('\\"', '"').replace("\\t", "\t").replace("\\\\", "\\")

    entries = {}
    pattern = re.compile(
        r'msgid\s+((?:"[^"\\]*(?:\\.[^"\\]*)*"\s*)+)'
        r'msgstr\s+((?:"[^"\\]*(?:\\.[^"\\]*)*"\s*)+)',
        re.MULTILINE,
    )
    for m in pattern.finditer(content):
        msgid = extract_str(m.group(1))
        msgstr = extract_str(m.group(2))
        if msgid and msgstr:
            entries[msgid] = msgstr
    return entries


def read_csv(path: str) -> dict:
    entries = {}
    if not os.path.exists(path):
        return entries
    with open(path, encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) >= 2 and row[0].strip():
                entries[row[0]] = row[1]
    return entries


def write_csv(path: str, entries: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        for source, translation in sorted(entries.items()):
            writer.writerow([source, translation])


def fix_app(config: dict) -> None:
    name = config["name"]
    zhtw_csv = config["zhtw_csv"]
    zh_po = config["zh_po"]
    zhtw_po = config.get("zhtw_po", "")

    print(f"\n[{name}]")

    existing = read_csv(zhtw_csv)
    zh_entries = parse_po(zh_po)
    zhtw_entries = parse_po(zhtw_po) if zhtw_po else {}

    fixed = {k: apply_term_map(v) for k, v in existing.items()}

    added_tw = 0
    for msgid, msgstr in zhtw_entries.items():
        if msgid not in fixed:
            fixed[msgid] = apply_term_map(msgstr)
            added_tw += 1
        elif msgid in existing:
            fixed[msgid] = apply_term_map(fixed[msgid])

    added_zh = 0
    for msgid, msgstr in zh_entries.items():
        if msgid not in fixed:
            fixed[msgid] = convert(msgstr)
            added_zh += 1

    fixed = {k: fix_halfwidth_punct(pangu_spacing(v)) for k, v in fixed.items()}

    write_csv(zhtw_csv, fixed)
    print(f"  existing={len(existing)}  +zh_TW.po={added_tw}  +zh.po={added_zh}  total={len(fixed)}")
    print(f"  → {zhtw_csv}")


if __name__ == "__main__":
    for config in APP_CONFIGS:
        fix_app(config)
    print("\n[fix_zhtw] Done.")
