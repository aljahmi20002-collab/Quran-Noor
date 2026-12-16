#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_video_folders.py — يُنشئ مجلد فيديو لكل سورة (114) ويضع فيه صورة الآية الأولى كـ poster.

    python3 tools/make_video_folders.py                      # مجلدات فقط + poster (بلا فيديو)
    python3 tools/make_video_folders.py --root assets/videos # المسار الافتراضي نفسه
    python3 tools/make_video_folders.py --root /tmp/videodirs --names   # أسماء وصفيّة: 001-الفاتحة
    python3 tools/make_video_folders.py --no-fit             # نسخ الصورة كما هي بلا مطابقة 1280×720
    python3 tools/make_video_folders.py --dry-run

الافتراضي: <root>/<n>/poster.jpg  — بصيغة JPEG بمقاس 1280×720 (مقاس الفيديو) عبر قصّ مركزي.
لا يحذف أي فيديو موجود ولا يلمس surah.mp4.
"""
import argparse
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import noor_paths as P

W, H = 1280, 720
QUALITY = 92


def first_image(s):
    """صورة الآية الأولى: assets/images/<img>/1.jpg (مع بديل أول ملف في المجلد)."""
    folder = s.get('img')
    if not folder:
        return None
    d = os.path.join(P.IMAGES, folder)
    cand = os.path.join(d, '1.jpg')
    if os.path.isfile(cand):
        return cand
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            if f.lower().endswith(('.jpg', '.jpeg', '.png')):
                return os.path.join(d, f)
    return None


def make_poster(src, dst, fit=True, quality=QUALITY):
    if fit:
        from PIL import Image
        with Image.open(src) as im:
            im = im.convert('RGB')
            r = max(W / im.width, H / im.height)
            nw, nh = max(W, round(im.width * r)), max(H, round(im.height * r))
            im = im.resize((nw, nh), Image.LANCZOS)
            l, t = (nw - W) // 2, (nh - H) // 2
            im = im.crop((l, t, l + W, t + H))
            tmp = dst + '.tmp'
            im.save(tmp, 'JPEG', quality=quality, optimize=True, progressive=True)
        os.replace(tmp, dst)
    else:
        shutil.copy2(src, dst)


def folder_name(s, names):
    if not names:
        return str(s['n'])
    return f"{s['n']:03d}-{s['name']}"


def main():
    ap = argparse.ArgumentParser(description='إنشاء مجلدات الفيديو الـ114 مع بوستر = صورة الآية الأولى')
    ap.add_argument('--root', default=P.VIDEOS, help='المجلد الجذر (افتراضيًا assets/videos)')
    ap.add_argument('--names', action='store_true', help='أسماء وصفيّة: 001-الفاتحة')
    ap.add_argument('--no-fit', dest='no_fit', action='store_true', help='نسخ الصورة كما هي')
    ap.add_argument('--quality', type=int, default=QUALITY)
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    if not a.no_fit:
        try:
            from PIL import Image  # noqa: F401
        except ImportError:
            print('❌ المطابقة تحتاج Pillow — أو استخدم --no-fit')
            return 2

    data = P.load_data()
    made = posters = exists = fail = 0
    for s in data:
        d = os.path.join(a.root, folder_name(s, a.names))
        dst = os.path.join(d, 'poster.jpg')
        if a.dry_run:
            print(f"  → {d}/poster.jpg")
            continue
        try:
            if os.path.isdir(d):
                exists += 1
            else:
                os.makedirs(d, exist_ok=True)
                made += 1
            src = first_image(s)
            if not src:
                print(f"  ✗ {s['n']:>3} {s['name']}: لا صورة أولى")
                fail += 1
                continue
            make_poster(src, dst, fit=not a.no_fit, quality=a.quality)
            posters += 1
        except Exception as e:
            print(f"  ✗ {s['n']:>3} {s['name']}: {type(e).__name__}: {e}")
            fail += 1

    if a.dry_run:
        print(f'\nعرض فقط — {len(data)} مجلدًا في {a.root}')
        return 0
    print(f"\nالمجلدات: أنشأتُ {made} · موجودة {exists} · من الإجمالي {len(data)}")
    print(f"البوسترات: {posters} · فشل: {fail}  →  {os.path.relpath(a.root, P.ROOT) if a.root.startswith(P.ROOT) else a.root}")
    return 0 if fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
