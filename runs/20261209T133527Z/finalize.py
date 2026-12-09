from pathlib import Path
from lxml import html
import json,datetime,hashlib,subprocess
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent;RID=R.name;PREV=ROOT/'runs/20261209T013254Z';now=datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def stamp(v):return int(datetime.datetime.fromisoformat(v.replace('Z','+00:00')).timestamp())
idx=read(ROOT/'price-inventory.json');byid={t['id']:t for t in idx['templates']};meta={m['id']:m for m in read(R/'metadata.json')};scope=read(ROOT/'active-price-scope.json');reg=read(ROOT/'register.json');man=read(ROOT/'design-manifests.json');manifest={m['id']:m for m in man['templates']};live=read(R/'live.json');sources={p['url']:p for p in live};plan=read(R/'dry-run.json');previous=read(PREV/'dry-run.json');mapped={t['id']:t for t in plan['mapped_templates']};blocked={t['id'] for t in plan['planned_template_updates']+plan['held_template_updates']};affected={x['id'] for x in plan['mapping_exceptions']};eligible=[t for t in idx['templates'] if t.get('price_scope_state')=='eligible'];fresh={'3992739000252019012','3992739000251769056','3992739000253005213'}
assert len(eligible)==len(mapped)==65 and len(blocked)==8 and len(affected)==10
assert all(x.get('property','').endswith('/28-warrington-street-st-albans-christchurch') for x in plan['mapping_exceptions'])
assert all(p.get('known_api_write_blocker') for p in plan['planned_template_updates'])
def signatures(p):return {t['id']:t.get('replacements',t.get('price_changes')) for t in p['planned_template_updates']+p['held_template_updates']}
assert signatures(plan)==signatures(previous)
fields=[];reverse={};copy_id='3992739000253005213'
for t in eligible:
 d=read(ROOT/t['body_cache']);assert stamp(d['modified_time'])==stamp(meta[t['id']]['modified_time']);body=d.get('mail_content') or d['content'];assert isinstance(body,str)
 state='source_unverified_404' if t['id'] in affected else 'source_verified_price_edit_blocked_by_api' if t['id'] in blocked else 'verified_current_asking_prices_copy_review_needed' if t['id']==copy_id else 'verified_current'
 t['price_audit']={'run_id':RID,'checked_at':now,'state':state,'body_cache_reused_at_current_server_version':t['id'] not in fresh,'fresh_current_body_read':t['id'] in fresh,'source_evidence':str(R.relative_to(ROOT)/'live.json')}
 if t['id'] in manifest:
  m=manifest[t['id']];tree=html.fromstring(body)
  for e in mapped[t['id']]['evidence']:
   assert e['old']==e['current'];xp=e.get('xpath') or m['header_price_xpath'];ns=tree.xpath(xp);assert len(ns)==1 and ns[0].text_content().strip()==e['current'];fields.append({'id':t['id'],'xpath':xp,'value':e['current'],'urls':e.get('urls',[e.get('url')])})
  m.update(last_price_check_run=RID,last_price_checked_at=now,last_price_check_state=state)
  if t['id'] in fresh:m.update(saved_html=str((R/'current-bodies'/(t['id']+'.html')).relative_to(ROOT)),sha256=hashlib.sha256(body.encode()).hexdigest(),current_body_read_run=RID,latest_external_version_preserved=True,subject=d['subject'])
  for rr in reg['templates']:
   if rr['id']==t['id']:
    rr.update(last_price_check_run=RID,last_price_checked_at=now,last_price_check_state=state)
    if t['id'] in fresh:rr.update(saved_html=m['saved_html'],current_snapshot=m['saved_html'],current_sha256=m['sha256'],subject=d['subject'])
 for e in mapped[t['id']]['evidence']:
  for u in e.get('urls',[e.get('url')]):
   if u:reverse.setdefault(u,[]).append({'template_id':t['id'],'scope':e['scope'],'xpath':e.get('xpath'),'verified_price':e.get('current'),'state':state})
