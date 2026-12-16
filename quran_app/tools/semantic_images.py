#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تصنيف موضوعي لكل آية من التفسير الميسّر + استبدال الصور غير الملائمة.

يعمل بالعربية (تجذيع خفيف + قاموس موضوعات + ترجيح tf-idf)، سريع بالكامل offline.
المرحلة 1: --plan  → يكتب tools/plan_review.json (الآية، الموضوع الحالي، الموضوع المقترح)
المرحلة 2: --apply → يستبدل الصور التي تغيّر موضوعها بصور من مجمع نظيف للموضوع الجديد
"""
import os, sys, json, re, glob, hashlib, argparse, collections
from noor_paths import ROOT as NOOR_ROOT  # جذر المشروع تلقائيًا (NOOR_ROOT)
APP = NOOR_ROOT
T = os.path.join(APP, 'tools')

# ---------- تجذيع عربي مبسّط ----------
def norm(t):
    t = re.sub(r'[\u064B-\u0652\u0670\u06D6-\u06ED\u0640\uFEFF]', '', t or '')
    t = re.sub('[أإآٱ]', 'ا', t).replace('ى', 'ي').replace('ؤ', 'و').replace('ئ', 'ي').replace('ة', 'ه')
    t = re.sub('[^ء-ي ]', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()

# ---------- موضوعات ----------
# كل موضوع: (وزن، [كلمات مفتاحية])
THEMES = {
 'sea':        (1.0, ['بحر','امواج','موج','سفينه','سفن','غرق','ماء','مياه','يم','نهر','انهار','عين','لجّي']),
 'desert':     (1.0, ['صحراء','رمل','رمال','كثبان','قفر','باديه','ارض جرداء']),
 'mountains':  (1.0, ['جبل','جبال','رواسي','اوتاد','صخر','صخور','حجاره','طور']),
 'sky':        (1.0, ['سماء','سماوات','نجم','نجوم','كوكب','كواكب','مجره','فلك','بروج','شمس','قمر']),
 'night':      (1.0, ['ليل','ظلام','ظلمات','سكون الليل','نجم الليل','سوي']),
 'rain':       (1.0, ['مطر','غيث','سحاب','سحابه','برق','رعد','صواعق','امطار','وابل','مزن']),
 'garden':     (1.0, ['جنّه','جنات','بستان','حدائق','نخيل','اعناب','ثمر','زروع','اشجار','شجر','ظلال']),
 'fire':       (1.0, ['نار','جهنم','لظى','سعير','حريق','وقود','لهب','عذاب النار','سقر','حطم']),
 'animal':     (1.0, ['انعام','ابل','بعير','خيل','بقر','غنم','دابه','طير','طيور','ذبابه','بعوضه','نحل','نمل','هدهد','حصان','كلب','ذيب','ساس']),
 'cave':       (1.0, ['كهف','غيران','غار','جبل الكهف']),
 'ruins':      (1.0, ['قريه','قري','دمرنا','اهلكنا','خراب','ديار','مساكن','عاد','ثمود','ايكه','اصحاب الرس']),
 'city':       (1.0, ['مدينه','قريه','باب','سور','مسجد','بيت','دور','قصور','مدائن','سوق']),
 'book':       (1.0, ['كتاب','كتب','صحف','قرطاس','الواح','توراه','انجيل','زبر','ايات','سوره']),
 'light':      (1.0, ['نور','ضياء','مصباح','هدايه','صراط','برهان']),
 'worship':    (1.0, ['صلاه','مسجد','سجود','ركوع','قبله','دعاء','عباده','طواف','مناسك','حج','صيام','زكاه']),
 'balance':    (1.0, ['ميزان','وزن','عدل','قسط','حساب','مثقال','كيال']),
 'field':      (0.9, ['زرع','حرث','ارض','ارضين','بذر','ثمرات','نبات','شجر','زراعه']),
 'earth':      (0.8, ['ارض','الارض','بسيط','سهول','وهاد','فجاج','سبل','مددنا']),
 'people':     (1.0, ['ناس','قوم','مؤمنين','كافرين','منافقين','يهود','نصاري','امه','بشر','انسان','والدين','اولاد','نساء']),
 'war':        (1.0, ['قتال','جهاد','حرب','سلاح','سيوف','خيل','غزوه','بدر','احد','خندق','فتح']),
 'signs':      (0.7, ['ايه','ايات','عبره','عجيب','معجزه','قدره','خلق','يخلق']),
}

PREF = ('وال', 'بال', 'كال', 'فال', 'لل', 'ال', 'و', 'ف', 'ب', 'ك', 'ل', 'س')


def stems(word):
    """شكلات الكلمة: كما هي + بلا (ال) + بلا حرف جر/عطف بادئ."""
    out = {word}
    for p in PREF:
        if word.startswith(p) and len(word) > len(p) + 1:
            out.add(word[len(p):])
    return out


def theme_scores(text):
    n = norm(text)
    words = n.split()
    bag = collections.Counter()
    for w in words:
        for st in stems(w):
            bag[st] += 1
    sc = collections.Counter()
    for th, (w, kws) in THEMES.items():
        for k in kws:
            kn = norm(k)
            if len(kn) < 3:
                continue          # نتجاهل الكلمات القصيرة جدًا (مثل «يم») لمنع التطابق العرضي
            hit = sum(cnt for st, cnt in bag.items() if st == kn)
            if hit:
                sc[th] += w * (1 + min(hit, 4) * 0.4)
    return sc

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plan', action='store_true')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    tafs = json.load(open(os.path.join(T, 'tafsir_all.json'), encoding='utf-8'))
    cred = json.load(open(os.path.join(APP, 'assets', 'credits.json'), encoding='utf-8'))
    data = json.loads(open(os.path.join(APP, 'js', 'data.js'), encoding='utf-8')
                      .read().split('window.QURAN_DATA = ', 1)[1].rstrip().rstrip(';'))
    plan = []
    for s in data:
        if not s.get('img'): continue
        for ay in s['ayahs']:
            cur = (cred.get(f"{s['img']}/{ay['i']}", {}) or {}).get('theme', '')
            txt = (tafs.get(str(s['n']), {}) or {}).get(str(ay['i']), '')
            sc = theme_scores(txt)
            if not sc:
                continue
            best, val = sc.most_common(1)[0]
            if best != cur and val >= 1.0:
                plan.append({'n': s['n'], 'i': ay['i'], 'cur': cur, 'new': best, 'score': round(val, 2)})
    print('needs theme change:', len(plan))
    c = collections.Counter(p['new'] for p in plan)
    print('by new theme:', c.most_common(12))
    json.dump(plan, open(os.path.join(T, 'plan_review.json'), 'w'), ensure_ascii=False, indent=1)
    for p in plan[:10]:
        print(p)

if __name__ == '__main__':
    main()
