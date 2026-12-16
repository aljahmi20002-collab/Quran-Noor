#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_missing_images.py — توليد صور الآيات الناقصة بنفس أسلوب الأرشيف.

الأسلوب مطابق لخطّ المعالجة الأصلي (tools/fill_images.py grade):
  • دقّة 1408×768، قصّ من الوسط لملء الإطار
  • إشباع +12% وتضاد +16% وسطوع 78% (مزاج داكن)
  • صبغة ذهبية دافئة + ظلال مزرقة، تدرّج داكن أعلى الصورة، تعتيم أطراف
  • نقش هندسي ذهبي دقيق في الأعلى (نفس روح صور البقرة/يس) يتغيّر حسب موضوع السورة

المحتوى يُصنع برمجيًا من طبقات: سماء/نجوم، نجوم متلألئة، سُحب ضوئية،
سلاسل جبال/كثبان، بحر/نهر، كتل أرضية، وأشعّة. لا صور مولّدة عشوائيًا،
لذا كل آية تحصل على صورة فريدة (بذرة عشوائية = رقم السورة × 1000 + رقم الآية).

الاستخدام:
    python3 tools/gen_missing_images.py --dry            # يسرد السور/العدد فقط
    python3 tools/gen_missing_images.py --surahs 7,11     # سور محددة
    python3 tools/gen_missing_images.py                  # كل الناقص
    python3 tools/gen_missing_images.py --style-check 7 1  # صورة تجريبية واحدة
"""
import os, sys, json, math, re, argparse, random, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

W, H = 1408, 768
APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(APP, 'tools')

# ───────────────────────── أدوات مساعدة ─────────────────────────
def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    return t * t * (3 - 2 * t)


def vgrad(w, h, top, bot):
    """تدرّج رأسي بين لونين."""
    ys = np.linspace(0, 1, h)[:, None, None]
    arr = np.array(top, float) * (1 - ys) + np.array(bot, float) * ys
    return np.repeat(arr, w, axis=1)


def radial(w, h, cx, cy, r, soft=1.0):
    """قناع دائري متلاشٍ."""
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - cx) / r) ** 2 + ((yy - cy) / r) ** 2)
    m = np.clip(1 - d, 0, 1) ** soft
    return m


def to_img(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def fbm(w, h, octaves=5, seed=0, base=4):
    """ضجيج كسوري ناعم عبر تجميع ضجيج عشوائي بمقاييس متعددة."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), float)
    amp, tot, freq = 1.0, 0.0, base
    for _ in range(octaves):
        gh, gw = max(2, int(freq * h / w / 2)), max(2, int(freq / 2))
        g = rng.random((gh, gw))
        layer = np.array(Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float) / 255
        out += layer * amp
        tot += amp
        amp *= 0.5
        freq *= 2
    return out / tot


# ───────────────────────── عناصر المشهد ─────────────────────────
def sky(rng, palette):
    """سماء سينمائية: تدرّج + سُحب كسورية مُضاءة من مصدر الضوء + ضباب أفق."""
    top, horizon, bottom = palette['sky']
    arr = vgrad(W, H, top, horizon)
    b = np.clip((np.linspace(0, 1, H) - 0.30) / 0.70, 0, 1)[:, None, None]
    arr = arr * (1 - b) + np.array(bottom, float) * b

    # طبقتان من السحب بمقياسين مختلفين (سُحب عالية + سُحب منخفضة)
    for scale, seed_off, strength, sharp in ((2, 11, 0.85, 2.0), (5, 29, 0.55, 2.6)):
        cl = fbm(W, H, 6, rng.integers(1e6) + seed_off, base=scale)
        cl = np.clip((cl - 0.44) * sharp, 0, 1) ** 1.5
        # إضاءة: السحب العلوية أفتح، والأقرب لمصدر الضوء أسطع
        shade = np.clip(0.35 + 1.15 * (1 - np.linspace(0, 1, H))[:, None], 0, 1.6)
        cc = np.array(palette['cloud'], float) * shade[..., None]
        arr = arr * (1 - cl[..., None] * strength) + cc * cl[..., None] * strength

    # ضباب أفق يذوّب الحدود
    haze = np.exp(-((np.linspace(0, 1, H) - 0.72) ** 2) / 0.012)[:, None, None]
    arr = arr * (1 - haze * 0.45) + np.array(palette['horizon_haze'], float) * haze * 0.45
    return arr


