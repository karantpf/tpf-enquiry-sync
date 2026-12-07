import asyncio,json,re,sys,concurrent.futures,subprocess,tempfile
from pathlib import Path
from lxml import html
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'));import check_saved_links
RUN=Path(__file__).parent
async def main(stage):
 source=RUN/(stage+'.html');tree=html.fromstring(source.read_text());check_saved_links.LEGACY=True
 entries=[('exempt' if 'Unsubscribe' in a.get('href') else 'href',a.get('href')) for a in tree.xpath('//a[@href]')]+[('image',u) for u in tree.xpath('//img/@src')]
 def check(entry):
  kind,url=entry
  if kind=='href' and '.pdf?' in url:
   safe=url.replace('${!Contacts.id}','TPF_LINK_CHECK')
   with tempfile.TemporaryDirectory() as tmp:
    out=Path(tmp)/'pdf';p=subprocess.run(['curl','-sSL','--max-time','35','--output',str(out),'--write-out','%{json}',safe],capture_output=True);m=json.loads(p.stdout)
    return {'kind':kind,'url':url,'status':m['http_code'],'final_url':m['url_effective'],'passed':p.returncode==0 and m['http_code']==200 and m['url_effective']==safe and out.read_bytes().startswith(b'%PDF')}
  return check_saved_links.check_one(entry)
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:links=list(pool.map(check,entries))
 (RUN/(stage+'-links.json')).write_text(json.dumps(links,indent=2)+'\n');print('link failures',json.dumps([x for x in links if x.get('passed') is False]),flush=True)
 renders=[]
 async with async_playwright() as p:
  browser=await p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox']);context=await browser.new_context(java_script_enabled=False)
  async def guard(route):
   url=route.request.url
   if '${' in url or '%24%7B' in url.upper() or re.search(r'unsubscribe|opt[-_]?out',url,re.I):await route.abort()
   else:await route.continue_()
  await context.route('**/*',guard);page=await context.new_page()
  for width in [800,375,320,414]:
   await page.set_viewport_size({'width':width,'height':1000});await page.set_content(source.read_text().replace('${!Contacts.id}','TPF_LINK_CHECK'),wait_until='load',timeout=60000)
   await page.screenshot(path=str(RUN/(stage+'-'+str(width)+'.png')),full_page=True)
   v=await page.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src)})');renders.append(v)
  await browser.close()
 result={'stage':stage,'links_passed':all(v.get('passed',v.get('status')=='native_merge_destination') for v in links),'renders':renders,'renders_passed':all(v['scroll']<=v['width'] and not v['broken'] for v in renders)}
 (RUN/(stage+'-qa.json')).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
asyncio.run(main(sys.argv[1]))
