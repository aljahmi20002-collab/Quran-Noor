#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mksynced_fast.py — نسخة سريعة (≈٢–٣×) من بناء فيديو «آية آية» بنفس الجودة والمزامنة.

التحسينات:
  1) الخلفية المعالجة تُنشأ مرة واحدة لكل سورة (بدل إعادة معالجة الصورة لكل آية).
  2) النص والرقم واسم السورة تُرسم في PNG واحد لكل آية (أرخص من طبقتين).
  3) ffmpeg يشغّل نسخ الصوت AAC بأمر بسيط لكل آية مع `-t` مضبوط.
  4) دمج آمن (concat -c copy) ثم تحسين faststart ورقم الصفحة البادئة.

النتيجة مطابقة بنيويًا لـmksynced: 1280×720 · 25fps · h264 crf27 · صوت AAC من المنشاوي.
"""
import os, sys, json, glob, subprocess, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mkvideo as MV
from PIL import Image
from noor_paths import ROOT as NOOR_ROOT  # جذر المشروع تلقائيًا (NOOR_ROOT)

FF, W, H = MV.FF, MV.W, MV.H
APP = NOOR_ROOT
AUD = os.path.join(APP, 'assets', 'audio')
REC_LABEL = {'minshawi': 'تلاوة القارئ محمد صديق المنشاوي',
             'alafasy': 'تلاوة القارئ مشاري راشد العفاسي'}


def dur_of(p):
    out = subprocess.run([FF, '-hide_banner', '-i', p], capture_output=True, text=True).stderr
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', out)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0


def build(num, reciter='minshawi', pad=0.55, crf=30, log=None, scene_fade=False):
    DATA = json.loads(open(os.path.join(APP, 'js', 'data.js'), encoding='utf-8')
                      .read().split('window.QURAN_DATA = ', 1)[1].rstrip().rstrip(';'))
    s = [x for x in DATA if x['n'] == num][0]
    adir = os.path.join(AUD, reciter, str(num))
    files = sorted(f for f in glob.glob(os.path.join(adir, '*.mp3')))
    if len(files) < s['count']:
        raise RuntimeError(f'NOAUDIO {num} ({len(files)}/{s["count"]})')

    outdir = os.path.join(APP, 'assets', 'videos', str(num))
    os.makedirs(outdir, exist_ok=True)
    work = os.path.join(APP, 'videos_src', str(num))
    os.makedirs(work, exist_ok=True)

    # خلفية سينمائية واحدة للسورة: زوم بطيء ٣٠ ثانية تُكرَّر (حركة هادئة بلا كلفة إضافية)
    bg = os.path.join(work, '_bg.mp4')
    img1 = os.path.join(APP, 'assets', 'images', s['img'], '1.jpg')
    BGLEN = 30
    subprocess.run([FF, '-y', '-hide_banner', '-loglevel', 'error',
                    '-loop', '1', '-i', img1, '-t', str(BGLEN), '-r', '25',
                    '-vf', (f'scale={int(W*1.06)}:{int(H*1.06)},'
                            f'zoompan=z=1.02+0.00035*on:x=iw/2-(iw/zoom/2):y=ih/2-(ih/zoom/2):'
                            f'd=1:s={W}x{H}:fps=25,'
                            f'eq=brightness=-0.05:contrast=1.06:saturation=1.03,setsar=1,format=yuv420p'),
                    '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '23',
                    '-pix_fmt', 'yuv420p', bg], check=True)

    segs, total = [], 0.0
    X264 = ['-c:v', 'libx264', '-preset', 'veryfast', '-tune', 'stillimage', '-crf', str(crf),
            '-pix_fmt', 'yuv420p', '-threads', '2']
    for a, mp3 in zip(s['ayahs'], files):
        d = dur_of(mp3)
        padded = round(d + pad, 3)
        ovp = os.path.join(work, f'_o{a["i"]}.png')
        MV.overlay_for(s, a, REC_LABEL[reciter]).save(ovp)
        seg = os.path.join(work, f'_s{a["i"]}.mp4')
        # صورة الخلفية ثابتة 1 ثانية → نتلوّب عليها بالمدة المطلوبة (looping input)
        vf = '[1:v]format=rgba[ov];[0:v][ov]overlay=0:0:format=auto'
        if scene_fade:
            fd = 0.45
            vf = (f'[0:v][1:v]overlay=0:0:format=auto,'
                  f'fade=t=in:st=0:d={fd},fade=t=out:st={max(0.1, padded-fd):.2f}:d={fd},'
                  f'format=yuv420p[v];[1:v]null[ov]')
            vf = ('[1:v]format=rgba[ov];[0:v][ov]overlay=0:0:format=auto,'
                  f'fade=t=in:st=0:d={fd},fade=t=out:st={max(0.1, padded-fd):.2f}:d={fd},'
                  'setsar=1,format=yuv420p[v]')
        else:
            vf += ',setsar=1,format=yuv420p[v]'
        subprocess.run([FF, '-y', '-hide_banner', '-loglevel', 'error',
                        '-stream_loop', '-1', '-i', bg, '-loop', '1', '-i', ovp, '-i', mp3,
                        '-filter_complex', vf + f';[2:a]adelay=250:all=1,apad,atrim=0:{padded:.3f}[a]',
                        '-map', '[v]', '-map', '[a]', '-t', f'{padded:.3f}', '-r', '25',
                        *X264, '-c:a', 'aac', '-b:a', '64k', '-ar', '44100', '-ac', '1',
                        seg], check=True)
        os.remove(ovp)
        segs.append(seg)
        total += padded

    lst = os.path.join(work, '_l.txt')
    open(lst, 'w').write(''.join(f"file '{p}'\n" for p in segs))
    final = os.path.join(outdir, 'surah.mp4')
    tmpf = os.path.join(work, '_final.mp4')
    if scene_fade:
        # إعادة ترميز واحدة على الملف الكامل — تدمج المشاهد مع تلاشٍ متقاطع بينها
        subprocess.run([FF, '-y', '-hide_banner', '-loglevel', 'error', '-f', 'concat', '-safe', '0',
                        '-i', lst, '-c:v', 'libx264', '-preset', 'veryfast', '-tune', 'stillimage',
                        '-crf', str(crf), '-pix_fmt', 'yuv420p', '-threads', '2',
                        '-c:a', 'aac', '-b:a', '64k', '-ar', '44100', '-ac', '1',
                        '-color_range', 'tv', '-colorspace', 'bt709',
                        '-movflags', '+faststart', tmpf], check=True)
    else:
        subprocess.run([FF, '-y', '-hide_banner', '-loglevel', 'error', '-f', 'concat', '-safe', '0',
                        '-i', lst, '-c', 'copy', '-movflags', '+faststart', tmpf], check=True)
    os.replace(tmpf, final)
    # البوستر: posters3d الرسمي إن وُجد (لا نطمس بوستر 3D بصور الآية)
    p3 = next((q for q in (os.path.join(APP, 'assets', 'posters_suar', '16x9', f'{num:03d}.jpg'),
                           os.path.join(APP, 'assets', 'posters3d', f'{num:03d}.jpg'))
               if os.path.isfile(q)), None)
    Image.open(p3 or img1).convert('RGB') \
        .resize((W, H), Image.LANCZOS).save(os.path.join(outdir, 'poster.jpg'), quality=88)
    for p in segs + [lst, bg]:
        try:
            os.remove(p)
        except OSError:
            pass
    try:
        os.rmdir(work)
    except OSError:
        pass
    mb = os.path.getsize(final) / 1e6
    if log:
        log(f'FINAL {num} {mb:.2f} MB {total:.1f}s ayahs={s["count"]}')
    return total


if __name__ == '__main__':
    for n in [int(x) for x in sys.argv[1:]]:
        build(n, log=print)