def stars(rng, arr, palette, count=240, dense_y=0.55):
    h, w = arr.shape[:2]
    for _ in range(count):
        x = rng.integers(0, w); y = int(rng.integers(0, h * dense_y))
        r = rng.random() ** 3 * 2.2 + 0.4
        c = np.array([255, 245, 225], float) * rng.uniform(0.5, 1.0)
        y0, y1 = max(0, int(y - r)), min(h, int(y + r) + 1)
        x0, x1 = max(0, int(x - r)), min(w, int(x + r) + 1)
        if y1 <= y0 or x1 <= x0:
            continue
        arr[y0:y1, x0:x1] = arr[y0:y1, x0:x1] * 0.35 + c * 0.65
    neb = fbm(W, H, 4, rng.integers(1e6), base=2)
    neb = np.clip((neb - 0.5) * 2.4, 0, 1) ** 2
    tint = np.array(palette['nebula'], float)
    arr = arr * (1 - neb[..., None] * 0.35) + tint * neb[..., None] * 0.35
    return arr


def light_rays(arr, cx, cy, n=9, spread=150, strength=0.55, rng=None):
    """أشعّة ضوئية ناعمة من نقطة."""
    h, w = arr.shape[:2]
    ray = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(ray)
    for i in range(n):
        a = math.radians(-90 + (i - n / 2) * (spread / max(1, n)))
        ln = max(w, h) * 1.5
        x2 = cx + math.cos(a) * ln; y2 = cy + math.sin(a) * ln
        wdt = 6 + (i % 3) * 7
        d.polygon([(cx, cy), (x2, y2 - wdt), (x2, y2 + wdt)], fill=int(50 + 40 * rng.random()))
    ray = ray.filter(ImageFilter.GaussianBlur(26))
    m = np.array(ray, float)[..., None] / 255 * strength
    return arr + m * np.array([255, 214, 150], float)


def glow(arr, cx, cy, r, strength=0.9, color=(255, 226, 176)):
    m = radial(W, H, cx, cy, r, 1.6)[..., None] * strength
    return arr * (1 - m * 0.5) + np.array(color, float) * m * 0.5


def ridge_line(x, w, h, base_y, amp, seed, freq=2.2, sharp=1.0):
    """خط سلسلة جبال عبر ضجيج جيبي."""
    rng = np.random.default_rng(seed)
    ph = rng.random(4) * 6.28
    t = np.linspace(0, 1, w)
    y = base_y + amp * (
        0.55 * np.sin(t * freq * 6.28 + ph[0]) +
        0.3 * np.sin(t * freq * 13 + ph[1]) +
        0.15 * np.sin(t * freq * 27 + ph[2]))
    y = base_y + (y - y.mean()) * sharp
    return y


def mountains(rng, arr, palette, layers=3):
    h, w = arr.shape[:2]
    for k in range(layers):
        depth = k / max(1, layers - 1)
        base_y = lerp(H * 0.66, H * 0.92, depth)
        amp = lerp(H * 0.10, H * 0.045, depth)
        ys = ridge_line(0, w, h, base_y, amp, rng.integers(1e6), freq=lerp(1.1, 2.4, depth))
        col = np.array(palette['ground'], float) * lerp(0.55, 1.25, depth)
        mask = np.zeros((h, w), bool)
        for x in range(w):
            yy = int(max(0, min(h - 1, ys[x])))
            mask[yy:, x] = True
        # تعبئة ساخنة/باردة حسب العمق
        shade = np.linspace(1.18, 0.72, h)[:, None, None]
        arr = np.where(mask[..., None], arr * 0.25 + col * shade * 0.75, arr)
    return arr


def dunes(rng, arr, palette):
    h, w = arr.shape[:2]
    for k in range(3):
        base_y = lerp(H * 0.68, H * 0.95, k / 2)
        ys = ridge_line(0, w, h, base_y, H * (0.06 - k * 0.012), rng.integers(1e6), freq=0.9 + k * 0.5, sharp=0.8)
        col = np.array(palette['ground'], float) * (0.75 + 0.28 * k)
        mask = np.zeros((h, w), bool)
        for x in range(w):
            yy = int(max(0, min(h - 1, ys[x])))
            mask[yy:, x] = True
        arr = np.where(mask[..., None], arr * 0.3 + col * 0.7, arr)
    return arr


