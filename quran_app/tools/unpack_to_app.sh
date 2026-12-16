#!/usr/bin/env bash
# ============================================================================
#  نسخ محتويات quran.zip إلى مجلدات المنظومة (خطوة بخطوة، مع معاينة قبل أي تعديل)
#
#  الاستخدام:
#     bash tools/unpack_to_app.sh /data/quran.zip            # معاينة فقط (dry-run)
#     bash tools/unpack_to_app.sh /data/quran.zip --apply     # نسخ فعلي
#     bash tools/unpack_to_app.sh /data/quran.zip --apply --general
#         (--general: ينسخ أيضًا صور السور المشهورة/القديمة إلى assets/drive_general)
#
#  ماذا يفعل:
#     1) يفكّ الأرشيف إلى مجلد مؤقت منفصل.
#     2) ينسخ الصور المطابقة لصور المنظومة إلى assets/images/<folder>/  (دون حذف أي موجود).
#     3) ينسخ التلاوة إلى assets/audio/amer_drive/<n>/001.mp3 بنفس بنية المنظومة.
#     4) يطبع تقريرًا: ما نُسخ، ما تخطّى لأنه موجود، وما لم يوجد في الأرشيف.
# ============================================================================
set -euo pipefail

ZIP="${1:-}"
MODE="${2:-}"
APPLY=0; GENERAL=0; FILL=0
for a in "$@"; do
  [[ "$a" == "--apply"     ]] && APPLY=1
  [[ "$a" == "--general"   ]] && GENERAL=1
  [[ "$a" == "--fill-gaps" ]] && FILL=1
done

[[ -f "$ZIP" ]] || { echo "الاستخدام: bash tools/unpack_to_app.sh /path/quran.zip [--apply] [--general]"; exit 1; }

APP="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMG="$APP/assets/images"
AUD="$APP/assets/audio"
STAGE="$(dirname "$ZIP")/quran_unzipped"
REPORT="$APP/tools/unpack_report.txt"

echo "== 0) فحص الأرشيف =="
python3 - "$ZIP" <<'PY'
import sys, zipfile, collections
z = zipfile.ZipFile(sys.argv[1])
names = z.namelist()
print("  الملفات:", len(names))
c = collections.Counter(n.split('/')[2] for n in names if n.startswith('quran/images/') and n.endswith('.jpg'))
print("  صور:", sum(c.values()), " في", len(c), "مجلدًا")
print("  تلاوة:", len([n for n in names if n.endswith('.mp3')]))
PY

echo
echo "== 1) فكّ الأرشيف =="
if [[ -d "$STAGE/quran" ]]; then
  echo "  موجود مسبقًا: $STAGE (تخطّي)"
else
  if [[ $APPLY -eq 0 ]]; then
    echo "  [معاينة] سيُفكّ إلى: $STAGE"
  else
    mkdir -p "$STAGE"
    unzip -q -o "$ZIP" -d "$STAGE"
    echo "  تم: $STAGE"
  fi
fi

echo
echo "== 2) نسخ الصور إلى assets/images =="
python3 - "$STAGE" "$IMG" "$APPLY" <<'PY'
import os, sys, shutil
stage, img, apply_ = sys.argv[1], sys.argv[2], int(sys.argv[3])
src_root = os.path.join(stage, 'quran', 'images')
if not os.path.isdir(src_root):
    print("  (لم يُفكّ الأرشيف بعد — معاينة فقط)"); sys.exit(0)
copied = skipped = 0
dirs = sorted(os.listdir(src_root))
for d in dirs:
    s = os.path.join(src_root, d)
    if not os.path.isdir(s): continue
    t = os.path.join(img, d)
    if not os.path.isdir(t):
        print(f"  جديد بالكامل: {d}/  ({len(os.listdir(s))} صورة) — يُنسخ كله")
        if apply_:
            os.makedirs(t, exist_ok=True)
            for f in os.listdir(s):
                shutil.copy2(os.path.join(s, f), os.path.join(t, f)); copied += 1
        continue
    for f in sorted(os.listdir(s)):
        if not f.lower().endswith('.jpg'): continue
        dst = os.path.join(t, f)
        if apply_:
            if os.path.exists(dst):
                skipped += 1          # لا نستبدل صور المنظومة الحالية
            else:
                shutil.copy2(os.path.join(s, f), dst); copied += 1
        else:
            skipped += 1 if os.path.exists(dst) else 0
            copied  += 0 if os.path.exists(dst) else 1
print(f"  صور جديدة: {copied}   |   موجودة مسبقًا (لم تُستبدل): {skipped}")
PY

