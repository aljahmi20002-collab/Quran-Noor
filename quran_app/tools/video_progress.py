#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""video_progress.py — حالة توليد الفيديوهات: المنجَز/المتبقي، السورة الجارية، الإطارات."""
import os, re, sys, glob, time, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import noor_paths as P

LOG = '/tmp/gen_v114.log'

def main():
    data = P.load_data()
    done = []
    if os.path.exists(LOG):
        for line in open(LOG, encoding='utf-8', errors='ignore'):
            m = re.match(r'FINAL (\d+)', line)
            if m: done.append(int(m.group(1)))
    # الأحدث: من زمن الملفات
    recent = sorted(glob.glob(os.path.join(P.ROOT,'assets','videos','*','surah.mp4')),
                    key=os.path.getmtime, reverse=True)[:3]
    print(f'مُنجَز: {len(done)}/114')
    if done: print('آخر 6:', ', '.join(map(str, done[-6:])))
    # السورة الجارية: من مجلد tmp
    cur = sorted(glob.glob('/tmp/v*_*'), key=os.path.getmtime, reverse=True)
    if cur:
        d = cur[0]
        n = int(re.search(r'/tmp/v(\d+)_', d).group(1))
        seq = os.path.join(d, 'seq')
        frames = len(os.listdir(seq)) if os.path.isdir(seq) else 0
        s = next((x for x in data if x['n']==n), None)
        print(f'جارٍ: سورة {n} {s["name"] if s else ""} — {frames} إطارًا، {len(glob.glob(os.path.join(d,"*.jpg")))} صورة مركّبة')
    print('أحدث ملفات:', ', '.join(os.path.basename(os.path.dirname(p)) for p in recent))

if __name__ == '__main__':
    main()