assert len(fields)==190 and len({f['id'] for f in fields})==50
oldreverse=json.loads(subprocess.run(['git','show','HEAD:reverse-price-mappings.json'],check=True,capture_output=True,text=True).stdout);missing=[]
for e in plan['mapping_exceptions']:
 m=manifest[e['id']];url=e['property'];xp=m['header_price_xpath'] if m.get('primary_url')==url else next(c['price_xpath'] for c in m.get('cards',m.get('comparisons',[])) if c['url']==url);d=read(ROOT/byid[e['id']]['body_cache']);ns=html.fromstring(d.get('mail_content') or d['content']).xpath(xp);assert len(ns)==1
 old=next((x for x in oldreverse['properties'].get(url,[]) if x['template_id']==e['id'] and x.get('xpath')==xp),{})
 record={'template_id':e['id'],'scope':'Exact asking-price location; source404 is not sale proof','xpath':xp,'verified_price':None,'last_saved_price':ns[0].text_content().strip(),'last_verified_price':old.get('verified_price') or old.get('last_verified_price'),'state':'source_unverified_HTTP404','source_evidence':str(R.relative_to(ROOT)/'live.json')};reverse.setdefault(url,[]).append(record);missing.append(dict(record,name=byid[e['id']]['name'],url=url))
write(R/'portfolio-verification.json',{'templates_attempted':50,'templates_fully_verified':40,'fields_total':200,'fields_verified':190,'fields_unverified':10,'fields':fields,'unverified_fields':missing,'errors':plan['mapping_exceptions']});write(ROOT/'reverse-price-mappings.json',{'run_id':RID,'properties':reverse})
write(R/'body-version-check.json',{'eligible':65,'fresh_full_bodies':3,'matching_complete_caches':62,'covered':65,'pending':[],'newly_eligible_current_use_bodies_included':1});write(R/'eligible-body-queue.json',[])
holds=read(PREV/'scope-holds.json')
for h in holds:
 if h['id']=='3992739000245699007':
  current=read(R/'scope-hold-bodies'/f"{h['id']}.json");assert stamp(current['modified_time'])==stamp(meta[h['id']]['modified_time']);h.update(name=current['name'],body_version=current['modified_time'],evidence=str(R.relative_to(ROOT)/'scope-hold-bodies'/f"{h['id']}.json"),reason='Current VA Tease still quotes759k–1.05m for2/3bedrooms without explicit stage scope; StageTwo3bed homes publish1.099m. Confirm intended unit/stage group; preserve consent/financial copy.')
 else:assert stamp(h['body_version'])==stamp(meta[h['id']]['modified_time'])
 h['last_checked_at']=now
write(R/'scope-holds.json',holds)
candidates=read(R/'current-use-candidates.json');reconciled=read(R/'current-use-reconciliation.json');nonasking=[x for x in reconciled if x['state']=='verified_non_asking_currency'];no_static=[x for x in reconciled if x['state']=='verified_no_static_asking_price'];pending=[x for x in candidates+reconciled if x['state'] not in ['verified_non_asking_currency','verified_no_static_asking_price'] and x['id'] not in mapped]
assert len(nonasking)==33 and len(no_static)==4 and len(pending)==335
for entry in scope['templates']:
 if entry['id'] not in mapped:continue
 entry['zoho_usage']={k:meta[entry['id']].get(k) for k in ['active','associated','last_used_time']};entry['last_live_evidence']=[{k:sources[u][k] for k in ['url','status','checked_at']} for u in ([entry['primary_url']] if entry.get('primary_url') else [])+entry.get('related_urls',[]) if u in sources]
scope.update(updated_at=now,last_run_id=RID,other_current_use_candidates=pending,other_current_use_verified_non_asking=nonasking,other_current_use_verified_no_static_price=no_static,price_edits_blocked_by_api=7,total_price_templates_blocked=8,legacy_price_and_availability_templates_held=1,offer_scope_holds=holds,price_maintenance_scope_complete=False,known_current_portfolio_price_check_complete=False,known_current_portfolio_checked=50,known_current_portfolio_fully_verified=40,source_unverified_templates=sorted(affected),other_library_reconciliation_complete=False)
reg['properties']=[sources.get(p['url'],p) for p in reg['properties']]
if not any(p['url'].endswith('/vines-estate-swanson-auckland') for p in reg['properties']):reg['properties'].append(sources['https://www.thepropertyfactory.co.nz/property/vines-estate-swanson-auckland'])
reg['last_sync_run']=RID;man['updated_at']=now;idx.update(eligible_template_count=65,count=len(meta),old_job_paused=True,additional_current_use_candidates=len(pending))
if not any(t['id']==copy_id for t in reg['templates']):reg['templates'].append({'id':copy_id,'name':meta[copy_id]['name'],'subject':meta[copy_id]['subject'],'folder_id':meta[copy_id]['folder']['id'],'primary_url':'https://www.thepropertyfactory.co.nz/property/3-mountain-view-drive-wanaka','related_urls':[],'scope':'exact_stage_one_unit_offer','source_units':['25','1'],'template_purpose':'marketing','counts_as_enquiry_version':False,'route_key':None,'sync_enabled':True,'price_check_enabled':True,'price_scope_state':'eligible','reviewed_price_locations':'reviewed-price-locations.json','saved_html':str(R.relative_to(ROOT)/'discovery-bodies'/f'{copy_id}.html'),'nonprice_copy_review':str(R.relative_to(ROOT)/'new-current-use-unit-review.json')})
for name,d in [('active-price-scope.json',scope),('register.json',reg),('design-manifests.json',man),('price-inventory.json',idx)]:write(ROOT/name,d)
rows=read(R/'sheet-rows.json')['sheets'][0]['data'][0]['rowData'];comments={c['id']:c for c in read(R/'sheet-comments.json')['comments']};requests=read(PREV/'creation-requests-reconciled.json')
for q in requests:
 c=comments[q['comment_id']];matches=[(i+1,row['values']) for i,row in enumerate(rows) if len(row.get('values',[]))>1 and row['values'][1].get('formattedValue','').strip()==q['property'].strip()];assert len(matches)==1;num,row=matches[0];q.update(checked_in_run=RID,row=num,current_cell='K'+str(num),current_row_address=row[1]['formattedValue'],current_email_template_checkbox=row[10].get('userEnteredValue',{}).get('boolValue'),current_comment_state={k:c.get(k) for k in ['resolved','content','anchor','modifiedTime']},creation_performed=False)
