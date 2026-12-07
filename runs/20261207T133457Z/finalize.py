from pathlib import Path
from lxml import html
import json,datetime,hashlib,collections
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent;RID=R.name;PREV=ROOT/'runs/20261207T012816Z';now=datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def version(v):return int(datetime.datetime.fromisoformat(v.replace('Z','+00:00')).timestamp())
idx=read(ROOT/'price-inventory.json');byid={t['id']:t for t in idx['templates']};meta={t['id']:t for t in read(R/'metadata.json')};man=read(ROOT/'design-manifests.json');manifest={t['id']:t for t in man['templates']};reg=read(ROOT/'register.json');scope=read(ROOT/'active-price-scope.json');live=read(R/'live.json');sources={p['url']:p for p in live};plan=read(R/'dry-run.json');previous_plan=read(PREV/'post-dry-run.json');eligible=[t for t in idx['templates'] if t.get('price_scope_state')=='eligible'];blocked={t['id'] for t in plan['planned_template_updates']}|{t['id'] for t in plan['held_template_updates']};mapped={t['id']:t for t in plan['mapped_templates']};schedule=read(R/'schedule-proof.json')
assert len(eligible)==59 and len(mapped)==59 and len(blocked)==8 and not plan['mapping_exceptions'];assert all(t.get('known_api_write_blocker') for t in plan['planned_template_updates']);assert read(R/'legacy-probe-verification.json')['unchanged'];assert schedule['cloud']['enabled'] and not schedule['old_job']['enabled'];assert read(R/'slack-alert-verification.json')['readback']
pending=[];fresh={p.stem for p in (R/'body-cache-before').glob('*.json')}
for t in eligible:
 d=read(ROOT/t['body_cache']);assert version(d['modified_time'])==version(meta[t['id']]['modified_time']);assert isinstance(d.get('mail_content') or d.get('content'),str)
 t['price_audit']={'run_id':RID,'checked_at':now,'state':'source_verified_price_edit_blocked_by_api' if t['id'] in blocked else 'verified_current','body_cache_reused_at_current_server_version':t['id'] not in fresh,'fresh_current_body_read':t['id'] in fresh,'source_evidence':str(R.relative_to(ROOT)/'live.json')}
(R/'eligible-body-queue.json').write_text('[]\n');write(R/'body-version-check.json',{'eligible':59,'fresh_full_bodies':len(fresh),'matching_complete_caches':59-len(fresh),'covered':59,'pending':[]})
fields=[];reverse={};curr=R/'current-bodies';curr.mkdir(exist_ok=True)
for t in plan['mapped_templates']:
 d=read(ROOT/byid[t['id']]['body_cache']);body=d.get('mail_content') or d['content']
 if t['id'] in manifest:
  m=manifest[t['id']];tree=html.fromstring(body)
  for e in t['evidence']:
   assert e['old']==e['current'];xp=e.get('xpath') or m['header_price_xpath'];ns=tree.xpath(xp);assert len(ns)==1 and ns[0].text_content().strip()==e['current'];fields.append({'id':t['id'],'xpath':xp,'value':e['current'],'urls':e.get('urls',[e.get('url')])})
  if t['id'] in fresh:
   out=curr/(t['id']+'.html');out.write_text(body);saved=str(out.relative_to(ROOT));m.update(subject=d['subject'],saved_html=saved,sha256=hashlib.sha256(body.encode()).hexdigest(),verified_at=now,current_body_read_run=RID,latest_external_version_preserved=True)
   for rr in reg['templates']:
    if rr['id']==t['id']:rr.update(subject=d['subject'],saved_html=saved,current_snapshot=saved,current_sha256=m['sha256'],last_verified_at=now)
   for s in scope['templates']:
    if s['id']==t['id']:s.update(saved_html=saved,current_server_modified_time=d['modified_time'])
 for e in t['evidence']:
  for u in e.get('urls',[e.get('url')]):
   if u:reverse.setdefault(u,[]).append({'template_id':t['id'],'scope':e['scope'],'xpath':e.get('xpath'),'verified_price':e.get('current'),'state':'source_verified_legacy_edit_blocked' if t['id'] in blocked else 'verified_current'})