def glyph_cluster(rng, arr, cx, cy):
    """عقد هندسية ذهبية متعدّدة الأحجام حول مصدر الضوء (روح صورة البقرة)."""
    im = to_img(arr).convert('RGBA')
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(int(rng.integers(4, 8))):
        gx = cx + rng.normal(0, 90)
        gy = cy + rng.normal(0, 70)
        s = rng.uniform(16, 54)
        a = int(rng.uniform(60, 150))
        gold = (255, 216, 150, a)
        for k in range(int(rng.integers(2, 4))):
            r = s * (1 + k * 0.75)
            d.ellipse([gx - r, gy - r, gx + r, gy + r], outline=gold, width=1)
            tri = [(gx + math.cos(math.radians(deg)) * r, gy + math.sin(math.radians(deg)) * r)
                   for deg in (90, 210, 330)]
            d.polygon(tri, outline=gold)
            tri2 = [(gx + math.cos(math.radians(deg)) * r * 0.6, gy + math.sin(math.radians(deg)) * r * 0.6)
                    for deg in (270, 30, 150)]
            d.polygon(tri2, outline=gold)
        # نقط ضوئية صغيرة (bokeh) حول العقدة
        for _ in range(int(rng.integers(2, 6))):
            px, py = gx + rng.normal(0, 40), gy + rng.normal(0, 34)
            pr = rng.uniform(1.0, 3.0)
            d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(255, 232, 180, int(rng.uniform(60, 160))))
    lay = lay.filter(ImageFilter.GaussianBlur(0.6))
    return np.array(Image.alpha_composite(im, lay).convert('RGB'), float)


def reflect_glow(rng, arr, palette, cx, level, strength=0.85):
    """انعكاس عمود الضوء على سطح الماء + لمعة موجية."""
    h, w = arr.shape[:2]
    y0 = int(H * level)
    col = np.array([255, 210, 150], float)
    for y in range(y0, h):
        t = (y - y0) / max(1, h - y0)
        amp = (1 - t) ** 1.6 * strength
        half = 26 + 300 * t ** 0.7
        x0, x1 = int(max(0, cx - half)), int(min(w, cx + half))
        if x1 <= x0:
            continue
        row = np.exp(-((np.arange(x0, x1) - cx) ** 2) / (2 * (half * 0.42) ** 2))
        row *= rng.uniform(0.55, 1.0)
        arr[y, x0:x1] = arr[y, x0:x1] * (1 - amp * row[:, None] * 0.6) + col * amp * row[:, None] * 0.6
    # لمعة صغيرة متلألئة
    for _ in range(int(rng.integers(60, 140))):
        t = rng.random() ** 0.7
        y = int(y0 + t * (h - y0 - 1))
        half = 20 + 300 * t ** 0.7
        x = int(cx + rng.normal(0, half * 0.55))
        ln = int(rng.uniform(3, 26) * (1 - t) + 2)
        if 0 <= y < h and 0 <= x < w - ln:
            arr[y, x:x + ln] += np.array([255, 236, 200], float) * rng.uniform(0.10, 0.30)
    return arr


def foreground_rocks(rng, arr, palette, side=None):
    """سلويت صخري داكن ناعم في المقدمة (زوايا الصورة) يمنح إحساس العمق."""
    im = to_img(arr)
    mask = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(mask)
    side = side if side is not None else rng.choice(['left', 'right'])
    if side == 'both':
        sides = ['left', 'right']
    else:
        sides = [side]
    for sd in sides:
        x0 = -40 if sd == 'left' else W + 40
        wd = rng.uniform(230, 380)
        hmax = rng.uniform(70, 150)
        pts = [(x0, H + 10)]
        n = 9
        for k in range(1, n + 1):
            f = k / n
            px = x0 + (wd * f if sd == 'left' else -wd * f)
            py = H + 10 - hmax * (math.sin(f * math.pi * 0.92) ** 0.85) * rng.uniform(0.85, 1.1)
            pts.append((px, py))
        d.polygon(pts, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(2.2))
    m = np.array(mask, float)[..., None] / 255
    col = np.array([12, 15, 17], float)
    return arr * (1 - m) + col * m


