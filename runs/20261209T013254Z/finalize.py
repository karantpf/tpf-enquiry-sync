from pathlib import Path
from lxml import html
import json,datetime,hashlib
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent;RID=R.name;PREV=ROOT/'runs/20261208T132723Z';now=datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def stamp(v):return int(datetime.datetime.fromisoformat(v.replace('Z','+00:00')).timestamp())
idx=read(ROOT/'price-inventory.json');byid={t['id']:t for t in idx['templates']};meta={t['id']:t for t in read(R/'metadata.json')};scope=read(ROOT/'active-price-scope.json');reg=read(ROOT/'register.json');man=read(ROOT/'design-manifests.json');manifest={m['id']:m for m in man['templates']};live=read(R/'live.json');sources={p['url']:p for p in live};plan=read(R/'dry-run.json');previous=read(PREV/'dry-run.json');mapped={t['id']:t for t in plan['mapped_templates']};blocked={t['id'] for t in plan['planned_template_updates']+plan['held_template_updates']};eligible=[t for t in idx['templates'] if t.get('price_scope_state')=='eligible']
affected={x['id'] for x in plan['mapping_exceptions']};assert len(eligible)==len(mapped)==62 and len(blocked)==8 and len(affected)==10;assert all(x.get('property','').endswith('/28-warrington-street-st-albans-christchurch') for x in plan['mapping_exceptions'])
assert all(p.get('known_api_write_blocker') for p in plan['planned_template_updates'])
def signatures(p):return {t['id']:t.get('replacements',t.get('price_changes')) for t in p['planned_template_updates']+p['held_template_updates']}
assert signatures(plan)==signatures(previous),'New/worsened price issue needs review'
fields=[];reverse={}
for t in eligible:
 d=read(ROOT/t['body_cache']);assert stamp(d['modified_time'])==stamp(meta[t['id']]['modified_time']);body=d.get('mail_content') or d['content'];assert isinstance(body,str)
 t['price_audit']={'run_id':RID,'checked_at':now,'state':'partially_unverified_source_unavailable' if t['id'] in affected else 'source_verified_price_edit_blocked_by_api' if t['id'] in blocked else 'verified_current','body_cache_reused_at_current_server_version':True,'fresh_current_body_read':False,'source_evidence':str(R.relative_to(ROOT)/'live.json')}
 item=mapped[t['id']]
 if t['id'] in manifest:
  tree=html.fromstring(body);m=manifest[t['id']]
  for e in item['evidence']:
   assert e['old']==e['current'];xp=e.get('xpath') or m['header_price_xpath'];ns=tree.xpath(xp);assert len(ns)==1 and ns[0].text_content().strip()==e['current'];fields.append({'id':t['id'],'xpath':xp,'value':e['current'],'urls':e.get('urls',[e.get('url')])})
  m['last_price_check_run']=RID;m['last_price_checked_at']=now
  for rr in reg['templates']:
   if rr['id']==t['id']:rr.update(last_price_check_run=RID,last_price_checked_at=now)
 for e in item['evidence']:
  for u in e.get('urls',[e.get('url')]):
   if u:reverse.setdefault(u,[]).append({'template_id':t['id'],'scope':e['scope'],'xpath':e.get('xpath'),'verified_price':e.get('current'),'state':'source_verified_legacy_edit_blocked' if t['id'] in blocked else 'verified_current'})
assert len(fields)==182 and len({f['id'] for f in fields})==48
write(R/'portfolio-verification.json',{'templates_attempted':48,'templates_fully_verified':38,'fields_total':192,'fields_verified':182,'fields_unverified':10,'fields':fields,'errors':plan['mapping_exceptions']});write(ROOT/'reverse-price-mappings.json',{'run_id':RID,'properties':reverse})
write(R/'body-version-check.json',{'eligible':62,'fresh_full_bodies':0,'matching_complete_caches':62,'covered':62,'pending':[],'other_current_use_discovery_bodies_reviewed':0});write(R/'eligible-body-queue.json',[])
holds=read(PREV/'scope-holds.json')
for h in holds:assert stamp(h['body_version'])==stamp(meta[h['id']]['modified_time']);h['last_checked_at']=now
write(R/'scope-holds.json',holds)
candidates=read(R/'current-use-candidates.json');reconciled=read(R/'current-use-reconciliation.json');nonasking=[x for x in reconciled if x['state']=='verified_non_asking_currency'];no_static=[x for x in reconciled if x['state']=='verified_no_static_asking_price'];pending=[x for x in candidates+reconciled if x['state'] not in ['verified_non_asking_currency','verified_no_static_asking_price'] and x['id'] not in mapped]
assert len(nonasking)==33 and len(no_static)==4 and len(pending)==335
for entry in scope['templates']:
 if entry['id'] not in mapped:continue
 entry['zoho_usage']={k:meta[entry['id']].get(k) for k in ['active','associated','last_used_time']};entry['last_live_evidence']=[{k:sources[u][k] for k in ['url','status','checked_at']} for u in ([entry['primary_url']] if entry.get('primary_url') else [])+entry.get('related_urls',[]) if u in sources]