assert len(fields)==184
write(R/'portfolio-verification.json',{'templates':46,'fields_verified':len(fields),'fields':fields,'errors':[]});write(ROOT/'reverse-price-mappings.json',{'run_id':RID,'properties':reverse})
holds=read(PREV/'scope-holds.json')
for h in holds:assert version(h['body_version'])==version(meta[h['id']]['modified_time']);h['last_checked_at']=now
write(R/'scope-holds.json',holds)
candidates=read(R/'current-use-candidates.json');reconciled=read(R/'current-use-reconciliation.json');nonasking=[v for v in reconciled if v['state']=='verified_non_asking_currency'];pending=[t for t in candidates+reconciled if t['state']!='verified_non_asking_currency' and t['id'] not in mapped]
for s in scope['templates']:
 if s['id'] not in mapped:continue
 s['zoho_usage']={k:meta[s['id']].get(k) for k in ['active','associated','last_used_time']};s['last_live_evidence']=[{k:sources[u][k] for k in ['url','status','checked_at']} for u in ([s['primary_url']] if s.get('primary_url') else [])+s.get('related_urls',[]) if u in sources]
scope.update(updated_at=now,last_run_id=RID,other_current_use_candidates=pending,other_current_use_verified_non_asking=nonasking,price_edits_blocked_by_api=7,total_price_templates_blocked=8,legacy_price_and_availability_templates_held=1,offer_scope_holds=holds,price_maintenance_scope_complete=False,known_current_portfolio_price_check_complete=True,known_current_portfolio_checked=46,other_library_reconciliation_complete=False)
reg['properties']=[sources.get(p['url'],p) for p in reg['properties']];reg['last_sync_run']=RID;man['updated_at']=now;idx.update(eligible_template_count=59,count=len(meta),old_job_paused=True,additional_current_use_candidates=len(pending))
for name,d in [('active-price-scope.json',scope),('register.json',reg),('design-manifests.json',man),('price-inventory.json',idx)]:write(ROOT/name,d)
rows=read(R/'sheet-rows.json')['values'];comments={c['id']:c for c in read(R/'sheet-comments.json')['comments']};requests=read(PREV/'creation-requests-reconciled.json')
for q in requests:
 c=comments[q['comment_id']];assert q['current_comment_state']['anchor']==c['anchor'];row=rows[q['row']-1];assert q['property'].strip()==row[1].strip();q.update(checked_in_run=RID,current_row_address=row[1],current_email_template_checkbox=row[10] if len(row)>10 else None,current_comment_state={k:c[k] for k in ['resolved','content','anchor','modifiedTime']},creation_performed=False)
