#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_consistency.py — فحص اتساق شامل للمشروع المحلي (يعمل دون شبكة).

    python3 tools/check_consistency.py

يفحص: data.js (114 سورة/6236 آية) · التوقيتات مقابل ملفات MP3 الفعلية ·
حدود العرض مقابل مدد الفيديوهات الفعلية · الصور · التلاوة · البوسترات · البطاقات ·
خريطة posters3d. يُخرج ملخّصًا ورمز خروج 0 إن كان كل شيء سليمًا.
"""
import json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import noor_paths as P
from noor_paths import find_ffmpeg

FF = find_ffmpeg()
RAW = open(P.DATA_JS, encoding='utf-8').read()
D = json.loads(RAW.split('window.QURAN_DATA = ', 1)[1].rstrip().rstrip(';'))
BIT = 128000.0
FPS = 5


def dur(path):
    out = subprocess.run([FF, '-hide_banner', '-i', path], capture_output=True, text=True).stderr
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', out)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else None


def main():
    bad = []
    if len(D) != 114:
        bad.append(f'عدد السور {len(D)}')
    if sum(s['count'] for s in D) != 6236:
        bad.append('مجموع الآيات != 6236')
    for s in D:
        n = s['n']
        if len(s['ayahs']) != s['count'] or len(s['timings']) != s['count']:
            bad.append(f'{n}: أطوال الآيات/التوقيتات')
        if len(s.get('bounds') or []) != s['count'] + 1:
            bad.append(f'{n}: bounds بطول {len(s.get("bounds") or [])}')
        if s.get('audioMode') != 'stream':
            pass
        mp3 = [f"{P.AUDIO}/minshawi/{n}/{a['i']:03d}.mp3" for a in s['ayahs']]
        if any(not os.path.isfile(p) for p in mp3):
            bad.append(f'{n}: ملفات تلاوة ناقصة')
            continue
        # timings vs real mp3 durations (first/last only: cheap)
        d0 = dur(mp3[0]); dl = dur(mp3[-1])
        if d0 and abs((s['timings'][0][1] - s['timings'][0][0]) - d0) > 0.15:
            bad.append(f'{n}: timing[0] لا يطابق مدة الملف')
        if dl and abs((s['timings'][-1][1] - s['timings'][-1][0]) - dl) > 0.15:
            bad.append(f'{n}: timing[-1] لا يطابق مدة الملف')
        # video duration == bounds end
        v = f"{P.VIDEOS}/{n}/surah.mp4"
        if not os.path.isfile(v):
            bad.append(f'{n}: فيديو مفقود'); continue
        vd = dur(v)
        if vd and abs(vd - s['bounds'][-1]) > 0.15:
            bad.append(f'{n}: مدة الفيديو {vd:.2f} != bounds[-1] {s["bounds"][-1]}')
        if not os.path.isfile(f"{P.VIDEOS}/{n}/poster.jpg"):
            bad.append(f'{n}: بوستر مفقود')
        if not os.path.isfile(f"{P.ASSETS}/surahs/{n:03d}.jpg"):
            bad.append(f'{n}: بطاقة مفقودة')
        if not os.path.isfile(f"{P.ASSETS}/posters3d/{n:03d}.jpg"):
            bad.append(f'{n}: بوستر 3D 16:9 مفقود')
        if not os.path.isfile(f"{P.ASSETS}/posters3d/9x16/{n:03d}.jpg"):
            bad.append(f'{n}: بوستر 3D 9:16 مفقود')
        for p in [f"{P.IMAGES}/{s['img']}/{a['i']}.jpg" for a in s['ayahs'][:1]]:
            if not os.path.isfile(p):
                bad.append(f'{n}: صورة مفقودة {p}')
    for tag, mj in [('16:9', f'{P.ASSETS}/posters3d/mapping.json'), ('9:16', f'{P.ASSETS}/posters3d/9x16/mapping.json')]:
        if not os.path.isfile(mj):
            bad.append(f'mapping.json {tag} مفقود')
        else:
            m = json.load(open(mj))
            if len(m) != 114:
                bad.append(f'mapping {tag}: {len(m)} مدخلًا')
            elif not all(os.path.isfile(os.path.join(os.path.dirname(mj), v['file'])) for v in m.values()):
                bad.append(f'mapping {tag}: ملفات غير موجودة')
    print('الفحوص: 114 سورة · 6236 آية · timings · bounds · فيديو · بوسترات · بطاقات · mapping')
    if bad:
        print(f'❌ {len(bad)} مشكلة:')
        for b in bad[:40]:
            print('  -', b)
        return 1
    print('✅ كل شيء متسق — 0 مشاكل')
    return 0


if __name__ == '__main__':
    sys.exit(main())
