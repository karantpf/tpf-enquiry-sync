from pathlib import Path
from playwright.async_api import async_playwright
import asyncio,json,re,datetime
R=Path(__file__).parent;rows=json.loads((R/'published-map-audit.json').read_text());targets=[r for r in rows if r['state']=='runtime_check_pending']
async def main():
 previous=json.loads((R/'map-runtime-verification.json').read_text()) if (R/'map-runtime-verification.json').exists() else [];results=[r for r in previous if r.get('passed')];done={r['row'] for r in results};sem=asyncio.Semaphore(2)
 async with async_playwright() as p:
  browser=await p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  async def check(row):
   async with sem:
    out={k:row[k] for k in ['row','address','city','listing_url','map_development','map_name','map_cell']};ctx=await browser.new_context(viewport={'width':1280,'height':1000})
    async def guard(route):
     if route.request.method not in ['GET','HEAD','OPTIONS']:await route.abort()
     elif re.search(r'googletagmanager|google-analytics|facebook.net|facebook.com/tr|salesiq|optibase',route.request.url,re.I):await route.abort()
     else:await route.continue_()
    await ctx.route('**/*',guard);page=await ctx.new_page()
    try:
     response=await page.goto(row['listing_url'],wait_until='domcontentloaded',timeout=60000);assert response.status==200 and page.url.split('?')[0].rstrip('/')==row['listing_url'].rstrip('/'),f'Listing landing/status mismatch: {response.status} {page.url}';root=page.locator('#tpf-site-map');assert await root.count()==1
     await root.scroll_into_view_if_needed(timeout=15000)
     await page.wait_for_function('''()=>{const m=document.querySelector('#tpf-site-map'),i=m?.querySelector('#tpfsmImg');return m&&getComputedStyle(m).display!=='none'&&i?.complete&&i.naturalWidth>0&&m.querySelectorAll('polygon.tpfsm-lot').length>0&&!m.querySelector('.tpfsm-wrap.loading')}''',timeout=25000)
     mapstate=await root.evaluate('''m=>({visible:getComputedStyle(m).display!=='none',width:m.getBoundingClientRect().width,height:m.getBoundingClientRect().height,image:m.querySelector('#tpfsmImg').src,imageWidth:m.querySelector('#tpfsmImg').naturalWidth,polygons:m.querySelectorAll('polygon.tpfsm-lot').length,labels:[...m.querySelectorAll('polygon.tpfsm-lot')].map(p=>p.getAttribute('data-u')),availability:m.querySelector('#avText').textContent})''');assert mapstate['width']>200 and mapstate['height']>200
     matched=[l for v in row['views'] for l in v['matched_unit_labels'] if l in mapstate['labels']]
     if 'stage two'in row['address'].lower():matched=[x for x in matched if re.match(r'S2\s*[-:]',x,re.I)];assert matched,'StageTwo units not present in live map'
     assert matched;target=matched[0];await root.locator('#homesBtn').click();entry=root.locator('.tpfsm-row[data-u='+json.dumps(target)+']')
     await entry.click();await root.locator('#panel.open').wait_for();await page.wait_for_function('''()=>document.querySelector('#tpf-site-map #panDetail')?.classList.contains('on')''');card=await root.locator('#panDetail').inner_text();assert card.strip() and 'undefined'not in card.lower();highlighted=await root.locator('polygon.tpfsm-lot.hl').get_attribute('data-u');assert highlighted==target,'Unit selection/highlight mismatch';out.update(state='verified_working_published_map',passed=True,selected_unit=target,unit_card_text=card,live_map=mapstate)
     await root.screenshot(path=str(R/(row['map_development']+'-published-map.png')))
     await root.locator('#dX').click();await page.set_viewport_size({'width':375,'height':900});await root.scroll_into_view_if_needed();await root.locator('#homesBtn').click();await entry.click();await root.locator('#panel.open').wait_for();mobile=await root.locator('#panDetail').inner_text();assert mobile.strip() and 'undefined'not in mobile.lower();out['mobile_unit_card_verified']=True;out['checked_at']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    except Exception as e:out.update(state='runtime_not_verified',passed=False,error=str(e)[:400])
    await ctx.close();results.append(out);(R/'map-runtime-verification.json').write_text(json.dumps(sorted(results,key=lambda x:x['row']),indent=2)+'\n');print(json.dumps({'row':out['row'],'property':out['address'],'passed':out['passed'],'error':out.get('error')}),flush=True)
  await asyncio.gather(*(check(r) for r in targets if r['row'] not in done));await browser.close()
 print(json.dumps({'maps_tested':len(results),'working_published':sum(r['passed'] for r in results)}))
asyncio.run(main())