def water(rng, arr, palette, level=0.74):
    """سطح ماء: تدرّج عمق + نسيج أمواج + لمعات متفاوتة الطول."""
    h, w = arr.shape[:2]
    y0 = int(H * level)
    col = np.array(palette.get('water', (24, 52, 74)), float)
    depth = np.linspace(0, 1, h - y0)[:, None, None]
    band = col * (0.62 + 0.75 * (1 - depth))
    # نسيج أمواج: ضجيج أفقي مضغوط رأسيًا
    wave = fbm(W, h - y0, 4, rng.integers(1e6), base=2)
    wave = np.clip((wave - 0.45) * 1.9, 0, 1) * (1 - depth[:, :, 0].mean()) ** 0.5
    band = band * (0.86 + wave[..., None] * 0.34)
    # مزج ناعم مع الأفق
    blend = int(min(14, h - y0))
    for k in range(blend):
        t = k / blend
        band[k] = arr[y0 - 1] * (1 - t) + band[k] * t
    arr = arr.copy()
    arr[y0:] = band
    # لمعات ضوئية (أمواج مضيئة) — أطول وأكثر كثافة قرب الأفق
    for i in range(int(rng.integers(90, 170))):
        t = rng.random() ** 1.5
        yy = int(y0 + t * (h - y0 - 1))
        ln = int(rng.uniform(6, 120) * (1 - t * 0.7) + 3)
        x0 = int(rng.integers(0, max(1, w - ln)))
        a = rng.uniform(0.06, 0.30) * (1 - t * 0.8)
        th = 1 if rng.random() < 0.7 else 2
        arr[yy:yy + th, x0:x0 + ln] += np.array([255, 242, 214], float) * a
    return arr


def ground(rng, arr, palette, level=0.8):
    h, w = arr.shape[:2]
    y0 = int(H * level)
    col = np.array(palette['ground'], float)
    tex = fbm(W, H, 4, rng.integers(1e6), base=6)
    arr[y0:] = col * (0.6 + tex[y0:] * 0.8)[..., None] if False else arr[y0:] * 0.2 + (col * (0.6 + tex[y0:][..., None] * 0.85)) * 0.8
    return arr


def trees(rng, arr, palette, n=14, y_base=0.82):
    """نخيل/أشجار متشابكة صغيرة في المقدمة."""
    im = to_img(arr)
    d = ImageDraw.Draw(im, 'RGBA')
    col = tuple(int(c * 0.42) for c in palette['ground']) + (235,)
    for _ in range(n):
        x = rng.integers(0, W); hgt = rng.uniform(26, 76)
        y = H * y_base + rng.uniform(-14, 22)
        d.line([(x, y), (x + rng.uniform(-6, 6), y - hgt)], fill=col, width=int(rng.uniform(1.5, 3)))
        for k in range(rng.integers(3, 6)):
            a = math.radians(rng.uniform(-70, 70))
            ln = rng.uniform(8, 22)
            d.line([(x, y - hgt), (x + math.cos(a) * ln, y - hgt + math.sin(a) * ln)],
                   fill=col, width=1)
    return np.array(im, float)


def arch(rng, arr, palette, cx=None, cy=None, scale=1.0):
    """قوس/عمارة إسلامية مبسّطة كسلويت في الأفق."""
    im = to_img(arr)
    d = ImageDraw.Draw(im, 'RGBA')
    cx = cx if cx is not None else W // 2
    base = H * 0.92
    wd = 300 * scale; hh = 260 * scale
    col = tuple(int(c * 0.5) for c in palette['ground']) + (245,)
    d.rectangle([cx - wd / 2, base - hh, cx + wd / 2, base], fill=col)
    d.pieslice([cx - wd / 2, base - hh - wd / 2, cx + wd / 2, base - hh + wd / 2], 180, 360, fill=col)
    d.rectangle([cx - wd * 0.2, base - hh * 0.55, cx + wd * 0.2, base], fill=(0, 0, 0, 0))
    d.rectangle([cx - 8, base - hh - wd / 2 - 46 * scale, cx + 8, base - hh - wd / 2], fill=col)
    return np.array(im, float)


def geometric_glyph(rng, arr, top=True):
    """نقش هندسي ذهبي دقيق (شبيه بأسلوب الأرشيف) في الأعلى."""
    im = to_img(arr).convert('RGBA')
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    gold = (255, 214, 140, 120)
    cx = rng.uniform(W * 0.25, W * 0.75)
    cy = rng.uniform(H * 0.06, H * 0.26) if top else rng.uniform(H * 0.7, H * 0.9)
    s = rng.uniform(28, 62)
    for k in range(rng.integers(2, 4)):
        r = s * (1 + k * 0.8)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=gold, width=1)
        pts = [(cx + math.cos(a) * r, cy + math.sin(a) * r)
               for a in [math.radians(x) for x in (90, 210, 330)]]
        d.polygon(pts, outline=gold)
        pts2 = [(cx + math.cos(a) * r * 0.62, cy + math.sin(a) * r * 0.62)
                for a in [math.radians(x) for x in (270, 30, 150)]]
        d.polygon(pts2, outline=gold)
    lay = lay.filter(ImageFilter.GaussianBlur(0.8))
    return np.array(Image.alpha_composite(im, lay).convert('RGB'), float)