scope.update(updated_at=now,last_run_id=RID,other_current_use_candidates=pending,other_current_use_verified_non_asking=nonasking,other_current_use_verified_no_static_price=no_static,price_edits_blocked_by_api=7,total_price_templates_blocked=8,legacy_price_and_availability_templates_held=1,offer_scope_holds=holds,price_maintenance_scope_complete=False,known_current_portfolio_price_check_complete=False,known_current_portfolio_checked=48,known_current_portfolio_fully_verified=38,source_unverified_templates=sorted(affected),other_library_reconciliation_complete=False)
reg['properties']=[sources.get(p['url'],p) for p in reg['properties']];reg['last_sync_run']=RID;man['updated_at']=now;idx.update(eligible_template_count=62,count=len(meta),old_job_paused=True,additional_current_use_candidates=len(pending))
for name,d in [('active-price-scope.json',scope),('register.json',reg),('design-manifests.json',man),('price-inventory.json',idx)]:write(ROOT/name,d)
rows=read(R/'sheet-rows.json')['sheets'][0]['data'][0]['rowData'];comments={c['id']:c for c in read(R/'sheet-comments.json')['comments']};requests=read(PREV/'creation-requests-reconciled.json')
for q in requests:
 c=comments[q['comment_id']];matches=[(i+1,row['values']) for i,row in enumerate(rows) if len(row.get('values',[]))>1 and row['values'][1].get('formattedValue','').strip()==q['property'].strip()];assert len(matches)==1,(q['property'],matches);num,row=matches[0];q.update(checked_in_run=RID,row=num,current_cell='K'+str(num),current_row_address=row[1]['formattedValue'],current_email_template_checkbox=row[10].get('userEnteredValue',{}).get('boolValue'),current_comment_state={k:c.get(k) for k in ['resolved','content','anchor','modifiedTime']},creation_performed=False)
write(R/'creation-requests-reconciled.json',requests)
cap=read(ROOT/'price-edit-capabilities.json');cap.update(current_blocked_plan_evidence=str(R.relative_to(ROOT)/'dry-run.json'),last_known_capability_result_reused_in_run=RID);write(ROOT/'price-edit-capabilities.json',cap)
alerts=read(ROOT/'alerts.json')
for value in alerts['open'].values():value['last_rechecked_at']=now
alert_key='source-unavailable:28-warrington-street-st-albans-christchurch'
assert alert_key not in alerts['open'],'Existing alert must be updated/deduplicated, not added again'
receipt=read(R/'slack-source-alert-verification.json');assert receipt['readback_verified']
alerts['open'][alert_key]={'state':'open','problem':'Exact live listing returns HTTP404 after bounded retries; current source prices unverified; never treated as a sale','url':'https://www.thepropertyfactory.co.nz/property/28-warrington-street-st-albans-christchurch','first_seen_at':now,'last_rechecked_at':now,'run_id':RID,'templates':read(R/'warrington-affected-templates.json'),'action_needed':'Restore page or confirm exact replacement canonical listing URL; preserve saved prices and routes meanwhile','comment_ts':receipt['comment_ts'],'source_evidence':str(R.relative_to(ROOT)/'live.json')}
alerts.update(last_scope_run_id=RID,last_successful_update_at=now,delivery_verified=True,method='One new source exception comment on the existing canonical task, read back')
alerts['last_deduplication_check']={'run_id':RID,'new_or_worsened_problems':1,'notification_sent':True,'evidence':str(R.relative_to(ROOT)/'deduplication-proof.json')};write(ROOT/'alerts.json',alerts)
cloud_raw=read(R/'schedule-proof.json');cloud=cloud_raw.get('structuredContent',cloud_raw)['automations'][0];old_raw=read(R/'old-job-paused-proof.json');old=old_raw.get('structuredContent',old_raw)['automations'][0];assert cloud['is_enabled'] and not old['is_enabled']
diff=read(R/'source-differences.json');status_changes=[]
assert {d['url'].rsplit('/',1)[-1] for d in diff}=={'3-mountain-view-drive-wanaka','28-warrington-street-st-albans-christchurch'}
for item in diff:
 if sources[item['url']]['status']=='exception':
  assert '404' in sources[item['url']]['error'];continue
 assert set(item['changes'])=={'stock_rows'}
 change=item['changes']['stock_rows'];key=lambda row:str(row.get('Unit/Lot',row.get('Lot Number',row.get('Lot'))));oldrows={key(x):x for x in change['old']}
 for row in change['new']:
  prior=oldrows[key(row)];assert row.get('Price')==prior.get('Price')
  if row.get('Status')!=prior.get('Status'):status_changes.append({'url':item['url'],'unit':key(row),'old':prior.get('Status'),'new':row.get('Status'),'asking_price':row.get('Price')})
 assert sources[item['url']]['status']=='active'