echo
echo "== 3) نسخ التلاوة إلى assets/audio/amer_drive =="
python3 - "$STAGE" "$AUD" "$APPLY" <<'PY'
import os, sys, re, shutil
stage, aud, apply_ = sys.argv[1], sys.argv[2], int(sys.argv[3])
src = os.path.join(stage, 'quran', 'audio')
if not os.path.isdir(src):
    print("  (لم يُفكّ الأرشيف بعد — معاينة فقط)"); sys.exit(0)
dst_root = os.path.join(aud, 'amer_drive')
n = 0
for f in sorted(os.listdir(src)):
    m = re.match(r'.*-(\d{3})-.*\.mp3$', f)
    if not m: 
        print("  تجاهل (اسم غير قياسي):", f); continue
    n += 1
    d = os.path.join(dst_root, str(int(m.group(1))))
    if apply_:
        os.makedirs(d, exist_ok=True)
        shutil.copy2(os.path.join(src, f), os.path.join(d, '001.mp3'))
print(f"  ملفات تلاوة: {n} → {dst_root}/<n>/001.mp3")
PY

echo
if [[ $FILL -eq 1 ]]; then
  echo "== 2b) تعبئة الفراغات من المجلدات المشهورة (يُعاد ترقيمها على أرقام الآيات) =="
  python3 - "$STAGE" "$IMG" "$APPLY" <<'PYGAP'
import os, sys, shutil, re
stage, img, apply_ = sys.argv[1], sys.argv[2], int(sys.argv[3])
src = os.path.join(stage, 'quran', 'images')
MAP = {'alfath': 'fatiha', 'amma_old': 'naba', 'tabarak_old': 'mulk',
       'yasin_old': 'yasin', 'rahman_old': 'rahman'}
def nums(d):
    out = []
    for f in os.listdir(d):
        m = re.match(r'(\d+)\.jpg$', f)
        if m:
            out.append(int(m.group(1)))
    return sorted(out)
def key(f):
    m = re.match(r'(\d+)', f)
    return int(m.group(1)) if m else 0
filled = 0
for d, surah in MAP.items():
    s = os.path.join(src, d)
    t = os.path.join(img, surah)
    if not (os.path.isdir(s) and os.path.isdir(t)):
        continue
    have = set(nums(t))
    srcs = [f for f in sorted(os.listdir(s), key=key) if f.lower().endswith('.jpg')]
    gaps = [n for n in range(1, max(have) + 1) if n not in have]
    add = list(zip(gaps, srcs))
    print(f"  {d}/ -> {surah}/  gaps: {len(gaps)}  available: {len(srcs)}  will_fill: {len(add)}")
    if apply_:
        for n, f in add:
            shutil.copy2(os.path.join(s, f), os.path.join(t, f'{n}.jpg'))
    filled += len(add)
print(f"  total_filled: {filled}")
PYGAP
fi

echo
if [[ $GENERAL -eq 1 ]]; then
  echo "== 4) صور إضافية إلى assets/drive_general =="
  python3 - "$STAGE" "$APP" "$APPLY" <<'PY'
import os, sys, shutil
stage, app, apply_ = sys.argv[1], sys.argv[2], int(sys.argv[3])
src = os.path.join(stage, 'quran', 'images')
extra = ['alfath','amma_old','rahman_old','tabarak_old','yasin_old']
dst = os.path.join(app, 'assets', 'drive_general')
n = 0
if os.path.isdir(src):
    for d in extra:
        s = os.path.join(src, d)
        if not os.path.isdir(s): continue
        t = os.path.join(dst, d)
        if apply_: os.makedirs(t, exist_ok=True)
        for f in os.listdir(s):
            if f.lower().endswith('.jpg'):
                if apply_: shutil.copy2(os.path.join(s, f), os.path.join(t, f))
                n += 1
print(f"  صور إضافية: {n}" + (f" → {dst}" if apply_ else " (معاينة)"))
PY
fi

echo
echo "== 5) التحقق =="
echo "  صور الآن: $(find "$IMG" -name '*.jpg' | wc -l)   (المتوقع 6236 أو أكثر)"
echo "  تلاوة المنشاوي: $(find "$AUD/minshawi" -name '*.mp3' 2>/dev/null | wc -l)"
echo "  تلاوة عامر:     $(find "$AUD/amer_drive" -name '*.mp3' 2>/dev/null | wc -l)"
if [[ $APPLY -eq 0 ]]; then
  echo
  echo "⚠️  هذه معاينة فقط. للنسخ الفعلي أضف --apply"
else
  echo
  echo "✅ تم النسخ. لتنظيف المجلد المؤقت: rm -rf '$STAGE'"
fi