vines=read(ROOT/'runs/20261209T021937Z-jess-request/request-proof.json');c=comments[vines['comment_id']];matched=[(i+1,row['values']) for i,row in enumerate(rows) if len(row.get('values',[]))>1 and row['values'][1].get('formattedValue','').strip()=='Vine Estates, Auckland'];assert len(matched)==1;num,row=matched[0];requests.append({'property':'Vine Estates, Auckland','canonical_property':'Vines Estate, Swanson, Auckland','comment_id':vines['comment_id'],'current_cell':'K'+str(num),'row':num,'current_email_template_checkbox':row[10].get('userEnteredValue',{}).get('boolValue'),'status':'completed_creation_request_both_enquiries_saved_previous_creation_run','templates':vines['templates'],'current_comment_state':{k:c.get(k) for k in ['resolved','content','anchor','modifiedTime']},'checked_in_run':RID,'creation_performed':False})
write(R/'creation-requests-reconciled.json',requests)
cap=read(ROOT/'price-edit-capabilities.json');cap.update(current_blocked_plan_evidence=str(R.relative_to(ROOT)/'dry-run.json'),last_known_capability_result_reused_in_run=RID);write(ROOT/'price-edit-capabilities.json',cap)
alerts=read(ROOT/'alerts.json')
for value in alerts['open'].values():value['last_rechecked_at']=now
alerts['open']['source-unavailable:28-warrington-street-st-albans-christchurch']['source_evidence']=str(R.relative_to(ROOT)/'live.json')
key='copy-review:3992739000253005213:unit-status-and-bathrooms';assert key not in alerts['open'];receipt=read(R/'slack-stage1-copy-alert-verification.json');assert receipt['readback_verified']
alerts['open'][key]={'state':'open','template_id':copy_id,'template_name':meta[copy_id]['name'],'source_url':'https://www.thepropertyfactory.co.nz/property/3-mountain-view-drive-wanaka','first_seen_at':now,'last_rechecked_at':now,'price_status':'Exact Unit25 and Unit1 prices match; no price change','issues':read(R/'new-current-use-unit-review.json')['nonprice_issues'],'comment_ts':receipt['comment_ts'],'evidence':str(R.relative_to(ROOT)/'new-current-use-unit-review.json')}
alerts.update(last_scope_run_id=RID,last_successful_update_at=now,delivery_verified=True,method='One new current-use factual-copy alert on existing canonical task; existing source/editor alerts deduplicated');write(ROOT/'alerts.json',alerts)
cloud_raw=read(R/'schedule-proof.json');cloud=cloud_raw.get('structuredContent',cloud_raw)['automations'][0];old_raw=read(R/'old-job-paused-proof.json');old=old_raw.get('structuredContent',old_raw)['automations'][0];assert cloud['is_enabled'] and not old['is_enabled']
assert sources['https://www.thepropertyfactory.co.nz/property/vines-estate-swanson-auckland']['headline_price']['low']==625000
summary={'run_id':RID,'completed_at':now,'scope':'Live active properties and confirmed in-use templates; creation separate; historical sweep stopped','metadata_discovered_including_drafts':len(meta),'confirmed_eligible_templates':65,'eligible_body_covered':65,'eligible_body_versions_match_fresh_metadata':True,'fresh_full_bodies_read':3,'additional_scope_hold_bodies_refreshed':1,'fresh_full_body_reads_total':4,'reused_matching_full_bodies':62,'newly_eligible_actual_use_templates':1,'fresh_external_template_versions_preserved':2,'mapped_asking_price_templates':65,'source_verified_price_mapped_templates':55,'current_static_price_templates_verified':47,'enquiry_portfolio_templates':50,'enquiry_price_fields_verified':190,'enquiry_price_fields_unverified':10,'exact_unit_asking_price_occurrences_verified':4,'source_unverified_templates':10,'nonprice_copy_review_holds':1,'additional_currency_templates_reviewed':33,'additional_current_use_no_static_price_templates':4,'source_listings_checked':len(live),'source_active_verified':sum(p['status']=='active' for p in live),'source_confirmed_sold':sum(p['status']=='sold_out' for p in live),'source_exceptions':sum(bool(p.get('stock_error')) or p['status']=='exception' for p in live),'price_edits_applied':0,'template_updates_applied':0,'api_price_edits_blocked':7,'api_blocked_ids':sorted(p['id'] for p in plan['planned_template_updates']),'total_price_templates_blocked':8,'legacy_price_and_availability_templates_held':1,'offer_scope_holds':3,'remaining_current_use_reconciliation_records':len(pending),'other_current_use_reconciliation_complete':False,'historical_body_sweep_resumed':False,'full_library_audit_complete':False,'new_or_worsened_problems':1,'sold_out_swaps':0,'slack_alerts_sent':1,'new_slack_tasks_created':0,'old_price_job_paused_confirmed':True,'cloud_owner_active':True,'emails_sent':0,'test_sends':0,'new_templates_created':0,'routing_changes':0,'generic_fallback_changes':0,'sheet_modified':False,'notification':'New StageOne campaign has correct prices but Unit1 UnderContract/Unit25 bathroom copy issues; prior source/editor/scope holds unchanged','next_run':cloud['next_run_time'],'cloud_environment_attached':bool(cloud.get('environments'))}
write(ROOT/'last-run.json',summary);write(R/'summary.json',summary);write(R/'deduplication-proof.json',{'price_and_legacy_card_problem_signatures_unchanged':True,'warrington404_unchanged_not_realerted':True,'new_problem_key':key,'single_canonical_comment_read_back':True,'new_sold_primary_or_comparison':False,'three_scope_hold_versions_unchanged':True})
(R/'report.md').write_text(f"""# Scoped price maintenance — {RID}

Newly actually-used native campaign {copy_id} “{meta[copy_id]['name']}” was read in full. Exact StageOne Unit25 $759,000 and Unit1 $1,050,000 match the live stock rows (four current asking-price occurrences). StageTwo $1,099,000 was not substituted. Unit1 is Under Contract; the campaign's last-chance/securable framing needs qualification. Unit25 says2bathrooms while live stock says2.5. Price-only maintenance preserved the native template/copy and flagged these two issues as one canonical Slack alert, read back. No remote edits/sends. Exact unit/stage price mappings now persist; a future change to the “original StageOne price” qualifier requires copy reconciliation.

65 eligible live/in-use templates, all full bodies at current server timestamp precision:62caches reused, two external newer versions and one newly eligible current-use body read. Rolleston generic/GolfLinks buyer newer versions preserved; no reversion. All50 enquiry templates attempted:190/200 asking-price locations verified,10 Warrington fields source-held.40modern templates fully current. Overall47templates' asking prices verified current,10source-held,8older-editor/legacy holds. One price-current template separately needs nonprice factual-copy review.

54exact source pages/public stock tables checked:52active,one known explicitly sold Meadowville with empty-table exception,one known Warrington404. The404 remains an exception, not sale proof; existing alert not repeated. New Vines source matches625k. No new price differences or sold-out swaps; no route pauses. Seven older-editor plans, legacy Spreydon hold and three scope decisions unchanged. No changed-template link/renderQA required because no remote saves.

335broader reconciliation records remain held;33non-asking-currency and4no-price reviews remain separate. Fixed maintained-use aging: crossing30days does not expire a previously established actual-use template. Oxford remains maintained with aged-use evidence visible, not retired/removed solely by recency. Discovery remains dynamic, not a historical full-body sweep.

Ten sheet request records reconciled, including Vines already completed in the separate creation run. No templates created or checkbox/comment changes. No emails, test sends, activation, new routes or generic-rule changes. Old price job paused; cloud owner enabled, next {cloud['next_run_time']}. All run records/alerts/source/reverse mappings committed on main.
""")
print(json.dumps(summary))

