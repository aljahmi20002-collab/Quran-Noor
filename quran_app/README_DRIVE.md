# نُور — حزم التثبيت على Google Drive

المجلد: **noor-quran**
https://drive.google.com/drive/folders/1SdBzNV5sF6-SC9XJSDZwYZgKQnUIUCEk

كل الأجزاء مرفوعة في هذا المجلد (26 ملفًا، ٢٫١٧ GB). فكّها بهذا الترتيب.

## ١) كود المنظومة أولًا
```
noor-quran-app.zip        (3.5 MB)
```
يفكّ: `index.html` · `css/` · `js/` · `tools/` · `deploy/` · `assets/credits.json` · كل ملفات التوثيق.

## ٢) الصور (6236 صورة، عرض ١٢٨٠px)
```
noor-images-part1.zip … noor-images-part4.zip      (4 × ~78 MB = 312 MB)
```
كلها تفك إلى `assets/images/<سورة>/<آية>.jpg`.

## ٣) التلاوة (6830 ملفًا: المنشاوي لكل السور + العفاسي لـ38)
```
noor-audio-part01.zip … noor-audio-part19.zip      (19 × ~90 MB = 1.73 GB)
```
تفك إلى `assets/audio/…` — لا تعتمد على الأرقام في أسماء Google؛ ارفعها بأي ترتيب،
فكل جزء ZIP مستقل ويحتوي مساراته الكاملة.

## ٤) الفيديوهات (١١٤ سورة بصوت المنشاوي المتزامن)
```
noor-videos-part1.zip · noor-videos-part2.zip      (121 MB)
```
تفك إلى `assets/videos/<سورة>/surah.mp4`.

---

## طريقة الفك على أوبنتو
```bash
mkdir -p ~/quran_app && cd ~/quran_app

# 1) الكود
unzip -q ~/Downloads/noor-quran-app.zip

# 2) الصور والصوت والفيديو (يكفي أمر واحد لكل مجموعة)
for f in ~/Downloads/noor-images-part*.zip; do unzip -q -o "$f"; done
for f in ~/Downloads/noor-audio-part*.zip;  do unzip -q -o "$f"; done
for f in ~/Downloads/noor-videos-part*.zip; do unzip -q -o "$f"; done

# 3) التحقق
find assets/images -name '*.jpg' | wc -l      # 6236
find assets/audio  -name '*.mp3' | wc -l      # 6830
find assets/videos -name '*.mp4' | wc -l      # 38

# 4) التشغيل
python3 tools/serve.py 8080
# ثم: http://IP-السيرفر:8080/index.html
```

