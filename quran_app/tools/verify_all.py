#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تحقق شامل: صور كل آية، تلاوة كل سورة (محلية/بثّ)، الفيديوهات، وعدم وجود أخطاء JS."""
import asyncio, json, os
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        pg = await b.new_page(viewport={'width':1500,'height':950})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('console:'+m.text) if m.type == 'error' else None)
        await pg.goto('http://127.0.0.1:8080/index.html', wait_until='networkidle')
        await pg.wait_for_timeout(1200)
        # 1) صور: عيّنة كثيفة (أول/وسط/آخر آية من كل سورة)
        img = await pg.evaluate("""(async()=>{const bad=[];let n=0;
          for(const s of QURAN_DATA){
            const picks=[1, Math.ceil(s.count/2), s.count];
            for(const a of picks){ n++;
              const ok=await fetch(`assets/images/${s.img}/${a}.jpg`,{method:'HEAD'}).then(r=>r.status===200).catch(()=>false);
              if(!ok) bad.push(`${s.n}:${a}`);}}
          return {checked:n, bad:bad.slice(0,8), nbad:bad.length};})()""")
        print('الصور:', img)
        # 2) تلاوة: طول كل ملف محلي آية-آية > 1000 بايت
        aud = await pg.evaluate("""(async()=>{const bad=[];let n=0;
          for(const s of QURAN_DATA.filter(x=>x.audioMode==='per-ayah')){
            for(const a of s.ayahs){ n++;
              const r=await fetch(`assets/audio/alafasy/${s.n}/${String(a.i).padStart(3,'0')}.mp3`,{method:'HEAD'}).catch(()=>null);
              if(!r||r.status!==200||+(r.headers.get('content-length')||0)<1000) bad.push(`${s.n}:${a.i}`);}}
          return {checked:n, nbad:bad.length, bad:bad.slice(0,8)};})()""")
        print('تلاوة العفاسي المحلية:', aud)
        # 2ب) المنشاوي: كل آية في كل السور (6236 ملفًا)
        min_ = await pg.evaluate("""(async()=>{const bad=[];let n=0,total=0;
          for(const s of QURAN_DATA){ if(!s.minshawi) continue;
            for(const a of s.ayahs){ n++;
              const r=await fetch(`assets/audio/minshawi/${s.n}/${String(a.i).padStart(3,'0')}.mp3`,{method:'HEAD'}).catch(()=>null);
              if(!r||r.status!==200||+(r.headers.get('content-length')||0)<1000) bad.push(`${s.n}:${a.i}`);
              else total+=+(r.headers.get('content-length')||0);}}
          return {checked:n, nbad:bad.length, bad:bad.slice(0,8), mb:+(total/1048576).toFixed(0)};})()""")
        print('تلاوة المنشاوي المحلية (١١٤ سورة):', min_)
        # 3) تشغيل فعلي عيّنة من كل مجموعة
        samples = [(2,'stream'), (3,'stream'), (78,'per-ayah'), (114,'per-ayah'), (36,'stream'), (96,'per-ayah')]
        for n, kind in samples:
            out = await pg.evaluate("""async(n)=>{const s=QURAN_DATA[n-1];
              const a=new Audio();
              a.src = s.audioMode==='per-ayah' ? `assets/audio/alafasy/${s.n}/001.mp3` : STREAM_BASE.alafasy.url(s.g0);
              return await new Promise(res=>{a.onloadedmetadata=()=>res(['ok',+a.duration.toFixed(1),s.audioMode]);
                a.onerror=()=>res(['error',s.audioMode]);setTimeout(()=>res(['timeout',s.audioMode]),9000);});}""", n)
            print(f'  تشغيل سورة {n} ({kind}):', out)
        # 4) الفيديوهات
        vid = await pg.evaluate("""(async()=>{const bad=[];const list=QURAN_DATA.filter(x=>x.videos);
          for(const s of list){const r=await fetch(`assets/videos/${s.n}/surah.mp4`,{method:'HEAD'}).catch(()=>null);
           if(!r||r.status!==200) bad.push(s.n);} return {n:list.length,bad};})()""")
        print('الفيديوهات:', vid)
        print('أخطاء الصفحة:', errs[:5] or 'لا شيء')
        await b.close()

asyncio.run(main())