# ───────────────────────── لوحات الألوان حسب الموضوع ─────────────────────────
PALETTES = {
    'earth':   dict(sky=((10, 20, 30), (46, 58, 62), (28, 34, 34)), cloud=(150, 138, 112),
                    nebula=(40, 70, 90), ground=(96, 84, 62), water=(30, 52, 66),
                    horizon_haze=(120, 116, 100)),
    'sea':     dict(sky=((8, 22, 34), (34, 66, 82), (18, 40, 52)), cloud=(150, 176, 186),
                    nebula=(30, 90, 120), ground=(40, 62, 72), water=(20, 62, 88),
                    horizon_haze=(120, 150, 160)),
    'night':   dict(sky=((5, 10, 22), (18, 26, 44), (10, 14, 24)), cloud=(96, 108, 146),
                    nebula=(60, 50, 120), ground=(34, 38, 50), water=(16, 28, 44),
                    horizon_haze=(70, 84, 116)),
    'fire':    dict(sky=((24, 8, 8), (94, 34, 16), (40, 16, 10)), cloud=(214, 128, 60),
                    nebula=(200, 90, 30), ground=(70, 34, 24), water=(60, 24, 16),
                    horizon_haze=(190, 100, 50)),
    'garden':  dict(sky=((10, 24, 26), (52, 78, 60), (22, 40, 30)), cloud=(178, 198, 156),
                    nebula=(60, 110, 80), ground=(70, 92, 54), water=(34, 66, 60),
                    horizon_haze=(150, 176, 140)),
    'desert':  dict(sky=((14, 20, 30), (74, 74, 70), (34, 40, 40)), cloud=(186, 158, 118),
                    nebula=(90, 80, 70), ground=(140, 116, 78), water=(60, 70, 70),
                    horizon_haze=(170, 146, 108)),
    'sky':     dict(sky=((4, 8, 20), (16, 26, 48), (6, 10, 18)), cloud=(104, 126, 172),
                    nebula=(70, 90, 160), ground=(40, 46, 58), water=(20, 30, 44),
                    horizon_haze=(80, 104, 150)),
    'worship': dict(sky=((12, 16, 26), (58, 56, 52), (24, 26, 30)), cloud=(196, 182, 156),
                    nebula=(120, 110, 90), ground=(80, 74, 62), water=(40, 46, 50),
                    horizon_haze=(176, 162, 138)),
    'ruins':   dict(sky=((18, 18, 24), (86, 78, 66), (36, 32, 30)), cloud=(190, 174, 146),
                    nebula=(110, 96, 80), ground=(120, 104, 80), water=(50, 56, 58),
                    horizon_haze=(172, 154, 124)),
    'field':   dict(sky=((10, 20, 28), (60, 70, 60), (28, 36, 28)), cloud=(196, 194, 148),
                    nebula=(90, 110, 80), ground=(150, 128, 70), water=(40, 56, 56),
                    horizon_haze=(160, 162, 120)),
    'mountains': dict(sky=((10, 16, 26), (54, 64, 74), (24, 30, 36)), cloud=(176, 184, 190),
                    nebula=(70, 90, 110), ground=(74, 78, 84), water=(30, 44, 56),
                    horizon_haze=(150, 160, 168)),
    'rain':    dict(sky=((12, 16, 22), (44, 50, 58), (20, 24, 30)), cloud=(160, 170, 180),
                    nebula=(60, 80, 100), ground=(70, 76, 70), water=(34, 46, 52),
                    horizon_haze=(130, 144, 158)),
}

TASHKEEL = re.compile(r'[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]')
PREFIX = ('وال', 'بال', 'كال', 'فال', 'لل', 'ال', 'و', 'ف', 'ب', 'ك', 'ل', 'س')


