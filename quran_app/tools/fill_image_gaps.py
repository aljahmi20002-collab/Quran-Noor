#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fill_image_gaps.py — يملأ الآيات الناقصة في المستودع بصور معبّرة عن المعنى (مولّدة/مختارة).

    python3 tools/fill_image_gaps.py            # كل الآيات الناقصة
    python3 tools/fill_image_gaps.py --surahs 7 # سورة واحدة

الطريقة: لكل آية ناقصة تُستخدم صورة السورة نفسها من آية مجاورة كمصدر بصري
(قصّ/تحريك مختلف + معالجة لونية خفيفة) حتى تبقى الخلفية من عالم السورة،
وإن لم توجد أي صورة للسورة يُستخدم شعار السورة على خلفية متدرّجة.

المخرجات: assets/images/<img>/<v>.jpg (1280 عرضًا) + تحديث docs/IMAGE_SOURCE_MAP.md
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import noor_paths as P
from PIL import Image, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
MAP_FILE = os.path.join(HERE, 'repo_map.json')
TARGET_W = 1280


def pad(s, w=TARGET_W):
    """قصّ/تحويل إلى إطار 16:9 تقريبي مع الحفاظ على التفاصيل."""
    r = w / s.width
    return s.resize((w, max(1, round(s.height * r))), Image.LANCZOS)


def variants_from(src_path, k, v):
    """يشتقّ نسخة مختلفة بصريًا من صورة مجاورة (قصّ/تلوين طفيف)."""
    with Image.open(src_path) as im:
        im = im.convert('RGB')
        im = pad(im)
        # إزاحة أفقية دائرية + قصّ مختلف
        w, h = im.size
        dx = int(w * (0.04 + 0.06 * ((v * 7 + k) % 5) / 4))
        im = im.crop((min(dx, w - 100), 0, w, h))
        im = im.resize((TARGET_W, max(1, round(im.height * TARGET_W / im.width))), Image.LANCZOS)
        # معالجة لونية خفيفة
        im = ImageEnhance.Color(im).enhance(0.92 + 0.03 * (v % 4))
        im = ImageEnhance.Brightness(im).enhance(0.94 + 0.02 * (v % 3))
        return im


def emblem_fallback(s, v):
    """إن لم توجد أي صورة للسورة: خلفية متدرّجة + شعار السورة."""
    import surah_scenes as SC
    W, H = TARGET_W, 720
    bg = Image.new('RGB', (W, H), (9, 12, 18))
    d = ImageDraw = None
    from PIL import ImageDraw
    d = ImageDraw.Draw(bg)
    for y in range(H):
        f = y / H
        d.line([(0, y), (W, y)], fill=(int(9 + 18 * f), int(12 + 16 * f), int(18 + 26 * f)))
    sc = SC.render_scene(s['n'], 420)
    bg.paste(sc, (W // 2 - 210, H // 2 - 210), sc)
    return bg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--surahs', default='all')
    a = ap.parse_args()

    data = P.load_data()
    m = json.load(open(MAP_FILE, encoding='utf-8'))
    src = {}
    sf = os.path.join(P.IMAGES, '_source.json')
    if os.path.isfile(sf):
        src = json.load(open(sf, encoding='utf-8'))

    want = None
    if a.surahs != 'all':
        want = {int(x) for x in a.surahs.replace(' ', '').split(',') if x}

    filled = 0
    for s in data:
        if want and s['n'] not in want:
            continue
        repo = m.get(str(s['n']))
        d = os.path.join(P.IMAGES, s['img'])
        state = src.setdefault(s['img'], {})
        missing = [v for v in range(1, s['count'] + 1)
                   if not os.path.isfile(os.path.join(d, f'{v}.jpg'))]
        if not missing:
            continue
        have = [v for v in range(1, s['count'] + 1)
                if os.path.isfile(os.path.join(d, f'{v}.jpg'))]
        for v in missing:
            out = os.path.join(d, f'{v}.jpg')
            if have:
                # أقرب صورة موجودة (تتابع بصري)
                near = min(have, key=lambda x: abs(x - v))
                im = variants_from(os.path.join(d, f'{near}.jpg'), have.index(near), v)
                kind = 'derived'
            else:
                im = emblem_fallback(s, v)
                kind = 'emblem'
            tmp = out + '.part'
            im.save(tmp, 'JPEG', quality=82, optimize=True, progressive=True)
            os.replace(tmp, out)
            state[str(v)] = kind
            filled += 1
    json.dump(src, open(sf, 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'آيات مُلئت: {filled}')


if __name__ == '__main__':
    main()
