"""Plan exact, evidence-scoped price edits without changing Zoho or HTML structure."""
from pathlib import Path
from lxml import html
import collections,datetime,hashlib,json,re,os
from template_native_content import body_fingerprint
from price_stock_scope import unsold_priced_rows
ROOT=Path(__file__).resolve().parents[1];RUN=ROOT/'runs'/os.environ.get('TPF_SYNC_RUN_ID','all-template-price-scope')
idx=json.loads((ROOT/'price-inventory.json').read_text());byid={x['id']:x for x in idx['templates']}
policy=json.loads((ROOT/'price-policy.json').read_text())
def eligible(t):return policy.get('scope_mode')!='live_active_in_use' or t.get('price_scope_state')=='eligible'
live={p['url']:p for p in json.loads((RUN/'live.json').read_text())};plans=[];mapped=[];issues=[]
def money(n):return '$'+f'{int(n):,}'
def available(p):return unsold_priced_rows(p) # Historical function name; includes Under Contract until Sold.
def rangeprice(p, *, stock_only=False):
 rows=available(p)
 if p['status']!='active' or p.get('stock_error') or not rows:raise ValueError('No verified unsold stock price')
 headline=p.get('headline_price',{});low=headline.get('low');high=headline.get('high')
 if not stock_only and isinstance(low,(int,float)) and low>0:return money(low)+('–'+money(high) if isinstance(high,(int,float)) and high>low else '')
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
  if t.get('remote_edit_hold'):item['remote_edit_hold']=t['remote_edit_hold']
  plans.append(item)
manifests=json.loads((ROOT/'design-manifests.json').read_text())['templates']
manifest_ids={m['id'] for m in manifests}
for m in manifests:
 t=byid[m['id']]
 if not eligible(t):continue
 if t['body_state']!='current_body_cached':continue
 content=body(t);tree=html.fromstring(content);replacements=[];evidence=[]
 generic=not m.get('primary_url')
 for c in m.get('cards',m.get('comparisons',[])):
  try:
   p=live[c['url']];new=rangeprice(p,stock_only=generic);nodes=tree.xpath(c['price_xpath']);assert len(nodes)==1,'Price locator missing/ambiguous'
   old=nodes[0].text_content().strip();assert re.fullmatch(r'\$[\d,]+(?:–\$[\d,]+)?',old),'Unexpected price text'
   evidence.append({'url':c['url'],'scope':'all currently unsold published stock rows (Under Contract retained until Sold)','old':old,'current':new,'xpath':c['price_xpath'],'source_checked_at':p['checked_at']})
   if old!=new:
    before,after=old,new
    if content.count(old)!=1:
     tag=re.escape(nodes[0].tag)
     matches=re.findall(r'<'+tag+r'\b[^>]*>'+re.escape(old)+r'</'+tag+r'\s*>',content)
     assert len(matches)==1,'Repeated price requires per-location mapping'
     before=matches[0];after=before.replace('>'+old+'<','>'+new+'<',1)
     edited=html.fromstring(content.replace(before,after,1)).xpath(c['price_xpath'])
     assert len(edited)==1 and edited[0].text_content().strip()==new,'Price fragment does not match the approved card'
    replacements.append({'field':'content','before':before,'after':after,'count':1})
  except (KeyError,ValueError,AssertionError) as e:issues.append({'id':t['id'],'property':c['url'],'issue':str(e)})
 # Header uses the exact primary scope; Rolleston minimum excludes its Halswell alternative.
 try:
  sources=[live[m['primary_url']]] if m.get('primary_url') else [live[c['url']] for c in m.get('cards',m.get('comparisons',[])) if 'Rolleston' not in m['name'] or c['slug'].startswith('lot-')]
  if any(p['status']!='active' or p.get('stock_error') for p in sources):raise ValueError('Header source unavailable')
  prices=[(None if generic else p.get('headline_price',{}).get('low')) or min(r['Price'] for r in available(p)) for p in sources];assert prices,'No unsold header price'
  nodes=tree.xpath(m.get('header_price_xpath','//h1/following-sibling::p[1]/span'));assert len(nodes)==1,'Header locator missing/ambiguous'
  old=nodes[0].text_content().strip();new=money(min(prices));evidence.append({'urls':[p['url'] for p in sources],'scope':'Unsold-stock minimum; Rolleston lots only for Rolleston header','old':old,'current':new,'xpath':m.get('header_price_xpath')})
  if old!=new:
   assert content.count(old)==1,'Repeated header price requires per-location mapping'
   replacements.append({'field':'content','before':old,'after':new,'count':1})
 except (KeyError,ValueError,AssertionError) as e:issues.append({'id':t['id'],'property':m.get('primary_url'),'issue':str(e)})
 add(t,replacements,evidence)
