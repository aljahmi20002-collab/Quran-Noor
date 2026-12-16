#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""drive_upload.py — رفع ملفات المنظومة إلى Google Drive عبر واجهة REST مباشرة.

لماذا؟ لأن أداة الرفع داخل المحادثة تحدّها 100 MB للملف الواحد، ولدينا مشروع 2.1 GB.
هذا السكربت يرفع بدعم «الرفع القابل للاستئناف» (resumable) على دفعات 256KiB كما يشترط Google،
ويتجاوز أي حدّ للحجم، ويعمل من السيرفر مباشرة.

الإعداد (مرة واحدة):
  1) console.cloud.google.com → مشروع جديد → تفعيل «Google Drive API».
  2) شاشة الموافقة OAuth (خارجي/Testing) → أضف بريدك كمستخدم تجريبي.
  3) بيانات الاعتماد → معرّف عميل OAuth → تطبيق سطح مكتب → حمّل client_secret.json.
  4) python3 tools/drive_upload.py --auth client_secret.json     # يفتح رابطًا للسماح مرة واحدة
     يُحفظ التوكن في ~/.config/noor/token.json

الاستخدام:
  python3 tools/drive_upload.py --zip quran_app.zip --folder-name noor-quran --to-folder 1QyWI...
  python3 tools/drive_upload.py --file assets/credits.json --folder-name meta
  python3 tools/drive_upload.py --tree . --folder-name noor-quran      # يرفع الشجرة كاملة
