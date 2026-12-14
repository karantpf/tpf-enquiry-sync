"""Discover current-use/property candidates without reopening the historical body sweep."""
from pathlib import Path
from lxml import etree
import json,re,datetime,unicodedata,os,sys
ROOT=Path(__file__).resolve().parents[1];RUN=ROOT/'runs'/os.environ['TPF_SYNC_RUN_ID']
sys.path.insert(0,str(ROOT/'scripts'));from read_live_listing import get
meta=json.loads((RUN/'metadata.json').read_text());p=ROOT/'price-inventory.json';idx=json.loads(p.read_text());byid={t['id']:t for t in idx['templates']}
for m in meta:
 t=byid.get(m['id'])
 if t is None:t={'id':m['id'],'price_scope_state':'needs_live_and_current_use_reconciliation','price_check_enabled':False};idx['templates'].append(t);byid[m['id']]=t
 for k in ['name','subject','modified_time','folder','category','content_type','primary_module','active','associated','last_used_time']:t[k]=m.get(k)
current_ids={m['id'] for m in meta};scope_path=ROOT/'active-price-scope.json';active_scope=json.loads(scope_path.read_text());now=datetime.datetime.now(datetime.timezone.utc)
for t in idx['templates']:
 t['discovered_in_current_run']=t['id'] in current_ids
 if t['id'] not in current_ids and t.get('price_scope_state')=='eligible':t.update(price_scope_state='not_currently_accessible',price_check_enabled=False)
for entry in active_scope['templates']:
 t=byid.get(entry['id']);ev=entry.get('use_evidence');selected=isinstance(ev,str) and 'explicit current enquiry portfolio' in ev
 if t and t.get('maintenance_override',{}).get('state')=='user_confirmed_off_site':
  t.update(price_scope_state='user_confirmed_off_site',price_check_enabled=False);entry['state']='user_confirmed_off_site';continue
 if not t or entry['id'] not in current_ids:entry['state']='not_currently_accessible';continue
 if t.get('active') is False:t.update(price_scope_state='explicitly_inactive',price_check_enabled=False);entry['state']='explicitly_inactive';continue
 used=None
 try:used=datetime.datetime.fromisoformat(t.get('last_used_time') or '')
 except ValueError:pass
 if not selected and not entry.get('approved_html_replacement_of') and not t.get('associated') and used is None:
  # This is a hold for fresh evidence, never proof of retirement or deletion.
  t.update(price_scope_state='needs_current_use_reconfirmation',price_check_enabled=False);entry['state']='needs_current_use_reconfirmation'
 # A previously established actual-use timestamp does not expire the maintained set.
 # Keep aged evidence visible; explicit inactivity/retirement or real uncertainty is separate.
 if used is not None and used<now-datetime.timedelta(days=30):
  entry['use_evidence_age_note']='Prior actual use retained;30day window is discovery-only, not a retirement/eligibility expiry rule'
idx['count']=len(meta);p.write_text(json.dumps(idx,indent=2)+'\n');scope_path.write_text(json.dumps(active_scope,indent=2)+'\n')
sitemap=RUN/'public-sitemap.xml'
if not sitemap.exists():sitemap.write_text(get('https://www.thepropertyfactory.co.nz/sitemap.xml')[0])
urls=etree.fromstring(sitemap.read_bytes()).xpath('//*[local-name()="loc"]/text()');urls=[u for u in urls if '/property/' in u]
suffix={'st':'street','rd':'road','ave':'avenue','pl':'place','ln':'lane','dr':'drive'};ends=set(suffix.values())|{'terrace','way','crescent','close','court','parade','grove','esplanade','boulevard','rise'}
def words(s):return [suffix.get(t,t) for t in re.findall('[a-z0-9]+',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower())]
def key(u):
 w=words(u.rsplit('/',1)[-1])
 for i,t in enumerate(w):
  if t in ends:return w[:i+1]
 return w[:4] if len(w)>3 and w[0]=='lot' and w[1].isdigit() else []
known={t['id'] for t in json.loads((ROOT/'active-price-scope.json').read_text())['templates']};now=datetime.datetime.now(datetime.timezone.utc);candidates=[];decisions=[]
role_path=ROOT/'currency-role-register.json';roles={r['id']:r for r in json.loads(role_path.read_text()).get('templates',[])} if role_path.exists() else {}
def version(v):
 try:return int(datetime.datetime.fromisoformat(v.replace('Z','+00:00')).timestamp())
 except (ValueError,TypeError,AttributeError):return None
