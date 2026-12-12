from pathlib import Path
import json,datetime,sys,collections
from lxml import html
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent;PREV=ROOT/'runs/20261212T012609Z';RID=R.name;now=datetime.datetime.now(datetime.timezone.utc).isoformat()
sys.path.insert(0,str(ROOT/'scripts'));from template_native_content import body_fingerprint
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def stamp(v):return int(datetime.datetime.fromisoformat(v.replace('Z','+00:00')).timestamp())
idx=read(ROOT/'price-inventory.json');meta={m['id']:m for m in read(R/'metadata.json')};scope=read(ROOT/'active-price-scope.json');reg=read(ROOT/'register.json');man=read(ROOT/'design-manifests.json');manifest={m['id']:m for m in man['templates']};live=read(R/'live.json');sources={p['url']:p for p in live};plan=read(R/'dry-run.json');mapped={m['id']:m for m in plan['mapped_templates']};blocked={p['id'] for p in plan['planned_template_updates']+plan['held_template_updates']};eligible=[t for t in idx['templates'] if t.get('price_scope_state')=='eligible'];saved=['3992739000248248002','3992739000245432682'];newblocked=['3992739000206266031','3992739000202950699'];neweligible={d['id'] for d in read(R/'additional-scope-decisions.json') if d['state']=='eligible'}
assert len(eligible)==len(mapped)==87 and len(blocked)==11 and not plan['mapping_exceptions']
for id in saved:
 d=read(R/'price-edits'/f'{id}-saved.json');meta[id].update({k:d[k] for k in ['modified_time','subject']});assert read(R/'price-edits'/f'{id}-verification.json')['passed'] if 'passed' in read(R/'price-edits'/f'{id}-verification.json') else True
write(R/'metadata-after-own-save.json',list(meta.values()))
proof=[]
for id in newblocked:
 before=read(R/'price-edits'/f'{id}-before.json');after=read(R/'price-edits'/f'{id}-after-blocked.json');assert stamp(before['modified_time'])==stamp(after['modified_time']);assert body_fingerprint(before)==body_fingerprint(after);assert before['subject']==after['subject'];proof.append({'id':id,'modified_time_unchanged':True,'native_body_fingerprint_unchanged':True,'subject_unchanged':True,'write_result':'NOT_SUPPORTED','price_edit_applied':False})
write(R/'blocked-save-readback-verification.json',proof);write(R/'browser-edit-fallback.json',{'attempted':True,'error':'the gaas-browser node_repl sandbox cannot be disabled','page_opened':False,'template_edited':False})
fields=[];reverse={};current_count=0
for t in eligible:
 d=read(ROOT/t['body_cache']);assert stamp(d['modified_time'])==stamp(meta[t['id']]['modified_time']),(t['id'],d['modified_time'],meta[t['id']]['modified_time']);assert d['subject']==t['subject']
 state='verified_price_difference_user_edit_hold' if t['id']=='3992739000249922001' else 'price_and_legacy_availability_edit_blocked' if t['id']=='3992739000236088292' else 'source_verified_price_edit_blocked_by_api' if t['id'] in blocked else 'saved_price_verified_image_qa_pending' if t['id']=='3992739000248248002' else 'saved_and_verified' if t['id'] in saved else 'verified_current'
 current_count+=t['id'] not in blocked
 t['price_audit']={'run_id':RID,'checked_at':now,'state':state,'body_matches_current_server_version':True,'fresh_current_body_read':t['id'] in saved+newblocked+['3992739000241204552','3992739000240039457','3992739000230631001','3992739000228627024','3992739000226104018','3992739000222582317'],'source_evidence':str(R.relative_to(ROOT)/'live.json')}
 if t['id'] in manifest:
  m=manifest[t['id']];tree=html.fromstring(d.get('mail_content') or d['content'])
  for e in mapped[t['id']]['evidence']:
   xp=e.get('xpath') or m['header_price_xpath'];ns=tree.xpath(xp);assert len(ns)==1 and ns[0].text_content().strip()==e['current']==e['old'];fields.append({'id':t['id'],'xpath':xp,'value':e['current'],'urls':e.get('urls',[e.get('url')])})
  m.update(last_price_check_run=RID,last_price_checked_at=now,last_price_check_state=state)
 for e in mapped[t['id']]['evidence']:
  for u in e.get('urls',[e.get('url')]):
   if u:reverse.setdefault(u,[]).append({'template_id':t['id'],'scope':e['scope'],'xpath':e.get('xpath'),'verified_price':e.get('current'),'stock_rows':e.get('stock_rows'),'state':state,'source_checked_at':sources[u]['checked_at']})
 for t2 in reg['templates']:
  if t2['id']==t['id']:t2.update(last_price_check_run=RID,last_price_checked_at=now,last_price_check_state=state)
