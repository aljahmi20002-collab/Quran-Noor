#!/usr/bin/env bash
# fix_paths.sh — ترقيع فوري لمسار جذر المشروع في أدوات نُور (يعمل في أي مجلد)
#   bash tools/fix_paths.sh
set -e
cd "$(dirname "$0")/.."
python3 - <<'PY'
import os, re, glob
APP = os.getcwd()
PATCH = """_APP=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))"""
FFPATCH = """def _ff():
    e=os.environ.get('NOOR_FFMPEG')
    if e and os.path.isfile(e): return e
    try:
        import imageio_ffmpeg; p=imageio_ffmpeg.get_ffmpeg_exe()
        if p and os.path.isfile(p): return p
    except Exception: pass
    import shutil as _s; return _s.which('ffmpeg') or 'ffmpeg'"""
OLDFF = re.compile(r"^FF\s*=\s*'/usr/local/lib/[^']*ffmpeg[^']*'$", re.M)
files = [f for f in glob.glob(os.path.join(APP, 'tools', '*.py')) if not f.endswith('noor_paths.py')]
n = 0
for p in files:
    s = open(p, encoding='utf-8').read(); o = s
    if "{_APP}" in s or "noor_paths" in s:
        continue
    if "expanduser('~/quran_app" not in s and 'expanduser("~/quran_app' not in s and not OLDFF.search(s):
        continue
    s = s.replace("os.path.expanduser('~/quran_app/assets')", "os.path.join(_APP,'assets')")
    s = s.replace('os.path.expanduser("~/quran_app/assets")', "os.path.join(_APP,'assets')")
    s = s.replace("os.path.expanduser('~/quran_app/js/data.js')", "os.path.join(_APP,'js','data.js')")
    s = s.replace('os.path.expanduser("~/quran_app/js/data.js")', "os.path.join(_APP,'js','data.js')")
    s = s.replace("os.path.expanduser('~/quran_app/js')", "os.path.join(_APP,'js')")
    s = s.replace("os.path.expanduser('~/quran_app')", "_APP")
    s = s.replace('os.path.expanduser("~/quran_app")', "_APP")
    if re.search(r"^FF\s*=\s*'/usr/local/lib/[^']*ffmpeg[^']*'$", s, re.M):
        s = OLDFF.sub(FFPATCH + "\nFF=_ff()", s, count=1)
    # استيراد mkvideo يحتاج مسار الأدوات قبل الاستيراد
    s = s.replace("import mkvideo as M",
                  "sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\nimport mkvideo as M", 1) if 'sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\nimport mkvideo' not in s else s
    # تعريف _APP في أعلى الملف (قبل أي كود تنفيذي) — بعد الترويسة/الوثيقة فقط
    if PATCH not in s:
        lines = s.split('\n')
        i, in_doc = 0, False
        while i < len(lines):
            ln = lines[i]; t = ln.strip()
            if not in_doc and ('"""' in t or "'" * 3 in t):
                in_doc = not (t.count('"""') == 2 or t.count("'''") == 2)
                if t.count('"""') == 2 or t.count("'''") == 2:
                    in_doc = False
                i += 1; continue
            if in_doc:
                i += 1; continue
            if t == '' or t.startswith('#'):
                i += 1; continue
            break
        lines.insert(i, "import os, sys  # noqa: E401\n" + PATCH + "  # جذر المشروع = مجلد الأب لمجلد tools")
        s = '\n'.join(lines)
    if s != o:
        open(p, 'w', encoding='utf-8').write(s); n += 1
print(f'تم ترقيع {n} ملفًا في {APP}')
PY
python3 -m compileall -q tools >/dev/null && echo "✅ الصياغة سليمة — الآن: python3 tools/gen_videos.py --all --jobs 2 --force"
