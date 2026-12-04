"""Plan exact, evidence-scoped price edits without changing Zoho or HTML structure."""
from pathlib import Path
from lxml import html
import collections,datetime,hashlib,json,re,os
from template_native_content import body_fingerprint
ROOT=Path(__file__).resolve().parents[1];RUN=ROOT/'runs'/os.environ.get('TPF_SYNC_RUN_ID','all-template-price-scope')
idx=json.loads((ROOT/'price-inventory.json').read_text());byid={x['id']:x for x in idx['templates']}
policy=json.loads((ROOT/'price-policy.json').read_text())
def eligible(t):return policy.get('scope_mode')!='live_active_in_use' or t.get('price_scope_state')=='eligible'
live={p['url']:p for p in json.loads((RUN/'live.json').read_text())};plans=[];mapped=[];issues=[]
def money(n):return '$'+f'{int(n):,}'
def available(p):return [r for r in p.get('stock_rows',[]) if str(r.get('Status','')).lower()=='available' and isinstance(r.get('Price'),(int,float))]
def rangeprice(p):
 rows=available(p)
 if p['status']!='active' or p.get('stock_error') or not rows:raise ValueError('No verified Available stock price')
 vals=[r['Price'] for r in rows];return money(min(vals))+('–'+money(max(vals)) if min(vals)!=max(vals) else '')
def body(t):
 d=json.loads((ROOT/t['body_cache']).read_text());return d.get('mail_content') or d['content']
def add(t,replacements,evidence):
 content=body(t);subject=t['subject'];values={'content':content,'subject':subject}
 for r in replacements:
  value=values[r['field']]
  assert value.count(r['before'])==r['count'],(t['id'],r,'occurrence mismatch')
  values[r['field']]=value.replace(r['before'],r['after'])
 mapped.append({'id':t['id'],'name':t['name'],'evidence':evidence,'static_asking_price_locations':sum(r['count'] for r in replacements),'state':'change_planned' if replacements else 'verified_no_change'})
 if replacements:
  item={'id':t['id'],'name':t['name'],'content_type':t['content_type'],'expected_modified_time':t['modified_time'],'expected_body_sha256':hashlib.sha256(content.encode()).hexdigest(),'expected_subject':subject,'replacements':replacements,'evidence':evidence}
  cached=json.loads((ROOT/t['body_cache']).read_text())
  if cached.get('inline_images'):item['expected_native_body_fingerprint']=body_fingerprint(cached)
  plans.append(item)
for m in json.loads((ROOT/'design-manifests.json').read_text())['templates']:
 t=byid[m['id']]
 if not eligible(t):continue
 if t['body_state']!='current_body_cached':continue
 content=body(t);tree=html.fromstring(content);replacements=[];evidence=[]
 for c in m.get('cards',m.get('comparisons',[])):
  try:
   p=live[c['url']];new=rangeprice(p);nodes=tree.xpath(c['price_xpath']);assert len(nodes)==1,'Price locator missing/ambiguous'
   old=nodes[0].text_content().strip();assert re.fullmatch(r'\$[\d,]+(?:–\$[\d,]+)?',old),'Unexpected price text'
   evidence.append({'url':c['url'],'scope':'all currently Available published stock rows','old':old,'current':new,'xpath':c['price_xpath'],'source_checked_at':p['checked_at']})
   if old!=new:
    assert content.count(old)==1,'Repeated price requires per-location mapping'
    replacements.append({'field':'content','before':old,'after':new,'count':1})
  except (KeyError,ValueError,AssertionError) as e:issues.append({'id':t['id'],'property':c['url'],'issue':str(e)})
 # Header uses the exact primary scope; Rolleston minimum excludes its Halswell alternative.
 try:
  sources=[live[m['primary_url']]] if m.get('primary_url') else [live[c['url']] for c in m.get('cards',m.get('comparisons',[])) if 'Rolleston' not in m['name'] or c['slug'].startswith('lot-')]
  if any(p['status']!='active' or p.get('stock_error') for p in sources):raise ValueError('Header source unavailable')
  prices=[r['Price'] for p in sources for r in available(p)];assert prices,'No Available header price'
  nodes=tree.xpath(m.get('header_price_xpath','//h1/following-sibling::p[1]/span'));assert len(nodes)==1,'Header locator missing/ambiguous'
  old=nodes[0].text_content().strip();new=money(min(prices));evidence.append({'urls':[p['url'] for p in sources],'scope':'Available-stock minimum; Rolleston lots only for Rolleston header','old':old,'current':new,'xpath':m.get('header_price_xpath')})
  if old!=new:
   assert content.count(old)==1,'Repeated header price requires per-location mapping'
   replacements.append({'field':'content','before':old,'after':new,'count':1})
 except (KeyError,ValueError,AssertionError) as e:issues.append({'id':t['id'],'property':m.get('primary_url'),'issue':str(e)})
 add(t,replacements,evidence)
