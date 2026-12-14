import asyncio, re, time
from playwright.async_api import async_playwright
URL='http://localhost:8765/index.html'
async def setup(p):
    b = await p.chromium.launch(); ctx = await b.new_context(viewport={'width':390,'height':800})
    await ctx.add_init_script(path='/home/claude/sim/mock2.js')
    await ctx.route('**/*', lambda r: r.continue_() if 'localhost' in r.request.url else r.abort())
    A = await ctx.new_page(); B = await ctx.new_page(); errs=[]
    for pg,nm in ((A,'방장'),(B,'친구')): pg.on('pageerror', lambda e, nm=nm: errs.append(nm+': '+str(e)))
    await A.goto(URL); await B.goto(URL); await A.wait_for_timeout(500)
    await A.click('[data-a=online]'); await A.click('[data-oa=create]'); await A.wait_for_timeout(800)
    code = (await A.locator('.hero p').inner_text()).strip()
    await B.click('[data-a=online]'); await B.fill('#ocode', code); await B.click('[data-oa=join]'); await B.wait_for_timeout(800)
    await A.click('[data-oa=ready]'); await B.click('[data-oa=ready]'); await A.wait_for_timeout(1500)
    return b,A,B,errs
async def playtick(pg):
    try:
        if await pg.locator('[data-oa=call]').count(): await pg.click('[data-oa=call]', timeout=1000)
    except Exception: pass
async def leave(pg):
    await pg.click('[data-oa=leaveask]'); await pg.wait_for_timeout(200); await pg.click('[data-oa=leaveyes]'); await pg.wait_for_timeout(300)
async def main():
    async with async_playwright() as p:
        # A) 친구 나갔다 4초 뒤 돌아옴
        b,A,B,errs = await setup(p)
        await leave(B); await A.wait_for_timeout(2500)
        note = await A.locator('text=친구가 나가 있어서 멈췄어요').count()
        home = await B.locator('[data-a=olback]').count()
        await B.click('[data-a=olback]'); await A.wait_for_timeout(1500)
        note2 = await A.locator('text=친구가 나가 있어서 멈췄어요').count()
        print('A 친구 잠깐 나감: 방장 화면 멈춤 문구', note, '친구 시작화면 돌아가기 버튼', home, '돌아온 뒤 멈춤 문구', note2)
        # B) 친구 나가서 안 돌아옴 → 탈락
        await leave(B); t0=time.time(); out=False
        while time.time()-t0 < 60:
            await playtick(A); await A.wait_for_timeout(400)
            txt = await A.locator('.app').inner_text()
            if re.search(r'친구\s*\n?\s*탈락', txt) or '친구' in txt and '탈락' in txt and await A.locator('.mseat.dim', has_text='친구').count():
                out=True; break
        await B.click('[data-a=olback]'); await B.wait_for_timeout(1500)
        bt = await B.locator('.app').inner_text()
        bt2=await B.locator('.sheet').inner_text() if await B.locator('.sheet').count() else 'no sheet'; print('친구 화면',bt2[:80].replace(chr(10),' ')); print('B 친구 안 돌아옴: 방장 화면에서 친구 탈락', out, round(time.time()-t0), '초 | 친구 복귀 화면에 탈락', '탈락' in bt, '| 리바인 버튼', await B.locator('[data-oa=rebuy]').count())
        print('errors', errs[:4]); await b.close()
        # C) 방장 나가서 안 돌아옴 → 방장 탈락, 친구는 계속
        b,A,B,errs = await setup(p)
        await leave(A); await B.wait_for_timeout(2000)
        gnote = await B.locator('text=방장이 나가 있어서 멈췄어요').count()
        t0=time.time(); hands0=None; ok=False
        while time.time()-t0 < 70:
            await playtick(B); await B.wait_for_timeout(400)
            m = re.search(r'(\d+)번째 핸드', await B.locator('.top').inner_text())
            if m:
                if hands0 is None: hands0=int(m.group(1))
                if await B.locator('.mseat', has_text='방장').filter(has_text='탈락').count() or await B.locator('.mseat.dim', has_text='방장').count():
                    if int(m.group(1))>hands0: ok=True; break
        print('C 방장 안 돌아옴: 친구 화면 멈춤 문구', gnote, '| 방장 탈락 후 게임 계속 진행', ok, round(time.time()-t0),'초')
        await A.click('[data-a=olback]'); await A.wait_for_timeout(800)
        print('방장 복귀 화면:', (await A.locator('.sheet').inner_text())[:60].replace('\n',' '))
        print('errors', errs[:4]); await b.close()
if __name__=="__main__": asyncio.run(main())
