import asyncio, re, time
from playwright.async_api import async_playwright
URL='http://localhost:8765/index.html'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={'width':390,'height':800})
        await ctx.add_init_script(path='/home/claude/sim/mock.js')
        await ctx.route('**/*', lambda r: r.continue_() if 'localhost' in r.request.url else r.abort())
        A = await ctx.new_page(); B = await ctx.new_page(); errs=[]
        for pg,nm in ((A,'방장'),(B,'친구')): pg.on('pageerror', lambda e, nm=nm: errs.append(nm+': '+str(e)))
        await A.goto(URL); await B.goto(URL); await A.wait_for_timeout(500)
        await A.click('[data-a=online]'); await A.click('[data-oa=create]'); await A.wait_for_timeout(800)
        code = (await A.locator('.hero p').inner_text()).strip()
        await B.click('[data-a=online]'); await B.fill('#ocode', code); await B.click('[data-oa=join]'); await B.wait_for_timeout(800)
        await A.click('[data-oa=ready]'); await B.click('[data-oa=ready]'); await A.wait_for_timeout(1500)
        seen_host_wait=False
        rb = {'방장':0,'친구':0}; log=[]; t0=time.time(); ended=False
        while time.time()-t0 < 900:
            for pg,nm in ((A,'방장'),(B,'친구')):
                try:
                    waitmsg = await pg.locator('text=안 하면 게임이 끝나요').count()
                    if nm=='친구' and waitmsg and await pg.locator('[data-oa=rebuy]').count():
                        stk_before = 0
                        txt = await pg.locator('[data-oa=rebuy]').inner_text(); await pg.click('[data-oa=rebuy]'); rb[nm]+=1; log.append((round(time.time()-t0),nm,'끝나기 직전 리바인',txt))
                        continue
                    if await pg.locator('[data-oa=raise]:not([disabled])').count():
                        await pg.click('[data-oa=raise]'); await pg.wait_for_timeout(50)
                        if await pg.locator('[data-oto]').count(): await pg.click('[data-oto]')
                        if await pg.locator('[data-oa=rconfirm]').count(): await pg.click('[data-oa=rconfirm]')
                    elif await pg.locator('[data-oa=call]').count(): await pg.click('[data-oa=call]')
                except Exception as e: pass
            if 'WIN' in await A.locator('.hero h1').all_inner_texts() or any(re.match(r'\d등',x) for x in await A.locator('.hero h1').all_inner_texts()):
                ended=True; break
            if await A.locator('text=안 하면 게임이 끝나요').count(): seen_host_wait=True
            await A.wait_for_timeout(250)
        print('방장 화면에 기다림 문구 본 적', seen_host_wait); print('끝남',ended,'걸린 초',round(time.time()-t0),'리바인',rb)
        for l in log: print(l)
        if ended:
            await B.wait_for_timeout(1500)
            print('방장 결과:', (await A.locator('.setup').inner_text()).replace('\n',' | '))
            print('친구 결과:', (await B.locator('.setup').inner_text()).replace('\n',' | '))
        print('errors', errs[:5])
        await b.close()
asyncio.run(main())
