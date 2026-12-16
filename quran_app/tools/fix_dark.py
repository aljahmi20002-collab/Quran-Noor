#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""استبدال الصور شديدة الظلمة/المسطّحة بصور واضحة (سطوع متوسط ≥ 45، تباين ≥ 18)."""
import os, sys, json, glob, hashlib, shutil
APP = NOOR_ROOT
GRD = os.path.join(APP, 'tools', 'commons2', '_grd')
META = os.path.join(APP, 'tools', 'commons2', 'pool_meta.json')
AUD = os.path.join(APP, 'tools', 'image_audit.json')
CRED_P = os.path.join(APP, 'assets', 'credits.json')
from PIL import Image, ImageStat
from concurrent.futures import ThreadPoolExecutor
from noor_paths import ROOT as NOOR_ROOT  # جذر المشروع تلقائيًا (NOOR_ROOT)


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()[:16]


def stats(p):
    im = Image.open(p).convert('RGB').resize((32, 32))
    st = ImageStat.Stat(im)
    return sum(st.mean) / 3, sum(st.stddev) / 3


def main():
    rows = json.load(open(AUD))
    targets = [r for r in rows if (0 <= r[3] < 24 or (r[4] < 11 and r[3] < 45))]
    paths = glob.glob(os.path.join(APP, 'assets', 'images', '*', '*.jpg'))
    with ThreadPoolExecutor(max_workers=8) as ex:
        used = set(ex.map(md5, paths))
    pool = []
    for g in sorted(glob.glob(GRD + '/*.jpg')):
        m, s = stats(g)
        if m >= 45 and s >= 18 and md5(g) not in used:
            pool.append((g, md5(g)))
    print('candidates', len(pool), 'targets', len(targets), flush=True)
    cred = json.load(open(CRED_P))
    meta = {str(i['pageid']): i for i in json.load(open(META))}
    data = json.loads(open(os.path.join(APP, 'js', 'data.js'), encoding='utf-8')
                      .read().split('window.QURAN_DATA = ', 1)[1].rstrip().rstrip(';'))
    folder_of = {s['img']: s for s in data if s['img']}
    i = 0; done = 0
    for r in targets:
        if i >= len(pool):
            break
        p = r[0]
        folder = p.split('/')[-2]
        ay = os.path.basename(p)[:-4]
        g, h = pool[i]; i += 1
        shutil.copyfile(g, p)
        used.add(h)
        it = meta.get(os.path.basename(g)[:-4], {})
        cred[f'{folder}/{ay}'] = {'title': it.get('title', ''), 'license': it.get('license', ''),
                                  'artist': it.get('artist', ''), 'src': it.get('descurl', ''),
                                  'theme': cred.get(f'{folder}/{ay}', {}).get('theme', 'earth')}
        done += 1
    json.dump(cred, open(CRED_P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('DONE replaced', done, flush=True)


if __name__ == '__main__':
    main()
