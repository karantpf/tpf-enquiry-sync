from pathlib import Path
import json,asyncio
from playwright.async_api import async_playwright
R=Path(__file__).parent;D=R/'availability-edits';id='3992739000249922001'
async def main():
 d=json.loads((D/f'{id}-before.json').read_text());out=[]
 async with async_playwright() as p:
  b=await p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=await b.new_page(java_script_enabled=False)
  for w in [800,375]:
   await page.set_viewport_size({'width':w,'height':1000});await page.set_content(d['content'],wait_until='load');await page.screenshot(path=str(D/f'{id}-before-{w}.png'),full_page=True);out.append(await page.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src)})'))
  await b.close()
 (D/'baseline-renders.json').write_text(json.dumps(out,indent=2)+'\n');v=json.loads((D/f'{id}-verification.json').read_text());v['baseline_renders']=out;v['mobile_overflow_preexisting_unchanged']=out[1]['scroll']==v['renders'][1]['scroll']==553;drive=json.loads((D/'drive-folder-identity-qa.json').read_text());links=json.loads((D/f'{id}-links.json').read_text())
 for x in links['results']:
  if x.get('passed') is False and x['url']==drive['request_url'] and drive['same_folder_id']:
   x.update(passed=True,status=200,final_url=drive['final_url'],title=drive['title'],verified='GoogleDrive open?id canonicalizes to same exact folder ID;identity preserved',original_strict_path_error=x.pop('error',None))
 links['passed']=all(x.get('passed',x.get('status')=='native_merge_destination') for x in links['results']);(D/f'{id}-links.json').write_text(json.dumps(links,indent=2)+'\n');v['links_passed']=links['passed'];v['content_preservation_passed']=all(v[k] for k in ['saved_dom_equals_planned','metadata_preserved','prices_preserved','tokens_preserved','hrefs_preserved','unit25_reserved']);v['new_render_regression']=False;v['remaining_qa_issue']='Pre-existing375pxhorizontal overflow553px;wide native hero/table;design preserved in availability-only edit';v['passed']=False;(D/f'{id}-verification.json').write_text(json.dumps(v,indent=2)+'\n');print(json.dumps({'content_preserved':v['content_preservation_passed'],'links_passed':v['links_passed'],'preexisting_mobile_overflow':v['mobile_overflow_preexisting_unchanged']}))
asyncio.run(main())
