#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بناء مجمّع صور جديدة: تنزيل + معالجة سينمائية + بصمة، بالتوازي، مع تخزين مؤقت.

الاستخدام: python3 tools/build_pool.py 1200
"""
import os, sys, json, io, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fill_images as F
from PIL import Image
from concurrent.futures import ThreadPoolExecutor, as_completed

C2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'commons2')
RAW = os.path.join(C2, '_raw')
GRD = os.path.join(C2, '_grd')
META = os.path.join(C2, 'pool_meta.json')
for d in (RAW, GRD):
    os.makedirs(d, exist_ok=True)


GENERIC = [
    'Featured pictures places', 'Quality images landscapes', 'panorama mountains',
    'desert dunes panorama', 'sea storm waves', 'forest light fog', 'river valley panorama',
    'historical place architecture', 'northern lights landscape', 'city skyline dusk',
    'waterfall cascade', 'cloudscape sky', 'rock formation geology', 'ancient mosque architecture',
    'camel desert', 'horse field', 'wheat field', 'olive tree', 'palm trees oasis',
    'starry night landscape', 'sunrise mountains', 'sunset over water', 'storm lightning',
]
EXTRA2 = {
    'animals': ['camel caravan', 'herd sheep', 'horses running', 'falcon bird', 'goats mountain'],
    'earth': ['canyon', 'badlands', 'hoodoo', 'salt flat', 'volcanic crater', 'glacier landscape'],
    'mountains': ['alpine ridge', 'snowy peak', 'mountain pass road'],
    'sky': ['milky way', 'star trail', 'aurora borealis'],
    'sea': ['ocean waves storm', 'sea cliff coast', 'lighthouse sea'],
    'water': ['waterfall cascade', 'mountain lake', 'spring stream'],
    'river': ['river bend aerial', 'canyon river', 'delta aerial'],
    'desert': ['sand dune', 'sahara', 'desert road'],
    'garden': ['palm grove', 'olive grove', 'flower meadow'],
    'field': ['wheat field', 'terrace farming', 'hay bales'],
    'night': ['night landscape moon', 'stars mountains', 'dark clouds'],
    'light': ['sunbeam forest', 'beams clouds', 'candle light'],
    'fire': ['volcano lava', 'bonfire', 'fire embers'],
    'ruins': ['ancient ruins', 'archaeological site', 'abandoned stone village'],
    'city': ['medina old town', 'mud brick village', 'arabic architecture courtyard'],
    'book': ['quran manuscript', 'illuminated manuscript', 'old book'],
    'cave': ['cave interior', 'grotto', 'rock shelter'],
    'birds': ['birds flock', 'eagle soaring', 'heron'],
    'worship': ['mosque architecture', 'minaret', 'prayer hall'],
    'balance': ['old scale', 'symmetry architecture', 'carved column'],
    'moon': ['moon landscape', 'crescent moon', 'moonrise'],
    'rain': ['storm clouds', 'rain landscape', 'lightning storm'],
    'sun': ['sunrise', 'sunset horizon', 'golden hour'],
}


def collect(target):
    items, seen = [], set()
    if os.path.exists(META):
        try:
            items = json.load(open(META))
            seen = {i['pageid'] for i in items}
        except Exception:
            items = []
    if len(items) >= target:
        return items[:target]
    # استعلامات: الافتراضية + الإضافية + توليفات أوسع (موضوع × منطقة/موسم/وقت)
    qs = []
    for t in F.THEMES:
        qs.extend(F.THEMES[t])
        qs.extend(EXTRA2.get(t, []))
    for extra in GENERIC:
        qs.append(extra)
    stems = []
    for t in ('earth', 'mountains', 'desert', 'sea', 'sky', 'night', 'river', 'field', 'garden'):
        stems.extend((F.THEMES.get(t) or [])[:2])
        stems.extend(EXTRA2.get(t, [])[:2])
    for st in stems:
        for suf in ('morocco', 'yemen', 'oman', 'jordan', 'egypt', 'iceland', 'norway',
                    'winter', 'autumn', 'aerial', 'panorama', 'dusk', 'fog'):
            qs.append(f'{st} {suf}')
    for q in qs:
        if len(items) >= target:
            break
        for off in (0, 50):
            if len(items) >= target:
                break
            try:
                for it in F.commons_search(q, 50, off):
                    if it['pageid'] in seen:
                        continue
                    seen.add(it['pageid'])
                    items.append(it)
                    if len(items) >= target:
                        break
            except Exception:
                continue
    json.dump(items, open(META, 'w'), ensure_ascii=False)
    return items[:target]


def process(it):
    g = os.path.join(GRD, f"{it['pageid']}.jpg")
    if os.path.exists(g) and os.path.getsize(g) > 1000:
        return it['pageid'], hashlib.md5(open(g, 'rb').read()).hexdigest()[:16]
    try:
        r = F.R.get(it['url'], timeout=60)
        im = Image.open(io.BytesIO(r.content)).convert('RGB')
        tmp = os.path.join(RAW, f"{it['pageid']}.jpg")
        im.save(tmp, quality=92)
        F.grade(tmp).save(g, quality=88)
        os.remove(tmp)
        return it['pageid'], hashlib.md5(open(g, 'rb').read()).hexdigest()[:16]
    except Exception:
        return it['pageid'], 'ERR'


if __name__ == '__main__':
    target = int(sys.argv[1]) if len(sys.argv) > 1 else 1200
    items = collect(target)
    print('collecting', len(items), flush=True)
    ok = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(process, it) for it in items]
        for k, f in enumerate(as_completed(futs)):
            pid, h = f.result()
            if h != 'ERR':
                ok += 1
            if k % 100 == 0:
                print(k, ok, flush=True)
    print('DONE processed', ok, flush=True)
