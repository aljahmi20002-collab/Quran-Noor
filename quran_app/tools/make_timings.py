#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_timings.py — يحسب توقيتات الآيات (timings/audioDur) من ملفات التلاوة المحلية.

    python3 tools/make_timings.py                # كل السور
    python3 tools/make_timings.py --surahs 67-77 # جزء تبارك
    python3 tools/make_timings.py --dry-run

لماذا: مشغّل الفيديو يحتاج `timings` ليُبرز الآية الصحيحة ويقفز إلى بداية كل آية.
بلا timings يستخدم التطبيق تقديرًا خطيًّا (audioDur/count) فتخرج المزامنة خاطئة.
تُحسب المدة من حجم ملف MP3 (CBR 128 كِلس/ث ⇒ الحجم×8/128000، دقة ~8ms) وهي نفس
الطريقة التي بُني بها الفيديو ⇒ تزامن مطابق.
"""
import argparse
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import noor_paths as P

BITRATE = 128000.0          # CBR لتلاوة المنشاوي المحلية
RECITER_DIR = 'minshawi'


def parse_range(txt):
    out = set()
    for part in txt.replace(' ', '').split(','):
        if not part:
            continue
        if '-' in part:
            a, b = part.split('-', 1)
            out.update(range(int(a), int(b) + 1))
        else:
            out.add(int(part))
    return out


def ayah_durations(s):
    d = os.path.join(P.AUDIO, RECITER_DIR, str(s['n']))
    durs = []
    for a in s['ayahs']:
        f = os.path.join(d, f"{a['i']:03d}.mp3")
        if not os.path.isfile(f):
            return None
        durs.append(os.path.getsize(f) * 8 / BITRATE)
    return durs


def main():
    ap = argparse.ArgumentParser(description='حساب timings/audioDur من ملفات التلاوة')
    ap.add_argument('--surahs', help='مثال: 67-77 أو 1,18')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--no-backup', action='store_true')
    ap.add_argument('--force', action='store_true',
                    help='استبدال timings الموجودة أيضًا (افتراضيًا: تُملأ الفارغة فقط)')
    a = ap.parse_args()

    data = P.load_data()
    want = parse_range(a.surahs) if a.surahs else None

    changed = same = missing = 0
    for s in data:
        if want and s['n'] not in want:
            continue
        durs = ayah_durations(s)
        if not durs:
            print(f"  ✗ {s['n']:>3} {s['name']}: ملفات تلاوة ناقصة")
            missing += 1
            continue
        t, cum = [], 0.0
        for d in durs:
            t.append([round(cum, 3), round(cum + d, 3)])
            cum += d
        total = round(cum, 3)
        if s.get('timings') == t and abs((s.get('audioDur') or 0) - total) < 0.002:
            same += 1
            continue
        if s.get('timings') and not a.force:
            # موجودة أصلًا (قد تكون محاذاة VAD للتلاوة المتّصلة) ⇒ لا نلمسها
            same += 1
            continue
        s['timings'] = t
        s['audioDur'] = total
        changed += 1

    print(f"سيُحدَّث: {changed} · مطابق مسبقًا: {same} · بلا تلاوة: {missing}")
    if a.dry_run or not changed:
        return 0

    if not a.no_backup:
        bak = P.DATA_JS + '.prev'
        if not os.path.exists(bak):
            shutil.copy2(P.DATA_JS, bak)
            print('نسخة احتياطية:', os.path.basename(bak))

    head = ''
    try:
        with open(P.DATA_JS, encoding='utf-8') as f:
            raw = f.read()
        head = raw.split('window.QURAN_DATA = ', 1)[0]
    except Exception:
        pass
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    with open(P.DATA_JS, 'w', encoding='utf-8') as f:
        f.write(head + 'window.QURAN_DATA = ' + payload + ';\n')
    print('كُتب:', os.path.relpath(P.DATA_JS, P.ROOT), f'({os.path.getsize(P.DATA_JS)/1e6:.2f} MB)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
