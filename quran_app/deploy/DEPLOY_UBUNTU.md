# تنزيل وتشغيل «نُور» على سيرفر أوبنتو
_دليل عملي مُختبر على Ubuntu 22.04 / 24.04_

المنظومة **موقع ساكن بالكامل** (HTML/CSS/JS + أصول: صور، صوت، فيديو). لا تحتاج قاعدة بيانات
ولا PHP ولا Node. الشرط الوحيد: خادم ويب يدعم **HTTP Range** (للقفز داخل الصوت والفيديو)
و**gzip** (لأن ملفات البيانات كبيرة).

الحجم الكامل للمشروع ≈ **٣٫٨ GB**؛ وبدون مجلدات أدوات الإنتاج (`tools/commons*`) ≈ **٣٫٣ GB**،
والحد الأدنى للتشغيل (بدون فيديو) ≈ **٣٫٢ GB**.

---

## الطريقة الأولى: تنصيب آلي بأمر واحد (موصى بها)

```bash
# انسخ المشروع إلى السيرفر أولًا (من جهازك):
rsync -avz --progress ./quran_app/ user@SERVER_IP:/tmp/quran_app/

# ثم على السيرفر:
cd /tmp/quran_app
sudo bash deploy/deploy.sh your-domain.com      # أو بدون نطاق: sudo bash deploy/deploy.sh
```

السكربت يقوم بكل شيء: تنصيب python3/nginx، نسخ الملفات إلى `/var/www/noor-quran`،
إنشاء مستخدم نظام `noor`، تشغيل خدمة `systemd` باسم `noor-quran`، ضبط nginx وgzip وRange،
وإعداد الجدار الناري، ثم يطبع لك الروابط. للـHTTPS:

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

---

## الطريقة الثانية: يدويًا خطوة بخطوة

### ١) تجهيز النظام
```bash
sudo apt update
sudo apt install -y python3 nginx curl
```

### ٢) نقل الملفات
```bash
sudo mkdir -p /var/www/noor-quran
sudo rsync -a \
  --exclude 'tools/commons' --exclude 'tools/commons2' --exclude '__pycache__' \
  ./quran_app/ /var/www/noor-quran/
sudo chown -R root:www-data /var/www/noor-quran
```

### ٣) تشغيل الخادم المرفق (يدعم Range + gzip)
```bash
cd /var/www/noor-quran
sudo PORT=8080 python3 tools/serve.py 8080 0.0.0.0      # للتجربة المباشرة
# ثم افتح:  http://SERVER_IP:8080/index.html
```

### ٤) تثبيته كخدمة دائمة (systemd)
```bash
sudo tee /etc/systemd/system/noor-quran.service >/dev/null <<'EOF'
[Unit]
Description=Noor Quran static server
After=network.target

[Service]
User=www-data
WorkingDirectory=/var/www/noor-quran
Environment=PORT=8080
Environment=HOST=127.0.0.1
ExecStart=/usr/bin/python3 /var/www/noor-quran/tools/serve.py 8080 127.0.0.1
Restart=always

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now noor-quran
sudo systemctl status noor-quran --no-pager
```

### ٥) nginx أمام الخادم (منفذ ٨٠/٤٤٣)
```bash
sudo tee /etc/nginx/sites-available/noor-quran >/dev/null <<'EOF'
server {
    listen 80;
    server_name _;

    gzip on;
    gzip_types application/javascript text/css application/json image/svg+xml;
    gzip_min_length 1024;

    location /assets/ {
        proxy_pass http://127.0.0.1:8080;
        proxy_http_version 1.1;
        proxy_set_header Range $http_range;
        proxy_set_header If-Range $http_if_range;
        add_header Cache-Control "public, max-age=2592000";
        add_header Accept-Ranges bytes;
    }
    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
    }
}
EOF
sudo ln -sf /etc/nginx/sites-available/noor-quran /etc/nginx/sites-enabled/noor-quran
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
```

### ٦) الجدار الناري
```bash
sudo ufw allow 'Nginx Full'
```

---

## الطريقة الثالثة: nginx يخدم الملفات مباشرة (أسرع للصور والصوت)

ملفات nginx نفسها تدعم Range. الفرق الوحيد أن gzip للملفات النصية يجب تفعيله في nginx
(انظر أعلاه)، ويُستحسن تفعيل `sendfile` و`tcp_nopush`:

```nginx
server {
    listen 80;
    server_name your-domain.com;
    root /var/www/noor-quran;
    index index.html;

    sendfile on;
    tcp_nopush on;
    gzip on;
    gzip_comp_level 5;
    gzip_min_length 1024;
    gzip_types application/javascript text/css application/json image/svg+xml;

    location /assets/ {
        add_header Cache-Control "public, max-age=2592000";
        add_header Accept-Ranges bytes;
        try_files $uri =404;
    }
    location / { try_files $uri $uri/ /index.html; }
}
```

---

## التحقق بعد التشغيل

```bash
# 1) الصفحة الرئيسية
curl -I http://127.0.0.1:8080/index.html          # 200 OK

# 2) دعم Range (206 = يعمل، وهو شرط المزامنة الدقيقة للصوت/الفيديو)
curl -s -o /dev/null -w "%{http_code}\n" -r 0-99 \
  http://127.0.0.1:8080/assets/audio/minshawi/1/001.mp3

# 3) الصور والتفسير والإسنادات موجودة
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8080/assets/images/baqarah/286.jpg
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8080/js/tafsir.js

# 4) فحص شامل آلي (صور + تلاوة + فيديو + أخطاء JS)
pip3 install playwright && python3 -m playwright install --with-deps chromium
python3 tools/verify_all.py            # يتوقع خادمًا على 127.0.0.1:8080
```

---

## أسئلة شائعة وحلول

| المشكلة | الحل |
|---|---|
| الصوت يبدأ من البداية بدل موضع الآية | خادمك لا يدعم `Range`. استخدم `tools/serve.py` أو nginx مباشرة (ليس `python -m http.server`). |
| الصفحة بطيئة أول تحميل | ملفات `data.js` و`tafsir.js` و`credits.js` ≈ ٣٫٧ MB — فعّل gzip (تهبط إلى ~٠٫٦ MB). |
| صور لا تظهر | تأكد من نسخ `assets/images` كاملة وأن الصلاحيات `644`. |
| تحسين الأداء للجوال | فعّل nginx `http2` وCaché-Control (مضبوطة أعلاه) وحوّل الصور إلى WebP لاحقًا. |
| حدود التخزين | ٣٫٣ GB أصول (صور ١٫٣ • تلاوة ١٫٧ • فيديو ٠٫١٢). |
| النطاق والـHTTPS | `certbot --nginx -d your-domain.com` بعد ضبط `server_name`. |

> **تنبيه**: خدمة البثّ الآني (سورٌ بلا ملفات محلية عند اختيار الحصري) تحتاج إنترنت من السيرفر
> المتصفح إلى `cdn.islamic.network`. التلاوة المحلية (المنشاوي لكل السور، والعفاسي لـ٣٨ سورة)
> لا تحتاج إنترنت إطلاقًا.

---

## ملفات النشر في المشروع
- `deploy/deploy.sh` — تنصيب آلي كامل.
- `deploy/nginx-noor.conf` — نموذج nginx جاهز للنسخ.
- `deploy/noor-quran.service` — نموذج خدمة systemd.
- `tools/serve.py` — الخادم المرفق (Range + gzip + HOST/PORT من المتغيرات).
