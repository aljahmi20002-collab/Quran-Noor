#!/usr/bin/env bash
# تشخيص سريع لأي إعداد على أوبنتو: يطبع المسار الحقيقي، الملكية، الصلاحيات، والمنافذ.
APP_DIR="${1:-/var/www/noor/quran_app}"
echo "== المجلد =="; echo "$APP_DIR"; ls -ld "$APP_DIR" 2>&1
echo "== الملفات الأساسية =="
for f in index.html js/app.js js/data.js assets/images tools/serve.py; do
  printf '%-22s %s\n' "$f" "$(ls -ld "$APP_DIR/$f" 2>&1 | awk '{print $1, $3":"$4}')"
done
echo "== أعداد الأصول =="
echo "صور: $(find "$APP_DIR/assets/images" -name '*.jpg' 2>/dev/null | wc -l)"
echo "صوت: $(find "$APP_DIR/assets/audio" -name '*.mp3' 2>/dev/null | wc -l)"
echo "فيديو: $(find "$APP_DIR/assets/videos" -name '*.mp4' 2>/dev/null | wc -l)"
echo "== الخدمة =="; systemctl is-enabled noor-quran 2>&1; systemctl is-active noor-quran 2>&1
echo "== المنافذ =="; ss -lntp 2>/dev/null | grep -E ':(80|8080)\b' || echo "لا شيء يستمع على 80/8080"
echo "== فحص HTTP =="; curl -s -o /dev/null -w 'index:%{http_code}\n' http://127.0.0.1:8080/index.html 2>&1
