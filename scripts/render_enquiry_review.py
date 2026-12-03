"""Render prepared or read-back HTML at desktop/mobile. No email sends."""
import asyncio,json,sys
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1];RUN=ROOT/'runs/neutral-rollout-2026-12-03'
async def main(stage,only=None):
 manifests=json.loads((RUN/'manifest.json').read_text());results=[]
 async with async_playwright() as p:
  browser=await p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=await browser.new_page()
  for m in manifests:
   if only and m['id']!=only:continue
   id=m['id'];file=RUN/stage/f'{id}.html';out=RUN/'qa'/stage;out.mkdir(parents=True,exist_ok=True)
   for width in [800,375]:
    await page.set_viewport_size({'width':width,'height':1000});await page.set_content(file.read_text(),wait_until='load');await page.evaluate('Promise.all([...document.images].map(i=>i.decode().catch(()=>{})))')
    image=out/f'{id}-{width}.png';await page.screenshot(path=str(image),full_page=True)
    r=await page.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth,shell:document.querySelector(".email-shell").getBoundingClientRect().width,broken:[...document.images].filter(i=>!i.complete||i.naturalWidth===0).map(i=>i.src),layouts:document.querySelectorAll(".layout-col").length,comparisonRows:document.querySelectorAll("a[href*=compare-]").length/2,headerPrice:document.querySelector("h1 + p span").textContent,layoutRects:[...document.querySelectorAll(".layout-col")].map(x=>({x:x.getBoundingClientRect().x,y:x.getBoundingClientRect().y,width:x.getBoundingClientRect().width})),buttons:[...document.querySelectorAll("a.button")].map(a=>({text:a.textContent,width:a.getBoundingClientRect().width})),introBold:document.querySelector(".email-shell").rows[2].querySelectorAll("strong").length})')
    assert r['scroll']<=width and not r['broken'] and r['layouts']==len(m['layouts']) and r['comparisonRows']==3 and r['introBold']>=1,r
    r.update(id=id,screenshot=str(image.relative_to(ROOT)),passed=True);results.append(r)
   (out/f'{id}.json').write_text(json.dumps(results[-2:],indent=2)+'\n');print(json.dumps({'id':id,'stage':stage,'widths':[800,375],'passed':True}),flush=True)
  await browser.close()
if __name__=='__main__':asyncio.run(main(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else None))
