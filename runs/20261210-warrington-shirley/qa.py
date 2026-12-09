import sys,json,asyncio,concurrent.futures,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
import check_saved_links as links
from lxml import html
from playwright.async_api import async_playwright
R=Path(__file__).resolve().parent
async def main(stage):
 files=sorted((R/stage).glob('*.html'));entries=set();per={}
 for f in files:
  t=html.fromstring(f.read_text());e=[('exempt' if 'unsubscribe' in a.text_content().lower() else 'href',a.get('href')) for a in t.xpath('//a[@href]')]+[('image',s) for s in t.xpath('//img/@src')];per[f.stem]=e;entries.update(e)
 links.LEGACY=True
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:results=list(ex.map(links.check_one,sorted(entries)))
 lookup={(x['kind'],x['url']):x for x in results};report=[]
 async with async_playwright() as p:
  b=await p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox']);ctx=await b.new_context(java_script_enabled=False);page=await ctx.new_page()
  for f in files:
   renders=[]
   for w in [800,375]:
    await page.set_viewport_size({'width':w,'height':1000});s=re.sub(r'\$\{!?Contacts\.(?:id|Contact Id)\}','TPF_LINK_CHECK',f.read_text());await page.set_content(s,wait_until='load');await page.screenshot(path=str(R/f'{stage}-{f.stem}-{w}.png'),full_page=True)
    v=await page.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src),shirley:[...document.querySelectorAll("img")].filter(i=>i.alt.includes("25 Shirley")).map(i=>({width:i.getBoundingClientRect().width,height:i.getBoundingClientRect().height}))})');v['passed']=v['scroll']<=w and not v['broken'] and len(v['shirley'])==1 and (w!=375 or v['shirley'][0]['width']>200);renders.append(v)
   rs=[lookup[e] for e in per[f.stem]];report.append({'id':f.stem,'links_passed':all(x.get('passed',x.get('status')=='native_merge_destination') for x in rs),'renders':renders,'results':rs});print(json.dumps({k:report[-1][k] for k in ['id','links_passed','renders']}),flush=True)
  await b.close()
 (R/f'{stage}-qa.json').write_text(json.dumps(report,indent=2)+'\n');assert all(x['links_passed'] and all(y['passed'] for y in x['renders']) for x in report),'QA failures; see report'
asyncio.run(main(sys.argv[1]))
