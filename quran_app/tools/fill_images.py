#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fill_images.py — إكمال صور الآيات الناقصة في الأرشيف.

المنهجية:
1) لكل آية ناقصة: جلب التفسير الميسّر (الوسيط) لتحديد "المشهد" المناسب.
2) تصنيف التفسير إلى موضوع (جبال/بحر/سماء/نبات/أنعام/نار/كهف/آثار/كتاب/فجر/ليل/عدل/عبادة...).
3) جلب صور فوتوغرافية عالية الدقة برخصة حرة من Wikimedia Commons لكل موضوع (مع تسجيل الترخيص والمصدر).
4) معالجة سينمائية لتنسجم مع هوية الأرشيف: اقتصاص 1408×768 + تدرّج دافئ داكن + تعتيم أطراف.
5) الحفظ في assets/images/<folder>/<ayah>.jpg + سجل الحقوق في assets/credits.json
"""
import json, os, re, io, hashlib, time, sys
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
from concurrent.futures import ThreadPoolExecutor
from noor_paths import ROOT as NOOR_ROOT  # جذر المشروع تلقائيًا (NOOR_ROOT)

ROOT = NOOR_ROOT
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'commons')
UA = {'User-Agent': 'NoorQuranMushaf/1.0 (educational non-commercial; image crediting included)'}
W, H = 1408, 768
R = requests.Session(); R.headers.update(UA)

FOLD = {1:'fatiha',2:'baqarah',3:'imran',4:'nisa',5:'maida',6:'anam',7:'araf',8:'anfal',9:'tawba',10:'yunus',11:'hud',12:'yusuf',
13:'rad',14:'ibrahim',15:'hijr',16:'nahl',17:'isra',18:'kahf',19:'maryam',20:'taha',21:'anbiya',22:'hajj',23:'muminun',24:'nur',
25:'furqan',26:'shuara',27:'naml',28:'qasas',29:'ankabut',30:'rum',31:'luqman',32:'sajda',33:'ahzab',34:'saba',35:'fatir',36:'yasin',
37:'saffat',38:'sad',39:'zumar',40:'ghafir',41:'fussilat',42:'shura',43:'zukhruf',44:'dukhan',45:'jathiya',46:'ahqaf',47:'muhammad',
48:'fath',49:'hujurat',50:'qaf',51:'dhariat',52:'tur',53:'najm',54:'qamar',55:'rahman',56:'waqiah',57:'hadid',58:'mujadila',59:'hashr',
60:'mumtahana',61:'saff',62:'jumua',63:'munafiqun',64:'taghabun',65:'talaq',66:'tahrim',67:'mulk',68:'qalam',69:'haqqah',70:'maarij',
71:'nuh',72:'jinn',73:'muzzammil',74:'muddaththir',75:'qiyamah',76:'insan',77:'mursalat',78:'naba',79:'naziat',80:'abasa',81:'takwir',
82:'infitar',83:'mutaffifin',84:'inshiqaq',85:'buruj',86:'tariq',87:'ala',88:'ghashiyah',89:'fajr',90:'balad',91:'shams',92:'layl',
93:'duha',94:'sharh',95:'tin',96:'alaq',97:'qadr',98:'bayyinah',99:'zalzalah',100:'adiyat',101:'qariah',102:'takathur',103:'asr',
104:'humazah',105:'fil',106:'quraysh',107:'maun',108:'kawthar',109:'kafirun',110:'nasr',111:'masad',112:'ikhlas',113:'falaq',114:'nas'}

# موضوع → استعلامات Commons
THEMES = {
 'mountains': ["mountain range panorama", "rocky mountains sunset", "high peak clouds"],
 'sky':       ["star trail night sky", "milky way desert night", "galaxy astrophotography wide"],
 'sun':       ["sunset horizon clouds", "sunrise rays lake", "golden hour sky"],
 'moon':      ["full moon night landscape", "crescent moon dusk sky", "moon over desert"],
 'sea':       ["stormy sea waves", "calm sea horizon", "ocean waves sunset"],
 'river':     ["river valley green", "stream water rocks forest", "river delta aerial"],
 'rain':      ["rain clouds storm sky", "rainfall field", "thunderstorm lightning night"],
 'desert':    ["sand dunes desert", "sahara dunes sunrise", "barren desert rocks"],
 'garden':    ["palm grove oasis", "olive grove landscape", "vineyard green hills", "garden flowers light"],
 'field':     ["wheat field golden", "green farmland aerial", "crop field sunset"],
 'animals':   ["camel caravan desert", "horses running field", "sheep grazing mountains", "cattle herd"],
 'birds':     ["flock of birds sky", "eagle soaring", "birds flying sunset"],
 'fire':      ["lava volcano eruption", "wildfire flames night", "embers fire dark"],
 'cave':      ["cave interior light", "rock cave entrance", "underground cavern"],
 'ruins':     ["ancient ruins stone", "desert abandoned village", "old stone wall ruins"],
 'city':      ["ancient mud brick city", "old town alley stone", "ancient architecture courtyard"],
 'book':      ["old manuscript pages", "open ancient book light", "arabic calligraphy manuscript"],
 'light':     ["light beam through clouds", "sun rays forest", "lamp light dark"],
 'night':     ["night sky stars silhouette", "dark night clouds moon", "night desert stars"],
 'worship':   ["mosque courtyard light", "prayer hands light", "mosque dome sky"],
 'balance':   ["old brass balance scale", "stone arch symmetry", "columns symmetry"],
 'earth':     ["vast earth landscape aerial", "rock formations desert", "canyon aerial"],
 'water':     ["waterfall rocks", "spring water desert oasis", "clear water surface"],
}
AR_RULES = [
 (r'جبل|جبال|رواسي|طود|صخر|حجر', 'mountains'),
 (r'نجوم|كواكب|سماء|سماوات|فلك|مجرة|شهاب|برج', 'sky'),
 (r'شمس|شروق|غروب|ضحى|مشرق|حرور', 'sun'),
 (r'قمر|أهلّة|هلال|بدر', 'moon'),
 (r'بحر|أمواج|موج|سفينة|فلك|يمّ|غرق|لجة', 'sea'),
 (r'نهر|أنهار|واد|وادي|ماء|عين|جريان', 'river'),
 (r'مطر|غيث|سحاب|برق|رعد|ريح|رياح|صيب|وبرق', 'rain'),
 (r'صحراء|رمل|كثبان|قفر|بيداء|أرض قاحلة', 'desert'),
 (r'نخيل|بستان|حديقة|جنات|ثمر|فاكهة|زيتون|عنب|نبات|شجر|زرع|حرث|نخل', 'garden'),
 (r'زرع|حرث|حب|سنبل|نبات الأرض', 'field'),
 (r'أنعام|إبل|بعير|بقر|غنم|خيل|دواب|بهيمة|حمير|بغال', 'animals'),
 (r'طير|طيور|نحل|ذباب|بعوض|جراد|هدهد|غراب|سلوى', 'birds'),
 (r'نار|جهنم|سعير|لهب|حريق|وقود|جحيم|سقر|لظى', 'fire'),
 (r'كهف|غار|مغارة', 'cave'),
 (r'عظام|أطلال|خرائب|ديار|قبور|قبر|بعثرة|رميم', 'ruins'),
 (r'قرية|مدينة|بيوت|مساكن|دور|قصر|مصر|أبواب', 'city'),
 (r'كتاب|مخطوط|صحف|آيات|لوح|قرآن|قلم|أسفار|زبور|إنجيل|توراة', 'book'),
 (r'نور|ضياء|مصباح|هدى|صراط|برهان|مبين', 'light'),
 (r'ليل|ظلمة|ظلمات|سُجى|غسق|زفرة', 'night'),
 (r'صلاة|سجود|عبادة|دعاء|مسجد|بيت الله|قبلة|ركوع|خشوع', 'worship'),
 (r'ميزان|وزن|عدل|قسط|كيل|عدل', 'balance'),
 (r'أرض|أرضين|بسيطة|مدّ|سطح|تراب|طين|صلصال', 'earth'),
]


def theme_for(text):
    for pat, th in AR_RULES:
        if re.search(pat, text):
            return th
    return 'earth'


def commons_search(q, limit=12, offset=0):
    p = {'action': 'query', 'format': 'json', 'generator': 'search', 'gsrsearch': q,
         'gsrnamespace': 6, 'gsrlimit': min(limit, 50), 'gsroffset': offset, 'prop': 'imageinfo',
         'iiprop': 'url|size|extmetadata', 'iiurlwidth': 1600}
    r = R.get('https://commons.wikimedia.org/w/api.php', params=p, timeout=40)
    out = []
    try:
        j = r.json()
    except Exception:
        return out
    for pg in (j.get('query', {}).get('pages', {}) or {}).values():
        ii = (pg.get('imageinfo') or [{}])[0]
        w, h = ii.get('width') or 0, ii.get('height') or 0
        if w < 1400 or w < h * 1.15:      # أفقي وعالي الدقة فقط
            continue
        md = ii.get('extmetadata') or {}
        lic = (md.get('LicenseShortName', {}) or {}).get('value', '')
        if re.search(r'NC|Non-?Commercial', lic, re.I):   # نستبعد غير التجاري للاحتياط
            continue
        out.append({
            'title': pg.get('title', ''),
            'pageid': pg.get('pageid'),
            'url': ii.get('thumburl') or ii.get('url'),
            'full': ii.get('url'),
            'license': lic,
            'artist': re.sub('<[^>]+>', '', (md.get('Artist', {}) or {}).get('value', ''))[:120],
            'descurl': ii.get('descriptionurl', ''),
            'w': w, 'h': h,
        })
    return out


def catalog_theme(theme):
    """يجمع ملفًا لصور الموضوع (مرة واحدة) ويخزّنها محليًا."""
    d = os.path.join(CACHE, theme)
    meta = os.path.join(d, 'meta.json')
    if os.path.exists(meta):
        return json.load(open(meta))
    os.makedirs(d, exist_ok=True)
    found, seen = [], set()
    for q in THEMES.get(theme, THEMES['earth']):
        for it in commons_search(q):
            if it['pageid'] in seen:
                continue
            seen.add(it['pageid'])
            found.append(it)
    # نزّل الأفضل (حتى 14 صورة)
    picked = []
    for it in found[:14]:
        fn = os.path.join(d, f"{it['pageid']}.jpg")
        if not os.path.exists(fn):
            try:
                r = R.get(it['url'], timeout=60)
                Image.open(io.BytesIO(r.content)).convert('RGB').save(fn, quality=90)
            except Exception:
                continue
        it['file'] = fn
        picked.append(it)
    json.dump(picked, open(meta, 'w'), ensure_ascii=False, indent=1)
    return picked


def grade(path):
    """معالجة سينمائية لتنسجم مع صور الأرشيف: تدرّج دافئ داكن + تعتيم أطراف."""
    im = Image.open(path).convert('RGB')
    # اقتصاص لملء 1408×768
    r_im, r_t = im.width / im.height, W / H
    if r_im > r_t:
        nh = im.height; nw = int(nh * r_t)
        x = (im.width - nw) // 2
        im = im.crop((x, 0, x + nw, nh))
    else:
        nw = im.width; nh = int(nw / r_t)
        y = (im.height - nh) // 2
        im = im.crop((0, y, nw, y + nh))
    im = im.resize((W, H), Image.LANCZOS)
    im = ImageEnhance.Color(im).enhance(1.12)
    im = ImageEnhance.Contrast(im).enhance(1.16)
    im = ImageEnhance.Brightness(im).enhance(0.78)
    # صبغة ذهبية دافئة + ظلال مزرقة خفيفة (مزاج الغروب)
    warm = Image.new('RGB', (W, H), (255, 186, 104))
    im = Image.blend(im, Image.composite(warm, im, Image.new('L', (W, H), 78)), 0.16)
    cool = Image.new('RGB', (W, H), (18, 34, 60))
    im = Image.blend(im, Image.composite(cool, im, Image.new('L', (W, H), 46)), 0.10)
    # تدرّج علوي داكن (حيث يوضع اسم السورة)
    grad = Image.new('L', (1, H))
    for y in range(H):
        grad.putpixel((0, y), int(max(0, 92 - y * 0.34)))
    grad = grad.resize((W, H))
    im = Image.composite(Image.new('RGB', (W, H), (5, 9, 11)), im, grad)
    # تعتيم أطراف (vignette)
    vig = Image.new('L', (W, H), 0)
    dv = ImageDraw.Draw(vig)
    dv.ellipse((-W * 0.28, -H * 0.34, W * 1.28, H * 1.34), fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(180))
    dark = Image.new('RGB', (W, H), (6, 10, 12))
    im = Image.composite(im, Image.blend(im, dark, 0.55), vig)
    return im


def main():
    data = json.loads(open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8')
                      .read().split('window.QURAN_DATA = ', 1)[1].rstrip(';\n'))
    plan = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'quran_audit', 'plan.json')))
    # التفسير الميسّر
    tafs_path = os.path.join(CACHE, 'tafsir.json')
    tafs = json.load(open(tafs_path)) if os.path.exists(tafs_path) else {}
    need_fetch = [n for n in range(1, 115) if str(n) not in tafs]
    for n in need_fetch:
        try:
            j = R.get(f'https://api.alquran.cloud/v1/surah/{n}/ar.muyassar', timeout=40).json()
            tafs[str(n)] = {a['numberInSurah']: a['text'] for a in j['data']['ayahs']}
        except Exception as e:
            print('tafsir fail', n, e)
    os.makedirs(CACHE, exist_ok=True)
    json.dump(tafs, open(tafs_path, 'w'), ensure_ascii=False)

    credits = {}
    cred_path = os.path.join(ROOT, 'assets', 'credits.json')
    if os.path.exists(cred_path):
        credits = json.load(open(cred_path))

    done = 0
    for (num, folder, lack) in plan:
        s = [x for x in data if x['n'] == num][0]
        themes = {}
        for i in lack:
            t = theme_for(tafs.get(str(num), {}).get(i, '') + ' ' + s['ayahs'][i - 1]['t'])
            themes.setdefault(t, []).append(i)
        for th, ayahs in themes.items():
            pool = catalog_theme(th)
            if not pool:
                pool = catalog_theme('earth')
            for k, i in enumerate(ayahs):
                it = pool[(i * 7 + len(th)) % len(pool)]
                out = os.path.join(ROOT, 'assets', 'images', folder, f'{i}.jpg')
                os.makedirs(os.path.dirname(out), exist_ok=True)
                if os.path.exists(out):
                    continue
                img = grade(it['file'])
                img.save(out, quality=86, optimize=True)
                credits[f'{folder}/{i}'] = {'title': it['title'], 'license': it['license'],
                                            'artist': it['artist'], 'src': it['descurl'],
                                            'theme': th}
                done += 1
        print(f'سورة {num}: {len(lack)} صورة — تم', flush=True)
    json.dump(credits, open(cred_path, 'w'), ensure_ascii=False, indent=1)
    print('إجمالي الصور المكملة:', done)


if __name__ == '__main__':
    main()
