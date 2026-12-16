#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""جلب التفسير الميسّر لكل السور (١١٤) وتخزينه في tools/tafsir_all.json"""
import json, os, sys, time
import requests
from noor_paths import ROOT as NOOR_ROOT  # جذر المشروع تلقائيًا (NOOR_ROOT)
APP = NOOR_ROOT
OUT = os.path.join(APP, 'tools', 'tafsir_all.json')
S = requests.Session(); S.headers.update({'User-Agent': 'NoorQuran/1.0'})
res = {}
if os.path.exists(OUT):
    res = json.load(open(OUT))
for n in range(1, 115):
    if str(n) in res and len(res[str(n)]) > 0:
        continue
    for attempt in range(4):
        try:
            r = S.get(f'https://api.alquran.cloud/v1/surah/{n}/ar.muyassar', timeout=40)
            j = r.json()
            ayahs = {str(a['numberInSurah']): a['text'] for a in j['data']['ayahs']}
            res[str(n)] = ayahs
            print(n, len(ayahs), flush=True)
            break
        except Exception as e:
            time.sleep(2)
    if n % 10 == 0:
        json.dump(res, open(OUT, 'w'), ensure_ascii=False)
json.dump(res, open(OUT, 'w'), ensure_ascii=False)
print('DONE surahs', len(res), 'ayahs', sum(len(v) for v in res.values()), flush=True)
