#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""إنتاج فيديو آية-آية لسور جزء عمّ (النبأ ٧٨ → الناس ١١٤) — نسخة مستقلة عن التوقيتات المحلية."""
import subprocess, os, json, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mkvideo as MV  # noqa
overlay_for, W, H, FF, ROOT, FONTS = MV.overlay_for, MV.W, MV.H, MV.FF, MV.ROOT, MV.FONTS
from PIL import Image
from noor_paths import ROOT as NOOR_ROOT  # جذر المشروع تلقائيًا (NOOR_ROOT)
APP = NOOR_ROOT
DATA = json.loads(open(os.path.join(APP, 'js', 'data.js'), encoding='utf-8')
                 .read().split('window.QURAN_DATA = ', 1)[1].rstrip(';\n'))


def build(num):
    s = [x for x in DATA if x['n'] == num][0]
    folder = s['img']
    outdir = os.path.join(APP, 'videos_src', str(num))
    os.makedirs(outdir, exist_ok=True)
    final_dir = os.path.join(APP, 'assets', 'videos', str(num))
    os.makedirs(final_dir, exist_ok=True)
    if os.path.exists(os.path.join(final_dir, 'surah.mp4')) and '--force' not in sys.argv:
        print(f'SKIP {num}', flush=True); return
    # مدة العرض: مُقاسة من تلاوة القارئ المحلية إن وُجدت، وإلا 9 ثوانٍ
    dur_file = os.path.join(APP, 'assets', 'audio', f'{num:03d}.mp3')
    if os.path.exists(dur_file):
        import subprocess as sp, re as _re
        out = sp.run([FF, '-hide_banner', '-i', dur_file], capture_output=True, text=True).stderr
        m = _re.search(r'Duration: (\d+):(\d+):([\d.]+)', out)
        total = int(m.group(1))*3600 + int(m.group(2))*60 + float(m.group(3)) if m else len(s['ayahs'])*9
    else:
        total = len(s['ayahs']) * 9.0
    segs = []
    for idx, a in enumerate(s['ayahs']):
        img = os.path.join(APP, 'assets', 'images', folder, f"{a['i']}.jpg")
        if not os.path.exists(img): continue
        ovp = os.path.join(outdir, f'_o{a["i"]}.png')
        overlay_for(s, a).save(ovp)
        seg = os.path.join(outdir, f'_s{a["i"]}.mp4')
        vf = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase:in_range=full:out_range=tv,crop={W}:{H},setsar=1,"
              f"eq=brightness=-0.05:contrast=1.06:saturation=1.03,format=yuv420p[bg];"
              f"[1:v]format=rgba[ov];[bg][ov]overlay=0:0:format=auto,format=yuv420p[v]")
        subprocess.run([FF, '-y', '-hide_banner', '-loglevel', 'error', '-loop', '1', '-i', img, '-loop', '1', '-i', ovp,
                        '-filter_complex', vf, '-map', '[v]', '-t', f'{max(2.0, total/len(s["ayahs"])):.3f}', '-r', '25',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '28', '-pix_fmt', 'yuv420p', seg], check=True)
        os.remove(ovp); segs.append(seg)
    lst = os.path.join(outdir, '_l.txt')
    open(lst, 'w').write(''.join(f"file '{p}'\n" for p in segs))
    final = os.path.join(final_dir, 'surah.mp4')
    subprocess.run([FF, '-y', '-hide_banner', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst,
                    '-c', 'copy', '-movflags', '+faststart', final], check=True)
    # ملصق
    Image.open(os.path.join(APP, 'assets', 'images', folder, '1.jpg')).convert('RGB').resize((W, H), Image.LANCZOS) \
        .save(os.path.join(final_dir, 'poster.jpg'), quality=86)
    for p in segs: os.remove(p)
    os.remove(lst)
    try: os.rmdir(outdir)
    except OSError: pass
    mb = os.path.getsize(final) / 1e6
    print(f'FINAL {num} {mb:.2f} MB', flush=True)

if __name__ == '__main__':
    for n in [int(x) for x in sys.argv[1:]]:
        build(n)
