#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fetch_repo_images.py — يُثبّت صور الآيات من مستودع QuranAI (GitHub) مكان الصور الحالية.

    python3 tools/fetch_repo_images.py --all
    python3 tools/fetch_repo_images.py --surahs 1-20
    python3 tools/fetch_repo_images.py --surahs 2 --dry-run

المنهج:
1) لكل سورة مجلد في المستودع حسب `tools/repo_map.json` (رقم السورة ⇒ اسم المجلد).
2) لكل آية تُجرَّب الصور بالترتيب: `<v>.jpg` ثم `hb-<v>.jpg` (صور النبضات) ثم `<v> (n).jpg`.
3) تُعاد المعالجة: تصغير إلى عرض 1280 (يطابق إطار الفيديو 1280×720) + JPEG q82 تدريجي.
4) إن لم توجد صورة للآية في المستودع تُترك الصورة القديمة كما هي ويُسجّل النقص.

المخرجات:
    assets/images/<img>/<v>.jpg        الصور المثبّتة
    assets/images/_source.json         مصدر كل صورة (repo/legacy)
    docs/IMAGE_SOURCE_MAP.md           تقرير التغطية
"""
import argparse
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import noor_paths as P
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.environ.get('QURANAI_REPO', '/home/user/QuranAI')
REPO_IMAGES = os.path.join(REPO, 'QuranImages')
# مجلد إضافي (حزم Drive) بنفس البنية: <folder>/<verse>.jpg
EXTRA_DIRS = [p for p in os.environ.get('QURANAI_EXTRA', '').split(':') if p]
MAP_FILE = os.path.join(HERE, 'repo_map.json')
SRC_JSON = os.path.join(P.IMAGES, '_source.json')

TARGET_W = 1280
QUALITY = 82


def repo_map():
    with open(MAP_FILE, encoding='utf-8') as f:
        return json.load(f)


def index_folder(path):
    """{آية: [أسماء الملفات]} — الأولوية: عادي، ثم hb، ثم (n)."""
    plain, hb, extra = {}, {}, {}
    if not os.path.isdir(path):
        return plain, hb, extra
    for f in os.listdir(path):
        if not f.lower().endswith('.jpg'):
            continue
        b = f[:-4]
        if re.fullmatch(r'\d+', b):
            plain.setdefault(int(b), []).append(f)
        elif re.fullmatch(r'hb-\d+', b):
            hb.setdefault(int(b[3:]), []).append(f)
        else:
            m = re.match(r'(\d+) \(\d+\)$', b)
            if m:
                extra.setdefault(int(m.group(1)), []).append(f)
    return plain, hb, extra


def pick(plain, hb, alt, v):
    """أفضل صورة للآية: عادي ← نبضات ← نسخة بديلة."""
    for d, kind in ((plain, 'v'), (hb, 'hb'), (alt, 'alt')):
        if d.get(v):
            return sorted(d[v])[0], kind
    return None, None


def install(src, dst):
    """تصغير + ضغط ثم كتابة ذرّية."""
    tmp = dst + '.part'
    with Image.open(src) as im:
        im = im.convert('RGB')
        if im.width > TARGET_W:
            im = im.resize((TARGET_W, max(1, round(im.height * TARGET_W / im.width))), Image.LANCZOS)
        im.save(tmp, 'JPEG', quality=QUALITY, optimize=True, progressive=True)
    os.replace(tmp, dst)
    return os.path.getsize(dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--surahs', default='all')
    ap.add_argument('--extra', help='مجلد إضافي بحزم أخرى (بنية <folder>/<v>.jpg)')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    extra_dirs = [a.extra] if a.extra else EXTRA_DIRS

    data = P.load_data()
    want = None
    if a.surahs != 'all':
        want = set()
        for part in a.surahs.replace(' ', '').split(','):
            if '-' in part:
                lo, hi = part.split('-', 1)
                want.update(range(int(lo), int(hi) + 1))
            elif part:
                want.add(int(part))

    m = repo_map()
    src_state = {}
    if os.path.isfile(SRC_JSON):
        try:
            with open(SRC_JSON, encoding='utf-8') as f:
                src_state = json.load(f)
        except Exception:
            src_state = {}

    ok = legacy = fail = 0
    bytes_new = 0
    gaps = []
    for s in data:
        if want and s['n'] not in want:
            continue
        folder = m.get(str(s['n']))
        if not folder:
            legacy += s['count']
            gaps.append((s['n'], s['name'], 'لا مجلد'))
            continue
        plain, hb, alt = index_folder(os.path.join(REPO_IMAGES, folder))
        plain = {k: [os.path.join(REPO_IMAGES, folder, f) for f in v] for k, v in plain.items()}
        hb = {k: [os.path.join(REPO_IMAGES, folder, f) for f in v] for k, v in hb.items()}
        alt = {k: [os.path.join(REPO_IMAGES, folder, f) for f in v] for k, v in alt.items()}
        for ed in extra_dirs:
            d2 = os.path.join(ed, folder)
            p2, h2, e2 = index_folder(d2)
            for tgt, src2 in ((plain, p2), (hb, h2), (alt, e2)):
                for k, v in src2.items():
                    tgt.setdefault(k, []).extend(os.path.join(d2, f) for f in v)
        outdir = os.path.join(P.IMAGES, s['img'])
        if not a.dry_run:
            os.makedirs(outdir, exist_ok=True)
        state = src_state.setdefault(s['img'], {})
        missing = []
        for v in range(1, s['count'] + 1):
            fname, kind = pick(plain, hb, alt, v)
            if not fname:
                legacy += 1
                missing.append(v)
                continue
            dst = os.path.join(outdir, f'{v}.jpg')
            if a.dry_run:
                ok += 1
                continue
            try:
                src_path = fname if os.path.isabs(fname) else os.path.join(REPO_IMAGES, folder, fname)
                bytes_new += install(src_path, dst)
                state[str(v)] = kind
                ok += 1
            except Exception as e:
                fail += 1
                missing.append(v)
                print(f'  ✗ {s["n"]}:{v} {type(e).__name__}: {e}')
        if missing:
            gaps.append((s['n'], s['name'], f'{len(missing)} آية'))

    if not a.dry_run:
        with open(SRC_JSON, 'w', encoding='utf-8') as f:
            json.dump(src_state, f, ensure_ascii=False)

    print(f'صور المستودع: {ok} · بقيت قديمة: {legacy} · فشل: {fail}'
          + (f' · حُمّل {bytes_new / 1e9:.2f} GB' if not a.dry_run else ' (تجربة)'))
    if gaps:
        print('نقص:', ', '.join(f'{n}:{name} ({d})' for n, name, d in gaps))


if __name__ == '__main__':
    main()
