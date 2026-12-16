#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
align.py — محاذاة دقيقة للتلاوة مع الآيات.

الفكرة: التلاوة المرتّلة تقف وقفةً قصيرة عند نهاية كل آية.
1) استخراج مقاطع الكلام من الصوت (VAD بسيط على الطاقة).
2) تقدير عدد الآيات المتوقّع في كل مجموعة مقاطع متجاورة (وقفة بين الآيات أطول من وقفة التنفّس).
3) إذا كان عدد المقاطع = عدد الآيات ⇒ كل مقطع = آية (دقة عالية).
4) وإلّا: تحسين حدود الآيات ليكون طول كل آية متناسبًا مع عدد حروفها
   (برمجة ديناميكية على كل الاحتمالات القريبة) — محاذاة فعلية مع الصوت لا نسبة عمياء.
5) الناتج: بداية/نهاية كل آية بالثانية + درجة ثقة + طريقة المحاذاة.
"""
import json, os, re, subprocess, sys
import numpy as np
from noor_paths import ROOT as NOOR_ROOT  # جذر المشروع تلقائيًا (NOOR_ROOT)

from noor_paths import find_ffmpeg as _find_ff
FF = _find_ff()
SR = 16000
ROOT = NOOR_ROOT
FOLDERS = {1:'fatiha',93:'duha',94:'sharh',95:'tin',96:'alaq',97:'qadr',98:'bayyinah',99:'zalzalah',
           100:'adiyat',101:'qariah',102:'takathur',103:'asr',104:'humazah',105:'fil',106:'quraysh',
           107:'maun',108:'kawthar',109:'kafirun',110:'nasr',111:'masad',112:'ikhlas',113:'falaq',114:'nas'}
HARAKAT = re.compile(r'[\u064B-\u0652\u0670\u06D6-\u06ED\u0640\uFEFF]')


def load_audio(path):
    raw = subprocess.run([FF, '-v', 'quiet', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def speech_runs(x, hop=0.01, win=0.025):
    """يرجع (مقاطع الكلام [(بداية,نهاية)], مدة الملف, منحنى الطاقة)"""
    frame = int(SR * win); step = int(SR * hop)
    if len(x) < frame:
        return [], len(x) / SR, None
    n = (len(x) - frame) // step
    idx = np.arange(n)[:, None] * step + np.arange(frame)[None, :]
    fr = x[idx]
    rms = np.sqrt((fr ** 2).mean(axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    # عتبة متكيّفة: منتصف المسافة بين الضجيج والكلام
    lo = np.percentile(db, 12); hi = np.percentile(db, 96)
    thr = lo + 0.32 * max(hi - lo, 6)
    voiced = db > thr
    # تنظيف: إزالة الجزر القصيرة وردم الفجوات القصيرة (<190ms) لأنها تنفّس لا وقفة آية
    min_gap = int(0.19 / hop); min_run = int(0.08 / hop)
    runs, i = [], 0
    while i < len(voiced):
        if voiced[i]:
            j = i
            while j < len(voiced) and voiced[j]:
                j += 1
            runs.append([i, j]); i = j
        else:
            i += 1
    merged = []
    for r in runs:
        if merged and r[0] - merged[-1][1] < min_gap:
            merged[-1][1] = r[1]
        else:
            merged.append(r[:])
    merged = [r for r in merged if r[1] - r[0] >= min_run]
    if not merged:
        return [], len(x) / SR, db
    # إزالة الصمت الطرفي (دعاء/تسجيل صامت)
    dur = len(x) / SR
    segs = [(r[0] * hop, r[1] * hop) for r in merged]
    return segs, dur, db


def gaps_between(segs):
    return [segs[i + 1][0] - segs[i][1] for i in range(len(segs) - 1)]


def letters(text):
    t = HARAKAT.sub('', text).replace(' ', '')
    return max(len(t), 3)


def build_boundaries(segs):
    """نقاط ترشيح لحدود الآيات: بدايات ونهايات مقاطع الكلام (وقفات حقيقية) + نقاط داخلية عند الحاجة."""
    pts = []   # (الزمن، كلفة اختيار هذا الحدّ)
    for a, b in segs:
        pts.append((a, 0.0))
        pts.append((b, 0.0))
        L = b - a
        if L > 1.0:                       # مقطع طويل: يُسمح بتقسيمه داخليًا (آيتان في نفَس واحد)
            for f in (0.3, 0.5, 0.7):
                pts.append((a + L * f, 0.30))
    pts = sorted(set((round(t, 2), c) for t, c in pts))
    return pts


def dp_align(segs, W):
    """
    محاذاة ديناميكية عامة: اختيار n-1 حدًّا من نقاط ترشيح زمنية بحيث يتناسب زمن كل آية
    مع عدد حروفها، مع تفضيل الوقفات الحقيقية (كلفة صفرية) على التقسيم داخل الكلام.
    """
    n = len(W)
    pts = build_boundaries(segs)
    K = len(pts)
    if K < n + 1: return None
    times = [pt[0] for pt in pts]
    pen = [pt[1] for pt in pts]
    total = times[-1] - times[0]
    tw = float(sum(W))
    target = [max(total * w / tw, 0.35) for w in W]
    INF = 1e18
    # dp[j][k] = أقل كلفة لتغطية أول j آية تنتهي عند الحدّ k
    dp = [[INF] * K for _ in range(n + 1)]
    par = [[-1] * K for _ in range(n + 1)]
    dp[0][0] = 0.0
    for j in range(1, n + 1):
        tgt = target[j - 1]
        for k in range(j, K - (n - j)):
            dur_best, bk = INF, -1
            for kk in range(j - 1, k):
                if dp[j - 1][kk] >= INF: continue
                dur = times[k] - times[kk]
                if dur < 0.25: continue
                c = abs(dur - tgt) / max(tgt, 0.4) + pen[k] * 0.6 + pen[kk] * 0.2
                v = dp[j - 1][kk] + c
                if v < dur_best: dur_best, bk = v, kk
            dp[j][k], par[j][k] = dur_best, bk
    if dp[n][K - 1] >= INF: return None
    bnd, k = [], K - 1
    for j in range(n, 0, -1):
        bnd.append(k); k = par[j][k]
    bnd.append(0); bnd.reverse()
    out = [[times[bnd[i]], times[bnd[i + 1]]] for i in range(n)]
    return out, dp[n][K - 1]


def refine_split(segs, times):
    """ضبط حدّ الآية عند الوقفة: البداية بعد الوقفة بهامش بسيط، والتقاء آيتين = نقطة واحدة."""
    out = [t[:] for t in times]
    for i in range(1, len(out)):
        end_prev, start_next = out[i - 1][1], out[i][0]
        if start_next <= end_prev:
            mid = round(end_prev, 2)
            out[i - 1][1] = mid; out[i][0] = mid
        else:
            gap = start_next - end_prev
            out[i][0] = round(start_next - min(0.12, gap * 0.08), 2)
    return out


def align_surah(num, ayah_texts):
    audio_path = os.path.join(ROOT, 'assets', 'audio', f'{num:03d}.mp3')
    x = load_audio(audio_path)
    segs, dur, db = speech_runs(x)
    n = len(ayah_texts)
    if not segs: return None
    W = [letters(t) for t in ayah_texts]
    tw = float(sum(W))

    if len(segs) == n:
        return {'method': 'silence-exact', 'conf': 0.95 if n > 2 else 0.88,
                'times': [[round(a, 2), round(b, 2)] for a, b in segs], 'segments': len(segs)}

    res = dp_align(segs, W)
    if res:
        times, cost = res
        times = refine_split(segs, times)
        mean_err = cost / n
        conf = max(0.45, min(0.92, 0.95 - 0.30 * mean_err))
        return {'method': 'silence-dp', 'conf': round(conf, 2), 'times': times, 'segments': len(segs)}

    sp_start, sp_end = segs[0][0], segs[-1][1]
    span = sp_end - sp_start
    out, acc = [], 0.0
    for wi in W:
        d = span * wi / tw
        out.append([round(sp_start + acc, 2), round(sp_start + acc + d, 2)]); acc += d
    return {'method': 'proportional', 'conf': 0.3, 'times': out, 'segments': len(segs)}


def audio_duration(path):
    out = subprocess.run([FF, '-hide_banner', '-i', path, '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', out)
    if not m: return 0.0
    h, mi, se = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(se)


def main():
    data = json.loads(open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf-8')
                      .read().split('window.QURAN_DATA = ', 1)[1].rstrip(';\n'))
    report = []
    for s in data:
        if s['n'] not in FOLDERS: continue
        texts = []
        for a in s['ayahs']:
            t = a['t']
            if a['i'] == 1 and s['n'] != 1 and str(a.get('full', '')).startswith('بِسْمِ'):
                t = a['full']
            texts.append(t)
        res = align_surah(s['n'], texts)
        if not res: continue
        s['timing'] = res['times']
        s['timingMeta'] = {'method': res['method'], 'conf': res['conf'], 'segments': res.get('segments')}
        # حدود العرض: تبديل الصورة/الآية يحدث في منتصف الوقفة بين الآيتين (لا أثناء التلاوة)
        dur = audio_duration(os.path.join(ROOT, 'assets', 'audio', f"{s['n']:03d}.mp3"))
        t = res['times']
        bounds = [0.0]
        for i in range(1, len(t)):
            bounds.append(round((t[i - 1][1] + t[i][0]) / 2, 2))
        bounds.append(round(dur, 2))
        # ضمان تزايد صارم
        for i in range(1, len(bounds)):
            if bounds[i] <= bounds[i - 1]: bounds[i] = round(bounds[i - 1] + 0.05, 2)
        s['bounds'] = bounds
        s['audioDur'] = round(dur, 2)
        report.append((s['n'], s['name'], len(s['ayahs']), res.get('segments'), res['method'], res['conf']))
    js = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(ROOT, 'js', 'data.js'), 'w', encoding='utf-8') as f:
        f.write('/* نُور — بيانات السور والآيات ومحاذاة التلاوة (مُولَّد آليًا: make_data.py + align.py) */\n')
        f.write('window.QURAN_DATA = '); f.write(js); f.write(';\n')
    print(f"{'سورة':>4} {'الآيات':>6} {'مقاطع':>6} {'الطريقة':<18} {'الثقة':>5}")
    for r in report:
        print(f"{r[0]:>4} {r[2]:>6} {str(r[3]):>6} {r[4]:<18} {r[5]:>5}")
    json.dump([{'n': r[0], 'ayahs': r[2], 'segs': r[3], 'method': r[4], 'conf': r[5]} for r in report],
              open(os.path.join(ROOT, 'tools', 'alignment_report.json'), 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
