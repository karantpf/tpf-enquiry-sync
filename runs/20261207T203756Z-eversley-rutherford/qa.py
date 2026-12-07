from pathlib import Path
import asyncio,json,sys
from playwright.async_api import async_playwright
R=Path(__file__).parent
async def main(stage,keys):
 results=[]
 async with async_playwright() as p:
  b=await p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox']);ctx=await b.new_context(java_script_enabled=False);page=await ctx.new_page()
  for key in keys:
   content=(R/(key+'-'+stage+'.html')).read_text().replace('${!Contacts.id}','TPF_LINK_CHECK')
   for width in ([800,375,320,414] if key=='eversley-owner' else [800,375]):
    await page.set_viewport_size({'width':width,'height':1000});await page.set_content(content,wait_until='load',timeout=60000);file=R/(key+'-'+stage+'-'+str(width)+'.png');await page.screenshot(path=str(file),full_page=True)
    row=await page.evaluate('''({width:innerWidth,scroll:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src),comparisons:[...document.querySelectorAll('.compare-image')].map(i=>({width:i.getBoundingClientRect().width,bottom:i.getBoundingClientRect().bottom,copy:i.closest('tr').querySelector('.compare-copy a').getBoundingClientRect().top})),layouts:[...document.querySelectorAll('.layout-col')].map(i=>i.getBoundingClientRect().width)})''');row.update(template=key,screenshot=file.name);assert row['scroll']<=width and not row['broken'],row
    if width<=414:assert all(i['width']>=width-60 and i['copy']>=i['bottom']+10 for i in row['comparisons']) and all(w>=width-60 for w in row['layouts']),row
    results.append(row)
  await b.close()
 (R/('qa-'+stage+'.json')).write_text(json.dumps(results,indent=2)+'\n');print(json.dumps({'templates':len(keys),'screenshots':len(results),'no_overflow_or_broken_images':True,'mobile_photos_full_width_stacked':True}))
asyncio.run(main(sys.argv[1],sys.argv[2:]))
