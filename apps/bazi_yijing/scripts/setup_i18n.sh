#!/bin/bash
# Frappe zh-TW i18n setup — idempotent, safe to re-run after bench update.
# 純 frappe 部署（無 erpnext/hrms）：無 merge_zh_tw 步驟（該 Easy Win 僅適用 erpnext zh_tw.csv）。
#
# Usage (from host via Makefile):
#   make setup-i18n
# or directly:
#   docker exec frappe_bazi_yijing-backend-1 bash /home/frappe/frappe-bench/apps/bazi_yijing/scripts/setup_i18n.sh
set -euo pipefail

BENCH="/home/frappe/frappe-bench"
SITE="${SITE:-bazi-yijing.localhost}"
SCRIPTS="$BENCH/apps/bazi_yijing/scripts"

echo "========================================"
echo " Frappe zh-TW i18n Setup (bazi_yijing)"
echo " Site: $SITE"
echo "========================================"

# Install OpenCC (pure-Python, no native deps)
if ! python3 -c "import opencc" 2>/dev/null; then
    echo ""
    echo "[setup] Installing opencc-python-reimplemented..."
    pip install --quiet opencc-python-reimplemented
fi

# Step 1: OpenCC s2twp + TERM_MAP + zh.po/zh_TW.po backfill（frappe only）
echo ""
echo "[Step 1] Applying fix_zhtw_terms.py..."
python3 "$SCRIPTS/fix_zhtw_terms.py"

# Step 2: Replace zh_TW .mo files with empty stubs so gettext doesn't fall back
# to zh (simplified Chinese) .mo.
echo ""
echo "[Step 2] Patching zh_TW .mo files (block simplified fallback)..."
LOCALE_ZH_TW="$BENCH/sites/assets/locale/zh_TW/LC_MESSAGES"
mkdir -p "$LOCALE_ZH_TW"
"$BENCH/env/bin/python3" - <<'PYEOF'
from babel.messages.catalog import Catalog
from babel.messages.mofile import write_mo
bench = "/home/frappe/frappe-bench"
locale_dir = f"{bench}/sites/assets/locale/zh_TW/LC_MESSAGES"
for app in ["frappe", "bazi_yijing"]:
    path = f"{locale_dir}/{app}.mo"
    with open(path, "wb") as f:
        write_mo(f, Catalog(locale="zh_TW"))
    print(f"  stub: {path}")
PYEOF

# Step 3: Clear Frappe translation cache（Redis *trans*/*lang* 由 Makefile i18n target 收尾清除）
echo ""
echo "[Step 3] Clearing cache..."
cd "$BENCH"
bench --site "$SITE" clear-cache

echo ""
echo "========================================"
echo " Done. Refresh browser (F5) to apply."
echo "========================================"
