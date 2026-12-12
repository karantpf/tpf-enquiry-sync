from pathlib import Path
import json,re,datetime,sys
from lxml import html
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent;now=datetime.datetime.now(datetime.timezone.utc).isoformat();cs=json.loads((R/'additional-live-candidate-review.json').read_text());sources={p['url']:p for p in json.loads((R/'live.json').read_text())}
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
idx=read(ROOT/'price-inventory.json');byid={t['id']:t for t in idx['templates']};scope=read(ROOT/'active-price-scope.json');reg=read(ROOT/'register.json');rules=read(ROOT/'reviewed-price-locations.json');roles=read(ROOT/'currency-role-register.json');reviews=[]
def field(quote,agg='min',**kw):return {'field':'content','current_quote':quote,'source_aggregation':agg,**kw}
def unique_fields(d,specs):
 raw=d.get('mail_content') or d['content'];matches=list(re.finditer(r'\$\d{1,3}(?:,\d{3})+',raw));assert len(matches)==len(specs),(d['id'],len(matches),len(specs));out=[]
 for m,spec in zip(matches,specs):
  quote=m.group();prefix=None
  for n in range(1,1600):
   p=raw[max(0,m.start()-n):m.start()]
   if raw.count(p+quote)==1:prefix=p;break
  assert prefix is not None;out.append(field(quote,count=1,context_prefix=prefix,**spec))
 return out
selected=[1,4,5,6,7,8,9,10,11,12,13,16,17,18,19,21,22,23,24,25,27]
for i in selected:
 c=cs[i];id=c['id'];t=byid[id];d=read(ROOT/c['body_cache']);p=sources[c['primary_candidate']];assert c['complete_cache_current'] and p['status']=='active' and not p.get('stock_error');raw=d.get('mail_content') or d['content'];spec=[]
 if i==1:spec=unique_fields(d,[{'agg':'min','source_stage':'Stage Two'}]*3+[{'agg':'min','source_stage':'Stage Two','source_beds':2},{'agg':'max','source_stage':'Stage Two','source_beds':2},{'agg':'min','source_stage':'Stage Two','source_beds':3},{'agg':'max','source_stage':'Stage Two','source_beds':3},{'agg':'min','source_stage':'Stage Two','source_beds':4},{'agg':'max','source_stage':'Stage Two','source_beds':4}])
 elif i in [6,7]:
  spec=unique_fields(d,[{'agg':'min'},{'agg':'max'},{'agg':'min','source_beds':2},{'agg':'min','source_beds':3}]);spec +=[{'field':'subject','current_quote':q,'source_aggregation':a,'count':d['subject'].count(q)} for q,a in [('$599,000','min'),('$699,000','max')]]
 else:
  config={4:('$759,000',{'source_units':['1','2','3']}),5:('$735,000',{'source_beds':3}),8:('$819,000',{'source_beds':3,'source_baths':3}),9:('$819,000',{'source_beds':3}),10:('$539,000',{'source_beds':2}),11:('$866,000',{}),12:('$824,000',{}),13:('$489,000',{'source_beds':2}),16:('$679,000',{'source_beds':2}),17:('$599,000',{'source_beds':2}),18:('$565,000',{'source_beds':2}),21:('$435,000',{'source_beds':1}),24:('$575,000',{'source_beds':3}),25:('$799,000',{}),27:('$639,000',{})}
  if i in config:
   q,extra=config[i];spec=[field(q,count=raw.count(q),**extra)]
   if q in d['subject']:spec.append({'field':'subject','current_quote':q,'source_aggregation':'min','count':d['subject'].count(q),**extra})
   for short in re.findall(r'\$\d+[kK]',d['subject']):spec.append({'field':'subject','current_quote':short,'quote_format':short[-1],'source_aggregation':'min','count':d['subject'].count(short),**extra})
  elif i==19:spec=[field('$629,000',count=1),field('$769,000','max',count=1)]
  elif i==22:spec=[field('$649k',count=1,quote_format='k'),field('$899k','max',count=1,quote_format='k')]
  elif i==23:spec=[field('$559,000',count=raw.count('$559,000'),source_beds=2),field('$669,000',count=1,source_beds=3),{'field':'subject','current_quote':'$559,000','source_aggregation':'min','count':1}]
  else:raise AssertionError(i)
 assert spec and all(f['count'] for f in spec)
 scope_text=('Featured Homes1–3 only,not development699000minimum' if i==4 else 'Three-bedroom group only,not two-bedroom development639000minimum' if i in [8,9] else 'StageTwo only;configuration-specific layout card ranges' if i==1 else 'Same exact live property and offered configurations;under-contract prices retained untilSold;non-asking amounts preserved')
 rule={'id':id,'scope':scope_text,'source':p['url'],'editor_capability':'HTML current native design' if d['content_type']=='html' else 'Existing native editor;no conversion or clone permitted;capability to be verified if correction needed','quotes_are_current_asking_not_rent_or_history':True,'reviewed_replacements':spec,'reviewed_server_modified_time':d['modified_time'],'review_evidence':str((R/'additional-live-candidate-review.json').relative_to(ROOT))}
 # Existing legacy Oxford mapping is deliberately superseded by this reviewed rule.
 assert not any(x['id']==id for x in rules['templates']);rules['templates'].append(rule);t.update(price_scope_state='eligible',price_check_enabled=True,price_scope_evidence='Exact live active offer plus actual Zoho use/association and complete current body review',price_scope_review=rule['review_evidence'])
 assert not any(x['id']==id for x in scope['templates']);scope['templates'].append({'id':id,'name':d['name'],'state':'eligible','primary_url':p['url'],'related_urls':[],'use_evidence':'actual current use/association plus complete current body and exact live property/configuration review','zoho_usage':{'active':t.get('active'),'associated':t.get('associated'),'last_used_time':t.get('last_used_time')},'current_server_modified_time':d['modified_time'],'reviewed_price_locations':'reviewed-price-locations.json'})
 if not any(x['id']==id for x in reg['templates']):reg['templates'].append({'id':id,'name':d['name'],'subject':d['subject'],'folder_id':d['folder']['id'],'primary_url':p['url'],'related_urls':[],'scope':'reviewed current marketing offer','template_purpose':'marketing','counts_as_enquiry_version':False,'route_key':None,'sync_enabled':True,'price_check_enabled':True,'price_scope_state':'eligible','reviewed_price_locations':'reviewed-price-locations.json','current_snapshot':c['body_cache']})
 reviews.append({'id':id,'name':d['name'],'state':'eligible','primary_url':p['url'],'scope':scope_text,'fields':len(spec)})
