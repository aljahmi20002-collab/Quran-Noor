#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تطبيق التصنيف الموضوعي على الصور: مطابقة كل آية بموضوعها من التفسير الميسّر.

- يحسب موضوع كل آية من التفسير (قاموس موضوعات + تجذيع).
- يستبدل صور الآيات ذات الموضوع القوي بصور من مجمع مُصنَّف (commons2/themed/<theme>)
  بشرط عدم تكرار أي صورة في المشروع، وتحديث credits.json.
- يحفظ البصمات في tools/themed_used.json لتجنّب التكرار مستقبلًا.
"""
import os, sys, json, re, glob, hashlib, argparse, collections
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import semantic_images as S
import fill_images as F
from noor_paths import ROOT as NOOR_ROOT  # جذر المشروع تلقائيًا (NOOR_ROOT)

APP = NOOR_ROOT
T = os.path.join(APP, 'tools')
THEMED = os.path.join(T, 'commons2', 'themed')
CRED_P = os.path.join(APP, 'assets', 'credits.json')


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--min-score', type=float, default=3.0)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    tafs = json.load(open(os.path.join(T, 'tafsir_all.json'), encoding='utf-8'))
    cred = json.load(open(CRED_P, encoding='utf-8'))
    data = json.loads(open(os.path.join(APP, 'js', 'data.js'), encoding='utf-8')
                      .read().split('window.QURAN_DATA = ', 1)[1].rstrip().rstrip(';'))
    paths = glob.glob(os.path.join(APP, 'assets', 'images', '*', '*.jpg'))
    with ThreadPoolExecutor(max_workers=8) as ex:
        used = set(ex.map(md5, paths))
    # مجمع مصنّف
    pools = {}
    for th in os.listdir(THEMED):
        gs = sorted(glob.glob(os.path.join(THEMED, th, '*.jpg')))
        pools[th] = [(g, md5(g)) for g in gs if md5(g) not in used]
    # ترتيب: الأقوى موضوعًا أولًا
    targets = []
    for s in data:
        if not s.get('img'):
            continue
        for ay in s['ayahs']:
            txt = (tafs.get(str(s['n']), {}) or {}).get(str(ay['i']), '')
            sc = S.theme_scores(txt)
            if not sc:
                continue
            best, val = sc.most_common(1)[0]
            if best in pools and val >= a.min_score:
                cur = (cred.get(f"{s['img']}/{ay['i']}", {}) or {}).get('theme', '')
                if best != cur:
                    targets.append((val, s['n'], s['img'], ay['i'], best, cur))
    targets.sort(reverse=True)
    if a.limit:
        targets = targets[:a.limit]
    print('targets', len(targets), collections.Counter(t[4] for t in targets).most_common(10), flush=True)
    done = 0
    cursor = collections.Counter()
    for val, n, folder, i, best, cur in targets:
        pool = pools[best]
        k = cursor[best]
        if k >= len(pool):
            continue
        g, h = pool[k]; cursor[best] += 1
        if h in used:
            continue
        dst = os.path.join(APP, 'assets', 'images', folder, f'{i}.jpg')
        if a.dry:
            print('WOULD', n, i, cur, '->', best, round(val, 1), flush=True)
            continue
        import shutil
        shutil.copyfile(g, dst)
        used.add(h)
        it = {}
        jp = os.path.join(THEMED, best, os.path.basename(g)[:-4] + '.json')
        if os.path.exists(jp):
            it = json.load(open(jp))
        cred[f'{folder}/{i}'] = {'title': it.get('title', ''), 'license': it.get('license', ''),
                                 'artist': it.get('artist', ''), 'src': it.get('descurl', ''),
                                 'theme': best}
        done += 1
        if done % 100 == 0:
            json.dump(cred, open(CRED_P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print(done, flush=True)
    if not a.dry:
        json.dump(cred, open(CRED_P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('DONE applied', done, flush=True)


if __name__ == '__main__':
    main()
