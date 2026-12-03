"""Render prepared or saved generic additions; no sends or shared browser control."""
import asyncio,json,sys
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1];RUN=ROOT/'runs/generic-additions-2026-12-04'
async def main(stage):
 results=[];out=RUN/'qa'/stage;out.mkdir(parents=True,exist_ok=True)
 async with async_playwright() as p:
  browser=await p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=await browser.new_page()
  for m in json.loads((RUN/'manifest.json').read_text()):
   file=RUN/stage/f'{m["key"]}.html'
   for width in [800,375,320,414]:
    await page.set_viewport_size({'width':width,'height':1000});await page.set_content(file.read_text(),wait_until='load');await page.evaluate('Promise.all([...document.images].map(i=>i.decode().catch(()=>{})))');img=out/f'{m["key"]}-{width}.png';await page.screenshot(path=str(img),full_page=True)
    r=await page.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth,shell:document.querySelector(".email-shell").getBoundingClientRect().width,broken:[...document.images].filter(i=>!i.complete||i.naturalWidth===0).map(i=>i.src),layouts:document.querySelectorAll(".layout-col").length,comparisonRows:document.querySelectorAll(".compare-copy").length,headerPrice:document.querySelector("h1 + p span").textContent,images:[...document.images].map(i=>({url:i.src,width:i.naturalWidth})),layoutRects:[...document.querySelectorAll(".layout-col")].map(i=>({x:i.getBoundingClientRect().x,y:i.getBoundingClientRect().y,width:i.getBoundingClientRect().width})),arrows:[...document.querySelectorAll(".compare-copy>a>span")].map(i=>({text:i.textContent,width:i.getBoundingClientRect().width})),introBold:document.querySelector(".email-shell").rows[2].querySelectorAll("strong").length})')
    assert r['scroll']<=width and not r['broken'] and r['layouts']==len(m['layouts']) and r['comparisonRows']==len(m['comparisons']) and r['introBold']==1,r
    r.update(key=m['key'],screenshot=str(img.relative_to(ROOT)),passed=True);results.append(r)
   print(json.dumps({'key':m['key'],'stage':stage,'widths':[800,375,320,414],'passed':True}),flush=True)
  await browser.close()
 (out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':asyncio.run(main(sys.argv[1]))