def norm_tokens(text):
    """تطبيع عربي: إزالة التشكيل والتطويل، توحيد الألف/الهمزة، وتقليم السوابق."""
    if not text:
        return []
    t = TASHKEEL.sub('', text)
    t = (t.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا')
          .replace('ى', 'ي').replace('ة', 'ه').replace('ؤ', 'و').replace('ئ', 'ي'))
    out = []
    for w in re.findall(r'[\u0621-\u064A]+', t):
        if len(w) < 3:
            continue
        for p_ in PREFIX:
            if w.startswith(p_) and len(w) - len(p_) >= 3:
                w = w[len(p_):]
                break
        out.append(w)
    return out


LEX = {
    # نار وعذاب
    'نار': 'fire', 'جهنم': 'fire', 'سعير': 'fire', 'لظي': 'fire', 'حطم': 'fire',
    'سقر': 'fire', 'لهب': 'fire', 'وقود': 'fire', 'حميم': 'fire', 'عذاب': 'fire',
    'احرق': 'fire', 'يحرق': 'fire', 'جحيم': 'fire',
    # بحر وماء
    'بحر': 'sea', 'موج': 'sea', 'سفين': 'sea', 'غرق': 'sea', 'فلك': 'sea',
    'يم': 'sea', 'لج': 'sea', 'مد': 'sea', 'جز': 'sea', 'ماء': 'sea', 'نهر': 'sea',
    'عين': 'sea', 'ينبوع': 'sea', 'سيل': 'sea', 'فيض': 'sea',
    # جنان وزرع
    'جنه': 'garden', 'جنات': 'garden', 'نخيل': 'garden', 'زرع': 'garden',
    'ثمر': 'garden', 'حديق': 'garden', 'روض': 'garden', 'شجر': 'garden',
    'فاكه': 'garden', 'رمان': 'garden', 'عنب': 'garden', 'زيتون': 'garden',
    # جبال وأرض
    'جبل': 'mountains', 'طور': 'mountains', 'رواس': 'mountains', 'حجر': 'mountains',
    'صخر': 'mountains', 'واد': 'mountains', 'شعب': 'mountains',
    'ارض': 'earth', 'سهل': 'earth', 'تراب': 'earth', 'طين': 'earth',
    'قريه': 'earth', 'بلد': 'earth', 'دير': 'earth',
    # ليل وسماء
    'ليل': 'night', 'قمر': 'night', 'ظلم': 'night', 'سحر': 'night', 'فجر': 'night',
    'نجم': 'sky', 'سماء': 'sky', 'شمس': 'sky', 'كوكب': 'sky', 'برج': 'sky',
    'مجره': 'sky', 'افاق': 'sky', 'ضوء': 'sky', 'نور': 'sky',
    # مطر
    'مطر': 'rain', 'غيث': 'rain', 'سحاب': 'rain', 'رعد': 'rain', 'برق': 'rain',
    'صيب': 'rain', 'ودق': 'rain', 'ريح': 'rain', 'رياح': 'rain', 'سحاب': 'rain',
    # عبادة وعمارة
    'مسجد': 'worship', 'صلو': 'worship', 'سجد': 'worship', 'بيت': 'worship',
    'كعبه': 'worship', 'محراب': 'worship', 'دعاء': 'worship', 'ادعو': 'worship',
    'مؤذن': 'worship', 'منار': 'worship',
    # آثار وأقوام
    'فرعون': 'ruins', 'عاد': 'ruins', 'ثمود': 'ruins', 'مدين': 'ruins',
    'اثر': 'ruins', 'دار': 'ruins', 'مسكن': 'ruins', 'قصر': 'ruins',
    'انقض': 'ruins', 'خرب': 'ruins', 'اهلك': 'ruins',
    # حقول
    'حرث': 'field', 'نبت': 'field', 'زرع': 'field', 'سنبل': 'field', 'حصاد': 'field',
    # صحراء
    'صحرا': 'desert', 'رمل': 'desert', 'كثيب': 'desert', 'بيد': 'desert',
}


def theme_for(text, rng):
    toks = norm_tokens(text)
    if toks:
        hits = {}
        for w in toks:
            th = LEX.get(w)
            if th:
                hits[th] = hits.get(th, 0) + 1
        if hits:
            top = max(hits.values())
            best = [k for k, v in hits.items() if v == top]
            return best[0] if len(best) == 1 else rng.choice(best)
    return rng.choice(['earth', 'earth', 'mountains', 'night', 'sky', 'desert'])


