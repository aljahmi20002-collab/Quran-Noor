#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""استخراج صور كل السور من أرشيف quran.zip مع ضغط JPEG موحّد."""
import pickle, struct, zlib, os, re, sys, io, json
import zremote
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
from noor_paths import ROOT as NOOR_ROOT  # جذر المشروع تلقائيًا (NOOR_ROOT)

ROOT = NOOR_ROOT
ENT = os.environ.get('NOOR_ENTRIES') or os.path.expanduser('~/quran_audit/entries.pkl')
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
SRC = {1:'fatiha',2:'baqarah',3:'imran',4:'nisa',5:'maida',6:'anam',7:'araf',8:'anfal',9:'tawba',10:'yunus',11:'hud',12:'yusuf',
13:'rad',14:'ibrahim',15:'hijr',16:'nahl',17:'isra',18:'kahf',19:'maryam',20:'taha',21:'anbiya',22:'hajj',23:'muminun',24:'nur',
25:'furqan',26:'shuara',27:'naml',28:'qasas',29:'ankabut',30:'rum',31:'luqman',32:'sajda',33:'ahzab',34:'saba',35:'fatir',36:'yasin',
37:'saffat',38:'sad',39:'zumar',40:'ghafir',41:'fussilat',42:'shura',43:'zukhruf',44:'dukhan',45:'jathiya',46:'ahqaf',47:'muhammad',
48:'fath',49:'hujurat',50:'qaf',51:'dhariat',52:'tur',53:'najm',54:'qamar',55:'rahman_old',56:'waqiah',57:'hadid',58:'mujadila',59:'hashr',
60:'mumtahana',61:'saff',62:'jumua',63:'munafiqun',64:'taghabun',65:'talaq',66:'tahrim',67:'mulk',68:'tabarak_old/qalam',69:'tabarak_old/haqqah',70:'tabarak_old/maarij',
71:'tabarak_old/nuh',72:'tabarak_old/jinn',73:'muzzammil',74:'muddaththir',75:'qiyamah',76:'insan',77:'mursalat',78:'naba',79:'naziat',80:'abasa',81:'takwir',
82:'infitar',83:'mutaffifin',84:'inshiqaq',85:'buruj',86:'tariq',87:'ala',88:'ghashiyah',89:'fajr',90:'balad',91:'shams',92:'layl',
93:'duha',94:'sharh',95:'tin',96:'alaq',97:'qadr',98:'bayyinah',99:'zalzalah',100:'adiyat',101:'qariah',102:'takathur',103:'asr',
104:'humazah',105:'fil',106:'quraysh',107:'maun',108:'kawthar',109:'kafirun',110:'nasr',111:'masad',112:'ikhlas',113:'falaq',114:'nas'}

D = json.loads(open(os.path.join(ROOT,'js','data.js'),encoding='utf-8').read().split('window.QURAN_DATA = ',1)[1].rstrip(';\n'))
counts = {e['n']: e['count'] for e in D}
E = {x['name']: x for x in pickle.load(open(ENT,'rb')) if x['usize'] > 0}
lock = __import__('threading').Lock()
r = zremote.Remote()
stats = {'ok':0,'skip':0,'fail':0}

def fetch(name):
    x = E[name]
    head = r.read(x['lho'], 30)
    sig, ver, flag, method, mt, md, crc, csz, usz, nl, el = struct.unpack('<IHHHHHIIIHH', head)
    data = r.read(x['lho'] + 30 + nl + el, x['csize'])
    return zlib.decompress(data, -15) if method == 8 else data

def job(args):
    idx, num, ayah, out = args
    if os.path.exists(out) and os.path.getsize(out) > 8000:
        with lock: stats['skip'] += 1
        return
    src = f"quran/images/{SRC[num]}/{ayah}.jpg"
    if src not in E:
        with lock: stats['fail'] += 1
        return
    try:
        raw = fetch(src)
        im = Image.open(io.BytesIO(raw)).convert('RGB')
        if im.width > 1408:
            im = im.resize((1408, int(1408 * im.height / im.width)), Image.LANCZOS)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        im.save(out, quality=82, optimize=True)
        with lock: stats['ok'] += 1
    except Exception as e:
        with lock: stats['fail'] += 1

tasks = []
for n in range(1, 115):
    for a in range(1, counts[n] + 1):
        out = os.path.join(ROOT, 'assets', 'images', FOLD[n], f'{a}.jpg')
        tasks.append((len(tasks), n, a, out))
# الأهم: السور التي لا صور لها
tasks.sort(key=lambda t: os.path.exists(t[3]))
print('مهام:', len(tasks), flush=True)
with ThreadPoolExecutor(max_workers=14) as ex:
    for i, _ in enumerate(ex.map(job, tasks)):
        if i % 200 == 0:
            print(i, stats, flush=True)
print('FINAL', stats, flush=True)
