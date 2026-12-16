#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""استبدال الصور المكرّرة بصور جديدة من المجمّع المُعالَج (سريع، بلا تنزيل).

- يقرأ tools/flagged_global.json (نسخ مكرّرة)
- يأخذ من tools/commons2/_grd/<pageid>.jpg مع بصمتها (لا تكرار)
- يحدّث credits.json
"""
import os, sys, json, glob, hashlib, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
import shutil
from noor_paths import ROOT as NOOR_ROOT  # جذر المشروع تلقائيًا (NOOR_ROOT)

APP = NOOR_ROOT
C2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'commons2')
GRD = os.path.join(C2, '_grd'); META = os.path.join(C2, 'pool_meta.json')
CRED_P = os.path.join(APP, 'assets', 'credits.json')


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    flagged = json.load(open(os.path.join(APP, 'tools', 'flagged_global.json')))
    credits = json.load(open(CRED_P))
    meta = {str(i['pageid']): i for i in json.load(open(META))}
    data = json.loads(open(os.path.join(APP, 'js', 'data.js'), encoding='utf-8')
                      .read().split('window.QURAN_DATA = ', 1)[1].rstrip().rstrip(';'))
    folder_of = {s['n']: s['img'] for s in data}
    paths = glob.glob(os.path.join(APP, 'assets', 'images', '*', '*.jpg'))
    with ThreadPoolExecutor(max_workers=8) as ex:
        used = set(h for h in ex.map(md5, paths))
    pool = []
    for g in sorted(glob.glob(GRD + '/*.jpg')):
        h = md5(g)
        if h not in used:
            pool.append((h, g))
    print('pool available', len(pool), 'to refill', len(flagged), flush=True)
    todo = sorted(flagged.items())[:a.limit] if a.limit else sorted(flagged.items())
    i = 0; done = 0
    for key, why in todo:
        if i >= len(pool): break
        n, ay = key.split('/'); ay = ay.replace('.jpg', '')
        folder = folder_of[int(n)]
        h, g = pool[i]; i += 1
        dst = os.path.join(APP, 'assets', 'images', folder, f'{ay}.jpg')
        shutil.copyfile(g, dst)
        pid = os.path.basename(g)[:-4]
        it = meta.get(pid, {})
        credits[f'{folder}/{ay}'] = {'title': it.get('title', ''), 'license': it.get('license', ''),
                                     'artist': it.get('artist', ''), 'src': it.get('descurl', ''),
                                     'theme': credits.get(f'{folder}/{ay}', {}).get('theme', 'earth')}
        used.add(h); done += 1
        if done % 100 == 0: print(done, flush=True)
    json.dump(credits, open(CRED_P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('DONE applied', done, flush=True)


if __name__ == '__main__':
    main()
