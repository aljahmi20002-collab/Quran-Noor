#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""merge_parts.py — دمج أجزاء سورة مقسّمة (part1..partN) في surah.mp4 بلا إعادة ترميز.

    python3 tools/merge_parts.py 2 3 4
    python3 tools/merge_parts.py --dir assets/videos/2
    python3 tools/merge_parts.py 2 --delete-parts
"""
import argparse, glob, os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import noor_paths as P

def parts_in(d):
    fs = sorted(glob.glob(os.path.join(d, '*part*.mp4')),
                key=lambda p: int((re.search(r'part(\d+)', p) or [0, 0])[1]))
    return fs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('surahs', nargs='*', help='أرقام السور (أو استخدم --dir)')
    ap.add_argument('--dir')
    ap.add_argument('--delete-parts', action='store_true')
    a = ap.parse_args()
    dirs = [a.dir] if a.dir else [os.path.join(P.VIDEOS, str(int(n))) for n in a.surahs]
    FF = P.find_ffmpeg()
    for d in dirs:
        fs = parts_in(d)
        if len(fs) < 2:
            print(f'  ⏭  {d}: أجزاء غير كافية ({len(fs)})'); continue
        out = os.path.join(d, 'surah.mp4')
        lst = os.path.join(d, '_parts.txt')
        with open(lst, 'w') as f:
            for p in fs: f.write(f"file '{p}'\n")
        try:
            subprocess.run([FF, '-y', '-hide_banner', '-loglevel', 'error', '-f', 'concat',
                            '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', out], check=True)
        finally:
            os.remove(lst)
        mb = os.path.getsize(out) / 1e6
        print(f'  ✅ {os.path.basename(d)}: دُمج {len(fs)} جزءًا ⇒ surah.mp4 ({mb:.1f} MB)')
        if a.delete_parts:
            for p in fs: os.remove(p)
            print('     حُذفت الأجزاء')

if __name__ == '__main__':
    main()
