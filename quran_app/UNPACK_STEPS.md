# نسخ ملفات `quran.zip` إلى مجلدات المنظومة — خطوات دقيقة

كل الأوامر تُنفَّذ من داخل مجلد المشروع:

```bash
cd ~/quran_app
```

## ٠) تنزيل الأرشيف أولًا (إن لم يكن عندك)
```bash
python3 tools/drive_fetch.py --id 1eUV-4RxxX5_AN2w1NKj7wpe-0BzKDqEN --full /data/quran.zip
```
> ضعه على قرص حقيقي (`/data`) لا في `/tmp` (حدّه ١ GB). الأمر يستأنف تلقائيًا إن انقطع.

## ١) معاينة قبل أي تعديل (لا تنسخ شيئًا)
```bash
bash tools/unpack_to_app.sh /data/quran.zip
```
يطبع: عدد الملفات، عدد الصور ومجلداتها، عدد ملفات التلاوة، ثم يقول "معاينة فقط".

## ٢) النسخ الفعلي (الأكثر أمانًا)
```bash
bash tools/unpack_to_app.sh /data/quran.zip --apply
```
ماذا يفعل بالضبط:
- يفكّ الأرشيف إلى `/data/quran_unzipped`.
- ينسخ صور `quran/images/<folder>/*.jpg` إلى `assets/images/<folder>/` **ولا يستبدل أي صورة موجودة**.
- ينسخ تلاوة `quran/audio/…-NNN-…mp3` إلى `assets/audio/amer_drive/<رقم السورة>/001.mp3` (نفس بنية المنظومة).

## ٣) تعبئة الفراغات (مهمة)
الأرشيف يحفظ بعض السور في مجلدات بأسماء قديمة، وهي **مصدر الصور المفقودة**:

| مجلد الأرشيف | السورة في المنظومة | المحتوى |
|---|---|---|
| `alfath` | `fatiha` | 20 |
| `tabarak_old` | `mulk` | 264 |
| `yasin_old` | `yasin` | 166 |
| `rahman_old` | `rahman` | 78 |
| `amma_old` | `naba` | 2 |

```bash
bash tools/unpack_to_app.sh /data/quran.zip --apply --fill-gaps
```
يعيد ترقيم صور هذه المجلدات على أرقام الآيات الناقصة فقط، فيُغلق فراغات الملك/يس/الرحمن/النبأ/الفاتحة.

## ٤) (اختياري) نسخ الصور الإضافية كأرشيف منفصل
```bash
bash tools/unpack_to_app.sh /data/quran.zip --apply --general
# → assets/drive_general/<folder>/*.jpg
```
مفيد إن أردت لاحقًا اختيار صور بديلة يدويًا دون مساس بالمنظومة.

## ٥) التحقق بعد النسخ
```bash
find assets/images -name '*.jpg' | wc -l      # ≥ 6236
find assets/audio/amer_drive -name '*.mp3' | wc -l   # 114
python3 tools/audit_images.py                  # فحص التكرار والظلمة (≈150 ثانية)
python3 tools/verify_all.py                    # الفحص الشامل
```

## ٦) ما لا يمكن الحصول عليه من الأرشيف
20 سورة غير موجودة فيه إطلاقًا: **الأعراف، هود، القلم، الحاقة، المدثر** (وغيرها).
صورها في المنظومة حاليًا من مجمع ويكيميديا المصنَّف، والأفضل الإبقاء عليها.

## ٧) الحذف والتنظيف
```bash
rm -rf /data/quran_unzipped        # المجلد المؤقت بعد التأكد
```
لا تحذف `/data/quran.zip` قبل أخذ نسخة احتياطية منه.

---

### نسخة يدوية (إن أردت أوامر شل صِرفة)
```bash
cd /data && unzip -q quran.zip -d quran_unzipped && cd quran_unzipped/quran

# الصور: نسخ بلا استبدال
rsync -a --ignore-existing images/ ~/quran_app/assets/images/

# التلاوة: تسمية NNN/001.mp3
for f in audio/*.mp3; do
  n=$(basename "$f" | sed -E 's/.*-([0-9]{3})-.*/\1/' | sed 's/^0*//')
  mkdir -p ~/quran_app/assets/audio/amer_drive/"$n"
  cp "$f" ~/quran_app/assets/audio/amer_drive/"$n"/001.mp3
done
```
> `--ignore-existing` في rsync هو مفتاح الأمان: يضيف الناقص فقط ولا يمسّ صورك الحالية.
