import asyncio,json,sys
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1];RUN=ROOT/'runs/generic-approved-rollout'
async def main(stage):
 results=[]
 async with async_playwright() as p:
  b=await p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=await b.new_page()
  for m in json.loads((RUN/'manifest.json').read_text()):
   for width in [800,375,320,414]:
    await page.set_viewport_size({'width':width,'height':1000});await page.set_content((RUN/f'{m["id"]}-{stage}.html').read_text(),wait_until='load');await page.evaluate('Promise.all([...document.images].map(i=>i.decode().catch(()=>{})))');out=RUN/'qa'/stage;out.mkdir(parents=True,exist_ok=True);await page.screenshot(path=str(out/f'{m["id"]}-{width}.png'),full_page=True)
    r=await page.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src),cards:[...document.querySelectorAll(".property-card")].map(x=>({width:x.getBoundingClientRect().width,height:x.getBoundingClientRect().height})),buttons:document.querySelectorAll(".home-button").length})');assert r['scroll']<=width and not r['broken'] and len(r['cards'])==3 and r['buttons']==3,r
    r.update(id=m['id']);results.append(r)
   print(json.dumps({'id':m['id'],'stage':stage,'renders':'passed'}),flush=True)
  await b.close()
 (RUN/f'qa/{stage}/results.json').write_text(json.dumps(results,indent=2)+'\n')
asyncio.run(main(sys.argv[1]))
