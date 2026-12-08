from pathlib import Path
import asyncio,json
from playwright.async_api import async_playwright
R=Path(__file__).parent
async def main():
 results=[]
 async with async_playwright() as p:
  b=await p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
  for width in [800,375,320,414]:
   page=await b.new_page(viewport={'width':width,'height':900})
   await page.set_content((R/'rutherford-owner-enquiry-prepared.html').read_text(),wait_until='networkidle')
   await page.screenshot(path=str(R/f'prepared-{width}.png'),full_page=True)
   loc=page.get_by_text('Choose your layout',exact=True)
   await loc.screenshot(path=str(R/f'layouts-heading-{width}.png'))
   result=await page.evaluate("""()=>({width:innerWidth,scroll:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src)})""")
   result['caption_visible']=await loc.is_visible();assert result['scroll']<=width and not result['broken'] and result['caption_visible'],result
   results.append(result);await page.close()
  await b.close()
 (R/'render-verification.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps({'renders':len(results),'passed':True}))
asyncio.run(main())