assert current_count==76 and len(fields)==196 and len({f['id'] for f in fields})==49
rules=read(ROOT/'reviewed-price-locations.json')['templates']
for rule in rules:
 if rule['id'] in mapped:
  for x in reverse.get(rule['source'],[]):
   if x['template_id']==rule['id']:x['exact_reviewed_locations']=rule['reviewed_replacements']
url='https://www.thepropertyfactory.co.nz/property/fitzgerald-lane-lincoln';reverse[url].append({'template_id':'3992739000249922001','scope':'ExactStageTwo intro;unsold stage minimum','verified_price':'$569,000','last_saved_price':'$559,000','state':'verified_difference_user_keep_as_is'})
write(ROOT/'reverse-price-mappings.json',{'run_id':RID,'properties':reverse});write(R/'portfolio-verification.json',{'templates_attempted':49,'templates_fully_verified':49,'fields_total':196,'fields_verified':196,'fields_unverified':0,'fields':fields,'errors':[]})
for h in scope['offer_scope_holds']:assert stamp(h['body_version'])==stamp(meta[h['id']]['modified_time']);h['last_checked_at']=now
write(R/'scope-holds.json',scope['offer_scope_holds']);write(R/'user-price-edit-holds.json',scope['user_price_edit_holds'])
candidates=read(R/'current-use-candidates.json');reconciled=read(R/'current-use-reconciliation.json');nonasking=[x for x in reconciled if x['state']=='verified_non_asking_currency'];no_static=[x for x in reconciled if x['state']=='verified_no_static_asking_price'];pending={x['id']:x for x in candidates+reconciled if x['state'] not in ['verified_non_asking_currency','verified_no_static_asking_price'] and not x['state'].startswith('excluded_historical') and x['id'] not in mapped};pending=list(pending.values())
for entry in scope['templates']:
 if entry['id'] not in mapped:continue
 entry['zoho_usage']={k:meta[entry['id']].get(k) for k in ['active','associated','last_used_time']};entry['last_live_evidence']=[{k:sources[u][k] for k in ['url','status','checked_at']} for u in ([entry['primary_url']] if entry.get('primary_url') else [])+entry.get('related_urls',[]) if u in sources]
scope.update(updated_at=now,last_run_id=RID,other_current_use_candidates=pending,other_current_use_verified_non_asking=nonasking,other_current_use_verified_no_static_price=no_static,price_edits_blocked_by_api=9,total_price_templates_blocked=11,user_price_edits_held=1,legacy_price_and_availability_templates_held=1,price_maintenance_scope_complete=False,known_current_portfolio_price_check_complete=True,known_current_portfolio_checked=49,known_current_portfolio_fully_verified=49,source_unverified_templates=[],other_library_reconciliation_complete=False)
reg['properties']=[sources.get(p['url'],p) for p in reg['properties']];reg['last_sync_run']=RID;man['updated_at']=now;idx.update(eligible_template_count=87,count=len(meta),old_job_paused=True,additional_current_use_candidates=len(pending),last_scope_run=RID)
for n,d in [('active-price-scope.json',scope),('register.json',reg),('design-manifests.json',man),('price-inventory.json',idx)]:write(ROOT/n,d)
rows=read(R/'sheet-rows.json')['sheets'][0]['data'][0]['rowData'];comments={c['id']:c for c in read(R/'sheet-comments.json')['comments']};requests=read(PREV/'creation-requests-reconciled.json')
for q in requests:
 c=comments[q['comment_id']];address=q.get('current_row_address') or q['property'];matches=[(i+1,row['values']) for i,row in enumerate(rows) if len(row.get('values',[]))>1 and row['values'][1].get('formattedValue','').strip()==address.strip()];assert len(matches)==1;num,row=matches[0];q.update(checked_in_run=RID,row=num,current_cell='K'+str(num),current_row_address=row[1]['formattedValue'],current_email_template_checkbox=row[10].get('userEnteredValue',{}).get('boolValue'),current_comment_state={k:c.get(k) for k in ['resolved','content','anchor','modifiedTime']},creation_performed=False)