review_path=ROOT/'reviewed-price-locations.json';review_rules=json.loads(review_path.read_text())['templates'] if review_path.exists() else [];review_ids={r['id'] for r in review_rules}
for rule in review_rules:
 t=byid.get(rule['id'])
 if not t or not eligible(t) or t.get('body_state')!='current_body_cached':continue
 try:
  p=live[rule['source']];rows=available(p);assert p['status']=='active' and not p.get('stock_error') and rows,'Source not verified'
  vals=[r['Price'] for r in rows];quotes={'min':money(min(vals)),'max':money(max(vals)),'range':rangeprice(p)};working={'content':body(t),'subject':t['subject']};edits=[]
  for field in rule['reviewed_replacements']:
   old=field['current_quote'];new=quotes[field['source_aggregation']];value=working[field['field']]
   if old==new:assert value.count(old)==field['count'],'Quote count changed; re-review'
   elif value.count(old)==field['count']:
    edits.append({'field':field['field'],'before':old,'after':new,'count':field['count']});working[field['field']]=value.replace(old,new)
   else:raise AssertionError('Reviewed quote/count drift; re-map exact price location')
  add(t,edits,[{'url':p['url'],'scope':rule['scope'],'source_checked_at':p['checked_at'],'stock_rows':rows}])
  if edits and rule.get('editor_capability','').startswith('blocked'):plans[-1]['known_api_write_blocker']='NOT_SUPPORTED; see price-edit-capabilities.json'
 except (KeyError,AssertionError,ValueError) as e:issues.append({'id':t['id'],'property':rule['source'],'issue':str(e)})
# Individually reviewed older scopes. No template/design allowlist is inferred from these.
legacy={
 '3992739000241939047':('114-coronation-road-mangere-bridge-auckland','$599,000','$589,000','2-bedroom / 1.5-bathroom group',2),
 '3992739000241939033':('114-coronation-road-mangere-bridge-auckland','$599,000','$589,000','2-bedroom / 1.5-bathroom group; retain rents/yields',2),
 '3992739000191026200':('332-oxford-terrace-christchurch-central-christchurch','$639,000','$629,000','development-wide From price',None),
 '3992739000202950699':('332-oxford-terrace-christchurch-central-christchurch','$639,000','$629,000','development-wide From price',None),
 '3992739000200104013':('332-oxford-terrace-christchurch-central-christchurch','$639,000','$629,000','development-wide From price',None),
 '3992739000211105171':('44-golf-links-road-shirley-christchurch','$529,000','$539,000','development-wide From price in subject',None),
}
for id,(slug,old,new,scope,beds) in legacy.items():
 t=byid[id]
 if id in review_ids:continue
 if not eligible(t):continue
 if t['body_state']!='current_body_cached':continue
 p=live.get('https://www.thepropertyfactory.co.nz/property/'+slug,{})
 try:
  assert p.get('status')=='active' and not p.get('stock_error'),'Source not verified'
  rows=available(p)
  if beds:rows=[r for r in rows if re.match(str(beds)+r'\b',str(r.get('Beds')))]
  assert rows and money(min(r['Price'] for r in rows))==new,'Mapped source price changed'
  content=body(t);replacements=[]
  for field,value in [('content',content),('subject',t['subject'])]:
   count=value.count(old)
   if count:replacements.append({'field':field,'before':old,'after':new,'count':count})
  assert replacements,'Old quote drifted; re-review required'
  add(t,replacements,[{'url':p['url'],'scope':scope,'stock_rows':rows,'source_checked_at':p['checked_at'],'preserved':'All rents, yields, historical comparisons and unrelated amounts'}])
 except AssertionError as e:issues.append({'id':id,'property':p.get('url',slug),'issue':str(e)})
plan={'created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'live active and confirmed in-use templates; only exact reviewed locations are executable; unresolved scope/capability stays visible','planned_template_updates':plans,'mapped_templates':mapped,'mapping_exceptions':issues}
(RUN/'dry-run.json').write_text(json.dumps(plan,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'planned':len(plans),'mapped':len(mapped),'exceptions':issues,'changes':[{'id':p['id'],'name':p['name'],'replacements':p['replacements']} for p in plans]},ensure_ascii=False))
