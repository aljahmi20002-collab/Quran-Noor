#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بناء مجمع صور مُصنَّف حسب الموضوع: commons2/themed/<theme>/<n>.jpg

لكل موضوع استعلامات محددة (بحر، جبال، سماء/نجوم، ليل، مطر، جنان، نار، أنعام، كهف،
آثار، مدينة، كتاب، نور، عبادة، ميزان، حقل، صحراء، قوم/بشر، سيف/حرب).
الاستخدام: python3 tools/build_pool_themed.py --per 40 --workers 6
"""
import os, sys, json, io, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fill_images as F
from PIL import Image
from concurrent.futures import ThreadPoolExecutor, as_completed, wait, FIRST_COMPLETED

T = os.path.join(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(T, 'commons2', 'themed')
RAW = os.path.join(T, 'commons2', '_raw2')

QUERIES = {
 'sea':       ['ocean waves storm', 'sea horizon sunset', 'rough sea cliffs', 'sailing ship sea', 'coral reef underwater', 'waves crashing rocks'],
 'desert':    ['sand dunes sahara', 'desert dunes sunrise', 'stony desert plateau', 'desert camel caravan', 'erg dunes shadows'],
 'mountains': ['mountain range peaks', 'rocky mountains snow', 'cliff face mountain', 'alpine ridge clouds', 'volcanic rock mountain'],
 'sky':       ['milky way night sky', 'star field astrophotography', 'galaxy wide field', 'planet sky sunset', 'night sky stars desert'],
 'night':     ['night landscape stars', 'dark night clouds moon', 'night desert silhouette', 'moonlit landscape'],
 'rain':      ['rain clouds storm', 'lightning storm night', 'rainfall landscape', 'thunderstorm supercell'],
 'garden':    ['palm grove oasis', 'orchard trees green', 'vineyard rows', 'garden flowers light', 'olive grove'],
 'fire':      ['volcano lava flow', 'wildfire flames', 'embers sparks dark', 'fire close up'],
 'animal':    ['camel caravan desert', 'horses pasture', 'sheep flock hills', 'cattle herd field', 'donkey village', 'bees flowers'],
 'cave':      ['cave interior light', 'rock cave entrance', 'grotto stalactites'],
 'ruins':     ['ancient ruins stone', 'desert abandoned village', 'archaeological columns', 'old mud brick ruins'],
 'city':      ['old town alley stone', 'mud brick architecture', 'ancient courtyard', 'medina street'],
 'book':      ['old manuscript pages', 'arabic calligraphy manuscript', 'open ancient book', 'illuminated quran page'],
 'light':     ['sun rays clouds', 'light beam forest', 'lamp light dark', 'sunbeam through window'],
 'worship':   ['mosque architecture dome', 'mosque courtyard light', 'minaret dusk', 'prayer hall arches'],
 'balance':   ['antique brass scale', 'stone arch symmetry', 'carved stone ornament', 'geometric architecture'],
 'field':     ['wheat field golden', 'terraced fields', 'farmland aerial', 'harvest field'],
 'earth':     ['vast landscape aerial', 'canyon river aerial', 'rock formations desert', 'green valley mountains'],
 'people':    ['market crowd street', 'people walking old city', 'pilgrims crowd', 'family silhouette sunset'],
 'war':       ['medieval battlefield reenactment', 'old swords museum', 'cavalry horses historical'],
}

def grab(theme, per):
    d = os.path.join(OUT, theme)
    os.makedirs(d, exist_ok=True)
    have = len([f for f in os.listdir(d) if f.endswith('.jpg')])
    if have >= per:
        return theme, have, 0
    items, seen = [], set()
    for q in QUERIES[theme]:
        if len(items) >= per * 2:
            break
        try:
            for it in F.commons_search(q, 30):
                if it['pageid'] in seen:
                    continue
                seen.add(it['pageid'])
                items.append(it)
        except Exception:
            continue
    got = 0
    for it in items:
        if have >= per:
            break
        dst = os.path.join(d, f"{it['pageid']}.jpg")
        if os.path.exists(dst):
            continue
        try:
            r = F.R.get(it['url'], timeout=60)
            im = Image.open(io.BytesIO(r.content)).convert('RGB')
            tmp = os.path.join(RAW, f"{it['pageid']}.jpg")
            os.makedirs(RAW, exist_ok=True)
            im.save(tmp, quality=92)
            F.grade(tmp).save(dst, quality=88)
            os.remove(tmp)
            json.dump(it, open(os.path.join(d, f"{it['pageid']}.json"), 'w'), ensure_ascii=False)
            have += 1
            got += 1
        except Exception:
            continue
    return theme, have, got


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--per', type=int, default=40)
    a = ap.parse_args()
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(grab, t, a.per): t for t in QUERIES}
        for k, f in enumerate(as_completed(futs, timeout=3000)):
            try:
                theme, have, got = f.result(timeout=5)
                print(theme, 'have', have, 'new', got, flush=True)
            except Exception as e:
                print('ERR', futs[f], str(e)[:50], flush=True)
    print('DONE', flush=True)
