from pathlib import Path
from lxml import html
from playwright.async_api import async_playwright
import json,sys,asyncio,concurrent.futures
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent;stage=sys.argv[1] if len(sys.argv)>1 else 'prepared'
sys.path.insert(0,str(ROOT/'scripts'));import check_saved_links as links
links.LEGACY=True
files={a:R/(a+'-'+stage+'.html') for a in ['owner','investor']};entries=set()
for key,path in files.items():
 t=html.fromstring(path.read_text());assert len(t.xpath('//td[contains(@class,"layout-col")]'))==2 and len(t.xpath('//table[contains(@class,"compare-stack")]'))==3
 for a in t.xpath('//a[@href]'):
  url=a.get('href');assert 'rutherford' not in url.lower() and 'hamilton' not in url.lower();entries.add(('exempt' if 'unsubscribe' in a.text_content().lower() else 'href',url))
 entries.update(('image',u) for u in t.xpath('//img/@src'))
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:results=list(ex.map(links.check_one,sorted(entries)))
proof={'stage':stage,'unique_urls':len(results),'passed':all(x.get('passed',x.get('status')=='native_merge_destination') for x in results),'results':results};(R/(stage+'-link-checks.json')).write_text(json.dumps(proof,indent=2)+'\n');print({'urls':len(results),'passed':proof['passed'],'failed':[x for x in results if x.get('passed') is False]},flush=True)
async def qa():
 out=[]
 async with async_playwright() as p:
  b=await p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
  for key,path in files.items():
   for width in [800,375,320,414]:
    page=await b.new_page(viewport={'width':width,'height':1000});await page.set_content(path.read_text(),wait_until='networkidle');await page.screenshot(path=str(R/(key+'-'+stage+'-'+str(width)+'.png')),full_page=True)
    row=await page.evaluate('''()=>({width:innerWidth,scroll:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src),layouts:[...document.querySelectorAll('.layout-col')].map(n=>n.getBoundingClientRect().width),photos:[...document.querySelectorAll('.compare-image')].map(n=>({width:n.getBoundingClientRect().width,bottom:n.getBoundingClientRect().bottom,copy:n.closest('tr').querySelector('.compare-copy a').getBoundingClientRect().top}))})''')
    assert row['scroll']<=width and not row['broken'],row
    if width<621:assert all(w>=width-60 for w in row['layouts']) and all(x['width']>=width-60 and x['copy']>x['bottom']+10 for x in row['photos']),row
    row.update(audience=key,screenshot=key+'-'+stage+'-'+str(width)+'.png');out.append(row);await page.close()
  await b.close()
 (R/(stage+'-render-checks.json')).write_text(json.dumps(out,indent=2)+'\n');print({'renders':len(out),'no_overflow_or_broken_images':True,'mobile_stacked_photos':True},flush=True)
asyncio.run(qa())

