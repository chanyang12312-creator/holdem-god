import asyncio, time
from leavetest import setup, leave, playtick
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b,A,B,errs = await setup(p)
        await leave(B); t0=time.time()
        while time.time()-t0 < 40:
            await playtick(A); await A.wait_for_timeout(400)
            st = await A.evaluate("(()=>{const H=__OL()._H; return {out:H.st.seats[3].out, stack:H.st.seats[3].stack, hand:H.st.handNo, pause:!!H.pause, hA:H.gAwaySince, req:H.req&&H.req.away}})()")
            if st['out']: break
        print('방장 내부', st, round(time.time()-t0))
        await B.wait_for_timeout(2000)
        gv = await B.evaluate("(()=>{const G=__OL()._G; const v=G.view&&JSON.parse(JSON.stringify(G.view)); return v?{out:v.seats[3].out, stack:v.seats[3].stack, hand:v.handNo}:null})()")
        print('친구 view(나가 있는 동안)', gv)
        await B.click('[data-a=olback]'); await B.wait_for_timeout(2000)
        print('친구 화면', (await B.locator('.sheet').inner_text())[:90].replace('\n',' '))
        print('errors', errs[:3]); await b.close()
asyncio.run(main())
