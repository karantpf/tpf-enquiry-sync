import asyncio,json,sys
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1];RUN=ROOT/'runs/generic-equal-weight-pilot'
async def main(stage):
 results=[]
 async with async_playwright() as p:
  b=await p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=await b.new_page()
  for width in [800,375,320,414]:
   await page.set_viewport_size({'width':width,'height':1000});await page.set_content((RUN/f'{stage}.html').read_text(),wait_until='load');await page.evaluate('Promise.all([...document.images].map(i=>i.decode().catch(()=>{})))');out=RUN/'qa'/stage;out.mkdir(parents=True,exist_ok=True);await page.screenshot(path=str(out/f'auckland-{width}.png'),full_page=True)
   r=await page.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src),cards:[...document.querySelectorAll(".property-card")].map(t=>({x:t.getBoundingClientRect().x,y:t.getBoundingClientRect().y,width:t.getBoundingClientRect().width,height:t.getBoundingClientRect().height,photoHeight:t.rows[0].cells[0].getBoundingClientRect().height})),buttons:[...document.querySelectorAll(".home-button")].map(x=>x.textContent),tokens:document.body.textContent.includes("${!Contacts.First_Name}")})')
   assert r['scroll']<=width and not r['broken'] and len(r['cards'])==4 and len(r['buttons'])==4 and r['tokens'],r
   assert max(c['width'] for c in r['cards'])-min(c['width'] for c in r['cards'])<2,r
   assert width<621 or max(c['height'] for c in r['cards'])-min(c['height'] for c in r['cards'])<2,r
   results.append(r)
  await b.close()
 (RUN/f'qa/{stage}/results.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps({'stage':stage,'widths':[800,375,320,414],'equal_cards':True,'no_overflow':True,'images_loaded':True}))
asyncio.run(main(sys.argv[1]))
