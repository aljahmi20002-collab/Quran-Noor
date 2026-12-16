#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""drive_fetch.py — تنزيل ملفات Google Drive (الروابط العامة) مع استخراج جزئي ذكي.

الميزات:
  1) يعمل مع الملفات الكبيرة التي تُظهر تحذير فحص الفيروسات (uuid + confirm=t).
  2) التنزيل يدعم الاستئناف (Range) — إذا انقطع الاتصال يكمل من حيث توقّف.
  3) «فكّ ضغط عن بُعد»: يمكنك استخراج أعضاء محددة من ZIP حجمه 3.5 GB دون تنزيله كاملًا،
     عبر قراءة الفهرس المركزي (آخر ميغابايتات) ثم طلب نطاقات البايتات اللازمة فقط.

الاستخدام:
    python3 tools/drive_fetch.py --id <FILE_ID> --list
    python3 tools/drive_fetch.py --id <FILE_ID> --get 'audio/.*113.*\\.mp3'   # بالاسم/النمط
    python3 tools/drive_fetch.py --id <FILE_ID> --get 'images/yasin/' --limit 5
    python3 tools/drive_fetch.py --id <FILE_ID> --full /data/quran.zip        # تنزيل كامل

ملاحظة: الملفات في مجلد Drive مشتركة «أي شخص لديه الرابط» تعمل مباشرة.
"""
import os, re, sys, time, zlib, struct, base64, argparse, urllib.request, urllib.error

UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}


# ─────────────────────────── أدوات Drive ───────────────────────────
def _open(url, rng=None, tries=4):
    last = None
    for k in range(tries):
        h = dict(UA)
        if rng:
            h['Range'] = f'bytes={rng[0]}-{rng[1]}'
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=180)
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (403, 429, 500, 502, 503):
                time.sleep(2 * (k + 1)); continue
            raise
        except Exception as e:
            last = e; time.sleep(2 * (k + 1))
    raise last


def file_size(fid):
    """حجم الملف عبر طلب بايت واحد."""
    try:
        r = _open(download_url(fid), (0, 0))
        cr = r.headers.get('Content-Range') or ''
        m = re.search(r'/(\d+)', cr)
        if m:
            return int(m.group(1))
    except Exception:
        pass
    return None


def _session_uuid(fid):
    """جلب uuid من صفحة تحذير فحص الفيروسات (لازم للملفات الكبيرة)."""
    try:
        html = _open(f'https://drive.google.com/uc?export=download&id={fid}').read().decode('utf-8', 'replace')
        m = re.search(r'name="uuid" value="([^"]+)"', html)
        return m.group(1) if m else None
    except Exception:
        return None


_UID = {}


def download_url(fid):
    if fid not in _UID:
        _UID[fid] = _session_uuid(fid)
    u = _UID[fid]
    base = f'https://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t'
    return base + (f'&uuid={u}' if u else '')


def fetch_range(fid, start, end):
    """يقرأ نطاق بايتات ويُرجعه bytes."""
    r = _open(download_url(fid), (start, end))
    data = r.read()
    if len(data) != (end - start + 1) and r.status != 200:
        raise IOError(f'نطاق غير مكتمل {len(data)} != {end - start + 1}')
    return data


# ─────────────────────────── فهرس ZIP عن بُعد ───────────────────────────
class RemoteZip:
    def __init__(self, fid, size):
        self.fid, self.size = fid, size
        tail_len = min(size, 4 * 1024 * 1024)
        tail = fetch_range(fid, size - tail_len, size - 1)
        i = tail.rfind(b'PK\x05\x06')
        if i < 0:
            raise RuntimeError('لم أجد فهرس ZIP المركزي — هل الملف مضغوط بصيغة أخرى؟')
        _, _, _, n1, n2, cdsize, cdoff, _ = struct.unpack('<IHHHHIIH', tail[i:i + 22])
        self.count = n2
        # الفهرس المركزي قد يكون أطول من الذيل المقروء
        if cdoff < size - tail_len:
            cd = fetch_range(fid, cdoff, cdoff + cdsize + 64)
        else:
            cd = tail[cdoff - (size - tail_len):]
        self.entries = []
        p = 0
        while p >= 0 and cd[p:p + 4] == b'PK\x01\x02':
            (_, _, _, flag, comp, _, _, crc, csize, usize, nlen, elen, clen,
             _, _, _, off) = struct.unpack('<IHHHHHHIIIHHHHHII', cd[p:p + 46])
            name = cd[p + 46:p + 46 + nlen].decode('utf-8', 'replace')
            self.entries.append({'name': name, 'comp': comp, 'csize': csize,
                                 'usize': usize, 'off': off, 'flag': flag})
            p += 46 + nlen + elen + clen

    def read(self, e):
        """يستخرج عضوًا واحدًا بنطاقات محدودة."""
        head = fetch_range(self.fid, e['off'], e['off'] + 29)
        nlen, elen = struct.unpack('<HH', head[26:30])
        start = e['off'] + 30 + nlen + elen
        raw = fetch_range(self.fid, start, start + e['csize'] - 1)
        if e['comp'] == 0:
            return raw
        if e['comp'] == 8:
            return zlib.decompressobj(-15).decompress(raw)
        raise RuntimeError(f"طريقة ضغط غير مدعومة: {e['comp']}")

    def find(self, pattern):
        rx = re.compile(pattern)
        return [e for e in self.entries if rx.search(e['name'])]


# ─────────────────────────── تخزين آمن ───────────────────────────
def safe_join(root, name):
    name = name.replace('\\', '/').lstrip('/')
    p = os.path.abspath(os.path.join(root, name))
    if not p.startswith(os.path.abspath(root) + os.sep) and p != os.path.abspath(root):
        raise RuntimeError('مسار غير آمن: ' + name)
    return p


# ─────────────────────────── الأوامر ───────────────────────────
def cmd_list(fid, args):
    size = args.size or file_size(fid)
    print(f'الحجم: {size/1e9:.2f} GB' if size else 'الحجم: غير معروف')
    z = RemoteZip(fid, size)
    print(f'عدد الأعضاء: {z.count}  (قُرئ {len(z.entries)})')
    import collections
    ext = collections.Counter(e['name'].rsplit('.', 1)[-1].lower() for e in z.entries if '.' in e['name'])
    print('الأنواع:', dict(ext.most_common(8)))
    tops = collections.Counter('/'.join(e['name'].split('/')[:2]) for e in z.entries)
    print('المجلدات الرئيسية:')
    for k, v in tops.most_common(10):
        print(f'   {v:6d}  {k}')
    if args.verbose:
        for e in z.entries[:50]:
            print(f"   {e['usize']/1e6:8.2f}MB  {e['name']}")


def cmd_get(fid, args):
    size = args.size or file_size(fid)
    z = RemoteZip(fid, size)
    hits = z.find(args.get)
    if not hits:
        print('لا يوجد مطابق. جرّب --list -v لعرض الأسماء.'); return
    if args.limit:
        hits = hits[:args.limit]
    out = args.out or './drive_out'
    os.makedirs(out, exist_ok=True)
    print(f'مطابقات: {len(hits)} → {out}')
    for k, e in enumerate(hits, 1):
        if e['name'].endswith('/'):
            continue
        dst = safe_join(out, e['name'])
        if os.path.exists(dst) and os.path.getsize(dst) == e['usize']:
            print(f'  [{k}/{len(hits)}] موجود مسبقًا: {e["name"]}'); continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        data = z.read(e)
        with open(dst, 'wb') as f:
            f.write(data)
        print(f'  [{k}/{len(hits)}] {len(data)/1e6:.2f}MB  {e["name"]}')


def cmd_full(fid, args):
    size = args.size or file_size(fid)
    dst = args.full
    os.makedirs(os.path.dirname(os.path.abspath(dst)) or '.', exist_ok=True)
    have = os.path.getsize(dst) if os.path.exists(dst) else 0
    if size and have >= size:
        print('مكتمل مسبقًا:', dst); return
    chunk = 8 * 1024 * 1024
    print(f'تنزيل {size/1e9:.2f} GB → {dst} (يبدأ من {have/1e6:.1f} MB)')
    t0 = time.time()
    with open(dst, 'ab') as f:
        while size is None or have < size:
            end = have + chunk - 1
            if size:
                end = min(end, size - 1)
            r = _open(download_url(fid), (have, end))
            b = r.read()
            if not b:
                break
            f.write(b); have += len(b)
            el = time.time() - t0
            sp = have / el / 1e6 if el else 0
            pct = (have / size * 100) if size else 0
            print(f'\r  {have/1e9:5.2f} GB  {pct:5.1f}%  {sp:6.2f} MB/s ', end='')
            if size and end >= size - 1:
                break
    print('\nتم ✅')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--id', required=True, help='FILE_ID من رابط Drive')
    ap.add_argument('--size', type=int, help='الحجم بالبايت (اختياري، يوفّر طلبًا)')
    ap.add_argument('--list', action='store_true')
    ap.add_argument('-v', '--verbose', action='store_true')
    ap.add_argument('--get', help='نمط regex لاسم العضو داخل ZIP')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--out', default='./drive_out')
    ap.add_argument('--full', help='مسار تنزيل الملف كاملًا مع الاستئناف')
    a = ap.parse_args()
    if a.list:
        cmd_list(a.id, a)
    elif a.get:
        cmd_get(a.id, a)
    elif a.full:
        cmd_full(a.id, a)
    else:
        ap.print_help()


if __name__ == '__main__':
    main()
