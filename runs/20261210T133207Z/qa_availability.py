from pathlib import Path
import sys,json,re,asyncio
from lxml import html,etree
R=Path(__file__).parent;ROOT=R.parents[1];sys.path.insert(0,str(ROOT/'scripts'));import check_saved_links as links
from playwright.async_api import async_playwright
id='3992739000249922001';D=R/'availability-edits';before=json.loads((D/f'{id}-before.json').read_text());saved=json.loads((D/f'{id}-saved.json').read_text());expected=(D/f'{id}-prepared.html').read_text();actual=saved['content'];canonical=lambda s:etree.tostring(html.fromstring(s),method='c14n')
checks={'saved_dom_equals_planned':canonical(actual)==canonical(expected),'metadata_preserved':all(saved.get(k)==before.get(k) for k in ['subject','name','folder','category','content_type','primary_module','secondary_module','attachments','inline_images']),'prices_preserved':re.findall(r'\$\d{1,3}(?:,\d{3})+',actual)==re.findall(r'\$\d{1,3}(?:,\d{3})+',before['content']),'tokens_preserved':re.findall(r'\$\{[^}]+\}',actual)==re.findall(r'\$\{[^}]+\}',before['content']),'hrefs_preserved':html.fromstring(actual).xpath('//a/@href')==html.fromstring(before['content']).xpath('//a/@href'),'unit25_reserved':html.fromstring(actual).xpath('string(//tr[td[1][normalize-space(.)="25"]]/td[last()])')=='Reserved'};assert all(checks.values()),checks
links.LEGACY=True;report=links.check_file(D/f'{id}-saved.html',D/f'{id}-links.json');checks['links_passed']=report['passed']
async def main():
 renders=[]
 async with async_playwright() as p:
  b=await p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox']);ctx=await b.new_context(java_script_enabled=False);page=await ctx.new_page()
  for w in [800,375]:
   await page.set_viewport_size({'width':w,'height':1000});await page.set_content(re.sub(r'\$\{!?Contacts\.(?:id|Contact Id)\}','TPF_LINK_CHECK',actual),wait_until='load');path=D/f'{id}-{w}.png';await page.screenshot(path=str(path),full_page=True);v=await page.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src)})');v['path']=str(path.relative_to(ROOT));v['passed']=v['scroll']<=w and not v['broken'];renders.append(v)
  await b.close()
 checks['renders']=renders;checks['passed']=all(v for k,v in checks.items() if k not in ['renders','passed']) and all(x['passed'] for x in renders);(D/f'{id}-verification.json').write_text(json.dumps(checks,indent=2)+'\n');print(json.dumps(checks));assert checks['passed']
asyncio.run(main())
