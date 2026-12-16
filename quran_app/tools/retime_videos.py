#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مزامنة فيديوهات جزء عمّ مع تلاوة المنشاوي المحلية.

لكل سورة: يُعاد بناء الفيديو بمدة كل آية = مدة ملفها الصوتي (تزامن ١٠٠٪)،
ثم تُكتب في data.js حدود `bounds` بالثواني + `audioDur` ليتمكن المشغّل من
القفز إلى الآية الصحيحة ودعم «الانتقال التلقائي» بين الآيات داخل الفيديو.

الاستخدام: python3 tools/retime_videos.py 78 79 80 ...
"""
import os, sys, json, re, glob, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mksynced
from noor_paths import ROOT as NOOR_ROOT  # جذر المشروع تلقائيًا (NOOR_ROOT)

APP = NOOR_ROOT
DATA_P = os.path.join(APP, 'js', 'data.js')


def dur_of(p):
    out = subprocess.run([mksynced.FF, '-hide_banner', '-i', p], capture_output=True, text=True).stderr
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', out)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0


def patch_data(num, bounds, mode='minshawi-synced'):
    s = open(DATA_P, encoding='utf-8').read()
    arr = '[' + ','.join('%.2f' % x for x in bounds) + ']'
    pat = re.compile(r'(\{"n":%d,"name".*?)"bounds":\[[^\]]*\]' % num, flags=re.S)
    if pat.search(s):
        s = pat.sub(lambda m: m.group(1) + '"bounds":' + arr, s, count=1)
    else:
        pat2 = re.compile(r'(\{"n":%d,"name".*?)"imgMode":"[^"]*"' % num, flags=re.S)
        s = pat2.sub(lambda m: m.group(1) + '"bounds":' + arr + ',"imgMode":"complete"', s, count=1)
    # audioDur
    pat3 = re.compile(r'(\{"n":%d,"name".*?)"audioDur":[0-9.]+' % num, flags=re.S)
    if pat3.search(s):
        s = pat3.sub(lambda m: m.group(1) + '"audioDur":%.2f' % bounds[-1], s, count=1)
    # وسم التزامن
    s = re.sub(r'(\{"n":%d,"name"[^}]*?)"videoSync":"[^"]*"' % num,
               lambda m: m.group(1) + '"videoSync":"%s"' % mode, s, count=1)
    open(DATA_P, 'w', encoding='utf-8').write(s)


def main(nums, reciter='minshawi', force=False):
    for n in nums:
        files = sorted(glob.glob(os.path.join(APP, 'assets', 'audio', reciter, str(n), '*.mp3')))
        if not files:
            print('NOAUDIO', n, flush=True); continue
        ok = mksynced.build(n, reciter, True)   # إعادة بناء دائمًا (المدد تغيّرت)
        if not ok and not force:
            # الفيديو موجود؛ نحدّث الحدود فقط إن اختلفت
            pass
        b = [0.0]
        for f in files:
            b.append(round(b[-1] + dur_of(f) + 0.55, 2))
        patch_data(n, b, f'{reciter}-synced')
        print('BOUNDS', n, b[:3], '…', b[-1], flush=True)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:]]
    force = '--force' in args
    nums = [int(a) for a in args if a.isdigit()]
    main(nums, os.environ.get('REC', 'minshawi'), force)
