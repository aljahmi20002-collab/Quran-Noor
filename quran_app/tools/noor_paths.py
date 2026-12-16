#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""noor_paths.py — تحديد جذر المشروع تلقائيًا (بدل الاعتماد على ~/quran_app).

ترتيب البحث:
  1) متغيّر البيئة NOOR_ROOT (إن وُجد وكان يحتوي js/data.js)
  2) المجلد الأب لمجلد هذا الملف (أي .../quran_app/tools/..)
  3) ~/quran_app
  4) /var/www/noor-quran/quran_app
  5) مجلد العمل الحالي وأعلى منه
وبذلك تعمل الأدوات من أي مكان ودون أن يكون اسمها أو مسارها `~/quran_app`.
"""
import os

def _valid(p):
    return bool(p) and os.path.isfile(os.path.join(p, 'js', 'data.js'))

def _find():
    env = os.environ.get('NOOR_ROOT')
    if _valid(env):
        return os.path.abspath(env)
    here = os.path.dirname(os.path.abspath(__file__))
    cand = os.path.abspath(os.path.join(here, '..'))
    if _valid(cand):
        return cand
    for c in (os.path.expanduser('~/quran_app'),
              '/var/www/noor-quran/quran_app',
              '/var/www/noor-quran',
              os.getcwd()):
        if _valid(c):
            return os.path.abspath(c)
    # لا يوجد data.js: نكتفي بالجذر المنطقي بجانب الأدوات حتى تُبنى الملفات لاحقًا
    return cand

ROOT = _find()
DATA_JS = os.path.join(ROOT, 'js', 'data.js')
ASSETS = os.path.join(ROOT, 'assets')
IMAGES = os.path.join(ASSETS, 'images')
AUDIO = os.path.join(ASSETS, 'audio')
VIDEOS = os.path.join(ASSETS, 'videos')
TOOLS = os.path.dirname(os.path.abspath(__file__))
# مجلد الخطوط: NOOR_FONTS أو ~/fonts (خط Amiri/Noto Kufi المستخدم في بناء الفيديو)
_FONTS_CAND = [os.path.join(ROOT, 'assets', 'fonts'), os.path.expanduser('~/fonts')]

FONTS = os.environ.get('NOOR_FONTS') or next((p for p in _FONTS_CAND if os.path.isdir(p)), os.path.expanduser('~/fonts'))

def find_ffmpeg():
    """مسار ffmpeg: NOOR_FFMPEG ثم حزمة imageio_ffmpeg ثم ffmpeg في PATH."""
    env = os.environ.get('NOOR_FFMPEG')
    if env and os.path.isfile(env):
        return env
    try:
        import imageio_ffmpeg
        p = imageio_ffmpeg.get_ffmpeg_exe()
        if p and os.path.isfile(p):
            return p
    except Exception:
        pass
    import shutil as _sh
    for name in ('ffmpeg', 'ffmpeg-linux-x86_64-v9.0.2'):
        p = _sh.which(name)
        if p:
            return p
    # آخر محاولة: البحث داخل site-packages
    import glob
    for pat in ('/usr/local/lib/python3*/site-packages/imageio_ffmpeg/binaries/ffmpeg*',
                os.path.expanduser('~/.local/lib/python3*/site-packages/imageio_ffmpeg/binaries/ffmpeg*')):
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[-1]
    return 'ffmpeg'

def load_data():
    """يقرأ js/data.js ويُعيد قائمة السور."""
    import json
    with open(DATA_JS, 'r', encoding='utf-8') as f:
        raw = f.read()
    return json.loads(raw.split('window.QURAN_DATA = ', 1)[1].rstrip(';\n').rsplit(';', 1)[0] if raw.rstrip().endswith(';') else raw.split('window.QURAN_DATA = ', 1)[1])