review_path=ROOT/'reviewed-price-locations.json';review_rules=json.loads(review_path.read_text())['templates'] if review_path.exists() else [];review_ids={r['id'] for r in review_rules}
for rule in review_rules:
 if rule['id'] in manifest_ids:continue # A verified redesign supersedes its older numeric/location mapping.
 t=byid.get(rule['id'])
 if not t or not eligible(t) or t.get('body_state')!='current_body_cached':continue
 try:
  p=live[rule['source']];rows=available(p);assert p['status']=='active' and not p.get('stock_error') and rows,'Source not verified'
  vals=[r['Price'] for r in rows];headline=p.get('headline_price',{});quotes={'min':money(headline.get('low') or min(vals)),'max':money(headline.get('high') or max(vals)),'range':rangeprice(p)};original={'content':body(t),'subject':t['subject']};working=dict(original);edits=[]
  for field in rule['reviewed_replacements']:
   old=field['current_quote'];value=working[field['field']];field_rows=[r for r in rows if not field.get('source_stage') or str(r.get('Stage','')).strip()==field['source_stage']]
   if field.get('source_units') is not None:field_rows=[r for r in field_rows if str(r.get('Unit/Lot',r.get('Lot Number',''))).strip() in [str(x) for x in field['source_units']]]
   for key,source_key in [('source_beds','Beds'),('source_baths','Baths')]:
    if field.get(key) is not None:
     wanted=field[key] if isinstance(field[key],list) else [field[key]]
     field_rows=[r for r in field_rows if re.search(r'\d+(?:\.\d+)?',str(r.get(source_key,''))) and float(re.search(r'\d+(?:\.\d+)?',str(r.get(source_key,''))).group()) in [float(x) for x in wanted]]
   assert field_rows,'Exact source stage/unit/configuration group has no unsold priced rows'
   if field.get('source_unit') is not None:
    matching=[r for r in field_rows if str(r.get('Unit/Lot','')).strip()==str(field['source_unit']).strip() and (not field.get('source_unit_stage') or str(r.get('Stage','')).strip()==field['source_unit_stage'])]
    assert len(matching)==1,'Exact source unit/stage missing or ambiguous'
    new=money(matching[0]['Price'])
   elif any(field.get(k) is not None for k in ['source_stage','source_units','source_beds','source_baths']):
    fv=[r['Price'] for r in field_rows];fq={'min':money(min(fv)),'max':money(max(fv)),'range':money(min(fv))+('–'+money(max(fv)) if min(fv)!=max(fv) else '')};new=fq[field['source_aggregation']]
   else:new=quotes[field['source_aggregation']]
   if field.get('quote_format') in ['k','K']:
    def short_quote(m):
     amount=int(m[1].replace(',',''));return '$'+str(amount//1000)+field['quote_format'] if amount%1000==0 else m[0]
    new=re.sub(r'\$([\d,]+)',short_quote,new)
   if field.get('range_separator') is not None:new=new.replace('–',field['range_separator'])
   old_match=field.get('context_prefix','')+old+field.get('context_suffix','');new_match=field.get('context_prefix','')+new+field.get('context_suffix','')
   if old!=new and field.get('requires_copy_review_on_change'):raise ValueError(field['requires_copy_review_on_change'])
   if old==new:assert original[field['field']].count(old_match)==field['count'],'Quote count changed; re-review'
   elif value.count(old_match)==field['count']:
    edits.append({'field':field['field'],'before':old_match,'after':new_match,'count':field['count']});working[field['field']]=value.replace(old_match,new_match)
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
 if id in manifest_ids:continue # Never run obsolete whole-body price replacements over a redesigned template.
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
held=[]
# Exact reviewed legacy multi-property locations remain maintained, but not guessed
# into whole-string replacements when the same quote occurs in different cards.
multi_path=ROOT/'reviewed-multi-property-prices.json'
for rule in (json.loads(multi_path.read_text())['templates'] if multi_path.exists() else []):
 t=byid.get(rule['id'])
 if not t or not eligible(t):continue
 try:
  assert t['body_state']=='current_body_cached','Current complete body required'
  stamp=lambda v:int(datetime.datetime.fromisoformat(v.replace('Z','+00:00')).timestamp())
  assert stamp(t['modified_time'])==stamp(rule['reviewed_server_modified_time']),'Body changed; re-review legacy card locators'
  tree=html.fromstring(body(t));evidence=[];changed=[];sold=[]
  for f in rule['fields']:
   ns=tree.xpath(f['xpath']);assert len(ns)==1 and ns[0].text_content()==f['expected_text'],'Legacy price locator/text drift'
   sources=[live[u] for u in f['source_urls']]
   sold_sources=[p for p in sources if p['status']=='sold_out']
   sold.extend(p['url'] for p in sold_sources)
   active_sources=[p for p in sources if p['status']!='sold_out']
   assert all(p['status']=='active' and not p.get('stock_error') for p in active_sources),'Live source unavailable; never infer sale'
   vals=[r['Price'] for p in active_sources for r in available(p)]
   new=None if not vals else money(min(vals))+('–'+money(max(vals)) if f['aggregation']=='range' and min(vals)!=max(vals) else '')
   ev={'urls':f['source_urls'],'xpath':f['xpath'],'old':f['expected_text'],'current':new,'scope':rule['price_scope'],'role':f['role'],'confirmed_sold_urls':[p['url'] for p in sold_sources]}
   evidence.append(ev)
   old_numbers=[int(s.replace(',','')) for s in re.findall(r'\$\s*([\d,]+)',f['expected_text'])]
   new_numbers=[int(s.replace(',','')) for s in re.findall(r'\$([\d,]+)',new or '')]
   if new is not None and old_numbers!=new_numbers:changed.append(ev)
  item={'id':t['id'],'name':t['name'],'state':'reviewed_legacy_price_and_availability_edit_blocked','price_changes':changed,'confirmed_sold_comparisons':sorted(set(sold)),'reason':rule['editor_capability'],'availability_hold':rule['availability_hold'],'evidence':evidence}
  held.append(item);mapped.append({'id':t['id'],'name':t['name'],'evidence':evidence,'state':item['state'],'static_asking_price_locations':len(rule['fields'])})
 except (KeyError,ValueError,AssertionError) as e:issues.append({'id':rule['id'],'issue':str(e),'state':'legacy_multi_property_mapping_hold'})
plan={'created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'live active and confirmed in-use templates; only exact reviewed locations are executable; unresolved scope/capability stays visible','planned_template_updates':plans,'held_template_updates':held,'mapped_templates':mapped,'mapping_exceptions':issues}
(RUN/'dry-run.json').write_text(json.dumps(plan,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'planned':len(plans),'mapped':len(mapped),'exceptions':issues,'changes':[{'id':p['id'],'name':p['name'],'replacements':p['replacements']} for p in plans]},ensure_ascii=False))
