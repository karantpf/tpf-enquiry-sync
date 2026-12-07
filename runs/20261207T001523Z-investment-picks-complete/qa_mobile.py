import asyncio,json,sys,re
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent
async def main(stage,ids):
 results=[]
 async with async_playwright() as p:
  b=await p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox']);context=await b.new_context(java_script_enabled=False);page=await context.new_page()
  for tid in ids:
   source=R/(tid+'-'+stage+'.html');content=source.read_text().replace('${!Contacts.id}','TPF_LINK_CHECK')
   for width in [800,375]:
    await page.set_viewport_size({'width':width,'height':1000});await page.set_content(content,wait_until='load',timeout=60000);await page.screenshot(path=str(R/(tid+'-'+stage+'-'+str(width)+'.png')),full_page=True)
    d=await page.evaluate('''({width:innerWidth,scroll:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src),photos:[...document.querySelectorAll('.compare-image')].map(i=>{let a=i.getBoundingClientRect(),c=i.closest('tr').querySelector('.compare-copy').getBoundingClientRect();return{imageWidth:a.width,imageBottom:a.bottom,copyTop:i.closest('tr').querySelector('.compare-copy a').getBoundingClientRect().top,copyLeft:c.left,imageLeft:a.left}}),layouts:[...document.querySelectorAll('.layout-col')].map(i=>({width:i.getBoundingClientRect().width,card:i.querySelector('table').getBoundingClientRect().width})),generic:[...document.querySelectorAll('.home-photo')].map(i=>({width:i.getBoundingClientRect().width,frame:i.closest('td').getBoundingClientRect().width}))})''')
    d.update(id=tid,stage=stage)
    assert d['scroll']<=width and not d['broken'],d
    if width==375:
     assert all(v['width']>=width-60 and v['card']>=width-60 for v in d['layouts']),d
     assert all(v['imageWidth']>=width-60 and v['copyTop']>=v['imageBottom']+10 and abs(v['copyLeft']-v['imageLeft'])<1 for v in d['photos']),d
     assert all(v['width']>=v['frame']-2 for v in d['generic']),d
    else:assert all(175<=v['imageWidth']<=177 and v['copyLeft']>v['imageLeft']+170 for v in d['photos']),d
    results.append(d)
  await b.close()
 (R/('qa-'+stage+'-'+str(len(ids))+'.json')).write_text(json.dumps(results,indent=2)+'\n');print(json.dumps({'templates':len(ids),'screenshots':len(results),'mobile_full_width_stacked':True,'desktop_unchanged':True}))
asyncio.run(main(sys.argv[1],sys.argv[2:]))
