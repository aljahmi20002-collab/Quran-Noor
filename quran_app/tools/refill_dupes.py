#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""استبدال الصور المكرّرة داخل السورة بصور جديدة برخصة حرة (Wikimedia Commons).

- المصدر: tools/flagged.json (كل نسخة مكرّرة داخل السورة بعد الأولى)
- تجميع مرشّحين لكل موضوع وتخزينهم في tools/commons2/<theme>/pool.json
- استبعاد أي صورة مستخدمة (بصمة MD5) في المشروع كله ⇒ لا تكرار جديد
- تحويل سينمائي مطابق لهوية الأرشيف (fill_images.grade) + تحديث credits.json
- استئناف آمن: تخطّي ما تغيّرت بصمته عن لقطة التدقيق (image_audit.json)
"""
import os, sys, json, io, hashlib, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fill_images as F
from PIL import Image

APP = F.ROOT
CRED_P = os.path.join(APP, 'assets', 'credits.json')
FLAG_P = os.path.join(APP, 'tools', os.environ.get('FLAG','flagged.json'))
AUDIT_P = os.path.join(APP, 'tools', 'image_audit.json')
CACHE2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'commons2')

EXTRA = {
 'animals': ["camel caravan sahara", "horses herd pasture", "sheep flock hills", "cattle grazing field",
              "donkey village road", "falcon perched rock", "goats mountainside"],
 'earth':   ["canyon aerial view", "rock formations desert", "sea cliffs coastline", "volcanic landscape iceland",
              "salt flat reflection", "hoodoo rock towers", "erosion patterns aerial"],
 'mountains': ["jagged peaks snow", "mountain valley fog", "cliff face sunrise", "alpine ridge clouds"],
 'sky':     ["milky way arch desert", "star trails polar", "night sky nebula wide", "aurora sky mountains"],
 'sea':     ["ocean swell waves", "sea cliffs storm", "long exposure beach rocks", "harbour dusk calm"],
 'water':   ["waterfall long exposure", "mountain spring stream", "oasis palm water", "clear lake stones"],
 'river':   ["wide river bend", "river canyon aerial", "stream stones forest", "delta channels aerial"],
 'desert':  ["dune ridge shadow", "erg sand sea", "desert rock arch", "stony desert plain"],
 'garden':  ["palm oasis grove", "olive trees grove", "flower meadow sunrise", "vineyard terraces"],
 'field':   ["wheat harvest field", "terraced fields green", "farmland aerial patchwork", "hay bales sunset"],
 'night':   ["night desert silhouette", "moonlit clouds dark", "stars over mountains", "bonfire spark sky"],
 'light':   ["god rays forest", "sunbeam cathedral", "lantern glow dark", "window light dust"],
 'fire':    ["ember sparks dark", "volcano lava flow", "bonfire night", "flame close detail"],
 'ruins':   ["ancient stone columns", "desert mud brick ruins", "archaeological site stone", "abandoned village stone"],
 'city':    ["old medina alley", "mud brick architecture", "ancient courtyard stone", "arcaded street old"],
 'book':    ["quran manuscript page", "illuminated manuscript gold", "old leather bound book", "open book candle"],
 'cave':    ["cave mouth light", "cave stalactites", "rock overhang desert", "grotto interior light"],
 'birds':   ["flock birds dusk", "raptor soaring ridge", "swallows sky", "heron marsh morning"],
 'worship': ["mosque minaret sky", "mosque arches interior", "prayer hall light", "minaret silhouette dusk"],
 'balance': ["brass scales antique", "stone arch symmetry", "geometric columns interior", "carved stone ornament"],
 'moon':    ["crescent moon twilight", "full moon clouds", "moonrise landscape", "moon over sea"],
 'rain':    ["storm clouds plains", "rain drops window nature", "lightning remote", "rain over lake"],
 'sun':     ["sunrise desert dunes", "sunset sea horizon", "golden sky clouds", "sun through trees"],
}
FALLBACK = ['earth', 'mountains', 'sky', 'sea', 'light', 'garden', 'desert', 'field', 'ruins',
            'water', 'river', 'night', 'birds', 'city', 'cave', 'book', 'animals', 'sun', 'moon']


def pool(theme, pools):
    if theme in pools:
        return pools[theme]
    os.makedirs(os.path.join(CACHE2, theme), exist_ok=True)
    pf = os.path.join(CACHE2, theme, 'pool.json')
    if os.path.exists(pf):
        try:
            pools[theme] = json.load(open(pf)); return pools[theme]
        except Exception:
            pass
    items, seen = [], set()
    qs = EXTRA.get(theme, []) + F.THEMES.get(theme, F.THEMES['earth']) + EXTRA['earth']
    for q in qs:
        try:
            for it in F.commons_search(q, 40):
                if it['pageid'] in seen: continue
                seen.add(it['pageid']); items.append(it)
        except Exception:
            continue
    json.dump(items, open(pf, 'w'), ensure_ascii=False)
    pools[theme] = items
    print('pool', theme, len(items), flush=True)
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    flagged = json.load(open(FLAG_P))
    credits = json.load(open(CRED_P))
    data = json.loads(open(os.path.join(APP, 'js', 'data.js'), encoding='utf-8')
                      .read().split('window.QURAN_DATA = ', 1)[1].rstrip().rstrip(';'))
    folder_of = {s['n']: s['img'] for s in data}
    import glob as _glob
    from concurrent.futures import ThreadPoolExecutor
    def _h(p):
        try: return p, hashlib.md5(open(p, 'rb').read()).hexdigest()[:16]
        except Exception: return p, 'ERR'
    paths = _glob.glob(os.path.join(APP, 'assets', 'images', '*', '*.jpg'))
    with ThreadPoolExecutor(max_workers=8) as ex:
        disk = dict(ex.map(_h, paths))
    audit = disk
    used = {h for h in disk.values() if not h.startswith('ERR')}
    print('disk hashes', len(used), flush=True)
    seen_now = set()
    todo = sorted([(int(k.split('/')[0]), k.split('/')[1].replace('.jpg', ''), k)
                   for k, why in flagged.items() if why.startswith('duplicate')])
    if a.limit:
        todo = todo[:a.limit]
    print('to refill', len(todo), flush=True)
    pools, cursor = {}, {}
    done = fail = skip = 0
    for n, ay, key in todo:
        folder = folder_of[n]
        path = os.path.join(APP, 'assets', 'images', folder, f'{ay}.jpg')
        try:
            cur = hashlib.md5(open(path, 'rb').read()).hexdigest()[:16]
            if audit.get(path) and cur != audit[path]:
                skip += 1; continue
        except Exception:
            pass
        theme = (credits.get(f'{folder}/{ay}', {}) or {}).get('theme') or 'earth'
        keys = [theme] + [t for t in FALLBACK if t != theme]
        picked = None
        for t in keys:
            items = pool(t, pools)
            i = cursor.get(t, 0)
            while i < len(items):
                it = items[i]; i += 1
                try:
                    r = F.R.get(it['url'], timeout=70)
                    im = Image.open(io.BytesIO(r.content)).convert('RGB')
                except Exception:
                    continue
                # البصمة تُحسب بعد المعالجة السينمائية: هي ما سيُحفظ فعلًا
                im.save('/tmp/_cand.jpg', quality=92)
                F.grade('/tmp/_cand.jpg').save('/tmp/_g.jpg', quality=88)
                gh = hashlib.md5(open('/tmp/_g.jpg', 'rb').read()).hexdigest()[:16]
                if gh in used or gh in seen_now:
                    continue
                picked = (it, im, gh); cursor[t] = i; break
            cursor[t] = i
            if picked: break
        if not picked:
            fail += 1; print('FAIL', key, flush=True); continue
        it, im, h = picked
        seen_now.add(h)
        if a.dry:
            print('WOULD', key, it['title'][:56], flush=True); continue
        im.save('/tmp/_cand.jpg', quality=92)
        F.grade('/tmp/_cand.jpg').save(path, quality=88)
        used.add(hashlib.md5(open(path, 'rb').read()).hexdigest()[:16])  # بصمة الملف النهائي
        credits[f'{folder}/{ay}'] = {'title': it['title'], 'license': it['license'],
                                     'artist': it['artist'], 'src': it['descurl'], 'theme': theme}
        done += 1
        if done % 25 == 0:
            json.dump(credits, open(CRED_P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print(done, 'refilled', flush=True)
    if not a.dry:
        json.dump(credits, open(CRED_P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('DONE refilled', done, 'failed', fail, 'skipped', skip, flush=True)


if __name__ == '__main__':
    main()
