#!/usr/bin/env bash
# إصلاح خدمة noor-quran: الخطأ status=200/CHDIR معناه أن مجلد WorkingDirectory غير موجود.
set -euo pipefail
APP_DIR="${1:-/var/www/noor/quran_app}"      # ← المسار الصحيح لمشروعك
PORT="${PORT:-8080}"

[[ -f "$APP_DIR/tools/serve.py" ]] || { echo "❌ لا يوجد $APP_DIR/tools/serve.py — صحّح المسار"; exit 1; }

sudo tee /etc/systemd/system/noor-quran.service >/dev/null <<EOF
[Unit]
Description=Noor Quran server
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=${APP_DIR}
ExecStart=/usr/bin/python3 ${APP_DIR}/tools/serve.py ${PORT} 127.0.0.1
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

sudo chmod -R a+rX "$APP_DIR"
sudo systemctl daemon-reload
sudo systemctl reset-failed noor-quran || true
sudo systemctl enable --now noor-quran
sleep 2
sudo systemctl status noor-quran --no-pager --lines=5
curl -s -o /dev/null -w 'index:%{http_code}\n' "http://127.0.0.1:${PORT}/index.html"
