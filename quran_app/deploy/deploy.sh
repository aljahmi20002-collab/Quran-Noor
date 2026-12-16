#!/usr/bin/env bash
# ============================================================================
#  نُور — تنصيب المنظومة على سيرفر أوبنتو (22.04 / 24.04) بضغطة واحدة
#  الاستخدام:  sudo bash deploy/deploy.sh [اسم-النطاق]
#  مثال:       sudo bash deploy/deploy.sh quran.example.com
# ============================================================================
set -euo pipefail

DOMAIN="${1:-_}"
APP_NAME="noor-quran"
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WEB_ROOT="/var/www/${APP_NAME}"
SERVICE="/etc/systemd/system/${APP_NAME}.service"
PORT="${PORT:-8080}"

blue()  { printf '\033[1;34m%s\033[0m\n' "$*"; }
green() { printf '\033[1;32m%s\033[0m\n' "$*"; }

[[ $EUID -eq 0 ]] || { echo "شغّل السكربت بـ sudo"; exit 1; }

blue "1/7 تحديث النظام وتنصيب الحِزم…"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3 python3-pip rsync nginx curl ufw >/dev/null

blue "2/7 نسخ ملفات المنظومة إلى ${WEB_ROOT} …"
mkdir -p "$WEB_ROOT"
# ننسخ الواجهة والأصول فقط (نستبعد أدوات الإنتاج الضخمة والمجمّعات)
rsync -a --delete \
  --exclude 'tools/commons' --exclude 'tools/commons2' --exclude 'tools/__pycache__' \
  --exclude 'tools/*.log' --exclude 'videos_src' --exclude '.git' \
  "$SRC_DIR"/index.html "$SRC_DIR"/css "$SRC_DIR"/js "$SRC_DIR"/assets "$SRC_DIR"/tools "$WEB_ROOT"/

blue "3/7 إنشاء مستخدم نظام وتصحيح الصلاحيات…"
id -u noor &>/dev/null || useradd --system --no-create-home --shell /usr/sbin/nologin noor
chown -R root:www-data "$WEB_ROOT"
find "$WEB_ROOT" -type d -exec chmod 755 {} \;
find "$WEB_ROOT" -type f -exec chmod 644 {} \;
chmod +x "$WEB_ROOT"/tools/serve.py || true

blue "4/7 تهيئة خدمة systemd (خادم Range + gzip)…"
cat > "$SERVICE" <<EOF
[Unit]
Description=Noor Quran — static server (Range/gzip)
After=network.target

[Service]
Type=simple
User=noor
WorkingDirectory=${WEB_ROOT}
Environment=PORT=${PORT}
Environment=HOST=127.0.0.1
ExecStart=/usr/bin/python3 ${WEB_ROOT}/tools/serve.py ${PORT} 127.0.0.1
Restart=always
RestartSec=3
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ReadOnlyPaths=${WEB_ROOT}
MemoryMax=512M

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now "${APP_NAME}.service"
sleep 2
systemctl --no-pager --lines=0 status "${APP_NAME}.service" | head -3 || true

blue "5/7 تهيئة nginx كواجهة أمامية…"
cat > /etc/nginx/sites-available/${APP_NAME} <<EOF
server {
    listen 80;
    listen [::]:80;
    server_name ${DOMAIN};

    # ضغط النصوص والخطوط
    gzip on;
    gzip_comp_level 5;
    gzip_min_length 1024;
    gzip_types application/javascript text/css application/json image/svg+xml text/plain;
    gzip_vary on;

    # ملفات الوسائط الكبيرة: كاش طويل + دعم Range
    location /assets/ {
        proxy_pass http://127.0.0.1:${PORT};
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header Range \$http_range;
        proxy_set_header If-Range \$http_if_range;
        add_header Cache-Control "public, max-age=2592000";
        add_header Accept-Ranges bytes;
    }

    location / {
        proxy_pass http://127.0.0.1:${PORT};
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Forwarded-For \$remote_addr;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }

    # حجم الطلب (رفع/معاينة) — لا يؤثر على التنزيل
    client_max_body_size 32m;
}
EOF
ln -sf /etc/nginx/sites-available/${APP_NAME} /etc/nginx/sites-enabled/${APP_NAME}
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx

blue "6/7 الجدار الناري…"
ufw allow 'Nginx Full' >/dev/null 2>&1 || true
ufw --force enable >/dev/null 2>&1 || true

blue "7/7 فحص سريع…"
curl -fsS -o /dev/null -w "index: %{http_code}\n" http://127.0.0.1:${PORT}/index.html || true
curl -fsS -o /dev/null -w "range: %{http_code}\n" -r 0-99 http://127.0.0.1:${PORT}/assets/audio/minshawi/1/001.mp3 || true

green "تم التنصيب ✅"
echo
echo "  العنوان المحلي :  http://127.0.0.1:${PORT}"
echo "  عبر nginx      :  http://${DOMAIN}"
echo "  الحالة         :  systemctl status ${APP_NAME}"
echo "  السجلات        :  journalctl -u ${APP_NAME} -f"
echo "  شهادة HTTPS    :  apt install -y certbot python3-certbot-nginx && certbot --nginx -d ${DOMAIN}"