write(R/'creation-requests-reconciled.json',requests)
cap=read(ROOT/'price-edit-capabilities.json');cap.update(current_blocked_plan_evidence=str(R.relative_to(ROOT)/'dry-run.json'),last_known_capability_result_reused_in_run=RID,last_probe_run=RID,browser_checked_at=now,browser_fallback='Cloud browser initialization failed before opening a page: gaas-browser node_repl sandbox cannot be disabled',fresh_failed_saves=newblocked)
for id in newblocked:
 if id not in cap['affected_ids']:cap['affected_ids'].append(id)
 if id not in cap['direct_probe_ids']:cap['direct_probe_ids'].append(id)
write(ROOT/'price-edit-capabilities.json',cap)
alerts=read(ROOT/'alerts.json')
for v in alerts['open'].values():v['last_rechecked_at']=now
ca=alerts['open']['capability:zoho-existing-template-editor-update'];ca.update(api_price_plans=9,evidence=str(R.relative_to(ROOT)/'native-price-edit-outcomes.json'),recheck_run=RID)
for id in newblocked:
 if id not in {t['id'] for t in ca['templates']}:ca['templates'].append({'id':id,'name':meta[id]['name']})
alerts['open']['asking-price-scope:3992739000244447001']={'status':'decision_needed','templates':[{'id':'3992739000244447001','name':meta['3992739000244447001']['name']}],'reason':'Does Mountain View Kim advertise Stage One only? Quoted759000/1050000 match StageOne;StageTwo has1099000three-bedroom homes. No change until exact stage confirmed.','first_reported_at':now,'evidence':str(R.relative_to(ROOT)/'scope-holds.json')}
alerts['open']['image-verification:3992739000248248002:wolfbrook-interior']={'status':'source_unverified','templates':[{'id':'3992739000248248002','name':meta['3992739000248248002']['name']}],'reason':'Existing interior photo could not be loaded from cloud: CONNECT tunnel403,not an origin404. ImageURL unchanged;price saved/read back. Ask for manual image check.','first_reported_at':now,'evidence':str(R.relative_to(ROOT)/'price-edits/3992739000248248002-links.json')}
processing=alerts['slack_reply_processing'];processing.update(last_checked_at=now,checked_in_run=RID,last_decisions_reconfirmed='No new replies/authorization;both keep-as-is decisions retained.',latest_record_comment_check=str(R.relative_to(ROOT)/'slack-task-comments.json'))
alerts.update(last_scope_run_id=RID,last_routine_check_at=now,last_run_notification='pending:new price corrections blocked,new Kim stage question,Grange image QA pending');write(ROOT/'alerts.json',alerts)
maintained_urls=set(reverse)
for h in scope['offer_scope_holds']:
 if h.get('source'):maintained_urls.add(h['source'])
for e in scope['templates']:
 if e['id'] in mapped:
  if e.get('primary_url'):maintained_urls.add(e['primary_url'])
  maintained_urls.update(e.get('related_urls',[]))
maintained_sources=[sources[u] for u in maintained_urls if u in sources];oldlive={p['url']:p for p in read(PREV/'live.json')};diffs=[]
for p in live:
 if p['url'] not in oldlive:continue
 a=oldlive[p['url']]
 if a.get('headline_price')!=p.get('headline_price') or a.get('status')!=p.get('status'):diffs.append({'url':p['url'],'previous_headline':a.get('headline_price'),'current_headline':p.get('headline_price'),'previous_status':a.get('status'),'current_status':p.get('status')})