"""
import os, sys, json, time, base64, hashlib, argparse, urllib.parse, urllib.request, urllib.error

CONF_DIR = os.path.expanduser('~/.config/noor')
TOKEN_P = os.path.join(CONF_DIR, 'token.json')
SECRET_P = os.path.join(CONF_DIR, 'client_secret.json')
SCOPE = 'https://www.googleapis.com/auth/drive'
API = 'https://www.googleapis.com/drive/v3'
UP = 'https://www.googleapis.com/upload/drive/v3'
CHUNK = 256 * 1024          # الحد الأدنى الذي يفرضه Google لمضاعفات الدفعات


# ────────────────────────── OAuth ──────────────────────────
def _post(url, data, headers=None):
    h = {'Content-Type': 'application/x-www-form-urlencoded'}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=data.encode(), headers=h)
    return json.loads(urllib.request.urlopen(req, timeout=60).read())


def save_token(tok):
    os.makedirs(CONF_DIR, exist_ok=True)
    json.dump(tok, open(TOKEN_P, 'w'))
    os.chmod(TOKEN_P, 0o600)


def load_token():
    if not os.path.exists(TOKEN_P):
        return None
    tok = json.load(open(TOKEN_P))
    if time.time() < tok.get('expires_at', 0) - 60:
        return tok
    # تجديد
    sec = json.load(open(SECRET_P))
    inst = sec.get('installed') or sec.get('web')
    body = urllib.parse.urlencode({
        'client_id': inst['client_id'], 'client_secret': inst['client_secret'],
        'refresh_token': tok['refresh_token'], 'grant_type': 'refresh_token'})
    r = _post(inst['token_uri'], body)
    tok.update(access_token=r['access_token'], expires_at=time.time() + r.get('expires_in', 3600))
    save_token(tok)
    return tok


def do_auth(secret_path):
    os.makedirs(CONF_DIR, exist_ok=True)
    sec = json.load(open(secret_path))
    json.dump(sec, open(SECRET_P, 'w'))
    inst = sec.get('installed') or sec.get('web')
    if 'redirect_uris' not in inst or not inst['redirect_uris']:
        inst['redirect_uris'] = ['http://localhost:8765']
    redirect = inst['redirect_uris'][0]
    q = urllib.parse.urlencode({
        'client_id': inst['client_id'], 'redirect_uri': redirect, 'response_type': 'code',
        'scope': SCOPE, 'access_type': 'offline', 'prompt': 'consent'})
    print('\nافتح هذا الرابط في المتصفح ووافق، ثم انسخ الكود الظاهر في الصفحة:\n')
    print(f"{inst['auth_uri']}?{q}\n")
    code = input('الصق الكود: ').strip()
    body = urllib.parse.urlencode({
        'code': code, 'client_id': inst['client_id'], 'client_secret': inst['client_secret'],
        'redirect_uri': redirect, 'grant_type': 'authorization_code'})
    r = _post(inst['token_uri'], body)
    save_token({'access_token': r['access_token'],
                'refresh_token': r.get('refresh_token', ''),
                'expires_at': time.time() + r.get('expires_in', 3600)})
    print('تم حفظ التوكن في', TOKEN_P)


# ────────────────────────── Drive API ──────────────────────────
def api(method, path, body=None, raw=False):
    tok = load_token()
    if not tok:
        sys.exit('لا يوجد توكن. شغّل: --auth client_secret.json')
    h = {'Authorization': 'Bearer ' + tok['access_token']}
    data = None
    if body is not None:
        h['Content-Type'] = 'application/json'
        data = json.dumps(body).encode()
    req = urllib.request.Request(API + path, data=data, headers=h, method=method)
    r = urllib.request.urlopen(req, timeout=180)
    b = r.read()
    return b if raw else (json.loads(b) if b else {})


def ensure_folder(name, parent=None):
    q = f"name='{name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
    if parent:
        q += f" and '{parent}' in parents"
    res = api('GET', '/files?' + urllib.parse.urlencode({'q': q, 'fields': 'files(id,name)'}))
    if res.get('files'):
        return res['files'][0]['id']
    body = {'name': name, 'mimeType': 'application/vnd.google-apps.folder'}
    if parent:
        body['parents'] = [parent]
    return api('POST', '/files?fields=id', body)['id']


def list_folder(folder_id):
    """يعيد {name: (id, size)} للأبناء المباشرين."""
    out, token = {}, None
    while True:
        params = {'q': f"'{folder_id}' in parents and trashed=false",
                  'fields': 'nextPageToken,files(id,name,size,mimeType)', 'pageSize': 1000}
        if token:
            params['pageToken'] = token
        res = api('GET', '/files?' + urllib.parse.urlencode(params))
        for f in res.get('files', []):
            out[f['name']] = (f['id'], int(f.get('size', 0) or 0))
        token = res.get('nextPageToken')
        if not token:
            return out


def md5_of(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return base64.b64encode(h.digest()).decode()


def start_session(name, size, mime, parent):
    tok = load_token()
    meta = {'name': name}
    if parent:
        meta['parents'] = [parent]
    h = {'Authorization': 'Bearer ' + tok['access_token'],
         'Content-Type': 'application/json; charset=UTF-8',
         'X-Upload-Content-Type': mime,
         'X-Upload-Content-Length': str(size)}
    url = UP + '/files?uploadType=resumable&fields=id,name,size,md5Checksum'
    req = urllib.request.Request(url, data=json.dumps(meta).encode(), headers=h, method='POST')
    r = urllib.request.urlopen(req, timeout=120)
    return r.headers['Location']


def put_chunk(session, data, offset, total, last):
    tok = load_token()
    h = {'Authorization': 'Bearer ' + tok['access_token'],
         'Content-Length': str(len(data)),
         'X-Goog-Upload-Offset': str(offset),
         'X-Goog-Upload-Command': 'upload, finalize' if last else 'upload'}
    req = urllib.request.Request(session, data=data, headers=h, method='PUT')
    for attempt in range(5):
        try:
            r = urllib.request.urlopen(req, timeout=600)
            st = r.headers.get('X-Goog-Upload-Status', 'final')
            body = r.read()
            return st, (json.loads(body) if body else {})
        except urllib.error.HTTPError as e:
            if e.code in (500, 502, 503, 504):
                time.sleep(2 * (attempt + 1)); continue
            raise
        except Exception:
            time.sleep(2 * (attempt + 1))
    raise IOError('فشل رفع دفعة عند', offset)


def upload(path, parent, existing=None, resume_ok=True):
    name = os.path.basename(path)
    size = os.path.getsize(path)
    mime = {'.js': 'application/javascript', '.css': 'text/css', '.html': 'text/html',
            '.json': 'application/json', '.md': 'text/markdown', '.jpg': 'image/jpeg',
            '.mp3': 'audio/mpeg', '.mp4': 'video/mp4', '.zip': 'application/zip',
            '.sh': 'text/x-shellscript', '.py': 'text/x-python', '.txt': 'text/plain',
            '.conf': 'text/plain', '.service': 'text/plain'}.get(
        os.path.splitext(name)[1].lower(), 'application/octet-stream')
    if existing and name in existing:
        fid, fsize = existing[name]
        if fsize == size:
            print(f'  = موجود بنفس الحجم، تخطّي: {name}')
            return fid
        print(f'  ↑ استبدال: {name} ({fsize} → {size})')
        return update_existing(fid, path, mime, size)
    session = start_session(name, size, mime, parent)
    done = 0
    t0 = time.time()
    with open(path, 'rb') as f:
        while True:
            chunk = f.read(CHUNK)
            last = len(chunk) < CHUNK
            st, res = put_chunk(session, chunk, done, size, last)
            done += len(chunk)
            sp = done / max(0.01, time.time() - t0) / 1e6
            print(f'\r    {done/1e6:8.1f}/{size/1e6:.1f} MB  {sp:5.1f} MB/s', end='', flush=True)
            if last or st == 'final':
                break
    print(f'\n  ✓ {name}')
    return res.get('id')


def update_existing(fid, path, mime, size):
    tok = load_token()
    h = {'Authorization': 'Bearer ' + tok['access_token'],
         'Content-Type': 'application/json; charset=UTF-8',
         'X-Upload-Content-Type': mime, 'X-Upload-Content-Length': str(size)}
    url = UP + f'/files/{fid}?uploadType=resumable&fields=id,name'
    req = urllib.request.Request(url, data=b'{}', headers=h, method='PATCH')
    session = urllib.request.urlopen(req, timeout=120).headers['Location']
    done = 0
    with open(path, 'rb') as f:
        while True:
            chunk = f.read(CHUNK)
            last = len(chunk) < CHUNK
            st, res = put_chunk(session, chunk, done, size, last)
            done += len(chunk)
            if last or st == 'final':
                break
    print(f'  ✓ حُدِّث: {os.path.basename(path)}')
    return fid


SKIP_DIRS = {'.git', '__pycache__', 'node_modules', '.venv', '_backup_gen'}


def walk_upload(root, parent, dry=False, prefix=''):
    existing = list_folder(parent)
    total = 0
    for entry in sorted(os.listdir(root)):
        p = os.path.join(root, entry)
        if entry in SKIP_DIRS:
            continue
        if os.path.isdir(p):
            sub = ensure_folder(entry, parent) if not dry else None
            print(f'[{prefix}{entry}/]' + (' (معاينة)' if dry else ''))
            walk_upload(p, sub, dry, prefix + entry + '/')
        else:
            sz = os.path.getsize(p)
            total += sz
            if dry:
                mark = '=' if (entry in existing and existing[entry][1] == sz) else '+'
                print(f'  {mark} {entry}  {sz/1e6:.2f} MB')
            else:
                upload(p, parent, existing)
    return total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--auth', help='مسار client_secret.json (مرة واحدة)')
    ap.add_argument('--zip', help='ملف ZIP واحد لرفعه')
    ap.add_argument('--file', help='ملف واحد')
    ap.add_argument('--tree', help='مجلد لرفعه شجريًا')
    ap.add_argument('--folder-name', default='noor-quran')
    ap.add_argument('--to-folder', default=None, help='معرّف مجلد أب في Drive (اختياري)')
    ap.add_argument('--dry', action='store_true', help='معاينة فقط بدون رفع')
    a = ap.parse_args()

    if a.auth:
        do_auth(a.auth); return

    parent = ensure_folder(a.folder_name, a.to_folder) if not a.dry else None
    if a.tree:
        if a.dry:
            tot = 0
            for r, d, fs in os.walk(a.tree):
                d[:] = [x for x in d if x not in SKIP_DIRS]
                tot += sum(os.path.getsize(os.path.join(r, f)) for f in fs)
            print(f'المجموع: {tot/1e9:.2f} GB في {a.tree}')
            return
        walk_upload(a.tree, parent)
    elif a.zip:
        upload(a.zip, parent, list_folder(parent) if parent else {})
    elif a.file:
        upload(a.file, parent, list_folder(parent) if parent else {})
    else:
        ap.print_help()


if __name__ == '__main__':
    main()
