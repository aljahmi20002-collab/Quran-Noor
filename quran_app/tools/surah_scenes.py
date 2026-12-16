#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""surah_scenes.py — «شعار» بصري لكل سورة، يُرسم خطًّا ذهبيًا داخل ميدالية البطاقة.

كل شعار دالة ترسم في مربّع 1000×1000 إحداثية (تُقاسّم لاحقًا إلى حجم الميدالية)،
وتعبّر عن معنى اسم السورة أو موضوعها الأساسي:
    كهف · نجوم · سفينة · نحلة · عنكبوت · ميزان · قلم · جبل · مشكاة · هلال …
استعمال:
    from surah_scenes import SCENE_OF, render_scene
"""
from PIL import Image, ImageDraw, ImageFilter

GOLD = (214, 176, 96, 255)
S = 1000                      # فضاء الرسم
C = 500                       # المركز
CW = 9                        # سماكة الخط الأساسية


# ───────────────────────── أدوات رسم ─────────────────────────
def ln(d, *pts, w=CW, g=GOLD):
    d.line(list(pts), fill=g, width=w, joint='curve')


def circ(d, cx, cy, r, w=CW, g=GOLD, fill=None):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=g, width=w, fill=fill)


def dot(d, cx, cy, r, g=GOLD):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=g)


def poly(d, pts, w=CW, g=GOLD, fill=None, closed=True):
    d.polygon(pts, outline=g, fill=fill, width=w)
    if closed:
        d.polygon(pts, outline=g, fill=fill, width=w)


def arc(d, cx, cy, r, a0, a1, w=CW, g=GOLD):
    d.arc([cx - r, cy - r, cx + r, cy + r], a0, a1, fill=g, width=w)


def rays(d, cx, cy, r0, r1, n=16, w=4, g=GOLD, a0=0, a1=360):
    for i in range(n):
        a = (a0 + (a1 - a0) * i / max(1, n - 1 if a1 - a0 < 360 else n)) * 3.14159 / 180
        d.line([cx + r0 * __import__('math').cos(a), cy + r0 * __import__('math').sin(a),
                cx + r1 * __import__('math').cos(a), cy + r1 * __import__('math').sin(a)],
               fill=g, width=w)


def star(d, cx, cy, r, n=5, w=5, g=GOLD, fill=None):
    import math
    pts = []
    for i in range(n * 2):
        rr = r if i % 2 == 0 else r * 0.42
        a = -math.pi / 2 + i * math.pi / n
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, outline=g, fill=fill, width=w)


def crescent(d, cx, cy, r, w=CW, g=GOLD):
    d.arc([cx - r, cy - r, cx + r, cy + r], 55, 305, fill=g, width=w)
    d.arc([cx - r * 0.62, cy - r * 1.02, cx + r * 1.38, cy + r * 1.02], 60, 300, fill=g, width=w)


def hill(d, y, w=CW, g=GOLD, x0=90, x1=910, h=90):
    d.line([(x0, y + h), (x0 + (x1 - x0) * 0.22, y), (x0 + (x1 - x0) * 0.5, y + h * 0.45),
            (x0 + (x1 - x0) * 0.74, y - h * 0.15), (x1, y + h)], fill=g, width=w, joint='curve')


def waves(d, y, g=GOLD, w=6, x0=110, x1=890, amp=16, step=60):
    x = x0
    pts = []
    up = True
    while x <= x1:
        pts.append((x, y + (-amp if up else amp)))
        up = not up
        x += step
    d.line(pts, fill=g, width=w, joint='curve')


# ───────────────────────── الشعارات ─────────────────────────
def book(d, g=GOLD):
    """كتاب مفتوح."""
    poly(d, [(150, 400), (470, 350), (470, 700), (150, 660)], g=g)
    poly(d, [(850, 400), (530, 350), (530, 700), (850, 660)], g=g)
    ln(d, (500, 345), (500, 705), g=g, w=11)
    for i in range(3):
        y = 440 + i * 70
        ln(d, (200, y), (430, y - 30), g=g, w=5)
        ln(d, (570, y - 30), (800, y), g=g, w=5)
    rays(d, 500, 300, 60, 120, 9, 4, g, 200, 340)


def cow(d, g=GOLD):
    """بقرة."""
    poly(d, [(330, 470), (330, 430), (300, 400), (300, 340), (360, 320), (420, 330),
             (430, 300), (470, 290), (500, 330), (560, 320), (640, 340), (680, 400),
             (700, 470), (690, 620), (655, 700), (600, 700), (590, 600), (470, 600),
             (450, 700), (400, 700), (390, 590), (350, 580)], g=g)
    circ(d, 380, 370, 9, g=g, fill=g)
    arc(d, 470, 400, 45, 20, 160, g=g, w=6)
    ln(d, (700, 380), (760, 330), g=g, w=8)


def arches(d, g=GOLD):
    """ثلاثة أقواس (آل عمران/البيت)."""
    for i, x in enumerate((250, 500, 750)):
        w = 150
        d.line([(x - w, 700), (x - w, 420)], fill=g, width=8)
        d.line([(x + w, 700), (x + w, 420)], fill=g, width=8)
        d.arc([x - w, 280, x + w, 560], 180, 360, fill=g, width=8)
        d.line([(x - w, 700), (x + w, 700)], fill=g, width=8)
        ln(d, (x, 470), (x, 700), g=g, w=3)
    rays(d, 500, 760, 40, 90, 7, 4, g, 200, 340)


def figures(d, g=GOLD):
    """جماعة نساء (النساء)."""
    for x in (260, 420, 580, 740):
        circ(d, x, 300, 46, g=g, w=7)
        d.line([(x, 350), (x, 520)], fill=g, width=8)
        d.arc([x - 90, 350, x + 90, 560], 180, 360, fill=g, width=8)
        ln(d, (x, 520), (x - 40, 690), g=g, w=8)
        ln(d, (x, 520), (x + 40, 690), g=g, w=8)
    ln(d, (150, 700), (850, 700), g=g, w=5)


def table(d, g=GOLD):
    """مائدة منزّلة."""
    circ(d, 500, 520, 230, g=g, w=9)
    circ(d, 500, 520, 120, g=g, w=5)
    for a in (0, 60, 120, 180, 240, 300):
        import math
        r = math.radians(a)
        dot(d, 500 + 175 * math.cos(r), 520 + 175 * math.sin(r), 20, g)
    for x in (340, 440, 540, 640):
        ln(d, (x, 260), (x, 330), g=g, w=6)
    ln(d, (300, 210), (700, 210), g=g, w=6)


def cattle(d, g=GOLD):
    """أنعام (ناقة/غنم)."""
    poly(d, [(300, 640), (300, 600), (250, 570), (250, 500), (300, 470), (320, 380),
             (360, 350), (390, 380), (420, 400), (520, 420), (560, 480), (600, 520),
             (640, 560), (650, 640), (610, 660), (590, 580), (480, 590), (450, 660),
             (410, 660), (400, 580), (340, 600)], g=g)
    dot(d, 320, 420, 8, g)
    ln(d, (600, 430), (650, 380), g=g, w=7)


def terraces(d, g=GOLD):
    """أرض ثمود المنقورة (الحجر)."""
    for i, y in enumerate((620, 500, 380)):
        x0 = 120 + i * 60
        d.rectangle([x0, y - 110, 900 - i * 60, y], outline=g, width=8)
        for k in range(3):
            xx = x0 + 60 + k * 150
            d.rectangle([xx, y - 80, xx + 90, y - 20], outline=g, width=5)
    ln(d, (100, 620), (900, 620), g=g, w=7)


def banner(d, g=GOLD):
    """راية الغنائم/النصر."""
    ln(d, (330, 760), (330, 230), g=g, w=10)
    poly(d, [(330, 250), (700, 250), (640, 330), (700, 410), (330, 410)], g=g)
    crescent(d, 505, 330, 44, w=6, g=g)
    ln(d, (230, 760), (430, 760), g=g, w=8)


def drop(d, g=GOLD):
    """قطرة التوبة."""
    d.line([(500, 220), (640, 470)], fill=g, width=9)
    d.line([(500, 220), (360, 470)], fill=g, width=9)
    arc(d, 500, 540, 200, 150, 390, g=g, w=9)
    circ(d, 500, 560, 70, g=g, w=5)
    waves(d, 800, g, 5, amp=10)


def whale(d, g=GOLD):
    """يونس والحوت."""
    d.arc([160, 300, 840, 720], 190, 350, fill=g, width=9)
    ln(d, (160, 420), (120, 320), g=g, w=8)
    ln(d, (160, 420), (110, 430), g=g, w=8)
    circ(d, 640, 430, 12, g=g, fill=g)
    d.arc([300, 330, 460, 470], 200, 340, fill=g, width=5)
    waves(d, 790, g, 6, amp=14)


def winds(d, g=GOLD):
    """رياح ذاريات."""
    for i, y in enumerate((330, 470, 610)):
        d.arc([160 + i * 40, y - 90, 560 + i * 40, y + 90], 0, 180, fill=g, width=8)
        d.arc([420 + i * 40, y - 90, 700 + i * 40, y + 90], 180, 360, fill=g, width=8)
    for i in range(5):
        dot(d, 220 + i * 140, 760, 9, g)


def well(d, g=GOLD):
    """جبّ يوسف + نجم."""
    d.rectangle([300, 420, 700, 760], outline=g, width=9)
    d.arc([300, 320, 700, 520], 180, 360, fill=g, width=7)
    ln(d, (500, 130), (500, 420), g=g, w=5)
    ln(d, (430, 420), (570, 420), g=g, w=7)
    star(d, 500, 120, 60, 5, 5, g)
    for x in (360, 440, 560, 640):
        ln(d, (x, 460), (x, 720), g=g, w=4)


def lightning(d, g=GOLD):
    """رعد."""
    d.arc([180, 240, 620, 560], 180, 360, fill=g, width=8)
    d.arc([380, 260, 820, 560], 180, 360, fill=g, width=8)
    ln(d, (170, 400), (830, 400), g=g, w=8)
    poly(d, [(530, 430), (430, 620), (520, 620), (450, 800), (640, 570), (540, 570), (610, 430)], g=g)


def kaaba(d, g=GOLD):
    """الكعبة المشرفة."""
    d.rectangle([300, 380, 700, 720], outline=g, width=9)
    ln(d, (300, 470), (700, 470), g=g, w=12)
    d.rectangle([455, 560, 545, 720], outline=g, width=6)
    d.arc([420, 480, 580, 640], 180, 360, fill=g, width=5)
    crescent(d, 500, 200, 60, w=6, g=g)
    for x in (200, 800):
        d.line([(x, 300), (x, 470)], fill=g, width=7)
        d.arc([x - 40, 230, x + 40, 310], 180, 360, fill=g, width=6)


def tombs(d, g=GOLD):
    """مدائن صالح."""
    hill(d, 520, g=g, h=70)
    d.rectangle([280, 330, 720, 560], outline=g, width=9)
    d.arc([280, 230, 720, 430], 180, 360, fill=g, width=9)
    for x in (330, 470, 610):
        d.rectangle([x - 45, 400, x + 45, 545], outline=g, width=5)
    ln(d, (150, 700), (850, 700), g=g, w=6)


def bee(d, g=GOLD):
    """نحل + شمع العسل."""
    for i in range(3):
        for k in range(3):
            import math
            cx, cy = 210 + k * 90, 220 + i * 78
            pts = [(cx + 34 * math.cos(math.radians(a)),
                    cy + 34 * math.sin(math.radians(a))) for a in range(0, 360, 60)]
            d.polygon(pts, outline=g, width=4)
    circ(d, 620, 620, 120, g=g, w=8)
    ln(d, (540, 560), (700, 680), g=g, w=6)
    ln(d, (560, 680), (690, 560), g=g, w=6)
    circ(d, 780, 470, 60, g=g, w=5)
    ln(d, (800, 520), (860, 430), g=g, w=5)


def dome_night(d, g=GOLD):
    """الإسراء والمعراج: قبة ونجوم."""
    d.arc([300, 300, 700, 700], 180, 360, fill=g, width=9)
    ln(d, (300, 500), (300, 720), g=g, w=8)
    ln(d, (700, 500), (700, 720), g=g, w=8)
    ln(d, (220, 720), (780, 720), g=g, w=8)
    ln(d, (500, 210), (500, 300), g=g, w=6)
    crescent(d, 500, 200, 40, w=5, g=g)
    for cx, cy, r in ((200, 330, 22), (800, 300, 26), (150, 560, 16), (860, 560, 20)):
        star(d, cx, cy, r, 5, 4, g)


def cave(d, g=GOLD):
    """الكهف."""
    d.arc([220, 300, 780, 860], 180, 360, fill=g, width=10)
    ln(d, (220, 580), (220, 800), g=g, w=10)
    ln(d, (780, 580), (780, 800), g=g, w=10)
    ln(d, (140, 800), (860, 800), g=g, w=8)
    for a in (250, 290, 330):
        import math
        r = math.radians(a)
        d.line([(500, 700), (500 + 230 * math.cos(r), 700 + 230 * math.sin(r))], fill=g, width=4)
    ln(d, (380, 700), (620, 700), g=g, w=6)


def mihrab(d, g=GOLD):
    """محراب مريم + نخلة."""
    d.arc([330, 220, 670, 620], 180, 360, fill=g, width=9)
    ln(d, (330, 420), (330, 740), g=g, w=9)
    ln(d, (670, 420), (670, 740), g=g, w=9)
    ln(d, (250, 740), (750, 740), g=g, w=8)
    ln(d, (500, 620), (500, 500), g=g, w=4)
    for a in (-60, -30, 0, 30, 60):
        import math
        r = math.radians(a - 90)
        d.line([(500, 500), (500 + 110 * math.cos(r), 500 + 110 * math.sin(r))], fill=g, width=5)
    star(d, 500, 190, 30, 5, 4, g)


def staff(d, g=GOLD):
    """عصا موسى تتحوّل حيّة."""
    ln(d, (300, 820), (330, 300), g=g, w=11)
    circ(d, 330, 270, 26, g=g, w=6)
    pts = [(560, 800), (520, 720), (610, 660), (560, 570), (650, 510), (600, 420),
           (690, 370), (660, 290)]
    d.line(pts, fill=g, width=9, joint='curve')
    d.polygon([(660, 290), (700, 240), (720, 300)], fill=g)
    dot(d, 700, 300, 9, g)
    waves(d, 850, g, 5, amp=10)


def stars_chain(d, g=GOLD):
    """نسيج الأنبياء: سلسلة نجوم + هلال."""
    for i in range(5):
        import math
        a = math.radians(200 + i * 35)
        star(d, 500 + 250 * math.cos(a), 560 + 250 * math.sin(a), 34, 5, 4, g)
    arc(d, 500, 560, 250, 200, 340, g=g, w=5)
    crescent(d, 500, 320, 90, w=7, g=g)


def prayer(d, g=GOLD):
    """قائم يصلّي."""
    circ(d, 500, 280, 60, g=g, w=8)
    ln(d, (500, 345), (500, 560), g=g, w=9)
    ln(d, (500, 400), (370, 470), g=g, w=8)
    ln(d, (500, 400), (630, 470), g=g, w=8)
    ln(d, (500, 560), (420, 730), g=g, w=9)
    ln(d, (500, 560), (580, 730), g=g, w=9)
    d.arc([300, 200, 700, 700], 200, 340, fill=g, width=3)


def lamp(d, g=GOLD):
    """مشكاة النور: قنديل معلّق."""
    ln(d, (500, 170), (500, 300), g=g, w=6)
    d.polygon([(430, 300), (570, 300), (600, 360), (400, 360)], fill=g)
    d.rectangle([400, 360, 600, 420], outline=g, width=8)
    poly(d, [(400, 420), (600, 420), (660, 560), (620, 720), (380, 720), (340, 560)], g=g, w=9)
    circ(d, 500, 560, 70, g=g, w=6)
    rays(d, 500, 560, 95, 160, 12, 5, g)
    d.rectangle([440, 720, 560, 760], outline=g, width=6)
    ln(d, (400, 830), (600, 830), g=g, w=6)


def scales(d, g=GOLD):
    """الميزان."""
    ln(d, (500, 200), (500, 720), g=g, w=10)
    ln(d, (250, 300), (750, 300), g=g, w=9)
    d.arc([150, 300, 350, 480], 0, 180, fill=g, width=8)
    d.arc([650, 300, 850, 480], 0, 180, fill=g, width=8)
    ln(d, (250, 300), (170, 390), g=g, w=4)
    ln(d, (250, 300), (330, 390), g=g, w=4)
    ln(d, (750, 300), (670, 390), g=g, w=4)
    ln(d, (750, 300), (830, 390), g=g, w=4)
    ln(d, (380, 720), (620, 720), g=g, w=9)
    star(d, 500, 180, 34, 5, 4, g)


def quill(d, g=GOLD):
    """القلم والكتابة."""
    ln(d, (700, 200), (360, 640), g=g, w=9)
    poly(d, [(700, 200), (760, 260), (620, 400), (560, 340)], g=g)
    d.arc([250, 640, 470, 800], 250, 90, fill=g, width=8)
    ln(d, (180, 830), (700, 830), g=g, w=5)
    for i in range(3):
        ln(d, (240 + i * 150, 880), (340 + i * 150, 880), g=g, w=4)


def ant(d, g=GOLD):
    """وادي النمل."""
    for i, (cx, r) in enumerate(((500, 62), (500, 690))):
        pass
    circ(d, 500, 330, 62, g=g, w=8)
    circ(d, 500, 470, 52, g=g, w=8)
    circ(d, 500, 600, 76, g=g, w=8)
    for sx in (-1, 1):
        for k, y in enumerate((430, 500, 570)):
            ln(d, (500 + sx * 55, y), (500 + sx * 200, y - 60 + k * 50), g=g, w=5)
            ln(d, (500 + sx * 70, 600), (500 + sx * 230, 700), g=g, w=5)
    ln(d, (470, 280), (430, 200), g=g, w=4)
    ln(d, (530, 280), (570, 200), g=g, w=4)
    ln(d, (140, 760), (860, 760), g=g, w=5)


def road(d, g=GOLD):
    """الطريق والوادي (القصص)."""
    ln(d, (100, 780), (400, 560), g=g, w=9)
    ln(d, (400, 560), (620, 620), g=g, w=9)
    ln(d, (620, 620), (900, 420), g=g, w=9)
    for x, y in ((300, 660), (520, 470), (700, 700)):
        ln(d, (x, y), (x, y - 90), g=g, w=5)
        for a in (-40, 0, 40):
            import math
            r = math.radians(a - 90)
            d.line([(x, y - 90), (x + 60 * math.cos(r), y - 90 + 60 * math.sin(r))], fill=g, width=4)
    star(d, 780, 260, 40, 5, 4, g)


def spider(d, g=GOLD):
    """بيت العنكبوت."""
    for i, r in enumerate((330, 250, 170)):
        arc(d, 500, 560, r, 200, 340, g=g, w=4)
        arc(d, 500, 400, r, 20, 160, g=g, w=4)
    circ(d, 500, 470, 52, g=g, w=7)
    circ(d, 500, 580, 70, g=g, w=7)
    for sx in (-1, 1):
        for k, (dx, dy) in enumerate(((120, -90), (150, 10), (140, 110), (100, 190))):
            ln(d, (500 + sx * 45, 470 + k * 34), (500 + sx * dx, 470 + dy), g=g, w=5)
            ln(d, (500 + sx * dx, 470 + dy), (500 + sx * (dx + 70), 470 + dy + 60), g=g, w=5)
    ln(d, (200, 800), (800, 800), g=g, w=5)


def standards(d, g=GOLD):
    """روم وفارس: رايتان."""
    ln(d, (300, 760), (300, 300), g=g, w=9)
    poly(d, [(300, 310), (520, 310), (470, 390), (520, 470), (300, 470)], g=g)
    ln(d, (700, 760), (700, 300), g=g, w=9)
    poly(d, [(700, 310), (480, 310), (530, 390), (480, 470), (700, 470)], g=g)
    waves(d, 800, g, 5, amp=10)


def lantern(d, g=GOLD):
    """حكمة لقمان: فانوس وكتاب."""
    poly(d, [(420, 250), (580, 250), (620, 400), (620, 560), (580, 700), (420, 700), (380, 560), (380, 400)], g=g)
    circ(d, 500, 470, 60, g=g, w=6)
    ln(d, (500, 190), (500, 250), g=g, w=5)
    ln(d, (430, 700), (570, 700), g=g, w=6)
    poly(d, [(200, 780), (480, 750), (480, 860), (200, 880)], g=g, w=6)
    poly(d, [(800, 780), (520, 750), (520, 860), (800, 880)], g=g, w=6)


def sujood(d, g=GOLD):
    """ساجد."""
    circ(d, 370, 470, 56, g=g, w=8)
    ln(d, (420, 510), (700, 640), g=g, w=10)
    ln(d, (700, 640), (740, 720), g=g, w=9)
    ln(d, (470, 560), (330, 700), g=g, w=8)
    ln(d, (200, 720), (820, 720), g=g, w=9)
    d.arc([300, 380, 700, 740], 200, 340, fill=g, width=3)


def tents(d, g=GOLD):
    """الأحزاب: مخيّم."""
    for x, w in ((300, 130), (500, 160), (700, 130)):
        poly(d, [(x - w, 640), (x, 440), (x + w, 640)], g=g)
        ln(d, (x, 440), (x, 340), g=g, w=5)
    ln(d, (120, 660), (880, 660), g=g, w=7)
    for y in (760, 820):
        ln(d, (200, y), (800, y), g=g, w=4)


def columns(d, g=GOLD):
    """قصور سبأ: أعمدة."""
    for x in (280, 500, 720):
        d.rectangle([x - 45, 330, x + 45, 700], outline=g, width=7)
        d.rectangle([x - 70, 300, x + 70, 335], outline=g, width=6)
    ln(d, (140, 700), (860, 700), g=g, w=9)
    ln(d, (160, 300), (840, 300), g=g, w=6)
    waves(d, 800, g, 5, amp=10)


def orbits(d, g=GOLD):
    """فاطر: أفلاك."""
    circ(d, 500, 520, 70, g=g, w=7)
    for r in (140, 210, 280):
        circ(d, 500, 520, r, g=g, w=4)
        dot(d, 500 + r, 520, 12, g)
        dot(d, 500, 520 - r, 10, g)


def heart(d, g=GOLD):
    """قلب القرآن (يس)."""
    d.arc([300, 300, 520, 520], 150, 360, fill=g, width=10)
    d.arc([480, 300, 700, 520], 180, 30, fill=g, width=10)
    ln(d, (302, 420), (500, 720), g=g, w=10)
    ln(d, (698, 420), (500, 720), g=g, w=10)
    rays(d, 500, 400, 130, 190, 12, 4, g)


def wings(d, g=GOLD):
    """صافّات أجنحتها."""
    for i, y in enumerate((380, 520, 660)):
        x0 = 200 + i * 20
        for k in range(4):
            d.arc([x0 + k * 140, y - 70, x0 + k * 140 + 130, y + 70], 200, 340, fill=g, width=6)
    ln(d, (160, 760), (840, 760), g=g, w=5)


def peak(d, g=GOLD):
    """جبل (ص/ق/الطور)."""
    ln(d, (150, 720), (420, 300), g=g, w=10)
    ln(d, (420, 300), (560, 470), g=g, w=10)
    ln(d, (560, 470), (700, 320), g=g, w=10)
    ln(d, (700, 320), (860, 720), g=g, w=10)
    ln(d, (100, 720), (900, 720), g=g, w=8)
    for cx, cy in ((330, 400), (470, 360), (660, 470)):
        d.line([(cx - 40, cy), (cx + 40, cy)], fill=g, width=4)


def processions(d, g=GOLD):
    """زمر الجنة وزمر النار."""
    for i in range(4):
        y = 380 + i * 90
        ln(d, (250, y), (470, y), g=g, w=6)
        d.polygon([(470, y - 12), (500, y), (470, y + 12)], fill=g)
        ln(d, (530, y), (750, y), g=g, w=6)
        d.polygon([(530, y - 12), (500, y), (530, y + 12)], fill=g)
    ln(d, (500, 300), (500, 760), g=g, w=4)


def gate(d, g=GOLD):
    """باب الرحمة/الفتح."""
    d.arc([300, 240, 700, 640], 180, 360, fill=g, width=9)
    ln(d, (300, 440), (300, 740), g=g, w=9)
    ln(d, (700, 440), (700, 740), g=g, w=9)
    ln(d, (240, 740), (760, 740), g=g, w=8)
    ln(d, (500, 740), (500, 480), g=g, w=4)
    for a in (240, 270, 300):
        import math
        r = math.radians(a)
        d.line([(500, 740), (500 + 260 * math.cos(r), 740 + 260 * math.sin(r))], fill=g, width=4)


def rays_scene(d, g=GOLD):
    """فصّلت/الشرح: انتشار النور."""
    circ(d, 500, 520, 60, g=g, w=8)
    rays(d, 500, 520, 110, 380, 20, 5, g)


def council(d, g=GOLD):
    """الشورى: دائرة تشاور."""
    circ(d, 500, 520, 280, g=g, w=4)
    import math
    for i in range(9):
        a = math.radians(i * 40 - 90)
        dot(d, 500 + 280 * math.cos(a), 520 + 280 * math.sin(a), 22, g)
    circ(d, 500, 520, 90, g=g, w=6)


def ornament(d, g=GOLD):
    """زخرف: نجمة زخرفية."""
    star(d, 500, 520, 300, 8, 7, g)
    star(d, 500, 520, 180, 8, 5, g)
    circ(d, 500, 520, 70, g=g, w=6)


def smoke(d, g=GOLD):
    """دخان."""
    for i, x in enumerate((360, 500, 640)):
        pts = []
        for k in range(9):
            pts.append((x + (60 if k % 2 else -60) * (1 + i * 0.15), 760 - k * 65))
        d.line(pts, fill=g, width=8, joint='curve')
    ln(d, (200, 780), (800, 780), g=g, w=7)


def kneeling(d, g=GOLD):
    """جاثية."""
    for x in (300, 500, 700):
        circ(d, x, 440, 44, g=g, w=7)
        ln(d, (x, 490), (x, 620), g=g, w=8)
        ln(d, (x - 70, 640), (x + 70, 640), g=g, w=8)
    ln(d, (180, 670), (820, 670), g=g, w=6)


def dunes(d, g=GOLD):
    """الأحقاف: رمال."""
    for y in (460, 600, 740):
        d.arc([150, y - 120, 700, y + 120], 200, 340, fill=g, width=8)
        d.arc([500, y - 120, 900, y + 120], 200, 350, fill=g, width=8)


def minbar(d, g=GOLD):
    """منبر الجمعة/محمد."""
    for i in range(3):
        d.rectangle([330 + i * 60, 640 - i * 90, 670 - i * 60, 660 - i * 90], outline=g, width=7)
    ln(d, (400, 380), (400, 200), g=g, w=6)
    crescent(d, 400, 190, 34, w=5, g=g)
    ln(d, (230, 720), (770, 720), g=g, w=8)


def lattice(d, g=GOLD):
    """الحجرات: مشربية."""
    d.rectangle([280, 260, 720, 740], outline=g, width=9)
    for i in range(1, 5):
        y = 260 + i * 96
        ln(d, (280, y), (720, y), g=g, w=4)
    for i in range(1, 4):
        x = 280 + i * 110
        ln(d, (x, 260), (x, 740), g=g, w=4)
    for i in range(3):
        d.ellipse([340 + i * 110, 400, 420 + i * 110, 480], outline=g, width=4)


def seeds(d, g=GOLD):
    """الذاريات: ذرّ."""
    for i in range(5):
        import math
        a = math.radians(210 + i * 30)
        d.line([(300, 700), (300 + 420 * math.cos(a), 700 + 420 * math.sin(a))], fill=g, width=5)
        dot(d, 300 + 420 * math.cos(a), 700 + 420 * math.sin(a), 12, g)
    circ(d, 300, 700, 42, g=g, w=7)


def moon_split(d, g=GOLD):
    """انشقاق القمر."""
    d.arc([250, 240, 620, 610], 300, 120, fill=g, width=10)
    d.arc([420, 240, 790, 610], 240, 60, fill=g, width=10)
    for y in (620, 690, 760):
        ln(d, (300 + y % 100, y), (700 - y % 100, y), g=g, w=4)


def mercy(d, g=GOLD):
    """الرحمن: مطر ونماء."""
    for i in range(4):
        y = 260 + i * 90
        for k in range(5):
            x = 260 + k * 120 + (i % 2) * 60
            ln(d, (x, y), (x - 25, y + 60), g=g, w=5)
    circ(d, 500, 700, 90, g=g, w=7)
    ln(d, (500, 610), (500, 470), g=g, w=6)
    ln(d, (500, 700), (410, 640), g=g, w=6)
    ln(d, (500, 700), (590, 640), g=g, w=6)


def falling(d, g=GOLD):
    """الواقعة/الحاقة: نجوم تتساقط."""
    for i in range(4):
        ln(d, (200 + i * 60, 250 + i * 40), (520 + i * 50, 640 + i * 40), g=g, w=4)
        dot(d, 520 + i * 50, 640 + i * 40, 10, g)
    hill(d, 760, g=g, h=60)


def iron(d, g=GOLD):
    """الحديد."""
    poly(d, [(280, 420), (620, 380), (740, 520), (520, 700), (260, 620)], g=g)
    ln(d, (330, 500), (600, 460), g=g, w=4)
    ln(d, (300, 570), (560, 630), g=g, w=4)
    rays(d, 720, 300, 50, 110, 8, 4, g, 200, 340)


def dialogue(d, g=GOLD):
    """المجادلة: حوار."""
    d.rounded_rectangle([220, 300, 540, 520], 60, outline=g, width=8)
    ln(d, (330, 520), (280, 620), g=g, w=8)
    d.rounded_rectangle([460, 560, 780, 760], 60, outline=g, width=8)
    ln(d, (660, 760), (710, 840), g=g, w=8)
    for i in range(2):
        ln(d, (280, 380 + i * 60), (480, 380 + i * 60), g=g, w=4)


def caravan(d, g=GOLD):
    """الحشر/قريش: قافلة."""
    hill(d, 640, g=g, h=60)
    for x in (320, 520, 720):
        circ(d, x, 640, 30, g=g, w=6)
        ln(d, (x + 30, 640), (x + 80, 620), g=g, w=5)
        ln(d, (x, 670), (x, 720), g=g, w=5)
    ln(d, (200, 730), (800, 730), g=g, w=5)
    star(d, 780, 240, 34, 5, 4, g)


def test(d, g=GOLD):
    """الممتحنة: اختبار القلوب."""
    circ(d, 390, 500, 160, g=g, w=8)
    circ(d, 610, 500, 160, g=g, w=8)
    ln(d, (500, 320), (500, 220), g=g, w=5)
    star(d, 500, 190, 30, 5, 4, g)


def soldiers(d, g=GOLD):
    """الصف: صفوف."""
    for i in range(3):
        y = 400 + i * 130
        for k in range(4):
            x = 280 + k * 150
            d.arc([x - 45, y - 60, x + 45, y + 60], 180, 360, fill=g, width=6)
            ln(d, (x, y + 60), (x, y + 120), g=g, w=6)
    ln(d, (180, 720), (820, 720), g=g, w=6)


def mosque(d, g=GOLD):
    """مسجد الجمعة."""
    d.arc([320, 300, 680, 660], 180, 360, fill=g, width=9)
    ln(d, (320, 480), (320, 720), g=g, w=8)
    ln(d, (680, 480), (680, 720), g=g, w=8)
    for x in (230, 770):
        ln(d, (x, 420), (x, 720), g=g, w=7)
        d.arc([x - 35, 340, x + 35, 420], 180, 360, fill=g, width=6)
    ln(d, (170, 720), (830, 720), g=g, w=8)
    ln(d, (500, 230), (500, 300), g=g, w=5)


def mask(d, g=GOLD):
    """المنافقون: وجهان."""
    d.arc([220, 300, 560, 640], 90, 270, fill=g, width=9)
    d.arc([440, 300, 780, 640], 270, 90, fill=g, width=9)
    dot(d, 330, 450, 14, g)
    dot(d, 670, 450, 14, g)
    ln(d, (500, 300), (500, 640), g=g, w=4)
    ln(d, (500, 640), (500, 760), g=g, w=6)


def market(d, g=GOLD):
    """التغابن: سوق الكسب والخسارة."""
    circ(d, 400, 420, 90, g=g, w=8)
    circ(d, 620, 420, 90, g=g, w=8)
    circ(d, 510, 560, 90, g=g, w=8)
    ln(d, (280, 720), (740, 720), g=g, w=7)
    for i in range(3):
        ln(d, (330 + i * 150, 760), (420 + i * 150, 760), g=g, w=5)


def contract(d, g=GOLD):
    """الطلاق: وثيقة وميثاق."""
    d.rounded_rectangle([300, 240, 700, 720], 20, outline=g, width=9)
    for i in range(4):
        ln(d, (350, 340 + i * 80), (650, 340 + i * 80), g=g, w=4)
    circ(d, 640, 690, 40, g=g, w=6)
    waves(d, 800, g, 5, amp=8)


def house(d, g=GOLD):
    """التحريم: بيوت النور."""
    poly(d, [(250, 500), (500, 300), (750, 500)], g=g)
    d.rectangle([300, 500, 700, 720], outline=g, width=8)
    for x in (380, 500, 620):
        d.rectangle([x - 35, 560, x + 35, 640], outline=g, width=5)
    circ(d, 500, 690, 22, g=g, w=5)


def crown(d, g=GOLD):
    """الملك."""
    poly(d, [(280, 560), (280, 380), (400, 470), (500, 340), (600, 470), (720, 380), (720, 560)], g=g)
    ln(d, (280, 620), (720, 620), g=g, w=9)
    for x in (280, 500, 720):
        star(d, x, 320 if x == 500 else 360, 26, 5, 4, g)


def haqqa(d, g=GOLD):
    """الحاقة: وقوع الحق."""
    ln(d, (200, 300), (800, 300), g=g, w=6)
    ln(d, (500, 300), (500, 520), g=g, w=5)
    circ(d, 500, 620, 110, g=g, w=9)
    rays(d, 500, 760, 40, 100, 6, 4, g, 200, 340)


def ladder(d, g=GOLD):
    """المعارج: معرج."""
    ln(d, (350, 780), (620, 200), g=g, w=7)
    ln(d, (450, 780), (720, 200), g=g, w=7)
    for i in range(5):
        y = 730 - i * 115
        ln(d, (345 + i * 55, y), (445 + i * 55, y), g=g, w=5)
    star(d, 760, 200, 34, 5, 4, g)


def ark(d, g=GOLD):
    """نوح: السفينة."""
    ln(d, (200, 480), (800, 480), g=g, w=9)
    d.arc([200, 300, 800, 660], 0, 180, fill=g, width=9)
    ln(d, (500, 300), (500, 120), g=g, w=7)
    poly(d, [(500, 150), (660, 190), (500, 240)], g=g)
    waves(d, 620, g, 7, amp=20)
    waves(d, 720, g, 6, amp=18)


def flame(d, g=GOLD):
    """الجن: نار صافية."""
    d.arc([360, 240, 640, 760], 250, 110, fill=g, width=8)
    d.arc([400, 380, 600, 760], 250, 110, fill=g, width=6)
    ln(d, (500, 760), (500, 520), g=g, w=5)
    for i in range(3):
        ln(d, (250 + i * 200, 820), (350 + i * 200, 820), g=g, w=5)


def wrapped(d, g=GOLD):
    """المزمل/المدثر: متلفّف."""
    circ(d, 500, 330, 62, g=g, w=8)
    d.arc([330, 380, 670, 780], 180, 360, fill=g, width=9)
    ln(d, (330, 580), (330, 760), g=g, w=9)
    ln(d, (670, 580), (670, 760), g=g, w=9)
    for i in range(3):
        d.arc([360 + i * 30, 400 + i * 40, 640 - i * 30, 560 + i * 40], 200, 340, fill=g, width=4)


def trumpet(d, g=GOLD):
    """النبأ: الصور."""
    ln(d, (230, 660), (520, 560), g=g, w=9)
    poly(d, [(520, 560), (760, 420), (760, 700), (520, 640)], g=g)
    circ(d, 240, 660, 22, g=g, w=6)
    for i, r in enumerate((80, 130, 180)):
        arc(d, 250, 660, r, 150, 210, g=g, w=5)


def above(d, g=GOLD):
    """الأعلى: ذروة وتسبيح."""
    ln(d, (150, 720), (500, 240), g=g, w=10)
    ln(d, (500, 240), (860, 720), g=g, w=10)
    ln(d, (100, 720), (900, 720), g=g, w=7)
    rays(d, 500, 200, 60, 130, 9, 4, g, 190, 350)


def shadow(d, g=GOLD):
    """الغاشية: ظلّ يغشى."""
    for i in range(3):
        d.arc([200 - i * 40, 300 + i * 60, 800 + i * 40, 700 + i * 60], 180, 360, fill=g, width=6)
    for x in (380, 500, 620):
        dot(d, x, 620, 14, g)


def dawn(d, g=GOLD):
    """الفجر/الضحى: شروق."""
    d.arc([250, 380, 750, 880], 180, 360, fill=g, width=9)
    ln(d, (140, 630), (860, 630), g=g, w=8)
    rays(d, 500, 630, 300, 380, 11, 5, g, 195, 345)
    for y in (700, 760, 820):
        ln(d, (260 + (y - 700) // 2, y), (740 - (y - 700) // 2, y), g=g, w=4)


def city(d, g=GOLD):
    """البلد الأمين."""
    for x, h in ((300, 200), (430, 280), (560, 240), (690, 180)):
        d.rectangle([x - 50, 700 - h, x + 50, 700], outline=g, width=5)
    ln(d, (180, 720), (820, 720), g=g, w=8)
    hill(d, 500, g=g, h=70)
    crescent(d, 790, 240, 44, w=5, g=g)


def sun(d, g=GOLD):
    """الشمس."""
    circ(d, 500, 520, 130, g=g, w=9)
    rays(d, 500, 520, 180, 330, 16, 6, g)


def night(d, g=GOLD):
    """الليل."""
    crescent(d, 500, 480, 200, w=10, g=g)
    for cx, cy, r in ((300, 320, 22), (700, 300, 26), (250, 700, 18), (740, 700, 20), (500, 250, 14)):
        star(d, cx, cy, r, 5, 4, g)


def figs(d, g=GOLD):
    """التين والزيتون."""
    ln(d, (500, 760), (500, 380), g=g, w=9)
    for a in (-55, -20, 20, 55):
        import math
        r = math.radians(a - 90)
        d.line([(500, 400), (500 + 240 * math.cos(r), 400 + 240 * math.sin(r))], fill=g, width=6)
        circ(d, 500 + 250 * math.cos(r), 400 + 250 * math.sin(r), 30, g=g, w=5)
    dot(d, 460, 470, 18, g)
    dot(d, 540, 500, 16, g)
    ln(d, (380, 790), (620, 790), g=g, w=6)


def night_glow(d, g=GOLD):
    """القدر: ليلة مضيئة."""
    circ(d, 500, 500, 150, g=g, w=8)
    rays(d, 500, 500, 200, 320, 14, 5, g)
    for cx, cy, r in ((260, 280, 18), (740, 300, 20), (280, 740, 16), (720, 720, 18)):
        star(d, cx, cy, r, 5, 4, g)


def proof(d, g=GOLD):
    """البينة: حجة مشرقة."""
    poly(d, [(200, 480), (500, 420), (500, 740), (200, 700)], g=g)
    poly(d, [(800, 480), (500, 420), (500, 740), (800, 700)], g=g)
    ln(d, (500, 420), (500, 740), g=g, w=9)
    rays(d, 500, 360, 60, 150, 11, 5, g, 200, 340)


def quake(d, g=GOLD):
    """الزلزلة: شقوق."""
    ln(d, (120, 700), (880, 700), g=g, w=8)
    for i, x in enumerate((320, 500, 680)):
        poi = [(x, 700)]
        y = 700
        k = 0
        while y > 300:
            y -= 45
            k += 1
            poi.append((x + (32 if k % 2 else -32), y))
        d.line(poi, fill=g, width=6, joint='curve')
    for x in (240, 760):
        d.arc([x - 60, 720, x + 60, 800], 180, 360, fill=g, width=5)


def horses(d, g=GOLD):
    """العاديات."""
    poly(d, [(180, 520), (260, 470), (330, 490), (420, 450), (520, 470), (600, 520),
             (640, 600), (600, 660), (560, 610), (470, 610), (430, 680), (380, 680),
             (380, 610), (300, 600), (260, 670), (210, 660)], g=g)
    ln(d, (640, 520), (720, 470), g=g, w=7)
    ln(d, (712, 470), (730, 420), g=g, w=6)
    for i in range(3):
        ln(d, (200 + i * 60, 760), (140 + i * 60, 810), g=g, w=5)


def strike(d, g=GOLD):
    """القارعة: طَرْق."""
    circ(d, 500, 520, 90, g=g, w=9)
    for r in (160, 230, 300):
        arc(d, 500, 520, r, 200, 340, g=g, w=6)
    for i, x in enumerate((300, 500, 700)):
        ln(d, (x, 220), (x, 300), g=g, w=6)


def heaps(d, g=GOLD):
    """التكاثر: أكوام."""
    for i in range(3):
        y = 700 - i * 110
        circ(d, 380, y, 55, g=g, w=6)
        circ(d, 500, y - 20, 55, g=g, w=6)
        circ(d, 620, y, 55, g=g, w=6)
    ln(d, (200, 740), (800, 740), g=g, w=7)


def hourglass(d, g=GOLD):
    """العصر: مرّ الزمن."""
    circuit = [(360, 240), (640, 240), (510, 490), (640, 760), (360, 760), (490, 490)]
    d.polygon(circuit, outline=g, width=9)
    ln(d, (360, 240), (640, 240), g=g, w=9)
    ln(d, (360, 760), (640, 760), g=g, w=9)
    ln(d, (470, 640), (530, 640), g=g, w=5)
    dot(d, 500, 560, 14, g)


def tongues(d, g=GOLD):
    """الهمزة: ألسنة وأقاويل."""
    for i, y in enumerate((360, 500, 640)):
        ln(d, (240, y), (400, y), g=g, w=6)
        d.polygon([(400, y - 14), (450, y), (400, y + 14)], fill=g)
    for x in (620, 700, 780):
        ln(d, (x, 300), (x, 700), g=g, w=5)


def elephant(d, g=GOLD):
    """الفيل."""
    poly(d, [(600, 300), (700, 320), (740, 420), (740, 600), (700, 660), (620, 660),
             (600, 560), (480, 540), (400, 560), (380, 660), (320, 660), (300, 540),
             (300, 420), (380, 380), (450, 380), (520, 340)], g=g)
    d.arc([700, 440, 830, 700], 270, 90, fill=g, width=9)
    dot(d, 660, 380, 10, g)
    for i in range(3):
        d.arc([240 + i * 90, 160 + i * 30, 330 + i * 90, 220 + i * 30], 180, 360, fill=g, width=5)


def bowl(d, g=GOLD):
    """الماعون: إناء الإعارة."""
    d.arc([280, 400, 720, 780], 0, 180, fill=g, width=9)
    ln(d, (280, 590), (720, 590), g=g, w=9)
    circ(d, 500, 730, 30, g=g, w=5)
    for x in (400, 600):
        d.arc([x - 60, 330, x + 60, 450], 180, 360, fill=g, width=5)


def river(d, g=GOLD):
    """الكوثر: نهر الخير."""
    for i, y in enumerate((420, 560, 700)):
        waves(d, y, g, 7, amp=22, x0=140 + i * 30, x1=860 - i * 30)
    for x in (330, 670):
        ln(d, (x, 400), (x, 300), g=g, w=5)
        circ(d, x, 280, 26, g=g, w=5)


def two_paths(d, g=GOLD):
    """الكافرون: فصل الطريقين."""
    ln(d, (500, 200), (500, 780), g=g, w=5)
    ln(d, (300, 760), (300, 360), g=g, w=8)
    ln(d, (300, 360), (420, 280), g=g, w=8)
    ln(d, (700, 760), (700, 360), g=g, w=8)
    ln(d, (700, 360), (580, 280), g=g, w=8)
    dot(d, 300, 800, 16, g)
    dot(d, 700, 800, 16, g)


def victory(d, g=GOLD):
    """النصر: فتح ودخول أفواج."""
    for i in range(3):
        for k in range(3):
            x, y = 330 + k * 170, 700 - i * 110
            circ(d, x, y - 28, 22, g=g, w=5)
            ln(d, (x, y), (x, y + 50), g=g, w=5)
    poly(d, [(480, 260), (480, 160), (660, 200), (480, 250)], g=g)
    ln(d, (480, 160), (480, 300), g=g, w=7)


def rope(d, g=GOLD):
    """المسد: حبل من ليف."""
    import math
    pts_top, pts_bot = [], []
    for i in range(0, 901, 6):
        x = 60 + i * 0.95
        pts_top.append((x, 400 + 70 * math.sin(i / 40.0)))
        pts_bot.append((x, 470 + 70 * math.sin(i / 40.0)))
    d.line(pts_top, fill=g, width=8, joint='curve')
    d.line(pts_bot, fill=g, width=8, joint='curve')
    for i in range(0, 900, 60):
        x = 60 + i * 0.95
        y = 435 + 70 * math.sin(i / 40.0)
        ln(d, (x, y - 45), (x + 60, y + 45), g=g, w=4)


def oneness(d, g=GOLD):
    """الإخلاص: الواحد."""
    circ(d, 500, 500, 70, g=g, w=8, fill=(214, 176, 96, 255))
    rays(d, 500, 500, 130, 340, 24, 5, g)
    circ(d, 500, 500, 260, g=g, w=4)


def knots(d, g=GOLD):
    """الفلق: فلق الصبح."""
    d.arc([240, 420, 760, 940], 180, 360, fill=g, width=10)
    ln(d, (140, 660), (860, 660), g=g, w=8)
    rays(d, 500, 660, 250, 320, 9, 5, g, 200, 340)
    for cx, cy in ((330, 360), (670, 360)):
        circ(d, cx, cy, 40, g=g, w=6)
        ln(d, (cx - 40, cy), (cx + 40, cy), g=g, w=4)
        ln(d, (cx, cy - 40), (cx, cy + 40), g=g, w=4)


def crowd(d, g=GOLD):
    """الناس: جماعة حول المركز."""
    import math
    for ring, n in ((280, 12), (180, 8)):
        for i in range(n):
            a = math.radians(i * 360 / n)
            circ(d, 500 + ring * math.cos(a), 500 + ring * math.sin(a), 26, g=g, w=5)
    circ(d, 500, 500, 60, g=g, w=6)


def throat(d, g=GOLD):
    """العلق: بدء الوحي والخلق."""
    circ(d, 500, 520, 150, g=g, w=8)
    ln(d, (500, 370), (500, 250), g=g, w=6)
    rays(d, 500, 520, 200, 300, 12, 4, g)
    circ(d, 500, 520, 60, g=g, w=5)


def palm(d, g=GOLD):
    """نخلة (عامّ)."""
    ln(d, (500, 780), (500, 420), g=g, w=10)
    for a in (-70, -40, -12, 12, 40, 70):
        import math
        r = math.radians(a - 90)
        d.line([(500, 420), (500 + 200 * math.cos(r), 420 + 200 * math.sin(r))], fill=g, width=7)
    dot(d, 450, 620, 14, g)
    dot(d, 550, 660, 14, g)


def hill_scene(d, g=GOLD):
    """آفاق وأرض."""
    hill(d, 560, g=g, h=110)
    hill(d, 700, g=g, h=90)
    ln(d, (120, 800), (880, 800), g=g, w=5)
    crescent(d, 760, 280, 50, w=5, g=g)



def tawaf(d, g=GOLD):
    """الحج: طواف حول الكعبة."""
    import math
    d.rectangle([430, 380, 570, 560], outline=g, width=8)
    ln(d, (430, 440), (570, 440), g=g, w=9)
    for r, n, sz in ((190, 10, 20), (290, 14, 14)):
        for i in range(n):
            a = math.radians(i * 360 / n + 12)
            circ(d, 500 + r * math.cos(a), 470 + r * 0.72 * math.sin(a), sz, g=g, w=4)
    circ(d, 500, 470, 330, g=g, w=3)


def expand(d, g=GOLD):
    """الشرح: انشراح الصدر برفع الذكر."""
    d.arc([300, 280, 700, 720], 200, 340, fill=g, width=9)
    ln(d, (300, 500), (300, 760), g=g, w=9)
    ln(d, (700, 500), (700, 760), g=g, w=9)
    ln(d, (240, 760), (760, 760), g=g, w=8)
    ln(d, (500, 700), (500, 430), g=g, w=6)
    ln(d, (500, 430), (420, 500), g=g, w=6)
    ln(d, (500, 430), (580, 500), g=g, w=6)
    rays(d, 500, 760, 70, 180, 11, 4, g, 205, 335)


def peak_light(d, g=GOLD):
    """الطور: جبل كلّم الله عنده موسى."""
    ln(d, (150, 720), (500, 320), g=g, w=10)
    ln(d, (500, 320), (860, 720), g=g, w=10)
    ln(d, (100, 720), (900, 720), g=g, w=7)
    rays(d, 500, 330, 80, 190, 13, 5, g, 200, 340)
    d.rectangle([452, 560, 494, 640], outline=g, width=5)
    d.rectangle([506, 560, 548, 640], outline=g, width=5)


def judgment(d, g=GOLD):
    """ص: مجلس الحكم."""
    d.rectangle([420, 300, 580, 360], outline=g, width=7)
    ln(d, (440, 360), (440, 520), g=g, w=6)
    ln(d, (560, 360), (560, 520), g=g, w=6)
    ln(d, (380, 520), (620, 520), g=g, w=7)
    for x in (300, 700):
        circ(d, x, 470, 40, g=g, w=6)
        ln(d, (x, 512), (x, 660), g=g, w=7)
    ln(d, (200, 700), (800, 700), g=g, w=6)
    ln(d, (440, 420), (560, 420), g=g, w=4)


def counsel(d, g=GOLD):
    """غافر: مؤمن ينصح قومه."""
    circ(d, 400, 330, 58, g=g, w=8)
    ln(d, (400, 392), (400, 620), g=g, w=9)
    ln(d, (400, 450), (540, 380), g=g, w=8)
    ln(d, (540, 380), (600, 300), g=g, w=7)
    ln(d, (400, 620), (340, 740), g=g, w=8)
    ln(d, (400, 620), (470, 740), g=g, w=8)
    for i in range(3):
        arc(d, 660, 340, 70 + i * 55, 300, 60, g=g, w=5)
    ln(d, (200, 780), (800, 780), g=g, w=6)


def gate_open(d, g=GOLD):
    """الفتح: باب مفتوح وأشعة."""
    d.arc([300, 260, 700, 660], 180, 360, fill=g, width=9)
    ln(d, (300, 460), (300, 760), g=g, w=9)
    ln(d, (700, 460), (700, 760), g=g, w=9)
    ln(d, (240, 760), (760, 760), g=g, w=8)
    for x0, x1 in ((180, 290), (710, 820)):
        for k in range(3):
            ln(d, (x0 + k * 18, 420 + k * 60), (x1 - k * 18, 480 + k * 60), g=g, w=4)
    for a in (240, 270, 300):
        import math
        r = math.radians(a)
        d.line([(500, 760), (500 + 240 * math.cos(r), 760 + 240 * math.sin(r))], fill=g, width=4)


def averted(d, g=GOLD):
    """عبس: وجه مُعرض وأعمى يقترب."""
    d.arc([260, 300, 640, 700], 90, 300, fill=g, width=9)
    dot(d, 420, 470, 14, g)
    ln(d, (330, 590), (470, 570), g=g, w=6)
    circ(d, 700, 560, 46, g=g, w=6)
    ln(d, (700, 606), (700, 720), g=g, w=7)
    ln(d, (700, 720), (650, 790), g=g, w=6)
    ln(d, (700, 720), (750, 790), g=g, w=6)
    ln(d, (660, 540), (600, 500), g=g, w=5)
    ln(d, (740, 540), (800, 500), g=g, w=5)


def sun_veiled(d, g=GOLD):
    """التكوير: الشمس إذا كُوّرت."""
    circ(d, 500, 500, 150, g=g, w=9)
    import math
    for i in range(2):
        pts = [(500 + (190 + 40 * math.sin(a / 18.0)) * math.cos(math.radians(a)),
                500 + (190 + 40 * math.sin(a / 18.0)) * math.sin(math.radians(a)))
               for a in range(0, 361, 12)]
        d.line(pts, fill=g, width=6, joint='curve')
    for a in (210, 330):
        r = math.radians(a)
        d.line([(500 + 130 * math.cos(r), 500 + 130 * math.sin(r)),
                (500 + 260 * math.cos(r), 500 + 260 * math.sin(r))], fill=g, width=4)


def sky_split(d, g=GOLD):
    """الانفطار: السماء إذا انفطرت."""
    ln(d, (120, 380), (880, 380), g=g, w=9)
    for x in (330, 500, 670):
        ln(d, (x, 380), (x - 40, 560), g=g, w=6)
        ln(d, (x - 40, 560), (x + 30, 740), g=g, w=6)
    for i in range(3):
        circ(d, 260 + i * 240, 270, 26, g=g, w=5)


def earth_split(d, g=GOLD):
    """الانشقاق: الأرض إذا انشقّت."""
    ln(d, (120, 660), (880, 660), g=g, w=9)
    ln(d, (500, 660), (430, 800), g=g, w=7)
    ln(d, (500, 660), (580, 800), g=g, w=7)
    for i in range(4):
        ln(d, (250 + i * 140, 720), (330 + i * 140, 720), g=g, w=4)
    crescent(d, 780, 230, 50, w=5, g=g)


def big_star(d, g=GOLD):
    """النجم: النجم إذا هوى."""
    star(d, 500, 460, 210, 8, 7, g)
    star(d, 500, 460, 90, 8, 5, g)
    ln(d, (860, 220), (700, 380), g=g, w=5)
    ln(d, (720, 180), (660, 300), g=g, w=4)


def pullers(d, g=GOLD):
    """النازعات: نازعات تنزع."""
    for i, x in enumerate((320, 500, 680)):
        ln(d, (x, 260), (x, 520), g=g, w=6)
        d.polygon([(x - 26, 520), (x + 26, 520), (x, 620)], fill=g)
    for i, x in enumerate((320, 500, 680)):
        ln(d, (x, 660), (x, 780), g=g, w=5)
    waves(d, 820, g, 5, amp=10)


def expulsion(d, g=GOLD):
    """الحشر: إجلاء القوم."""
    d.rectangle([300, 330, 700, 720], outline=g, width=9)
    d.arc([300, 230, 700, 430], 180, 360, fill=g, width=8)
    ln(d, (400, 720), (400, 500), g=g, w=6)
    ln(d, (480, 720), (480, 500), g=g, w=6)
    ln(d, (740, 520), (900, 520), g=g, w=7)
    d.polygon([(900, 500), (960, 520), (900, 540)], fill=g)
    dot(d, 790, 470, 12, g)


def uneven(d, g=GOLD):
    """المطففين: ميزان ناقص."""
    ln(d, (500, 200), (500, 700), g=g, w=10)
    ln(d, (270, 300), (730, 300), g=g, w=9)
    d.arc([180, 300, 360, 470], 0, 180, fill=g, width=8)
    d.arc([660, 250, 840, 420], 0, 180, fill=g, width=8)
    ln(d, (500, 700), (390, 760), g=g, w=8)
    ln(d, (500, 700), (610, 760), g=g, w=8)
    ln(d, (660, 250), (600, 300), g=g, w=4)


def lyre(d, g=GOLD):
    """الشعراء: قيثارة الشعر."""
    d.arc([300, 300, 700, 760], 180, 360, fill=g, width=9)
    ln(d, (300, 530), (300, 760), g=g, w=9)
    ln(d, (700, 530), (700, 760), g=g, w=9)
    for x in (380, 460, 540, 620):
        ln(d, (x, 760), (x, 420), g=g, w=3)
    ln(d, (280, 420), (720, 420), g=g, w=6)
    for cx, cy in ((240, 300), (760, 300)):
        star(d, cx, cy, 34, 5, 4, g)


def towers(d, g=GOLD):
    """البروج: بروج في السماء."""
    for x, h in ((260, 150), (500, 220), (740, 150)):
        d.rectangle([x - 55, 680 - h, x + 55, 680], outline=g, width=6)
        d.arc([x - 55, 680 - h - 55, x + 55, 680 - h + 55], 180, 360, fill=g, width=6)
    ln(d, (140, 700), (860, 700), g=g, w=8)
    for cx, cy, r in ((300, 200, 18), (700, 170, 22), (500, 140, 14), (860, 300, 16)):
        star(d, cx, cy, r, 5, 4, g)


def morning(d, g=GOLD):
    """الضحى: ضوء الضحى."""
    circ(d, 500, 420, 100, g=g, w=8)
    rays(d, 500, 420, 150, 280, 15, 5, g)
    for i in range(2):
        d.arc([240 + i * 60, 560 + i * 60, 760 - i * 60, 900 - i * 60], 180, 360, fill=g, width=6)
    ln(d, (140, 800), (860, 800), g=g, w=6)


def shooting(d, g=GOLD):
    """الطارق: نجم ثاقب يخرق الليل."""
    star(d, 560, 480, 90, 5, 6, g)
    ln(d, (490, 550), (180, 800), g=g, w=7)
    ln(d, (450, 510), (150, 720), g=g, w=3)
    ln(d, (520, 590), (220, 850), g=g, w=3)
    for cx, cy, r in ((260, 260, 18), (780, 240, 22), (830, 640, 16)):
        star(d, cx, cy, r, 5, 4, g)


def blow(d, g=GOLD):
    """المرسلات: عواصف متتابعة."""
    for i, y in enumerate((380, 520, 660)):
        pts = []
        for k in range(8):
            pts.append((140 + k * 96, y + (28 if k % 2 else -28)))
        d.line(pts, fill=g, width=7, joint='curve')
        for k in range(4):
            dot(d, 240 + k * 160 + i * 30, y + 90, 8, g)


def rise(d, g=GOLD):
    """القيامة: قيام الأيدي والشهادة."""
    ln(d, (200, 660), (800, 660), g=g, w=7)
    for i, x in enumerate((360, 500, 640)):
        circ(d, x, 590, 34, g=g, w=6)
        ln(d, (x, 556), (x, 400 - i * 20), g=g, w=7)
    rays(d, 500, 300, 90, 190, 11, 4, g, 200, 340)

# ───────────────────────── الخريطة: سورة ⇒ شعار ─────────────────────────
SCENE_OF = {
    1: book, 2: cow, 3: arches, 4: figures, 5: table, 6: cattle, 7: terraces,
    8: banner, 9: drop, 10: whale, 11: winds, 12: well, 13: lightning, 14: kaaba,
    15: tombs, 16: bee, 17: dome_night, 18: cave, 19: mihrab, 20: staff,
    21: stars_chain, 22: tawaf, 23: prayer, 24: lamp, 25: scales, 26: lyre,
    27: ant, 28: road, 29: spider, 30: standards, 31: lantern, 32: sujood,
    33: tents, 34: columns, 35: orbits, 36: heart, 37: wings, 38: judgment,
    39: processions, 40: counsel, 41: rays_scene, 42: council, 43: ornament,
    44: smoke, 45: kneeling, 46: dunes, 47: minbar, 48: gate_open, 49: lattice,
    50: peak, 51: seeds, 52: peak_light, 53: big_star, 54: moon_split, 55: mercy,
    56: falling, 57: iron, 58: dialogue, 59: expulsion, 60: test, 61: soldiers,
    62: mosque, 63: mask, 64: market, 65: contract, 66: house, 67: crown,
    68: quill, 69: haqqa, 70: ladder, 71: ark, 72: flame, 73: wrapped,
    74: wrapped, 75: rise, 76: palm, 77: blow, 78: trumpet, 79: pullers,
    80: averted, 81: sun_veiled, 82: sky_split, 83: uneven, 84: earth_split, 85: towers,
    86: shooting, 87: above, 88: shadow, 89: dawn, 90: city, 91: sun,
    92: night, 93: morning, 94: expand, 95: figs, 96: throat, 97: night_glow,
    98: proof, 99: quake, 100: horses, 101: strike, 102: heaps, 103: hourglass,
    104: tongues, 105: elephant, 106: caravan, 107: bowl, 108: river,
    109: two_paths, 110: victory, 111: rope, 112: oneness, 113: knots,
    114: crowd,
}

# وصف نصّي مختصر للشعار (للاستخدام في التوثيق/البدائل)
LABEL = {
    'book': 'كتاب', 'cow': 'بقرة', 'arches': 'أقواس', 'figures': 'جماعة',
    'table': 'مائدة', 'cattle': 'أنعام', 'terraces': 'أرض منقورة', 'banner': 'راية',
    'drop': 'قطرة', 'whale': 'حوت', 'winds': 'رياح', 'well': 'جبّ', 'lightning': 'برق',
    'kaaba': 'كعبة', 'tombs': 'مقابر صخرية', 'bee': 'نحل', 'dome_night': 'قبة ونجوم',
    'cave': 'كهف', 'mihrab': 'محراب', 'staff': 'عصا', 'stars_chain': 'نجوم',
    'prayer': 'مصلٍّ', 'lamp': 'مشكاة', 'scales': 'ميزان', 'quill': 'قلم',
    'ant': 'نملة', 'road': 'طريق', 'spider': 'عنكبوت', 'standards': 'رايتان',
    'lantern': 'فانوس', 'sujood': 'ساجد', 'tents': 'مخيّم', 'columns': 'أعمدة',
    'orbits': 'أفلاك', 'heart': 'قلب', 'wings': 'أجنحة', 'peak': 'جبل',
    'processions': 'زمر', 'gate': 'باب', 'rays_scene': 'أشعة', 'council': 'شورى',
    'ornament': 'زخرف', 'smoke': 'دخان', 'kneeling': 'جاثية', 'dunes': 'رمال',
    'minbar': 'منبر', 'lattice': 'مشربية', 'seeds': 'ذرّ', 'moon_split': 'قمر',
    'mercy': 'مطر ونماء', 'falling': 'تساقط', 'iron': 'حديد', 'dialogue': 'حوار',
    'caravan': 'قافلة', 'test': 'امتحان', 'soldiers': 'صفوف', 'mosque': 'مسجد',
    'mask': 'وجهان', 'market': 'سوق', 'contract': 'وثيقة', 'house': 'بيوت',
    'crown': 'تاج', 'haqqa': 'وقوع', 'ladder': 'معراج', 'ark': 'سفينة',
    'flame': 'نار', 'wrapped': 'متلفّف', 'trumpet': 'صور', 'above': 'ذروة',
    'shadow': 'ظلّ', 'dawn': 'شروق', 'city': 'مدينة', 'sun': 'شمس', 'night': 'ليل',
    'figs': 'تين وزيتون', 'night_glow': 'ليلة مضيئة', 'proof': 'كتاب مشرق',
    'quake': 'زلزلة', 'horses': 'خيل', 'strike': 'طرق', 'heaps': 'أكوام',
    'hourglass': 'ساعة رملية', 'tongues': 'ألسنة', 'elephant': 'فيل',
    'bowl': 'إناء', 'river': 'نهر', 'two_paths': 'طريقان', 'victory': 'فتح',
    'rope': 'حبل', 'oneness': 'الواحد', 'knots': 'فلق', 'crowd': 'جماعة',
    'throat': 'علق', 'tawaf': 'طواف', 'peak_light': 'جبل مضيء',
    'judgment': 'مجلس حكم', 'counsel': 'ناصح', 'expand': 'انشراح', 'sun_veiled': 'شمس مكوّرة',
    'sky_split': 'سماء منفطرة', 'earth_split': 'أرض منشقّة', 'big_star': 'نجم',
    'pullers': 'نازعات', 'expulsion': 'إجلاء', 'uneven': 'ميزان ناقص',
    'lyre': 'قيثارة', 'towers': 'بروج', 'morning': 'ضحى', 'blow': 'عواصف', 'shooting': 'نجم ثاقب', 'rise': 'قيام', 'gate_open': 'باب مفتوح', 'averted': 'وجه معرض', 'palm': 'نخلة', 'hill_scene': 'آفاق',
}

_BY_NAME = {f.__name__: f for f in set(SCENE_OF.values())}


def scene_for(n):
    """يعيد دالة شعار السورة."""
    return SCENE_OF.get(n, hill_scene)


def scene_name(n):
    f = scene_for(n)
    return f.__name__


def render_scene(n, size, g=GOLD, blur=0):
    """يرسم شعار السورة على طبقة RGBA بحجم size×size."""
    layer = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    scene_for(n)(d, g)
    if size != S:
        layer = layer.resize((size, size), Image.LANCZOS)
    if blur:
        layer = layer.filter(ImageFilter.GaussianBlur(blur))
    return layer
