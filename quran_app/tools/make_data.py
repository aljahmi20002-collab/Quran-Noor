import json, os, re, unicodedata

quran = json.load(open('quran_raw.json'))['data']['surahs']
meta_api = json.load(open('surah_meta.json'))['data']
seg = json.load(open('seg.json'))

AR_NAMES = """الفاتحة|البقرة|آل عمران|النساء|المائدة|الأنعام|الأعراف|الأنفال|التوبة|يونس|هود|يوسف|الرعد|إبراهيم|الحجر|النحل|الإسراء|الكهف|مريم|طه|الأنبياء|الحج|المؤمنون|النور|الفرقان|الشعراء|النمل|القصص|العنكبوت|الروم|لقمان|السجدة|الأحزاب|سبأ|فاطر|يس|الصافات|ص|الزمر|غافر|فصلت|الشورى|الزخرف|الدخان|الجاثية|الأحقاف|محمد|الفتح|الحجرات|ق|الذاريات|الطور|النجم|القمر|الرحمن|الواقعة|الحديد|المجادلة|الحشر|الممتحنة|الصف|الجمعة|المنافقون|التغابن|الطلاق|التحريم|الملك|القلم|الحاقة|المعارج|نوح|الجن|المزمل|المدثر|القيامة|الإنسان|المرسلات|النبأ|النازعات|عبس|التكوير|الانفطار|المطففين|الانشقاق|البروج|الطارق|الأعلى|الغاشية|الفجر|البلد|الشمس|الليل|الضحى|الشرح|التين|العلق|القدر|البينة|الزلزلة|العاديات|القارعة|التكاثر|العصر|الهمزة|الفيل|قريش|الماعون|الكوثر|الكافرون|النصر|المسد|الإخلاص|الفلق|الناس""".split('|')
assert len(AR_NAMES) == 114, len(AR_NAMES)

FOLDERS = {1:'fatiha',93:'duha',94:'sharh',95:'tin',96:'alaq',97:'qadr',98:'bayyinah',99:'zalzalah',
           100:'adiyat',101:'qariah',102:'takathur',103:'asr',104:'humazah',105:'fil',106:'quraysh',
           107:'maun',108:'kawthar',109:'kafirun',110:'nasr',111:'masad',112:'ikhlas',113:'falaq',114:'nas'}

from noor_paths import ROOT as NOOR_ROOT, IMAGES as IMG_ROOT, AUDIO as AUD_ROOT, VIDEOS as VID_ROOT

BISMILLAH = "بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ"

def strip_basmala(tx):
    # basmala = 4 words; remove them when ayah 1 begins with it
    if tx.startswith('بِسْمِ'):
        parts = tx.split()
        return ' '.join(parts[4:]).strip()
    return tx

def clean(text):
    return text.replace('\ufeff', '').strip()

def timing_for(number, ayahs):
    """returns list of [start, end] per ayah"""
    s = seg.get(str(number)) or seg.get(number)
    n = len(ayahs)
    if not s:
        return None
    blocks = s['blocks']
    sil = s['sils']
    total = s['total']
    if len(blocks) == n and n > 1:
        return [[round(b[0],2), round(b[1],2)] for b in blocks]
    # proportional over speech span weighted by letters count
    if not blocks:
        return [[round(total*i/n,2), round(total*(i+1)/n,2)] for i in range(n)]
    sp_start = blocks[0][0]
    sp_end = blocks[-1][1]
    weights = []
    for a in ayahs:
        t = re.sub(r'[\u064B-\u0652\u0670\u06D6-\u06ED\u0640]', '', a['text'])
        t = t.replace(' ', '')
        weights.append(max(len(t), 4))
    W = sum(weights)
    span = sp_end - sp_start
    out, acc = [], 0.0
    for w in weights:
        d = span * w / W
        out.append([round(sp_start + acc, 2), round(sp_start + acc + d, 2)])
        acc += d
    return out

out = []
g_counter = 0
for s in quran:
    num = s['number']
    ayahs = s['ayahs']
    m = meta_api[num-1]
    folder = FOLDERS.get(num)
    has_media = folder is not None and os.path.isdir(os.path.join(IMG_ROOT, folder))
    img_dir = folder if has_media else None
    timings = timing_for(num, ayahs) if has_media else None
    entry = {
        'n': num,
        'g0': g_counter + 1,
        'name': AR_NAMES[num-1],
        'en': m['englishName'],
        'type': 'مكية' if m['revelationType'] == 'Meccan' else 'مدنية',
        'count': len(ayahs),
        'juz': sorted({a['juz'] for a in ayahs}),
        'img': img_dir,
        'audio': f'assets/audio/{num:03d}.mp3' if has_media and os.path.exists(os.path.join(AUD_ROOT, f'{num:03d}.mp3')) else None,
        'audioMode': 'local' if has_media and os.path.exists(os.path.join(AUD_ROOT, f'{num:03d}.mp3')) else 'stream',
        'videos': has_media and os.path.exists(os.path.join(VID_ROOT, str(num), 'surah.mp4')),
        'timings': timings,
        'ayahs': [{'i': a['numberInSurah'],
                   't': (strip_basmala(clean(a['text'])) if (a['numberInSurah'] == 1 and num != 1) else clean(a['text'])),
                   'full': clean(a['text']), 'p': a['page'], 'sajda': bool(a['sajda'])} for a in ayahs],
    }
    out.append(entry)
    g_counter += len(ayahs)

js = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
os.makedirs(os.path.join(NOOR_ROOT,'js'), exist_ok=True)
with open(os.path.join(NOOR_ROOT,'js','data.js'), 'w', encoding='utf-8') as f:
    f.write('/* نُزّل هذا الملف آليًا من أرشيف المصحف — بيانات السور والآيات والتوقيتات */\n')
    f.write('window.QURAN_DATA = ')
    f.write(js)
    f.write(';\n')
print('surahs', len(out), 'media', sum(1 for s in out if s['img']), 'bytes', len(js))
