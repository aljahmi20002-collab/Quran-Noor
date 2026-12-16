import pickle, struct, zlib, os, sys, json, re
import zremote
from concurrent.futures import ThreadPoolExecutor

e = pickle.load(open('entries.pkl','rb'))
by_name = {x['name']: x for x in e if x['usize'] > 0}
r = zremote.Remote()
from noor_paths import ASSETS as OUT  # جذر الأصول تلقائيًا

def fetch(name):
    x = by_name[name]
    head = r.read(x['lho'], 30)
    sig, ver, flag, method, mt, md, crc, csz, usz, nl, el = struct.unpack('<IHHHHHIIIHH', head)
    data = r.read(x['lho'] + 30 + nl + el, x['csize'])
    raw = zlib.decompress(data, -15) if method == 8 else data
    return name, raw

def job(args):
    name, dest = args
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return "skip " + dest
    n, raw = fetch(name)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, 'wb').write(raw)
    return "ok %s %d" % (dest, len(raw))

FOLDERS = {1:'fatiha',93:'duha',94:'sharh',95:'tin',96:'alaq',97:'qadr',98:'bayyinah',99:'zalzalah',
           100:'adiyat',101:'qariah',102:'takathur',103:'asr',104:'humazah',105:'fil',106:'quraysh',
           107:'maun',108:'kawthar',109:'kafirun',110:'nasr',111:'masad',112:'ikhlas',113:'falaq',114:'nas'}

quran = json.load(open('quran_raw.json'))['data']['surahs']
counts = {s['number']: len(s['ayahs']) for s in quran}

tasks = []
for n, folder in FOLDERS.items():
    for a in range(1, counts[n] + 1):
        src = f'quran/images/{folder}/{a}.jpg'
        if src in by_name:
            tasks.append((src, f'{OUT}/images/{folder}/{a}.jpg'))
        else:
            print("MISSING", src)
# audio
for name in by_name:
    m = re.match(r'quran/audio/mohammed-hussein-amer-(\d{3})-', name)
    if m and int(m.group(1)) in FOLDERS:
        tasks.append((name, f'{OUT}/audio/{int(m.group(1)):03d}.mp3'))

print("tasks", len(tasks))
with ThreadPoolExecutor(max_workers=12) as ex:
    for i, res in enumerate(ex.map(job, tasks)):
        if i % 25 == 0: print(i, res, flush=True)
print("done")
