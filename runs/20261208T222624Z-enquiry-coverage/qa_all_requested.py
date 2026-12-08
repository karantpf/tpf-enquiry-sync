from pathlib import Path
from playwright.async_api import async_playwright
from lxml import html
import sys,json,concurrent.futures,asyncio
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent
sys.path.insert(0,str(ROOT/'scripts'));import check_saved_links as links
links.LEGACY=True
files={'rutherford-owner':R/'rutherford-owner-enquiry-saved.html','eversley-owner':R/'current-targets/3992739000252749042.html','eversley-investor':R/'current-targets/3992739000252299182.html','rutherford-investor':R/'current-targets/3992739000245432759.html'}
entries=set()
for name,path in files.items():
 t=html.fromstring(path.read_text())
 for a in t.xpath('//a[@href]'):
  entries.add(('exempt' if 'unsubscribe' in a.text_content().lower() else 'href',a.get('href')))
 for src in t.xpath('//img/@src'):entries.add(('image',src))
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:checks=list(ex.map(links.check_one,sorted(entries)))
result={'unique_urls':len(checks),'passed':all(x.get('passed',x.get('status')=='native_merge_destination') for x in checks),'results':checks};(R/'all-requested-link-checks.json').write_text(json.dumps(result,indent=2)+'\n');print({'urls':len(checks),'passed':result['passed'],'failed':[x for x in checks if x.get('passed') is False]},flush=True)
async def qa():
 results=[]
 async with async_playwright() as p:
  b=await p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
  for name,path in files.items():
   for width in [800,375]:
    page=await b.new_page(viewport={'width':width,'height':900});await page.set_content(path.read_text(),wait_until='networkidle');await page.screenshot(path=str(R/(name+'-verified-'+str(width)+'.png')),full_page=True)
    d=await page.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src)})');d.update(template=name,screenshot=name+'-verified-'+str(width)+'.png');assert d['width']>=d['scroll'] and not d['broken'],d;results.append(d);await page.close()
  await b.close()
 (R/'all-requested-render-checks.json').write_text(json.dumps(results,indent=2)+'\n');print({'renders':len(results),'all_passed':True},flush=True)
asyncio.run(qa())