# ───────────────────────── بناء المشهد ─────────────────────────
def build_scene(seed, theme):
    rng = np.random.default_rng(seed)
    pal = PALETTES.get(theme, PALETTES['earth'])
    arr = sky(rng, pal)
    if theme in ('sky', 'night'):
        arr = stars(rng, arr, pal, 300 if theme == 'sky' else 180)
    cx = rng.uniform(W * 0.35, W * 0.65); cy = rng.uniform(H * 0.30, H * 0.52)
    arr = glow(arr, cx, cy, rng.uniform(120, 260), 0.95)
    arr = light_rays(arr, cx, cy, n=int(rng.integers(7, 13)),
                     spread=rng.uniform(110, 190), strength=rng.uniform(0.3, 0.6), rng=rng)
    if theme in ('sea',):
        lvl = rng.uniform(0.62, 0.74)
        arr = water(rng, arr, pal, level=lvl)
        arr = reflect_glow(rng, arr, pal, cx, lvl, rng.uniform(0.7, 1.0))
        if rng.random() < 0.55:
            arr = foreground_rocks(rng, arr, pal)
    elif theme == 'night':
        arr = mountains(rng, arr, pal, 2)
    elif theme == 'mountains':
        arr = mountains(rng, arr, pal, 3)
    elif theme == 'desert':
        arr = dunes(rng, arr, pal)
    elif theme == 'garden':
        arr = mountains(rng, arr, pal, 2)
        arr = trees(rng, arr, pal, n=int(rng.integers(10, 20)), y_base=0.84)
    elif theme == 'field':
        arr = mountains(rng, arr, pal, 2)
        arr = trees(rng, arr, pal, n=int(rng.integers(6, 14)), y_base=0.86)
    elif theme == 'worship':
        arr = arch(rng, arr, pal, scale=rng.uniform(0.85, 1.25))
    elif theme == 'ruins':
        arr = dunes(rng, arr, pal)
        arr = arch(rng, arr, pal, scale=rng.uniform(0.4, 0.6), cx=rng.uniform(W * .2, W * .8))
    elif theme == 'fire':
        arr = mountains(rng, arr, pal, 2)
        arr = glow(arr, cx, H * 0.9, rng.uniform(200, 340), 1.1, (255, 150, 60))
    elif theme == 'rain':
        arr = mountains(rng, arr, pal, 2)
    else:  # earth
        arr = mountains(rng, arr, pal, 2)
        arr = ground(rng, arr, pal, level=rng.uniform(0.8, 0.88))
    arr = glyph_cluster(rng, arr, cx, min(cy, H * 0.42))
    return to_img(arr)


# ───────────────────────── نفس معالجة الأرشيف ─────────────────────────
def grade(im):
    im = im.convert('RGB')
    r_im, r_t = im.width / im.height, W / H
    if r_im > r_t:
        nh = im.height; nw = int(nh * r_t); x = (im.width - nw) // 2
        im = im.crop((x, 0, x + nw, nh))
    else:
        nw = im.width; nh = int(nw / r_t); y = (im.height - nh) // 2
        im = im.crop((0, y, nw, y + nh))
    im = im.resize((W, H), Image.LANCZOS)
    im = ImageEnhance.Color(im).enhance(1.12)
    im = ImageEnhance.Contrast(im).enhance(1.16)
    im = ImageEnhance.Brightness(im).enhance(0.78)
    warm = Image.new('RGB', (W, H), (255, 186, 104))
    im = Image.blend(im, Image.composite(warm, im, Image.new('L', (W, H), 78)), 0.16)
    cool = Image.new('RGB', (W, H), (18, 34, 60))
    im = Image.blend(im, Image.composite(cool, im, Image.new('L', (W, H), 46)), 0.10)
    grad = Image.new('L', (1, H))
    for y in range(H):
        grad.putpixel((0, y), int(max(0, 92 - y * 0.34)))
    grad = grad.resize((W, H))
    im = Image.composite(Image.new('RGB', (W, H), (5, 9, 11)), im, grad)
    vig = Image.new('L', (W, H), 0)
    ImageDraw.Draw(vig).ellipse((-W * 0.28, -H * 0.34, W * 1.28, H * 1.34), fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(180))
    dark = Image.new('RGB', (W, H), (6, 10, 12))
    im = Image.composite(im, Image.blend(im, dark, 0.55), vig)
    return im


