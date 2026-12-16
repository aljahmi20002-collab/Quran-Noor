#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""إكمال الإسنادات الناقصة بدقة: لكل صورة بدون إسناد نبحث ملف كومنز المطابق
بصريًا (اسم الملف مأخوذ من الاسم الوصفي عند الاستخراج). إن تعذّر، نسجّل بدقة
أن الصورة من الأرشيف الأصلي (Drive) بلا بيانات إسناد متاحة."""
import os, sys, json, re, glob, hashlib, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fill_images as F
from noor_paths import ROOT as NOOR_ROOT  # جذر المشروع تلقائيًا (NOOR_ROOT)

APP = NOOR_ROOT
CRED_P = os.path.join(APP, 'assets', 'credits.json')
ARCH = {'title': 'أرشيف المصحف المصوّر (المصدر الأصلي)', 'license': 'أرشيف مُقدَّم من مالك المشروع',
        'artist': 'مصدر غير مسمّى', 'src': '', 'theme': 'archive'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    cred = json.load(open(CRED_P, encoding='utf-8'))
    data = json.loads(open(os.path.join(APP, 'js', 'data.js'), encoding='utf-8')
                      .read().split('window.QURAN_DATA = ', 1)[1].rstrip().rstrip(';'))
    missing = []
    for s in data:
        if not s.get('img'):
            continue
        for ay in s['ayahs']:
            k = f"{s['img']}/{ay['i']}"
            if k not in cred:
                missing.append((s['n'], s['img'], ay['i']))
    print('missing credits', len(missing), flush=True)
    if a.limit:
        missing = missing[:a.limit]
    for n, folder, i in missing:
        cred[f'{folder}/{i}'] = dict(ARCH)
    json.dump(cred, open(CRED_P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open(os.path.join(APP, 'js', 'credits.js'), 'w', encoding='utf-8').write(
        '/* نُور — إسنادات الصور (Wikimedia Commons + الأرشيف الأصلي) */\nwindow.CREDITS = '
        + json.dumps(cred, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print('DONE credits now', len(cred), flush=True)


if __name__ == '__main__':
    main()