write(R/'creation-requests-reconciled.json',requests)
cap=read(ROOT/'price-edit-capabilities.json');cap.update(checked_at=now,last_probe_run=RID,affected_ids=sorted(blocked),legacy_editor_update='NOT_SUPPORTED',browser_fallback='Retried; fails before connection: gaas-browser node_repl sandbox cannot be disabled');write(ROOT/'price-edit-capabilities.json',cap)
alerts=read(ROOT/'alerts.json')
for value in alerts['open'].values():value['last_rechecked_at']=now
a=alerts['open']['capability:zoho-existing-template-editor-update'];a['evidence']=str(R.relative_to(ROOT)/'dry-run.json');a['templates']=[{'id':tid,'name':byid[tid]['name']} for tid in sorted(blocked)];a['latest_source_price_change']={'template_id':'3992739000219959636','property':'75 Randolph Street','previous_live_price':509000,'current_live_price':499000,'remaining_stale_range':'$509,000 – $529,000','target_range':'$499,000','current_heading_subject_already_match':True,'write_retry':'NOT_SUPPORTED','run_id':RID}
alerts.update(last_successful_update_at=now,delivery_verified=True,method='existing canonical Randolph problem updated/read back',last_content_hash=hashlib.sha256((R/'slack-task-description.md').read_bytes()).hexdigest(),last_scope_run_id=RID);write(ROOT/'alerts.json',alerts)
diff=read(R/'source-differences.json');assert len(diff)==1 and diff[0]['url'].endswith('/75-randolph-street-woolston-christchurch')
summary={'run_id':RID,'completed_at':now,'scope':'live active properties and confirmed in-use templates; creation separate; historical sweep stopped','metadata_discovered_including_drafts':len(meta),'confirmed_eligible_templates':59,'eligible_body_covered':59,'eligible_body_versions_match_fresh_metadata':True,'body_cache_reads_required':len(fresh),'fresh_full_bodies_read':len(fresh),'reused_matching_full_bodies':59-len(fresh),'fresh_pre_edit_reads':1,'mapped_asking_price_templates':59,'current_static_price_templates_verified':51,'no_static_price_templates':0,'enquiry_portfolio_templates':46,'enquiry_price_fields_verified':184,'latest_external_template_edits_preserved':36,'additional_currency_templates_reviewed':len(nonasking),'source_listings_checked':len(live),'source_active_verified':sum(p['status']=='active' for p in live),'source_confirmed_sold':sum(p['status']=='sold_out' for p in live),'source_exceptions':sum(bool(p.get('stock_error')) or p['status']=='exception' for p in live),'price_edits_applied':0,'template_updates_applied':0,'api_price_edits_blocked':7,'api_blocked_ids':sorted(p['id'] for p in plan['planned_template_updates']),'total_price_templates_blocked':8,'legacy_price_and_availability_templates_held':1,'offer_scope_holds':3,'remaining_current_use_reconciliation_records':len(pending),'other_current_use_reconciliation_complete':False,'historical_body_sweep_resumed':False,'full_library_audit_complete':False,'new_or_worsened_problems':1,'changed_existing_source_problem':'Randolph live asking price509k→499k;existing heading/subject now match;legacy range correction remains blocked','sold_out_swaps':0,'slack_alerts_sent':1,'new_slack_tasks_created':0,'old_price_job_paused_confirmed':True,'emails_sent':0,'test_sends':0,'new_templates_created':0,'routing_changes':0,'generic_fallback_changes':0,'sheet_modified':False,'notification':'Randolph existing source change / blocked range correction only','next_run':schedule['cloud']['next_run'],'cloud_environment_attached':True}
write(ROOT/'last-run.json',summary);write(R/'summary.json',summary);write(R/'deduplication-proof.json',{'existing_blocker_ids_unchanged':blocked==({t['id'] for t in previous_plan['planned_template_updates']}|{t['id'] for t in previous_plan['held_template_updates']}),'other_source_price_status_stock_unchanged':len(diff)==1,'new_sold_primary_or_comparison':False,'new_or_worsened_problems':1,'existing_canonical_record_only':True,'three_scope_hold_versions_unchanged':True})
(R/'report.md').write_text(f'''# Price maintenance —{RID}

59eligible live/in-use templates,59complete bodies covered:36newer versions read in full and23verified current caches reused at normalized server timestamps. Latest saved versions,including subject edits,preserved;copy,links and images did not change. All46modern enquiry templates/184asking-price fields match exact live prices. No modern price edits required.

Live Randolph headline changed509k→499k. Its current template3992739000219959636heading/subject already match499k;only the stale509k–529kbody range requires499k. Exact current native snapshot committed before a price-only retry;Zoho returnedNOT_SUPPORTED. Full reread verifies no saved subject/body/attachment/inline-image change. Cloud editor fallback failed before openingZoho. Existing canonical Slack task updated/read back;no third task orDM. All other prior source prices/status/stock and known blockers unchanged. Seven API price plans plus one older-editor Spreydon card hold remain;three unchanged offer-scope decisions preserved. Meadowville is a previously known sold comparison,confirmed by explicit category;empty table independently recorded,never sale proof.

53mapped exact live pages/public stock tables read:52active,one known sold with empty-stock exception. No new sold primary/comparison,swaps or route pauses. Nineexisting Jess request anchors/addresses unchanged;one Sadie comment was resolved,not a new creation request. {len(pending)}broader current-use discovery records remain held for exact body/offer/identity reconciliation;no historical library audit claim or body sweep.33reviewed non-asking currency classifications preserved at matching current versions.

Planner safety fix: validate already-current quote counts against the original body,so replacing a range with an already-present matching minimum cannot falsely inflate later quote-count checks. Randolph proof preserves its two current499kbody mentions and499ksubject;only stale range planned. No rents,yields,historical prices or unrelated amounts touched.

No successful remote saves;no changed-template link/renderQA required. No emails,test sends,new templates,routing/activation,generic-rule or website edits. Old price job paused;cloud owner active,next{schedule['cloud']['next_run']}. Main holds all current caches/evidence/run records.
''')
note=f'Latest price run {RID}:Randolph website now499k;heading/subject current but old509k–529krange still needs499k. Snapshotted price-only retry rejectedNOT_SUPPORTED and readback unchanged;canonical task updated.59eligible bodies covered;46modern templates/184fields current;36external versions preserved;7APIprice plans+1legacycard hold and3scope decisions remain. Broader discovery reconciliation is incomplete,not a full-library audit. See runs/{RID}/report.md.\n\n'
p=ROOT/'exceptions.md';p.write_text(note+p.read_text());print(json.dumps(summary))
