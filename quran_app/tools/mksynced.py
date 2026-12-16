#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فيديو آية-آية بحساب مدة كل مشهد من تلاوة محلية حقيقية (ملف لكل آية).

الطريقة: لكل آية ملف MP3 مستقل ⇒ مدته هي مدة مشهدها بالضبط ⇒ تزامن ١٠٠٪ بين
الصوت والصورة والنص، بلا أي محاذاة تقديرية.

الاستخدام:
  python3 tools/mksynced.py --reciter minshawi 78 79 80
  python3 tools/mksynced.py --reciter alafasy 1 93 --force
"""
import os, sys, json, glob, subprocess, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mkvideo as MV
from PIL import Image
from noor_paths import ROOT as NOOR_ROOT  # جذر المشروع تلقائيًا (NOOR_ROOT)
FF, W, H, FONTS = MV.FF, MV.W, MV.H, MV.FONTS
APP = NOOR_ROOT
AUDIO_DIR = os.path.join(APP, 'assets', 'audio')
REC_LABEL = {'minshawi': 'تلاوة القارئ محمد صديق المنشاوي',
             'alafasy': 'تلاوة القارئ مشاري راشد العفاسي',
             'husary': 'تلاوة القارئ محمود خليل الحصري'}


def dur_of(path):
    out = subprocess.run([FF, '-hide_banner', '-i', path], capture_output=True, text=True).stderr
    import re
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', out)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0


def build(num, reciter='minshawi', force=False, pad=0.55):
    DATA = json.loads(open(os.path.join(APP, 'js', 'data.js'), encoding='utf-8')
                      .read().split('window.QURAN_DATA = ', 1)[1].rstrip(';\n'))
    s = [x for x in DATA if x['n'] == num][0]
    adir = os.path.join(AUDIO_DIR, reciter, str(num))
    files = sorted(glob.glob(os.path.join(adir, '*.mp3')))
    if len(files) < s['count']:
        print(f'NOAUDIO {num} ({len(files)}/{s["count"]})', flush=True); return False
    final_dir = os.path.join(APP, 'assets', 'videos', str(num))
    final = os.path.join(final_dir, 'surah.mp4')
    if os.path.exists(final) and not force:
        print(f'SKIP {num}', flush=True); return False
    os.makedirs(final_dir, exist_ok=True)
    src = os.path.join(APP, 'videos_src', str(num))
    os.makedirs(src, exist_ok=True)

    segs, total, durs = [], 0.0, []
    for a, mp3 in zip(s['ayahs'], files):
        d = dur_of(mp3)
        padded = d + pad
        img = os.path.join(APP, 'assets', 'images', s['img'], f"{a['i']}.jpg")
        ovp = os.path.join(src, f'_o{a["i"]}.png')
        MV.overlay_for(s, a, REC_LABEL[reciter]).save(ovp)
        seg = os.path.join(src, f'_s{a["i"]}.mp4')
        vf = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,"
              f"eq=brightness=-0.05:contrast=1.06:saturation=1.03,format=yuv420p[bg];"
              f"[1:v]format=rgba[ov];[bg][ov]overlay=0:0:format=auto,format=yuv420p[v]")
        apf = f'adelay=250:all=1,apad=pad_dur={pad:.2f},atrim=0:{padded:.3f}'
        subprocess.run([FF, '-y', '-hide_banner', '-loglevel', 'error',
                        '-loop', '1', '-i', img, '-loop', '1', '-i', ovp, '-i', mp3,
                        '-filter_complex', vf + f';[2:a]{apf}[a]',
                        '-map', '[v]', '-map', '[a]', '-t', f'{padded:.3f}', '-r', '25',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '27',
                        '-c:a', 'aac', '-b:a', '96k', '-ar', '44100', '-ac', '1',
                        '-pix_fmt', 'yuv420p', seg], check=True)
        segs.append(seg); total += padded; durs.append(round(d, 2))
        os.remove(ovp)
    lst = os.path.join(src, '_l.txt')
    open(lst, 'w').write(''.join(f"file '{p}'\n" for p in segs))
    subprocess.run([FF, '-y', '-hide_banner', '-loglevel', 'error', '-f', 'concat', '-safe', '0',
                    '-i', lst, '-c', 'copy', '-movflags', '+faststart', final], check=True)
    _p3 = next((q for q in (os.path.join(APP, 'assets', 'posters_suar', '16x9', f'{num:03d}.jpg'),
                            os.path.join(APP, 'assets', 'posters3d', f'{num:03d}.jpg'))
                if os.path.isfile(q)), None)
    Image.open(_p3 or os.path.join(APP, 'assets', 'images', s['img'], '1.jpg')).convert('RGB') \
        .resize((W, H), Image.LANCZOS).save(os.path.join(final_dir, 'poster.jpg'), quality=88)
    for p in segs: os.remove(p)
    os.remove(lst)
    try: os.rmdir(src)
    except OSError: pass
    mb = os.path.getsize(final) / 1e6
    print(f'FINAL {num} {mb:.2f} MB {total:.1f}s ayahs={s["count"]} durs={durs[:4]}...', flush=True)
    return True


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('surahs', nargs='+', type=int)
    ap.add_argument('--reciter', default='minshawi')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    for n in a.surahs:
        build(n, a.reciter, a.force)
