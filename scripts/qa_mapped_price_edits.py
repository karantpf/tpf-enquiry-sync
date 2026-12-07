"""Link/image checks and safe saved-body renders for actual price-only edits."""
from pathlib import Path
import asyncio,json,re,sys,os
from playwright.async_api import async_playwright
import check_saved_links
ROOT=Path(__file__).resolve().parents[1];RUN=ROOT/'runs'/os.environ.get('TPF_SYNC_RUN_ID','all-template-price-scope');DIR=RUN/'price-edits'
async def main():
 report=DIR/'qa-results.json';results=json.loads(report.read_text()) if report.exists() else []
 async with async_playwright() as p:
  b=await p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for f in sorted(DIR.glob('*-verification.json')):
   verification=json.loads(f.read_text());id=verification['id']
   if not verification['passed']:continue
   saved=json.loads((DIR/f'{id}-saved.json').read_text())
   if any(r['id']==id and r.get('modified_time')==saved['modified_time'] for r in results):continue
   results=[r for r in results if r['id']!=id];preview=DIR/f'{id}-preview.html';source=preview if preview.exists() else DIR/f'{id}-saved.html';row={'id':id,'readback_passed':True,'modified_time':saved['modified_time'],'render_source':'Zoho saved-template preview without recipient' if preview.exists() else 'saved HTML'}
   if saved['content_type']=='plain_text':row['plain_text_exact']=True;results.append(row);continue
   # Price-only verification already proves image URLs/bindings unchanged.
   # Existing approved icons/JPEG delivery/native sources need HTTP/content QA,
   # not a new Webflow-only design restriction based on the template name.
   check_saved_links.LEGACY=True
   links=await asyncio.to_thread(check_saved_links.check_file,source,DIR/f'{id}-links.json');row['links_passed']=links['passed']
   # Never execute template scripts, open action links, or resolve a real recipient.
   context=await b.new_context(java_script_enabled=False)
   async def guard(route):
    url=route.request.url
    if '${' in url or '%24%7B' in url.upper() or re.search(r'unsubscribe|opt[-_]?out',url,re.I):await route.abort()
    else:await route.continue_()
   await context.route('**/*',guard);page=await context.new_page();renders=[]
   for width in [800,375]:
    await page.set_viewport_size({'width':width,'height':1000})
    content=re.sub(r'\$\{!?Contacts\.(?:id|Contact Id)\}','TPF_LINK_CHECK',source.read_text())
    try:
     await page.set_content(content,wait_until='load',timeout=45000)
     await page.screenshot(path=str(DIR/f'{id}-{width}.png'),full_page=True)
     r=await page.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.getAttribute("src"))})');r['screenshot']=f'{id}-{width}.png';renders.append(r)
    except Exception as e:renders.append({'width':width,'error':str(e)[:300]})
   row['renders']=renders;await context.close();results.append(row);report.write_text(json.dumps(results,indent=2)+'\n')
   print(json.dumps({'id':id,'links_passed':row['links_passed'],'renders':len(renders),'render_issues':any(r.get('error') or r.get('broken') or r.get('scroll',0)>r['width'] for r in renders)}),flush=True)
  await b.close()
 (DIR/'qa-results.json').write_text(json.dumps(results,indent=2)+'\n')
asyncio.run(main())