write(R/'stock-status-changes.json',status_changes)
summary={'stock_status_changes':len(status_changes),'run_id':RID,'completed_at':now,'scope':'live active properties and confirmed in-use templates; creation separate; historical sweep stopped','metadata_discovered_including_drafts':len(meta),'confirmed_eligible_templates':62,'eligible_body_covered':62,'eligible_body_versions_match_fresh_metadata':True,'fresh_full_bodies_read':0,'reused_matching_full_bodies':62,'additional_current_use_discovery_bodies_reviewed':0,'mapped_asking_price_templates':62,'source_verified_price_mapped_templates':52,'current_static_price_templates_verified':44,'no_static_price_templates_in_maintained_property_scope':0,'additional_current_use_no_static_price_templates':4,'enquiry_portfolio_templates':48,'enquiry_price_fields_verified':182,'enquiry_price_fields_unverified':10,'source_unverified_templates':10,'additional_currency_templates_reviewed':33,'source_listings_checked':len(live),'source_active_verified':sum(p['status']=='active' for p in live),'source_confirmed_sold':sum(p['status']=='sold_out' for p in live),'source_exceptions':sum(bool(p.get('stock_error')) or p['status']=='exception' for p in live),'price_edits_applied':0,'template_updates_applied':0,'api_price_edits_blocked':7,'api_blocked_ids':sorted(p['id'] for p in plan['planned_template_updates']),'total_price_templates_blocked':8,'legacy_price_and_availability_templates_held':1,'offer_scope_holds':3,'remaining_current_use_reconciliation_records':len(pending),'other_current_use_reconciliation_complete':False,'historical_body_sweep_resumed':False,'full_library_audit_complete':False,'new_or_worsened_problems':1,'sold_out_swaps':0,'slack_alerts_sent':1,'new_slack_tasks_created':0,'old_price_job_paused_confirmed':True,'cloud_owner_active':True,'emails_sent':0,'test_sends':0,'new_templates_created':0,'routing_changes':0,'generic_fallback_changes':0,'sheet_modified':False,'notification':'New Warrington404 source exception blocks10 templates; existing price/editor/scope holds unchanged','next_run':cloud['next_run_time'],'cloud_environment_attached':bool(cloud.get('environments'))}
write(ROOT/'last-run.json',summary);write(R/'summary.json',summary);write(R/'deduplication-proof.json',{'price_and_legacy_card_problem_signatures_unchanged':True,'new_source_exception':'28 Warrington Street HTTP404','affected_templates':sorted(affected),'new_sold_primary_or_comparison':False,'new_or_worsened_problems':1,'slack_notification_required':True,'single_canonical_comment_read_back':True,'three_scope_hold_versions_unchanged':True})
(R/'report.md').write_text(f"""# Scoped price maintenance — {RID}

NEW: 28 Warrington Street, St Albans, Christchurch returns HTTP404 after bounded retries. Its exact URL remains in the fresh live sitemap; no replacement URL inferred. This is a source exception, NEVER sale proof. Current price verification is blocked for its investor primary enquiry and nine comparison-card templates. Saved prices/cards/routes preserved; no card swaps or pauses. One deduplicated comment naming all10 affected templates was added to the existing canonical Slack task and read back. Action: restore the page or confirm its exact replacement canonical listing URL.

62 maintained live/in-use templates have complete cached bodies matching current server timestamps, including the newly saved Rutherford buyer enquiry. No full-body refresh required. All48 modern enquiry templates attempted:182 asking-price fields verified against fresh live sources,10 Warrington locations unverified;38 modern templates fully current. Of62 mapped templates,44 are verified current,10 have an unavailable source and8 have pre-existing editor/legacy holds. Seven older-editor price plans and one legacy Spreydon availability hold remain unchanged. Three separate offer-scope decisions remain on unchanged versions. No remote saves or changed-template link/render QA. Recent caption/design/native tokens/financial figures preserved. No retry of unchanged known NOT_SUPPORTED edits.

53 exact live listings/public stock tables checked:51active,one previously known explicitly sold Meadowville comparison with a separate empty-stock exception,one Warrington404 exception. Failed sources retried only within bounds and failure history retained. Mountain View has six non-Sold status transitions with unchanged prices; no newly sold-out primary/comparison. Under Contract/Reserved prices retained until Sold.

1785 metadata entries discovered, including drafts.33 financial/historical currency and4 no-static-price current-use classifications remain current. Broader reconciliation remains incomplete with335 records. A still-active Wanaka Stage1 Update record fell outside the30-day discovery window; it was retained as unresolved, never inferred retired. Helper now preserves such pending records. No historical body sweep or full-library price clearance.

Nine prior creation request rows/comments reconciled, with no new instructions or creation during price maintenance. The separate enquiry-coverage audit/gaps remain preserved. No emails/test sends, new templates, sheet edits, activation, new routes or generic-rule changes. Other price job confirmed paused; cloud owner enabled, next run {cloud['next_run_time']}. Evidence/coverage/alerts committed on main.
""")
print(json.dumps(summary))
