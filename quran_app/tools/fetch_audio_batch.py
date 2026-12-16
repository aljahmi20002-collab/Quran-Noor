#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تنزيل تلاوة آية-آية محليًا لقارئ محدّد: assets/audio/<reciter>/<surah>/NNN.mp3

الاستخدام:  REC=ar.minshawi Q=128 python3 tools/fetch_audio_batch.py 1 2 3
"""
import os, sys, json, requests
from concurrent.futures import ThreadPoolExecutor
from noor_paths import ROOT as NOOR_ROOT  # جذر المشروع تلقائيًا (NOOR_ROOT)
APP = NOOR_ROOT
REC = os.environ.get('REC', 'ar.alafasy')   # مشاري راشد العفاسي
Q = os.environ.get('Q', '64')               # 64 kBps: جودة كافية للجوال وحجم أقل
REC_DIR = REC.replace('ar.', '').split('mujawwad')[0]  # مجلد القارئ داخل assets/audio
DATA = json.loads(open(os.path.join(APP, 'js', 'data.js'), encoding='utf-8')
                  .read().split('window.QURAN_DATA = ', 1)[1].rstrip(';\n'))
S = requests.Session()
S.headers.update({'User-Agent': 'NoorQuran/1.0'})
stats = {'ok': 0, 'skip': 0, 'fail': 0}
lock = __import__('threading').Lock()

def job(args):
    g, out = args
    if os.path.exists(out) and os.path.getsize(out) > 3000:
        with lock: stats['skip'] += 1
        return
    for attempt in range(3):
        try:
            r = S.get(f'https://cdn.islamic.network/quran/audio/{Q}/{REC}/{g}.mp3', timeout=60)
            if r.status_code == 200 and len(r.content) > 2000:
                os.makedirs(os.path.dirname(out), exist_ok=True)
                open(out, 'wb').write(r.content)
                with lock: stats['ok'] += 1
                return
        except Exception:
            pass
    with lock: stats['fail'] += 1

if __name__ == '__main__':
    nums = [int(x) for x in sys.argv[1:]]
    tasks = []
    for n in nums:
        s = [x for x in DATA if x['n'] == n][0]
        d = os.path.join(APP, 'assets', 'audio', REC_DIR, str(n))
        for i in range(1, s['count'] + 1):
            tasks.append((s['g0'] + i - 1, os.path.join(d, f'{i:03d}.mp3')))
    print('مهام', len(tasks), flush=True)
    with ThreadPoolExecutor(max_workers=10) as ex:
        for k, _ in enumerate(ex.map(job, tasks)):
            if k % 50 == 0: print(k, stats, flush=True)
    print('DONE', stats, flush=True)
