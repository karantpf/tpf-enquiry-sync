from pathlib import Path
import json,datetime,hashlib,sys,re
from lxml import html
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent;now=datetime.datetime.now(datetime.timezone.utc).isoformat();id='3992739000249922001';source='https://www.thepropertyfactory.co.nz/property/3-mountain-view-drive-wanaka'
def load(p):return json.loads(p.read_text())
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
d=load(R/'discovery-bodies'/f'{id}.json');t=html.fromstring(d['content']);p=next(x for x in load(R/'live.json') if x['url']==source);rows={str(x['Unit/Lot']):x for x in p['stock_rows']};checks=[]
for unit in ['25','32','61','62']:
 tr=t.xpath('//tr[td[1][normalize-space(.)=$u]]',u=unit);assert len(tr)==1
 price=tr[0].xpath('./td')[1].text_content().strip();assert price=='$'+f'{rows[unit]["Price"]:,}';checks.append({'unit':unit,'xpath':t.getroottree().getpath(tr[0].xpath('./td')[1]),'quote':price,'source_price':rows[unit]['Price'],'source_stage':rows[unit]['Stage'],'source_status':rows[unit]['Status'],'passed':True})
assert '$759,000' in d['subject'] and rows['25']['Price']==759000;checks.append({'field':'subject','scope':'named StageOne Unit25','quote':'$759,000','passed':True})
assert p['headline_price']=={'low':759000,'high':1099000};checks.append({'field':'content','scope':'development-wide range','quote':'$759,000 – $1,099,000','price_occurrences':2,'passed':True})
assert rows['25']['Price']==759000;checks.append({'field':'content','scope':'intro named Unit25','quote':'$759,000','passed':True})
three=[x for x in p['stock_rows'] if x.get('Stage')=='Stage Two' and x['Beds']=='3 BR' and x['Status'].lower()!='sold'];assert three and all(x['Price']==1099000 for x in three);checks.append({'field':'content','scope':'StageTwo3BR group','quote':'$1,099,000','source_units':[x['Unit/Lot'] for x in three],'passed':True})
corner_matches=[x['Unit/Lot'] for x in p['stock_rows'] if x.get('Stage')=='Stage Two' and x['Beds']=='2 BR' and x['Status'].lower()!='sold' and x['Price']==779000]
review={'id':id,'name':d['name'],'body_version':d['modified_time'],'source':source,'actual_use':'2026-12-10T09:46:30+13:00','asking_price_occurrences':10,'verified_asking_price_occurrences':9,'unresolved_asking_price_occurrences':1,'verified_checks':checks,'unresolved':[{'quote':'$779,000','context':'the corner units in Stage2','reason':'Published stock rows corroborate779000 forStageTwo2BR units31,33,50,54,57 but do not identify corner position; intended group not safely established','possible_units_at_quoted_price':corner_matches,'action':'Confirm exact intended StageTwo corner unit/group; do not substitute development minimum769000 or infer corner position from external area'}],'remote_edit':False,'checked_at':now}
save(R/'new-current-use-scope-review.json',review)
idx=load(ROOT/'price-inventory.json');item=next(x for x in idx['templates'] if x['id']==id);save(ROOT/'price-cache'/f'{id}.json',d);sys.path.insert(0,str(ROOT/'scripts'));from index_price_templates import inspect
item.update(body_state='current_body_cached',body_cache=f'price-cache/{id}.json',price_scan=inspect(d['content'],d['subject']),price_scope_state='asking_price_scope_hold',price_check_enabled=False,price_scope_review=str((R/'new-current-use-scope-review.json').relative_to(ROOT)))
scope=load(ROOT/'active-price-scope.json');hold={'id':id,'name':d['name'],'state':'asking_price_scope_hold','reason':review['unresolved'][0]['reason'],'body_version':d['modified_time'],'last_checked_at':now,'evidence':str((R/'new-current-use-scope-review.json').relative_to(ROOT)),'source':source,'verified_price_occurrences':9,'unresolved_price_occurrences':1,'decision':review['unresolved'][0]['action']};scope['offer_scope_holds']=[h for h in scope['offer_scope_holds'] if h['id']!=id]+[hold];save(ROOT/'active-price-scope.json',scope);save(ROOT/'price-inventory.json',idx)
print(json.dumps({'new_current_use_body':id,'verified_price_occurrences':9,'held_price_occurrences':1,'source_scope_decision_needed':True}))