for m in meta:
 if m['id'] in known:continue
 used=None
 try:used=datetime.datetime.fromisoformat(m.get('last_used_time') or '')
 except ValueError:pass
 recent=used is not None and now-datetime.timedelta(days=30)<=used<=now+datetime.timedelta(minutes=5)
 if not m.get('active') or not (m.get('associated') or recent):continue
 prior_scope=byid[m['id']].get('scope_review_exclusion')
 if prior_scope and version(prior_scope.get('reviewed_server_modified_time'))==version(m.get('modified_time')) and version(prior_scope.get('reviewed_last_used_time'))==version(m.get('last_used_time')) and prior_scope.get('reviewed_associated')==m.get('associated') and prior_scope.get('reviewed_active')==m.get('active'):
  decisions.append({'id':m['id'],'name':m['name'],'state':prior_scope['state'],'basis':prior_scope['basis'],'source_url':prior_scope['source_url'],'review_evidence':'price-inventory.json scope_review_exclusion','recheck_on':'template version/new usage/association/activity change'});continue
 role=roles.get(m['id'])
 if role and byid[m['id']].get('body_state')=='current_body_cached' and version(role.get('server_modified_time'))==version(m.get('modified_time')) and not byid[m['id']].get('price_scan',{}).get('dynamic_price_merge_fields') and not byid[m['id']].get('price_scan',{}).get('property_urls'):
  decisions.append({'id':m['id'],'name':m['name'],'state':('verified_no_static_asking_price' if role['classification']=='no_current_asking_price_no_currency' else 'verified_non_asking_currency'),'classification':role['classification'],'server_modified_time':m['modified_time'],'review_evidence':'currency-role-register.json','basis':'Complete current body reviewed; hypothetical/historical/loan/deposit/rent amounts are preserved, not live asking prices'});continue
 if role and version(role.get('server_modified_time'))!=version(m.get('modified_time')):
  decisions.append({'id':m['id'],'name':m['name'],'state':'changed_currency_role_reverification_required','server_modified_time':m['modified_time'],'fetch_full_current_body':True,'basis':'Known current-use template changed; invalidate earlier currency classification and review this body only, not the historical library'});continue
 if re.search(r'open.?home|webinar|\bevent\b|build update|settlement|construction update',m['name'],re.I):
  decisions.append({'id':m['id'],'name':m['name'],'state':'historical_event_or_non_asking_price_workflow','basis':'event/build/settlement name; not automatically maintained as a current property offer'});continue
 w=words(m['name']);matches=[]
 for u in urls:
  k=key(u)
  if len(k)>=2 and any(w[i:i+len(k)]==k for i in range(len(w)-len(k)+1)):matches.append(u)
 if len(matches)==1:candidates.append({'id':m['id'],'name':m['name'],'primary_candidate':matches[0],'associated':m.get('associated'),'last_used_time':m.get('last_used_time'),'basis':'exact address tokens in template name plus current association/recent actual use','state':'live_and_body_scope_review_required'})
 else:decisions.append({'id':m['id'],'name':m['name'],'state':'identity_reconciliation_pending','candidate_urls':matches,'basis':'No unique exact named-property match; never guessed'})
# Falling out of the recent-use discovery window is not evidence of retirement.
# Retain unresolved live-metadata records until their identity/use is reconciled.
seen={x['id'] for x in candidates+decisions};metabyid={m['id']:m for m in meta};retained=[]
for previous in active_scope.get('other_current_use_candidates',[]):
 id=previous['id'];m=metabyid.get(id)
 if id in seen or id in known or m is None or m.get('active') is False:continue
 item=dict(previous);item.update(last_used_time=m.get('last_used_time'),associated=m.get('associated'),discovery_window_note='Outside current recent-use discovery window; retained for reconciliation, never inferred retired')
 decisions.append(item);retained.append({'id':id,'name':m['name'],'reason':item['discovery_window_note']});seen.add(id)
(RUN/'retained-pending-discovery.json').write_text(json.dumps(retained,indent=2)+'\n')
(RUN/'current-use-candidates.json').write_text(json.dumps(candidates,indent=2)+'\n');(RUN/'current-use-reconciliation.json').write_text(json.dumps(decisions,indent=2)+'\n')
print(json.dumps({'metadata':len(meta),'named_property_current_use_candidates':len(candidates),'other_current_use_records':len(decisions),'candidate_properties':len({c['primary_candidate'] for c in candidates})}))