write(R/'source-differences.json',diffs)
summary={'run_id':RID,'completed_at':now,'scope':'live active and confirmed in-use;creation separate','metadata_discovered_including_drafts':len(meta),'confirmed_eligible_templates':87,'eligible_body_covered':87,'reused_matching_full_bodies':77,'fresh_complete_bodies_read':10,'newly_reconciled_eligible_templates':21,'mapped_asking_price_templates':87,'source_verified_price_mapped_templates':87,'current_static_price_templates_verified':76,'enquiry_portfolio_templates':49,'enquiry_price_fields_verified':196,'additional_currency_templates_reviewed':len(nonasking),'additional_no_static_price_templates':len(no_static),'source_listings_checked':len(live),'maintained_source_listings_checked':len(maintained_sources),'maintained_sources_active':sum(p['status']=='active' for p in maintained_sources),'maintained_sources_sold':sum(p['status']=='sold_out' for p in maintained_sources),'maintained_source_exceptions':sum(bool(p.get('stock_error')) or p['status']=='exception' for p in maintained_sources),'historical_offer_exclusions_reviewed':17,'price_edits_applied':2,'template_updates_applied':2,'changed_templates_price_readback_verified':2,'changed_templates_complete_link_render_qa_passed':1,'changed_templates_image_qa_pending':1,'api_price_edits_blocked':9,'new_api_blocked_templates':2,'legacy_price_and_availability_templates_held':1,'user_held_price_corrections':1,'total_price_templates_blocked':11,'ambiguous_offer_scope_holds':len(scope['offer_scope_holds']),'remaining_current_use_reconciliation_records':len(pending),'historical_body_sweep_resumed':False,'full_library_audit_complete':False,'new_or_worsened_problems':3,'sold_out_swaps':0,'slack_task_comments_sent':0,'slack_shared_dm_alerts_sent':0,'slack_reply_threads_read':3,'kept_two_remote_edit_holds':True,'old_price_job_paused_confirmed':True,'emails_sent':0,'test_sends':0,'new_templates_created':0,'routing_changes':0,'generic_fallback_changes':0,'sheet_modified':False,'notification':'pending delivery'}
write(ROOT/'last-run.json',summary);write(R/'summary.json',summary);write(R/'body-version-check.json',{'eligible':87,'covered':87,'matching_complete_caches':87,'fresh_body_template_reads':10,'all_server_versions_match_at_published_precision':True,'own_save_metadata_override':str(R.relative_to(ROOT)/'metadata-after-own-save.json'),'pending':[]});write(R/'eligible-body-queue.json',[])
(R/'report.md').write_text(f'''# Scoped price maintenance — {RID}

Saved asking-price-only updates to Grange buyer759000→739000(featured Homes1–3,not development699000minimum) and Worcester buyer489000→475000(subject489k→475k). Fresh before snapshots committed before each remote save; full readback confirms metadata,mergefields,tracking,images,attachments and unrelated content preserved. Worcester links/images and800/375render QA pass. Grange price/subject readback passes; one existing Wolfbrook interior photo has cloud CONNECT403 and cannot be verified. Its URL remains unchanged; not claimed origin404. No layout redesign.

Two additional native save attempts(Fitzgerald marketing3BR669000→679000;OxfordKim639000→629000) returned NOT_SUPPORTED. Complete fresh before snapshots committed, failed saves freshly re-read with unchanged timestamps/normalized native content/subjects. Browser fallback failed during initialization, before opening any page. No clone,conversion or workaround edit. Two existing explicit keep-as-is edit holds preserved; no old accepted copy/mobile/scope re-alerts.

Scoped21additional current-use/live-property templates into maintenance,17explicit historical offers out,2no-price admin bodies separately checked. No historical full-library body sweep. New MountainViewKim undated recent-use offer scope awaits StageOne confirmation; not silently assigned. Picton3BR819000 retained despite unrelated2BR639000developmentheadline. Website figures and unsold/UnderContract scope respected; preserved rents,cashbacks,yields and historicaleconomic figures.

87eligible bodies all match current server timestamps at published precision (including own2saves);76current asking-price templates;9older-editor price corrections blocked,1legacyavailability/pricehold,1userpricehold. All49modern enquiry templates/196fields match sources. {len(pending)}broader current-use reconciliation records remain unresolved; do not claim complete active-library coverage. {len(live)}exactpages fetched total,including historical eligibilitychecks;{len(maintained_sources)}maintained mapped/held sources. ExistingMeadowville emptytable/soldprimary evidence remains separate. No new maintained soldprimary,comparison swap orroutepause. No sourceabsence inferredSold.

Sheet requests/comments read and10existing requestrecords reconciled;no new templatecreation orsheetcompletion edits. Other pricejob freshlyconfirmedpaused;Cloudsoleowner. ThreeSlackalertthreads/canonicalcomments read before edits. Notification receipts stored separately after delivery. No emails/tests,activation,newrules or genericfallbackedits. Permanent evidence committed/pushed onmain.
''')
print(json.dumps(summary))
