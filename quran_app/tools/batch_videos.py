#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""batch_videos.py — توليد فيديو «آية آية» لكل السور (بصوت المنشاوي المتزامن).

- لكل آية: مشهد = صورتها + نصها + رقمها، ومدّته = مدّة ملفها الصوتي بالضبط.
- القوائم التي انتهت تُعلَّم في data.js (videos:true, videoSync:'minshawi-synced', bounds, audioDur).
- يستأنف تلقائيًا: يتخطى ما اكتمل، ويكمل بعد أي انقطاع.
- سجلّ تقدّم في tools/batch_videos.log و tools/batch_videos_state.json

الاستخدام:
  python3 tools/batch_videos.py                 # كل السور الناقصة بالترتيب
  python3 tools/batch_videos.py --max 5         # أول 5 فقط (لتجربة)
  python3 tools/batch_videos.py --force 2 3     # إعادة بناء سور محددة
  python3 tools/batch_videos.py --order long    # الأطول أولًا
"""
import os, sys, json, re, time, argparse, subprocess
from noor_paths import ROOT as NOOR_ROOT  # جذر المشروع تلقائيًا (NOOR_ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

APP = NOOR_ROOT
DATA_P = os.path.join(APP, 'js', 'data.js')
VID = os.path.join(APP, 'assets', 'videos')
AUD = os.path.join(APP, 'assets', 'audio')
LOG = os.path.join(APP, 'tools', 'batch_videos.log')
STATE = os.path.join(APP, 'tools', 'batch_videos_state.json')


def log(msg):
    line = time.strftime('[%H:%M:%S] ') + msg
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def load_data():
    return json.loads(open(DATA_P, encoding='utf-8')
                      .read().split('window.QURAN_DATA = ', 1)[1].rstrip().rstrip(';'))


def dur_of(p):
    out = subprocess.run([sys.modules['mksynced'].FF, '-hide_banner', '-i', p],
                         capture_output=True, text=True).stderr
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', out)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0


def patch_entry(num, bounds, mode='minshawi-synced'):
    """يكتب في data.js: videos / videoSync / bounds / audioDur — بطريقة JSON آمنة."""
    data = load_data()
    for s in data:
        if s['n'] == num:
            s['videos'] = True
            s['videoSync'] = mode
            s['bounds'] = [round(x, 2) for x in bounds]
            s['audioDur'] = round(bounds[-1], 2)
            break
    js = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    tmp = DATA_P + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write('/* نُور — بيانات السور والآيات ومحاذاة التلاوة والفيديو */\n')
        f.write('window.QURAN_DATA = ' + js + ';\n')
    os.replace(tmp, DATA_P)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('nums', nargs='*', type=int)
    ap.add_argument('--max', type=int, default=0)
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--order', default='normal', choices=['normal', 'long', 'short'])
    ap.add_argument('--reciter', default='minshawi')
    a = ap.parse_args()

    import mksynced_fast as mksynced
    data = load_data()
    done = [s['n'] for s in data if s.get('videos')]
    nums = a.nums or [s['n'] for s in data if s['n'] not in done]
    if a.order == 'long':
        cnt = {s['n']: s['count'] for s in data}
        nums.sort(key=lambda n: -cnt[n])
    elif a.order == 'short':
        cnt = {s['n']: s['count'] for s in data}
        nums.sort(key=lambda n: cnt[n])
    if a.max:
        nums = nums[:a.max]

    
    log(f'بدء التوليد: {len(nums)} سورة (مكتمل سابقًا {len(done)})')
    t_all = time.time()
    ok = 0
    for i, n in enumerate(nums, 1):
        t0 = time.time()
        try:
            r = mksynced.build(n, a.reciter, True)
        except Exception as e:
            log(f'ERROR {n}: {type(e).__name__} {e}')
            continue
        files = sorted(os.listdir(os.path.join(AUD, a.reciter, str(n))))
        files = [f for f in files if f.endswith('.mp3')]
        b = [0.0]
        for f in files:
            b.append(round(b[-1] + dur_of(os.path.join(AUD, a.reciter, str(n), f)) + 0.55, 2))
        patch_entry(n, b, f'{a.reciter}-synced')
        ok += 1
        el = time.time() - t0
        remain = (len(nums) - i) * (time.time() - t_all) / i / 60
        log(f'DONE {n} ({i}/{len(nums)}) {el/60:.1f}د — متبقٍ تقريبًا {remain:.0f}د')
        json.dump({'done': done + nums[:i], 'last': n, 'ok': ok},
                  open(STATE, 'w', encoding='utf-8'), ensure_ascii=False)
    log(f'انتهى: {ok}/{len(nums)} في {(time.time()-t_all)/60:.1f} دقيقة')


if __name__ == '__main__':
    main()
