"""Render pilot/reference HTML without sending. Saved-source screenshots are deliverables."""
import asyncio,json,sys
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'runs/hobson-reference-review-2026-12-03'
async def main(stage):
 path=ROOT/'deliverables'/('hobson-neutral-prepared.html' if stage=='prepared' else 'hobson-neutral.html')
 output=RUN/'qa'/stage;output.mkdir(parents=True,exist_ok=True);results=[]
 async with async_playwright() as p:
  browser=await p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  page=await browser.new_page()
  for width in [800,375]:
   await page.set_viewport_size({'width':width,'height':1000})
   await page.set_content(path.read_text(),wait_until='load')
   image=ROOT/'deliverables'/f'hobson-neutral-{width}.png' if stage=='saved' else output/f'hobson-neutral-{width}.png'
   await page.screenshot(path=str(image),full_page=True)
   check=await page.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth,shell:document.querySelector(".email-shell").getBoundingClientRect().width,broken:[...document.images].filter(i=>!i.complete||i.naturalWidth===0).map(i=>i.src),images:[...document.images].map(i=>({url:i.src,naturalWidth:i.naturalWidth})),layouts:document.querySelectorAll("[data-layout]").length,comparisonRows:document.querySelectorAll("[data-sync-comparison]").length,buttons:[...document.querySelectorAll("a.button")].map(a=>({text:a.textContent,width:a.getBoundingClientRect().width})),headerPrice:document.querySelector("[data-sync-price=header]").textContent})')
   assert check['scroll']<=width,check
   assert not check['broken'],check
   assert check['layouts']==1 and check['comparisonRows']==3
   results.append(check)
  await browser.close()
 (output/'results.json').write_text(json.dumps(results,indent=2)+'\n')
 print(json.dumps({'stage':stage,'widths':[r['width'] for r in results],'overflow':False,'broken_images':False,'header_price':results[0]['headerPrice'],'layouts':1,'comparisons':3}))
if __name__=='__main__':asyncio.run(main(sys.argv[1]))
