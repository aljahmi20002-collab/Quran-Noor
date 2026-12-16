import asyncio, json, os
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        pg=await b.new_page(viewport={'width':1500,'height':950})
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://127.0.0.1:8080/index.html', wait_until='networkidle'); await pg.wait_for_timeout(1200)
        await pg.evaluate("goSurah(1,'video')"); await pg.wait_for_timeout(1500)
        print('pill:', await pg.evaluate("document.getElementById('syncConf').textContent"), await pg.evaluate("document.getElementById('syncPill').title"))
        # اختبار تزامن وضع الفيديو: الانتقال إلى لحظات مختلفة وقراءة الآية المعروضة
        tests=[2.0, 9.5, 14.6, 20.0, 27.0, 38.0, 50.0]
        for t in tests:
            await pg.evaluate(f"el.video.currentTime={t}; el.video.dispatchEvent(new Event('timeupdate'))")
            await pg.wait_for_timeout(200)
            shown=await pg.evaluate("[document.getElementById('vnAyah').textContent, document.getElementById('vnText').textContent.slice(0,40)]")
            print(f"t={t:>5} → المعروض: {shown}")
        # اختبار وضع القراءة الصوتي
        await pg.evaluate("goSurah(112,'read')"); await pg.wait_for_timeout(800)
        for t in (1,5,11,14,18):
            await pg.evaluate(f"audio.src='assets/audio/112.mp3'; audio.currentTime={t}; audio.dispatchEvent(new Event('timeupdate'))")
            await pg.wait_for_timeout(250)
            idx=await pg.evaluate("S.aIndex")
            hl=await pg.evaluate("document.querySelector('.a-marker.on')?.dataset.a")
            print(f"audio t={t:>3} → الآية المبرزة: {hl} (index {idx})")
        print('errors', errs or 'none')
        await b.close()
asyncio.run(main())
