#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_videos.py — توليد فيديو آية-آية لكل سورة من صور الآيات + تلاوة المنشاوي المحلية.

    python3 tools/gen_videos.py --all --jobs 2
    python3 tools/gen_videos.py --surahs 67-77 --force
    python3 tools/gen_videos.py --list
    python3 tools/gen_videos.py --surahs 2 --fps 10

الفكرة (وأسبابها):
1) لكل آية: صورة (assets/images/<img>/<ayah>.jpg) + ملف تلاوة (assets/min­shawi/<n>/<ayah>.mp3)
   ⇒ نركّب طبقة النص/الشارات فوق الصورة ونحفظها إطارًا مرجعيًا.
2) نُولّد **تسلسل إطارات حقيقيًا**: لكل آية n = round(مدة الآية × fps) إطارًا، عبر
   روابط صُلبة (hardlink) لملف صورتها ⇒ لا مساحة إضافية.
   لماذا؟ لأن concat demuxer يضيف **إطارًا واحدًا لكل صورة** (تقريب للأعلى) فيتراكم
   انزياح إيجابي (كان +28 ثانية في البقرة!). بهذه الطريقة: مجموع الإطارات =
   مجموع مدد الآيات بدقة ≤ نصف إطار لكل آية، بلا أي تراكم.
3) الصوت: concat لملفات MP3 ثم AAC 48k أحادي، والفيديو يُقصّ بـ -shortest ⇒
   مدة الفيديو = مدة التلاوة بالضبط.
4) ffmpeg واحد: H.264 (libx264, veryfast, CRF) + faststart.

النتائج المقيسة: الإخلاص 13.80s مقابل صوت 13.99s (فرق 0.19s = ذيل إطار واحد)،
الشرح 38.80s مقابل 38.82s.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from noor_paths import ROOT as NOOR_ROOT, ASSETS, AUDIO, VIDEOS  # noqa: E402

ROOT = NOOR_ROOT
import mkvideo as M  # noqa: E402

FF = M.FF
W, H = M.W, M.H
PER_AUDIO = os.path.join(AUDIO, 'minshawi')
OUT = VIDEOS
BITRATE = 128000.0            # CBR لتلاوة المنشاوي المحلية ⇒ المدة = الحجم×8/128000


def load_data():
    import json
    with open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8') as f:
        raw = f.read()
    return json.loads(raw.split('window.QURAN_DATA = ', 1)[1].rstrip().rstrip(';'))


def mp3_dur(path):
    """المدة من حجم الملف (CBR 128k) — دقة ~8ms؛ وهي نفس ما حُسبت به timings."""
    return os.path.getsize(path) * 8.0 / BITRATE


def _free_gb(path='/home'):
    st = os.statvfs(path)
    return st.f_bavail * st.f_frsize / 1e9


def _check_disk(need_gb, path='/home'):
    free = _free_gb(path)
    if free < need_gb:
        raise RuntimeError(f'مساحة غير كافية: متاح {free:.1f} GB والمطلوب ~{need_gb:.1f} GB')


