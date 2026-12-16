#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_posters.py — بناء بوستر كل سورة داخل مجلد فيديو السورة.

المصدر (بالأولوية):
  1) assets/posters_suar/16x9/<NNN>.jpg — بوستر «سُوَر» الرسمي 16:9 (من suar-images)
  2) assets/posters3d/<NNN>.jpg         — بوستر 3D السينمائي (من quran3d/16x9)
  3) assets/images/<img>/1.jpg          — الاحتياط: صورة الآية الأولى (imgSrc(s,1))

    python3 tools/make_posters.py                  # كل السور (114)
    python3 tools/make_posters.py --surahs 1,18,112
    python3 tools/make_posters.py --dry-run        # عرض ما سيحدث دون كتابة
    python3 tools/make_posters.py --force          # تجاوز الموجود
    python3 tools/make_posters.py --name cover.jpg # اسم آخر للبوستر
    python3 tools/make_posters.py --no-fit         # نسخ البايتات كما هي بلا مطابقة 1280×720

السلوك:
- المصدر: assets/posters_suar/16x9/<NNN>.jpg ثم assets/posters3d/<NNN>.jpg ثم assets/images/<img>/1.jpg
- الهدف:  assets/videos/<n>/poster.jpg
- إن كان الهدف مطابقًا للمصدر (نفس المقاس/الجودة ونفس البكسلات) يُتخطّى،
  ولذلك يمكن إعادة تشغيله آمنًا في أي وقت (idempotent).
- الافتراضي: مطابقة أبعاد الفيديو 1280×720 (cover + قصّ مركزي) بجودة عالية،
  لأن بعض مشغّلات الفيديو تُسيء عرض البوستر غير المطابق للنسبة.
  مع --no-fit يُنسخ الملف كما هو (بايت ببايت).
