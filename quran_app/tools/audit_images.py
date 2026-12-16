#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق شامل لكل الصور: الأبعاد، السطوع، التكرار داخل السورة، وقابلية الفتح."""
import os, glob, json, hashlib, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageStat
from noor_paths import ROOT as NOOR_ROOT  # جذر المشروع تلقائيًا (NOOR_ROOT)

APP = NOOR_ROOT
OUT = os.path.join(APP, 'tools', 'image_audit.json')

def probe(path):
    try:
        im = Image.open(path)
        w, h = im.size
        im = im.convert('RGB')
        th = im.resize((32, 32))
        st = ImageStat.Stat(th)
        mean = sum(st.mean) / 3
        std = sum(st.stddev) / 3
        md5 = hashlib.md5(open(path, 'rb').read()).hexdigest()[:16]
        return (path, w, h, round(mean, 1), round(std, 1), md5)
    except Exception as e:
        return (path, 0, 0, -1, -1, 'ERR:' + str(e)[:40])

if __name__ == '__main__':
    files = sorted(glob.glob(os.path.join(APP, 'assets', 'images', '*', '*.jpg')))
    res = []
    with ProcessPoolExecutor(max_workers=8) as ex:
        for i, r in enumerate(ex.map(probe, files, chunksize=32)):
            res.append(r)
            if i % 500 == 0:
                print(i, flush=True)
    json.dump(res, open(OUT, 'w'), ensure_ascii=False)
    print('DONE', len(res), flush=True)
