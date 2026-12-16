#!/usr/bin/env bash
# ============================================================================
#  جلب بقية ملفات Google Drive (مجلد quran.zip) إلى المشروع
#  الاستخدام:
#     bash tools/drive_sync.sh                 # يعرض ما هو ناقص فقط
#     bash tools/drive_sync.sh --general       # يجلب صور السور الناقصة (أحمد العجمي/عامر)
#     bash tools/drive_sync.sh --audio         # يجلب التلاوة واحدة واحدة (114 ملفًا ~2.1GB)
#     bash tools/drive_sync.sh --all
# ============================================================================
set -euo pipefail
ID="1eUV-4RxxX5_AN2w1NKj7wpe-0BzKDqEN"      # quran.zip
SIZE=3572859500
APP="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOL="$APP/tools/drive_fetch.py"
TMP="$APP/.drive_tmp"

MODE="${1:-}"

echo "== معلومات الأرشيف =="
python3 "$TOOL" --id "$ID" --size "$SIZE" --list

if [[ "$MODE" == "--general" || "$MODE" == "--all" ]]; then
  echo
  echo "== تنزيل صور السور الناقصة (لا تستبدل صور المنظومة الحالية) =="
  mkdir -p "$APP/assets/drive_general"
  # 20 سورة ناقصة في الأرشيف الأصلي — نطلب مشاهيرها فقط
  python3 "$TOOL" --id "$ID" --size "$SIZE" \
    --get "(imran|maida|yunus|isra|taha|sad|zumar|ghafir|fussilat|shura|zukhruf|dukhan|jathiya|ahqaf|muhammad|insan|mursalat|alfath|amma_old|rahman_old|tabarak_old|yasin_old)/[0-9]+\.jpg" \
    --out "$APP/assets/drive_general"
fi

if [[ "$MODE" == "--audio" || "$MODE" == "--all" ]]; then
  echo
  echo "== تنزيل التلاوة (114 ملفًا، ~2.1GB) =="
  python3 "$TOOL" --id "$ID" --size "$SIZE" --get 'quran/audio/.*\.mp3' \
    --out "$APP/assets/audio/amer_drive"
fi

if [[ -z "$MODE" ]]; then
  echo
  echo "لم تُنزّل شيئًا. اختر:"
  echo "   bash tools/drive_sync.sh --general    # صور إضافية (~180MB)"
  echo "   bash tools/drive_sync.sh --audio      # تلاوة كاملة (~2.1GB)"
  echo "   bash tools/drive_sync.sh --all"
fi