"""
import argparse
import hashlib
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import noor_paths as P

W, H = 1280, 720          # أبعاد فيديوهات المشروع
POSTER_QUALITY = 92
SIG_TOL = 6.0             # متوسط فرق مسموح (0-255) بين بصمتي المصدر والبوستر


def md5(path, chunk=1 << 20):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for blk in iter(lambda: f.read(chunk), b''):
            h.update(blk)
    return h.hexdigest()


def _cover_sig(img, size=(32, 18)):
    """بصمة بصرية متسامحة (تحويل رمادي متوسط 32×18) بعد قصّ cover إلى 16:9.

    المقارنة على *المحتوى* لا الملف: اختلاف الترميز/إعادة الضغط لا يُفسدها.
    """
    from PIL import Image
    im = img.convert('RGB')
    tr = size[0] / size[1]
    w, h = im.size
    if w / h > tr:                      # أعرض من اللازم ⇒ قصّ الجانبين
        nw = round(h * tr)
        im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:                               # أطول من اللازم ⇒ قصّ أعلى/أسفل
        nh = round(w / tr)
        im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    return im.convert('L').resize(size, Image.BOX)


def md5_bytes(b):
    return hashlib.md5(b).hexdigest()


def is_current(src, dst, no_fit, quality):
    """هل البوستر الحالي مطابق للمطلوب؟ (نفس المقاس/الجودة + نفس الصورة)"""
    if not os.path.isfile(dst):
        return False
    if no_fit:
        return os.path.getsize(dst) == os.path.getsize(src) and md5(src) == md5(dst)
    try:
        from PIL import Image
        with Image.open(src) as a, Image.open(dst) as b:
            if b.size != (W, H):
                return False
            sa = _cover_sig(a).tobytes()
            sb = _cover_sig(b).tobytes()
            diff = sum(abs(x - y) for x, y in zip(sa, sb)) / len(sa)
            return diff <= SIG_TOL
    except Exception:
        return False


def make_fitted(src, dst, quality=POSTER_QUALITY):
    """ينسخ الصورة مع قصّ مركزي (cover) إلى 1280×720 — بلا تشويه للنسبة."""
    from PIL import Image
    with Image.open(src) as im:
        im = im.convert('RGB')
        scale = max(W / im.width, H / im.height)
        nw, nh = max(W, round(im.width * scale)), max(H, round(im.height * scale))
        im = im.resize((nw, nh), Image.LANCZOS)
        left, top = (nw - W) // 2, (nh - H) // 2
        im = im.crop((left, top, left + W, top + H))
        tmp = dst + '.tmp'
        im.save(tmp, 'JPEG', quality=quality, optimize=True, progressive=True)
    os.replace(tmp, dst)


def poster3d_path(s):
    """بوستر السورة الرسمي (16:9) إن وُجد: posters_suar/16x9 ثم posters3d."""
    for d in (('posters_suar', '16x9'), ('posters3d',)):
        p = os.path.join(P.ASSETS, *d, f"{s['n']:03d}.jpg")
        if os.path.isfile(p):
            return p
    return None


def first_image(data, s):
    """مصدر البوستر: posters3d/<NNN>.jpg ثم صورة الآية الأولى."""
    p3 = poster3d_path(s)
    if p3:
        return p3
    folder = s.get('img')
    cands = []
    if folder:
        cands.append(os.path.join(P.IMAGES, folder, '1.jpg'))
        # بديل: أول ملف موجود داخل المجلد
        d = os.path.join(P.IMAGES, folder)
        if os.path.isdir(d):
            jpgs = sorted(f for f in os.listdir(d) if f.lower().endswith(('.jpg', '.jpeg', '.png')))
            if jpgs:
                cands.append(os.path.join(d, jpgs[0]))
    for c in cands:
        if os.path.isfile(c):
            return c
    return None


def main():
    ap = argparse.ArgumentParser(description='نسخ صورة الآية الأولى كبوستر داخل مجلد فيديو السورة')
    ap.add_argument('--surahs', help='أرقام سور مفصولة بفواصل (افتراضيًا: كل السور)')
    ap.add_argument('--dry-run', action='store_true', help='عرض دون كتابة')
    ap.add_argument('--force', action='store_true', help='استبدال البوستر الموجود دائمًا')
    ap.add_argument('--name', default='poster.jpg', help='اسم ملف البوستر (افتراضيًا poster.jpg)')
    ap.add_argument('--no-fit', dest='no_fit', action='store_true',
                    help='نسخ البايتات كما هي بلا مطابقة 1280×720')
    ap.add_argument('--quality', type=int, default=POSTER_QUALITY, help='جودة JPEG عند المطابقة (افتراضيًا 92)')
    a = ap.parse_args()

    data = P.load_data()
    if a.surahs:
        want = set()
        for part in a.surahs.replace(' ', '').split(','):
            if not part:
                continue
            if '-' in part:
                lo, hi = part.split('-', 1)
                want.update(range(int(lo), int(hi) + 1))
            else:
                want.add(int(part))
        data = [s for s in data if s['n'] in want]
        missing = want - {s['n'] for s in data}
        if missing:
            print('⚠ أرقام غير موجودة:', sorted(missing))

    if not a.no_fit:
        try:
            from PIL import Image  # noqa: F401
        except ImportError:
            print('❌ المطابقة تحتاج Pillow:  python3 -m pip install Pillow')
            print('   أو شغّل مع --no-fit لنسخ الملفات كما هي.')
            return 2

    ok = skip = miss = fail = 0
    for s in data:
        src = first_image(data, s)
        out_dir = os.path.join(P.VIDEOS, str(s['n']))
        dst = os.path.join(out_dir, a.name)
        if not src:
            print(f"  ✗ {s['n']:>3} {s['name']}: لا صورة أولى")
            miss += 1
            continue
        if is_current(src, dst, a.no_fit, a.quality) and not a.force:
            skip += 1
            continue
        if a.dry_run:
            print(f"  → {s['n']:>3} {s['name']}: {os.path.relpath(src, P.ROOT)} ⇒ "
                  f"{os.path.relpath(dst, P.ROOT)}{' (موجود)' if os.path.isfile(dst) else ''}")
            ok += 1
            continue
        try:
            os.makedirs(out_dir, exist_ok=True)
            if a.no_fit:
                shutil.copy2(src, dst)
            else:
                make_fitted(src, dst, a.quality)
            ok += 1
        except Exception as e:
            print(f"  ✗ {s['n']:>3} {s['name']}: {type(e).__name__}: {e}")
            fail += 1

    verb = 'سيُكتب' if a.dry_run else 'كُتب'
    print(f"\n{'عرض فقط — ' if a.dry_run else ''}{verb}: {ok} · تُخطّي (مطابق): {skip} · "
          f"بلا صورة: {miss} · فشل: {fail}")
    return 0 if fail == 0 and miss == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
