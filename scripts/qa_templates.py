import asyncio,json,sys
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1]
async def main(stage='prepared'):
 manifest=json.loads((ROOT/'prepared/manifest.json').read_text());out=[]; dest=ROOT/'qa'/stage;dest.mkdir(parents=True,exist_ok=True)
 async with async_playwright() as p:
  b=await p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for item in manifest:
   page=await b.new_page()
   source=ROOT/(item['path'] if stage=='prepared' else f"snapshots/verified/{item['id']}.html")
   if not source.exists():continue
   for width in [800,320,375,414]:
    await page.set_viewport_size({'width':width,'height':900})
    await page.set_content(source.read_text(),wait_until='load')
    await page.screenshot(path=str(dest/f"{item['id']}-{width}.png"),full_page=True)
    result=await page.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth,links:[...document.querySelectorAll("a")].filter(a=>a.href.includes("utm_content=related-")).map(a=>({text:a.textContent,href:a.getAttribute("href"),width:a.getBoundingClientRect().width})),broken:[...document.images].filter(i=>!i.complete||i.naturalWidth===0).map(i=>i.src)})')
    out.append({'id':item['id'],'viewport':width,**result})
   await page.close()
  await b.close()
 (dest/'results.json').write_text(json.dumps(out,indent=2))
 print(json.dumps({'checks':len(out),'overflow':sum(x['scroll']>x['width'] for x in out),'broken':sum(bool(x['broken']) for x in out)}))
if __name__=='__main__':asyncio.run(main(sys.argv[1] if len(sys.argv)>1 else 'prepared'))
