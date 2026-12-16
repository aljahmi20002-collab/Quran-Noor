#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""doctor.py — تشخيص سريع لبيئة التشغيل قبل بناء/تحقق.

    python3 tools/doctor.py
يُبلغ عن: جذر المشروع المكتشف، data.js، الأصول، الخطوط، ffmpeg، وحزم Python.
"""
import os, sys, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import noor_paths as P

def chk(label, ok, detail=''):
    print(('  ✅ ' if ok else '  ❌ ') + label + (f'  — {detail}' if detail else ''))
    return ok

def main():
    print('«نُور» — تشخيص البيئة\n')
    print('١) المسارات')
    chk('جذر المشروع', os.path.isdir(os.path.join(P.ROOT, 'js')), P.ROOT)
    chk('js/data.js', os.path.isfile(P.DATA_JS), P.DATA_JS)
    for name, path in (('الصور', P.IMAGES), ('التلاوة', P.AUDIO), ('الفيديوهات', P.VIDEOS)):
        chk(f'assets/{os.path.basename(path)}', os.path.isdir(path), path)
    chk('الخطوط', os.path.isdir(P.FONTS), P.FONTS)

    print('\n٢) الأدوات')
    ff = P.find_ffmpeg()
    ffok = bool(ff) and (os.path.isfile(ff) or shutil.which(ff))
    chk('ffmpeg', ffok, ff)
    for mod, label in (('PIL', 'Pillow (PIL)'), ('numpy', 'numpy'),
                       ('requests', 'requests'), ('playwright', 'playwright')):
        try:
            __import__(mod)
            chk(label, True)
        except Exception as e:
            chk(label, False, f'{type(e).__name__} — python3 -m pip install '
                + {'PIL': 'Pillow', 'playwright': 'playwright'}.get(mod, mod))

    print('\n٣) البيانات')
    try:
        data = P.load_data()
        ay = sum(len(s.get('ayahs', [])) for s in data)
        chk('عدد السور', len(data) == 114, str(len(data)))
        chk('عدد الآيات', ay == 6236, str(ay))
        chk('كل السور لها فيديو',
            all(s.get('videos') for s in data), 'videos:true')
    except Exception as e:
        chk('قراءة data.js', False, f'{type(e).__name__}: {e}')

    print('\nإن ظهر ❌ في الحزم: python3 -m pip install -r requirements.txt')
    print('وإن ظهر ❌ في ffmpeg: NOOR_FFMPEG=/path/to/ffmpeg python3 tools/gen_videos.py --all')

if __name__ == '__main__':
    main()
