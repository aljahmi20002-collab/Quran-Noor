#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
serve.py — خادم محلي يدعم طلبات النطاق (HTTP Range) لتمكين القفز داخل
ملفات التلاوة والفيديو (ضروري للمزامنة الدقيقة).

    python3 tools/serve.py 8080
"""
import http.server, os, re, socketserver, sys, gzip, io, functools, json, shutil, tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
# PORT/HOST من الوسائط أو متغيرات البيئة: HOST=0.0.0.0 PORT=8080 python3 tools/serve.py
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get('PORT', 8080))
HOST = sys.argv[2] if len(sys.argv) > 2 else os.environ.get('HOST', '0.0.0.0')
GZIP_TYPES = ('.js', '.css', '.html', '.json', '.svg')
GZIP_MIN = 1024


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    # ---- كتم إزعاج انقطاع العميل (Broken pipe / Reset) — ليس خطأ في الخادم ----
    def log_error(self, fmt, *args):
        msg = (fmt % args) if args else str(fmt)
        if 'Broken pipe' in msg or 'Connection reset' in msg or 'timed out' in msg:
            return
        super().log_error(fmt, *args)

    def handle(self):
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, fmt, *args):
        pass

    # ============================ حفظ الفيديو المولَّد ============================
    MAX_UPLOAD = 512 * 1024 * 1024          # 512 MB سقف أمان

    def _json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_POST(self):
        from urllib.parse import urlparse, parse_qs
        u = urlparse(self.path)
        if u.path != '/api/save-video':
            return self._json(404, {'ok': False, 'error': 'مسار غير معروف'})
        q = parse_qs(u.query)
        try:
            n = int((q.get('n') or [''])[0])
        except ValueError:
            return self._json(400, {'ok': False, 'error': 'رقم السورة غير صالح'})
        ext = ((q.get('ext') or ['mp4'])[0] or 'mp4').lower().lstrip('.')
        if ext not in ('mp4', 'webm', 'mkv'):
            return self._json(400, {'ok': False, 'error': 'صيغة غير مدعومة'})
        if not (1 <= n <= 114):
            return self._json(400, {'ok': False, 'error': 'رقم السورة خارج النطاق'})
        try:
            length = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            length = 0
        if length <= 0:
            return self._json(400, {'ok': False, 'error': 'الجسم فارغ'})
        if length > self.MAX_UPLOAD:
            return self._json(413, {'ok': False, 'error': 'الملف أكبر من السقف المسموح'})

        outdir = os.path.join(ROOT, 'assets', 'videos', str(n))
        os.makedirs(outdir, exist_ok=True)
        final = os.path.join(outdir, f'surah.{ext}')
        tmp = final + '.part'
        remain = length
        try:
            with open(tmp, 'wb') as f:
                while remain > 0:
                    chunk = self.rfile.read(min(1 << 20, remain))
                    if not chunk:
                        break
                    f.write(chunk)
                    remain -= len(chunk)
        except Exception as e:
            try: os.remove(tmp)
            except OSError: pass
            return self._json(500, {'ok': False, 'error': f'فشل الاستقبال: {e}'})
        if remain > 0:
            try: os.remove(tmp)
            except OSError: pass
            return self._json(400, {'ok': False, 'error': 'انقطع الإرسال قبل اكتمال الملف'})

        # ملف قديم بصيغة أخرى (كان mp4 والآن webm) — أزله حتى لا يبقى مصدر قديم
        for other in ('mp4', 'webm', 'mkv'):
            old = os.path.join(outdir, f'surah.{other}')
            if other != ext and os.path.exists(old):
                try: os.remove(old)
                except OSError: pass
        os.replace(tmp, final)

        # 1) poster.jpg (اختياري: يحتاج Pillow)
        poster_ok = False
        try:
            import subprocess
            ff = None
            try:
                sys.path.insert(0, os.path.join(ROOT, 'tools'))
                from noor_paths import find_ffmpeg
                ff = find_ffmpeg()
            except Exception:
                ff = shutil.which('ffmpeg')
            if ff:
                subprocess.run([ff, '-y', '-ss', '1', '-i', final, '-frames:v', '1',
                                '-vf', 'scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720',
                                os.path.join(outdir, 'poster.jpg'), '-loglevel', 'error'],
                               check=True, timeout=120)
                poster_ok = True
        except Exception:
            poster_ok = False

        # 2) videos:true في js/data.js (+ timings إن كانت فارغة، بحساب تقديري من مدة الفيديو غير متاح ⇒ نتركها)
        data_ok = False
        try:
            dj = os.path.join(ROOT, 'js', 'data.js')
            with open(dj, encoding='utf-8') as f:
                raw = f.read()
            head, rest = raw.split('window.QURAN_DATA = ', 1)
            data = json.loads(rest.rstrip().rstrip(';'))
            s0 = next(x for x in data if x['n'] == n)
            s0['videos'] = True
            s0['videoExt'] = ext
            with open(dj, 'w', encoding='utf-8') as f:
                f.write(head + 'window.QURAN_DATA = ' +
                        json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')
            data_ok = True
        except Exception as e:
            data_ok = False
            err = str(e)

        size = os.path.getsize(final)
        print(f'  ⤓ حُفظ فيديو سورة {n}: {os.path.relpath(final, ROOT)} '
              f'({size/1e6:.1f} MB) poster={poster_ok} data={data_ok}', flush=True)
        return self._json(200, {
            'ok': True, 'surah': n, 'file': os.path.relpath(final, ROOT),
            'size': size, 'poster': poster_ok, 'dataUpdated': data_ok,
            'url': f'assets/videos/{n}/surah.{ext}'
        })

    def do_GET(self):
        """ضغط gzip للأصول النصية الكبيرة (js/css/html/json) لتسريع التحميل."""
        path = self.translate_path(self.path)
        ext = os.path.splitext(path)[1].lower()
        accepts = 'gzip' in (self.headers.get('Accept-Encoding') or '')
        if (accepts and ext in GZIP_TYPES and os.path.isfile(path)
                and os.path.getsize(path) > GZIP_MIN and not self.headers.get('Range')):
            try:
                with open(path, 'rb') as f:
                    raw = f.read()
                buf = io.BytesIO()
                with gzip.GzipFile(fileobj=buf, mode='wb', compresslevel=5) as gz:
                    gz.write(raw)
                data = buf.getvalue()
                self.send_response(200)
                self.send_header('Content-Type', self.guess_type(path))
                self.send_header('Content-Encoding', 'gzip')
                self.send_header('Content-Length', str(len(data)))
                self.send_header('Vary', 'Accept-Encoding')
                self.send_header('Cache-Control', 'public, max-age=3600')
                self.send_header('Accept-Ranges', 'bytes')
                self.end_headers()
                self.wfile.write(data)
                return
            except (BrokenPipeError, ConnectionResetError):
                return          # العميل أغلق الاتصال — لا شيء نفعله
            except Exception:
                pass
        return super().do_GET()

    def translate_path(self, path):
        p = super().translate_path(path)
        # لو طُلب surah.mp4 ولم يوجد، أخدم surah.webm (فيديو مولَّد داخل المتصفح)
        if p.endswith(os.path.join('videos', p.split(os.sep)[-2], 'surah.mp4')) or \
           (os.sep + 'videos' + os.sep in p and p.endswith('surah.mp4')):
            if not os.path.isfile(p):
                alt = p[:-4] + '.webm'
                if os.path.isfile(alt):
                    return alt
        return p

    def send_head(self):
        rng = self.headers.get('Range')
        if not rng:
            return super().send_head()
        path = self.translate_path(self.path)
        if os.path.isdir(path):
            return super().send_head()
        try:
            f = open(path, 'rb')
        except OSError:
            self.send_error(404)
            return None
        size = os.fstat(f.fileno()).st_size
        m = re.match(r'bytes=(\d*)-(\d*)', rng.strip())
        if not m:
            f.close(); self.send_error(400); return None
        start = int(m.group(1)) if m.group(1) else 0
        end = int(m.group(2)) if m.group(2) else size - 1
        end = min(end, size - 1)
        if start > end:
            f.close()
            self.send_response(416)
            self.send_header('Content-Range', f'bytes */{size}')
            self.end_headers()
            return None
        self.send_response(206)
        self.send_header('Content-Type', self.guess_type(path))
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.send_header('Content-Length', str(end - start + 1))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        f.seek(start)
        self._remaining = end - start + 1
        return _LimitedReader(f, self._remaining)

    def end_headers(self):
        self.send_header('Accept-Ranges', 'bytes')
        super().end_headers()


class _LimitedReader:
    def __init__(self, f, n):
        self.f, self.n = f, n

    def read(self, amt=-1):
        if self.n <= 0:
            return b''
        if amt is None or amt < 0 or amt > self.n:
            amt = self.n
        data = self.f.read(amt)
        self.n -= len(data)
        return data

    def close(self):
        self.f.close()


def _mime_gz(t):
    """نوع MIME مع gzip للأصول النصية."""
    return t


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 128

    def handle_error(self, request, client_address):
        """انقطاع العميل ليس خطأً — لا نطبع أثرًا مزعجًا في السجل."""
        import sys as _s
        et = _s.exc_info()[0]
        if et and issubclass(et, (BrokenPipeError, ConnectionResetError)):
            return
        super().handle_error(request, client_address)


if __name__ == '__main__':
    httpd = Server((HOST, PORT), Handler)
    print(f'نور القرآن — خادم يدعم Range وgzip على {HOST}:{PORT} (الجذر: {ROOT})', flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print('\nإيقاف الخادم…', flush=True)
    finally:
        httpd.server_close()