def build(num, crf=33, preset='veryfast', fps=5, abr='48k', quiet=False):
    data = load_data()
    s = next(x for x in data if x['n'] == num)
    folder = s['img']
    ap = os.path.join(PER_AUDIO, str(num))
    if not os.path.isdir(ap):
        raise FileNotFoundError(ap)
    outdir = os.path.join(OUT, str(num))
    os.makedirs(outdir, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=f'v{num}_', dir='/tmp')

    # هامش مساحة: صور الإطارات المركّبة ~ 0.25 MB/آية
    _check_disk(max(0.5, s['count'] * 0.0004))

    frames, durs, alist = [], [], []
    for a in s['ayahs']:
        src = os.path.join(ROOT, 'assets', 'images', folder, f"{a['i']}.jpg")
        mp3 = os.path.join(ap, f"{a['i']:03d}.mp3")
        if not (os.path.exists(src) and os.path.exists(mp3)):
            continue
        ov = M.overlay_for(s, a)
        base = M.Image.open(src).convert('RGB').resize((W, H), M.Image.LANCZOS)
        base.paste(ov, (0, 0), ov)
        f = os.path.join(tmp, f"{a['i']:04d}.jpg")
        base.save(f, quality=90)
        frames.append(f)
        durs.append(mp3_dur(mp3))
        alist.append(mp3)
    if not frames:
        shutil.rmtree(tmp, ignore_errors=True)
        raise RuntimeError(f'سورة {num}: لا مقاطع')

    # البوستر: posters3d الرسمي (16:9) إن وُجد، وإلا أول إطار
    try:
        p3 = next((q for q in (os.path.join(ASSETS, 'posters_suar', '16x9', f'{num:03d}.jpg'),
                               os.path.join(ASSETS, 'posters3d', f'{num:03d}.jpg'))
                   if os.path.isfile(q)), None)
        src_p = p3 or frames[0]
        M.Image.open(src_p).convert('RGB').resize((W, H), M.Image.LANCZOS) \
            .save(os.path.join(outdir, 'poster.jpg'), quality=88)
    except Exception:
        pass

    # تسلسل إطارات حقيقي: n = round(d*fps) إطارًا لكل آية (hardlink ⇒ بلا مساحة إضافية)
    seq = os.path.join(tmp, 'seq')
    os.makedirs(seq, exist_ok=True)
    idx = 0
    for f, d in zip(frames, durs):
        n = max(1, round(d * fps))
        for _ in range(n):
            idx += 1
            dst = os.path.join(seq, f'{idx:06d}.jpg')
            try:
                os.link(f, dst)
            except OSError:
                shutil.copyfile(f, dst)

    al = os.path.join(tmp, 'a.txt')
    with open(al, 'w') as fh:
        for p in alist:
            fh.write(f"file '{p}'\n")

    final = os.path.join(outdir, 'surah.mp4')
    part = final + '.part.mp4'          # كتابة ذرّية: لا ملف تالف لو انقطع التشغيل
    subprocess.run([
        FF, '-y', '-hide_banner', '-loglevel', 'error',
        '-framerate', str(fps), '-i', os.path.join(seq, '%06d.jpg'),
        '-f', 'concat', '-safe', '0', '-i', al,
        '-map', '0:v', '-map', '1:a',
        '-c:v', 'libx264', '-preset', preset, '-crf', str(crf),
        '-pix_fmt', 'yuv420p', '-g', str(fps * 4),
        '-c:a', 'aac', '-b:a', abr, '-ac', '1', '-ar', '44100',
        '-shortest', '-movflags', '+faststart', part], check=True)
    os.replace(part, final)

    shutil.rmtree(tmp, ignore_errors=True)
    mb = round(os.path.getsize(final) / 1e6, 1)
    total = sum(durs)
    if not quiet:
        print(f'FINAL {num} {mb} MB  {len(frames)} آية  {total/60:.1f} دقيقة', flush=True)
    return num, mb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--surahs', default='', help='مثال: 1,18 أو 67-77')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--list', action='store_true', help='عرض ما هو موجود وما ينقص')
    ap.add_argument('--jobs', type=int, default=1)
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--crf', type=int, default=33)
    ap.add_argument('--abr', default='48k')
    ap.add_argument('--fps', type=int, default=5,
                    help='5 = معدل المشروع · 10 = تزامن أدق (≤100ms) لكن حجم/زمن أكبر')
    a = ap.parse_args()

    data = load_data()
    done = {s['n'] for s in data if os.path.exists(os.path.join(OUT, str(s['n']), 'surah.mp4'))}
    if a.list or (not a.all and not a.surahs):
        miss = [s['n'] for s in data if s['n'] not in done]
        print('موجود:', len(done), '| ناقص:', len(miss))
        print(miss)
        return

    want = set()
    for part in a.surahs.replace(' ', '').split(','):
        if not part:
            continue
        if '-' in part:
            lo, hi = part.split('-', 1)
            want.update(range(int(lo), int(hi) + 1))
        else:
            want.add(int(part))
    todo = [s['n'] for s in data if a.all or s['n'] in want]
    todo = [n for n in todo if a.force or n not in done]
    print('سيُولَّد:', len(todo), flush=True)
    if a.jobs <= 1:
        for n in todo:
            build(n, crf=a.crf, abr=a.abr, fps=a.fps)
    else:
        with ThreadPoolExecutor(max_workers=a.jobs) as ex:
            list(ex.map(lambda n: build(n, crf=a.crf, abr=a.abr, fps=a.fps), todo))
    print('DONE', flush=True)


if __name__ == '__main__':
    main()