# Clear non-offer administrative emails are reviewed separately;no template edits.
for i in [2,3]:
 c=cs[i];d=read(ROOT/c['body_cache']);t=byid[c['id']];assert not c['price_contexts'] and not c['property_urls'];role={'id':c['id'],'name':d['name'],'classification':'no_current_asking_price_no_currency','server_modified_time':d['modified_time'],'reviewed_at':now,'basis':'Post-settlement insurance/code-compliance administration,not a current asking-price offer;complete current body has no static currency','review_evidence':str((R/'additional-live-candidate-review.json').relative_to(ROOT))};roles['templates']=[x for x in roles['templates'] if x['id']!=c['id']]+[role];t.update(price_scope_state='reviewed_no_current_asking_price',price_check_enabled=False);reviews.append({'id':c['id'],'name':d['name'],'state':'verified_no_static_asking_price','basis':role['basis']})
# Exclude old sold-property/unit campaigns by explicit live sale evidence,not by age/absence.
for i,c in enumerate(cs):
 p=sources[c['primary_candidate']];state=None;basis=None
 if p['status']=='sold_out':state='excluded_historical_sold_offer';basis='Exact named property has explicit sold-properties category;historical campaign excluded,not a new retirement alert'
 if i==20:
  u=next(u for u in p['stock_rows'] if str(u.get('Unit/Lot'))=='17');assert u['Status']=='Sold';state='excluded_historical_sold_unit_offer';basis='Exact marketed Unit17 is explicitlySold;development remainsactive;historicunitcampaignexcluded,not substitutedwithUnit18'
 if i==15:state='excluded_historical_pre_release_campaign';basis='Body explicitly markets private access before the secondweek ofNovember;public StageTwo is alreadyreleased,so this is a historical release event,not evergreen asking-price maintenance'
 if state:
  t=byid[c['id']];review={'id':c['id'],'name':c['name'],'state':state,'basis':basis,'source_url':p['url'],'source_status':p['status'],'source_category':p.get('category'),'reviewed_server_modified_time':t['modified_time'],'reviewed_last_used_time':t.get('last_used_time'),'reviewed_associated':t.get('associated'),'reviewed_active':t.get('active'),'checked_at':now};t.update(price_scope_state=state,price_check_enabled=False,scope_review_exclusion=review);reviews.append(review)
# Kim's undated soft launch is recently used but still lacks explicit stage identity;hold,never assume.
c=cs[14];t=byid[c['id']];t.update(price_scope_state='asking_price_scope_hold',price_check_enabled=False);hold={'id':c['id'],'name':c['name'],'state':'asking_price_scope_hold','reason':'Recent-use undated soft-launch copy quotes2BR759000/3BR1050000 without explicitstage;these matchStageOne,butStageTwo3BR1099000alsoexist. Confirm the intended stage before changing the advertised group.','body_version':t['modified_time'],'source':c['primary_candidate'],'last_checked_at':now,'evidence':str((R/'additional-live-candidate-review.json').relative_to(ROOT))};scope['offer_scope_holds'].append(hold);reviews.append(hold)
for n,x in [('price-inventory.json',idx),('active-price-scope.json',scope),('register.json',reg),('reviewed-price-locations.json',rules),('currency-role-register.json',roles)]:write(ROOT/n,x)
write(R/'additional-scope-decisions.json',reviews);print(json.dumps({'new_eligible':len(selected),'new_no_price_admin':2,'historical_exclusions':sum(x['state'].startswith('excluded') for x in reviews),'new_scope_holds':1}))
