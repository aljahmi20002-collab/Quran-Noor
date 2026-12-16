# تنزيل بقية الملفات من Google Drive

## ١) ما هو موجود في المجلد (فحص فعلي)
| الملف | الحجم | الحالة |
|---|---|---|
| `quran.zip` | **3.57 GB** | **الأهم** — يحتوي ٨٢٤٢ ملفًا: `quran/images/` (٨٠٠٣ صورة) + `quran/audio/` (١١٤ تلاوة بصيغة واحدة لكل سورة) + ملف ترجمة نصي |
| `smart-quranic-video-system1.zip` / `2.zip` | 78 KB / 177 KB | نسخ قديمة من كود الواجهة — لا حاجة لها (المشروع الحالي أحدث) |
| `mushaf-qatar-hafs.pdf` | 239 MB | مصحف كامل PDF — **اختياري** (نسخة ورقيّة للعرض/الطباعة) |
| `mushaf-oman-hafs.pdf` | 266 MB | مصحف كامل PDF — اختياري |
| `index.html`, `app.js`, `style.css`, `videos.js`, `surah_names.json` | 3–117 KB | نسخ منفردة من ملفات المشروع — مُستوعبة مسبقًا |

**الخلاصة:** الباقي الذي يستحق التنزيل هو `quran.zip` فقط. ما داخل المشروع الآن (٦٢٣٦ صورة + تلاوة المنشاوي ٦٢٣٦ ملفًا + ١١٤ فيديو + ١١٤ بوستر 16:9 + ١١٤ بوستر 9:16) يغطي التطبيق كاملًا، وما في الأرشيف **إضافات** لا نواقص حرجة: ٨٠٠٣ صورة (منها ٥٢٠ في مجلدات `_old`)، وتلاوة قارئ آخر (محمد حسين عامر) بصيغة سورة/ملف.

## ٢) الطريقة السريعة: استخراج انتقائي بدون تنزيل 3.5 GB
أضفت أداة `tools/drive_fetch.py` تقرأ فهرس ZIP عن بُعد ثم تنزّل **البايتات المطلوبة فقط**.

```bash
cd ~/quran_app

# عرض محتويات الأرشيف وحجمه دون تنزيله
python3 tools/drive_fetch.py --id 1eUV-4RxxX5_AN2w1NKj7wpe-0BzKDqEN --size 3572859500 --list

# سحب التلاوة كاملة (114 ملفًا، ≈2.1 GB، ملفًا ملفًا بالاسم)
bash tools/drive_sync.sh --audio

# سحب الصور الإضافية (صور السور الناقصة في الأرشيف + المجلدات القديمة، ≈180 MB)
bash tools/drive_sync.sh --general

# سحب صورة واحدة أو نمط محدد
python3 tools/drive_fetch.py --id 1eUV-4RxxX5_AN2w1NKj7wpe-0BzKDqEN --size 3572859500 \
  --get 'quran/images/yasin/[1-9]\.jpg' --out /tmp/out
```
كل استخراج يضع الملفات في `assets/drive_general` أو `assets/audio/amer_drive` **دون المساس** بصور المنظومة الحالية.

## ٣) تنزيل الأرشيف كاملًا (مع الاستئناف)
```bash
python3 tools/drive_fetch.py --id 1eUV-4RxxX5_AN2w1NKj7wpe-0BzKDqEN \
  --full /data/quran.zip
unzip -q /data/quran.zip -d /data/quran_src
```
إذا انقطع الاتصال: أعد نفس الأمر → يكمل من حيث توقف (`لا يوجد خطر تنزيل مزدوج`).
> محليًا استخدم `--full` إلى قرص حقيقي (مثل `/data`) لا إلى `/tmp` (محدود بـ1GB) ولا إلى مجلد المشروع على JuiceFS.

## ٤) البديل الرسمي: rclone (الأفضل للنسخ التلقائي والمتزامن)
```bash
sudo apt install -y rclone
rclone config       # new remote → اسمه gdrive → نوع drive → اتبع المتصفح (OAuth)
# نسخ المجلد كاملًا (يستأنف تلقائيًا ويتحقق من البصمات)
rclone copy gdrive:quran_app_backup/quran.zip /data/ --progress
# أو مزامنة مجلد كامل
rclone sync gdrive:FOLDER_NAME /data/quran --progress
```

## ٥) تنزيل مجلد كامل عبر gdown (بديل بايثون)
```bash
pip3 install --user gdown
gdown --folder 'https://drive.google.com/drive/folders/1QyWISgO1HwCh7zzow1W_pIgB2XVy2GwL'
gdown 'https://drive.google.com/uc?id=1eUV-4RxxX5_AN2w1NKj7wpe-0BzKDqEN' -O quran.zip
```

## ٦) ملاحظة مهمة عن تحذير “Virus scan warning”
Google لا يسمح بتنزيل ملف >100MB مباشرة، ويعرض صفحة تحذير. الأداة تتجاوزها تلقائيًا
بجلب `uuid` من الصفحة ثم استخدام `drive.usercontent.google.com/...&confirm=t`.
إن ظهر لك هذا في المتصفح: اضغط **Download anyway**.

## ٧) الفحص بعد التنزيل
```bash
unzip -l /data/quran.zip | tail -3                 # 8242 ملفًا
python3 -c "import zipfile;print(len(zipfile.ZipFile('/data/quran.zip').namelist()))"
```
## ٨) حالة رفع بوسترات السور الجديدة (2026-12-08)
- المجلد: `16GUB4W1H1KbHRXCGpkRqdRfITGa6KQWY` (فيديوهات-جديدة-بالصور-المحدثة)
- المصدر المعتمد: `assets/posters_suar/16x9/NNN.jpg` (مضاف 2026-12-14)
- الرفع الحالي:
  - 16:9: ~103/114 مرفوعة (001–099 + 084–087 + 089–099) حسب السجل
  - 9:16: 0/114 (لم يبدأ بسبب حد المعدل)
  - القديمة المحذوفة: 001 (16:9 `1OMABuP3g...`) + 001 (9:16 `1AxVvYemm...`)
- المتبقي: 100–114 (16:9) + 001–114 (9:16) + حذف بقية القديمة (113+113)
- حد المعدل: ≤10 ملفات/ردّ؛ تم الالتزام به. التقدم محفوظ في `/home/user/upload_poster_progress.md` و`/home/user/PROGRESS.md`.
- الأسماء: `NNN-<الاسم>-poster.jpg` (16:9) و`NNN-<الاسم>-poster-9x16.jpg` (9:16).

| العنصر | المتوقع |
|---|---|
| صور | 8003 (منها 520 في `*_old`) |
| تلاوة | 114 mp3 (≈2.1 GB) |
| نص | QuranTranslation.txt |