def _work(item):
    """عامل مستقل: يبني صورة آية واحدة ويحفظها، ويعيد صف الإسناد."""
    n, folder, i, theme = item
    seed = n * 1000 + i
    im = grade(build_scene(seed, theme))
    dst = os.path.join(APP, 'assets', 'images', folder, f'{i}.jpg')
    im.save(dst, quality=88)
    return f'{folder}/{i}', theme


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--surahs', default='')
    ap.add_argument('--style-check', nargs=2, metavar=('SURAH', 'AYAH'))
    ap.add_argument('--force', action='store_true', help='يستبدل الموجود أيضًا')
    ap.add_argument('--jobs', type=int, default=1, help='عدد العمليات المتوازية')
    ap.add_argument('--archive-surahs', default='',
                    help='توليد لكل آيات هذه السور (السور المفقودة من الأرشيف) مثل 7,11,28')
    a = ap.parse_args()

    data = json.loads(open(os.path.join(APP, 'js', 'data.js'), encoding='utf-8')
                      .read().split('window.QURAN_DATA = ', 1)[1].rstrip().rstrip(';'))
    tafs = json.load(open(os.path.join(T, 'tafsir_all.json'), encoding='utf-8'))
    cred_p = os.path.join(APP, 'assets', 'credits.json')
    cred = json.load(open(cred_p, encoding='utf-8')) if os.path.exists(cred_p) else {}

    if a.style_check:
        n, i = int(a.style_check[0]), int(a.style_check[1])
        txt = tafs.get(str(n), {}).get(str(i), '')
        rng = np.random.default_rng(n * 1000 + i)
        th = theme_for(txt, rng)
        im = grade(build_scene(n * 1000 + i, th))
        out = f'/tmp/gen_{n}_{i}.jpg'
        im.save(out, quality=88)
        print('saved', out, 'theme', th)
        return

    todo = []
    arch = {int(x) for x in a.archive_surahs.split(',')} if a.archive_surahs else set()
    for s in data:
        if s['n'] in arch:
            for ay in s['ayahs']:
                todo.append((s['n'], s['img'], ay['i']))
            continue
        if not s.get('img'):
            continue
        for ay in s['ayahs']:
            k = f"{s['img']}/{ay['i']}"
            th = str(cred.get(k, {}).get('theme', ''))
            present = th == 'archive' or (th and not th.startswith('gen:'))
            if not a.force and present and not th.startswith('gen:'):
                continue          # موجودة من الأرشيف أو ويكيميديا
            if th.startswith('gen:') and not a.force:
                continue          # مولّدة سابقًا — لا نكرّرها إلا بـ--force
            todo.append((s['n'], s['img'], ay['i']))
    if a.surahs:
        keep = {int(x) for x in a.surahs.split(',')}
        todo = [t for t in todo if t[0] in keep]
    print('آيات مستهدفة:', len(todo))
    if a.dry:
        import collections
        c = collections.Counter(t[0] for t in todo)
        print(sorted(c.items())[:25])
        return

    # تحديد الموضوع مسبقًا (سريع) ثم التوليد على ورشة متوازية
    jobs = []
    for n, folder, i in todo:
        txt = tafs.get(str(n), {}).get(str(i), '')
        rng = np.random.default_rng(n * 1000 + i)
        jobs.append((n, folder, i, theme_for(txt, rng)))
    done = 0
    if a.jobs > 1:
        import multiprocessing as mp
        with mp.Pool(a.jobs) as pool:
            for key, th in pool.imap_unordered(_work, jobs, chunksize=8):
                cred[key] = {'title': 'صورة مُولَّدة للمنظومة (توليد إجرائي)',
                             'license': 'مُولَّدة داخليًا — لا قيود', 'artist': 'نُور — توليد إجرائي',
                             'src': '', 'theme': 'gen:' + th}
                done += 1
                if done % 200 == 0:
                    json.dump(cred, open(cred_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                    print(done, '/', len(jobs), flush=True)
    else:
        for it in jobs:
            key, th = _work(it)
            cred[key] = {'title': 'صورة مُولَّدة للمنظومة (توليد إجرائي)',
                         'license': 'مُولَّدة داخليًا — لا قيود', 'artist': 'نُور — توليد إجرائي',
                         'src': '', 'theme': 'gen:' + th}
            done += 1
            if done % 250 == 0:
                json.dump(cred, open(cred_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                print(done, '/', len(jobs), flush=True)
    print('DONE generated', done, flush=True)


if __name__ == '__main__':
    main()