## التحقق من سلامة التنزيل (اختياري)
| الملف | الحجم (بايت) | MD5 |
|---|---|---|
| noor-quran-app.zip | 3593580 | `6a149f4588d74852c95326ddaa0f01d6` |
| noor-images-part1.zip | 81953156 | `ab2038ba1f68be9c434ec70fe15fb383` |
| noor-images-part2.zip | 81958356 | `86bed350c396aa808a91303f00be27f8` |
| noor-images-part3.zip | 81945257 | `4abb70ec24f47e98b92c58ad223b7303` |
| noor-images-part4.zip | 66759378 | `656b25c76f7a4ac02c2f1b8728d24c44` |
| noor-videos-part1.zip | 79724870 | `0c695e54ec81ca5821f79e776e05fdb3` |
| noor-videos-part2.zip | 43350581 | `f6db42edc7a8f4a5545709132fb0959d` |
| noor-audio-part1.zip | 94151426 | `a03b4469bcbc808d1a26f0887b180d4e` |
| noor-audio-part2.zip | 94296732 | `e5f67744669c580f10ca6dbd76b72363` |
| noor-audio-part3.zip | 94020730 | `59671748b085bbf8bfaef8b369b9cac7` |
| noor-audio-part4.zip | 94301305 | `d30955d3b8bac0930275c60664ae4be7` |
| noor-audio-part5.zip | 93754867 | `eebd171bebfa250f60306209ed895b98` |
| noor-audio-part6.zip | 94310928 | `404b9bc4e9602968dedaaa9aa79a4296` |
| noor-audio-part7.zip | 94325745 | `36f015872d5ba0853b3a4cb4c3f75112` |
| noor-audio-part8.zip | 94191403 | `59ddb22de9639ff7b71bdbc00fd2e0ea` |
| noor-audio-part9.zip | 94302572 | `46c249a7331507975d865d81a87b2754` |
| noor-audio-part10.zip | 94340356 | `034cd3ae33286416434507e8a7b92cc7` |
| noor-audio-part11.zip | 94371224 | `016cf09f81a4d0f1f63835c78fe6b0aa` |
| noor-audio-part12.zip | 94317072 | `2b8c00ae1dd492cf36f5fb0d9c180a30` |
| noor-audio-part13.zip | 92735946 | `24e711bcb5e60007cdcc1ad9db1da6db` |
| noor-audio-part14.zip | 94413830 | `2fd47959a2f490cab0f221d3389a3a70` |
| noor-audio-part15.zip | 94005349 | `568b836b8a8c2f20b0cc543481b85489` |
| noor-audio-part16.zip | 94408990 | `d35321b8c509afdc1fc5fbde392edf1f` |
| noor-audio-part17.zip | 94339470 | `3078d750123b170f5466e016a8a9ef00` |
| noor-audio-part18.zip | 94264124 | `2984ff0246a7299a728599ea53e2bf8f` |
| noor-audio-part19.zip | 32515785 | `71913707e29b410a0a74b243144c6037` |

```bash
md5sum noor-*.zip      # قارن السطر بالسطر
```

## بديل: التنزيل من الطرفية (بدون متصفح)
```bash
pip3 install --user gdown
gdown --folder 'https://drive.google.com/drive/folders/1SdBzNV5sF6-SC9XJSDZwYZgKQnUIUCEk' -O /data/noor
```

## ملاحظات
- التقسيم إلى 90 MB كان **ضرورة** لأن أداة الرفع تحدّ الملف بـ100 MB؛ الأجزاء متتابعة ومستقلة.
- أرشيف المصدر `quran.zip` (3.57 GB) تركناه كما هو في مجلدك الأصلي ولم نمسّه.
- `tools/drive_upload.py` مرفق: يرفع 2.1 GB دفعة واحدة (resumable) إن أردت لاحقًا رفعًا بلا تقسيم،
  أو مزامنة تلقائية عبر `rclone`.

## تحديث v1.7 — رفع بوسترات السور الجديدة 2026-12-08
- المجلد: `16GUB4W1H1KbHRXCGpkRqdRfITGa6KQWY`.
- المصدر الجديد المعتمد: `assets/posters_suar/16x9/NNN.jpg` + `9x16/NNN.jpg` (إضافة 14 Dec).
- الرفع الحالي (حسب `upload_poster_progress.md`):
  - 16:9 ~103/114 (آخر ناجح 099)
  - 9:16 0/114
  - قديم محذوف: 001 (16:9 + 9:16)
- المتبقي: 100–114 (16:9) + 001–114 (9:16) + حذف بقية القديمة.
- الأسماء: `NNN-الاسم-poster.jpg` / `NNN-الاسم-poster-9x16.jpg`.

## تحديث v1.6 — مولّد الفيديو داخل المتصفح
- `js/mp4-muxer.js` + `js/webm-muxer.js`: مزج الفيديو داخل المتصفح (مسار MP4/H.264+AAC، وبديل WebM/VP8+Opus تلقائيًا إن غاب AAC).
- زر «توليد الفيديو» في لوحة الفيديو لكل سورة: يعيد بناء الفيديو من صور الآيات المحلية + ملفات تلاوة المنشاوي المحلية دون خادم أو إنترنت.
- الكود الكامل محدَّث في `noor-code-v1.6.zip` داخل هذا المجلد.
