from pathlib import Path
from lxml import html
import json,datetime,sys,hashlib,collections
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent;RID=R.name;now=datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def version(v):return int(datetime.datetime.fromisoformat(v.replace('Z','+00:00')).timestamp())
idx=read(ROOT/'price-inventory.json');byid={t['id']:t for t in idx['templates']};meta={t['id']:t for t in read(R/'metadata-after-saves.json')};scope=read(ROOT/'active-price-scope.json');reg=read(ROOT/'register.json');live=read(R/'live.json');sources={p['url']:p for p in live};plan=read(R/'post-dry-run.json');before=read(R/'dry-run.json');man={t['id']:t for t in read(ROOT/'design-manifests.json')['templates']};eligible=[t for t in idx['templates'] if t.get('price_scope_state')=='eligible'];mapped={t['id']:t for t in plan['mapped_templates']};blocked={p['id'] for p in plan['planned_template_updates']}|{p['id'] for p in plan['held_template_updates']};edited=read(R/'edit-ids.json');schedule=read(R/'schedule-proof.json')
assert len(eligible)==59 and len(mapped)==59 and len(edited)==6 and len(blocked)==8
assert all(p.get('known_api_write_blocker') for p in plan['planned_template_updates']) and not plan['mapping_exceptions']
assert read(R/'legacy-probe-verification.json')['unchanged'];assert schedule['cloud']['enabled'] and not schedule['old_job']['enabled']
assert read(R/'slack-task-verification.json')['readback']
for t in eligible:
 body=read(ROOT/t['body_cache']);assert version(body['modified_time'])==version(meta[t['id']]['modified_time']);assert isinstance(body.get('mail_content') or body.get('content'),str)
fields=[];reverse={}
for t in plan['mapped_templates']:
 for e in t['evidence']:
  if t['id'] in man:
   assert e['old']==e['current'];tree=html.fromstring((lambda d:d.get('mail_content') or d['content'])(read(ROOT/byid[t['id']]['body_cache'])));xp=e.get('xpath') or man[t['id']]['header_price_xpath'];ns=tree.xpath(xp);assert len(ns)==1 and ns[0].text_content().strip()==e['current'];fields.append({'id':t['id'],'xpath':xp,'value':e['current'],'sources':e.get('urls',[e.get('url')])})
  for url in e.get('urls',[e.get('url')]):
   if url:reverse.setdefault(url,[]).append({'template_id':t['id'],'scope':e['scope'],'xpath':e.get('xpath'),'verified_price':e.get('current'),'state':'source_verified_legacy_edit_blocked' if t['id'] in blocked else 'verified_current'})
assert len(fields)==184
write(R/'portfolio-verification.json',{'templates':46,'fields_verified':len(fields),'errors':[],'fields':fields});write(ROOT/'reverse-price-mappings.json',{'run_id':RID,'properties':reverse})
for t in eligible:t['price_audit']={'run_id':RID,'checked_at':now,'state':'source_verified_price_edit_blocked_by_api' if t['id'] in blocked else 'verified_current','body_cache_reused_at_current_server_version':t['id'] not in edited,'source_evidence':str(R.relative_to(ROOT)/'live.json')}
candidates=read(R/'current-use-candidates.json');reconciled=read(R/'current-use-reconciliation.json');nonasking=[v for v in reconciled if v['state']=='verified_non_asking_currency'];candidate_reviews=[]
for c in candidates:
 p=sources[c['primary_candidate']];candidate_reviews.append({**c,'live_named_property_status':p['status'],'source_checked_at':p['checked_at'],'body_cache_state':byid[c['id']].get('body_state'),'eligibility':'held_for_exact_body_offer_reconciliation' if p['status']=='active' else 'historical_named_property_sold_no_edit_no_retirement_alert','no_template_edit':True,'reason':'Positive use/name discovery alone does not prove exact body/unit offer. Retain bounded queue; no historical body sweep.'})
write(R/'additional-use-source-reconciliation.json',candidate_reviews)
pending=[t for t in candidates+reconciled if t['state']!='verified_non_asking_currency' and t['id'] not in {x['id'] for x in eligible}]
idx.update(eligible_template_count=len(eligible),old_job_paused=True,additional_current_use_candidates=len(pending),count=len(meta),indexed_at=now);write(ROOT/'price-inventory.json',idx)
holds=read(ROOT/'runs/20261206T133441Z/scope-holds.json')
for h in holds:
 assert version(h['body_version'])==version(meta[h['id']]['modified_time']);h['last_checked_at']=now
 if h['id']=='3992739000219556378':h['reason']=h['reason'].replace('currently Available','currently unsold (including Under Contract until Sold)')
write(R/'scope-holds.json',holds)
for s in scope['templates']:
 if s['id'] not in mapped:continue
 s['zoho_usage']={k:meta[s['id']].get(k) for k in ['active','associated','last_used_time']};s['last_live_evidence']=[{k:sources[u][k] for k in ['url','status','checked_at']} for u in ([s['primary_url']] if s.get('primary_url') else [])+s.get('related_urls',[]) if u in sources]
scope.update(updated_at=now,last_run_id=RID,other_current_use_candidates=pending,other_current_use_verified_non_asking=nonasking,price_edits_blocked_by_api=7,total_price_templates_blocked=8,legacy_price_and_availability_templates_held=1,offer_scope_holds=holds,price_maintenance_scope_complete=False,known_current_portfolio_price_check_complete=True,known_current_portfolio_checked=46,other_library_reconciliation_complete=False);write(ROOT/'active-price-scope.json',scope)
reg['properties']=[sources.get(p['url'],p) for p in reg['properties']];reg['last_sync_run']=RID;write(ROOT/'register.json',reg)
cap=read(ROOT/'price-edit-capabilities.json');cap.update(checked_at=now,last_probe_run=RID,affected_ids=sorted(blocked),legacy_editor_update='NOT_SUPPORTED',browser_fallback='Retried; fails before connection: gaas-browser node_repl sandbox cannot be disabled');write(ROOT/'price-edit-capabilities.json',cap)
alerts=read(ROOT/'alerts.json');closed=alerts['open'].pop('decision:hobson-investor-design',None)
if closed:alerts.setdefault('closed',{})['decision:hobson-investor-design']=closed|{'status':'closed','reason':'Karan approved full Investment Picks batch;35active investor templates saved/verified7Dec2026','closed_at':now,'evidence':'runs/20261207T001523Z-investment-picks-complete/report.md'}
for key,value in alerts['open'].items():value['last_rechecked_at']=now
alert=alerts['open']['capability:zoho-existing-template-editor-update'];alert['templates']=[{'id':tid,'name':byid[tid]['name']} for tid in sorted(blocked)];alert['evidence']=str(R.relative_to(ROOT)/'post-dry-run.json');alert['price_rule']='Live website; Under Contract retained until explicitly Sold';alert['api_price_plans']=7;alert['legacy_card_holds']=1
for h in holds:
 key='asking-price-scope:'+h['id']
 if key in alerts['open']:alerts['open'][key]['reason']=h['reason']
alerts.update(last_successful_update_at=now,delivery_verified=True,method='canonical task Description corrected/read back; no new problem alert',last_content_hash='see canonical task verification',last_scope_run_id=RID);write(ROOT/'alerts.json',alerts)
oldplan=read(ROOT/'runs/20261206T133441Z/dry-run.json');same_blocked_ids={p['id'] for p in oldplan['planned_template_updates']}|{p['id'] for p in oldplan['held_template_updates']};assert blocked<=same_blocked_ids
summary={'run_id':RID,'completed_at':now,'scope':'live active properties and confirmed in-use templates; creation separate; historical sweep stopped','metadata_discovered_including_drafts':len(meta),'confirmed_eligible_templates':59,'eligible_body_covered':59,'eligible_body_versions_match_fresh_metadata':True,'body_cache_reads_required':0,'fresh_pre_edit_reads':7,'mapped_asking_price_templates':59,'current_static_price_templates_verified':51,'no_static_price_templates':0,'enquiry_portfolio_templates':46,'enquiry_price_fields_verified':184,'additional_currency_templates_reviewed':len(nonasking),'source_listings_checked':len(live),'mapped_source_listings':len(reverse),'source_active_verified':sum(p['status']=='active' for p in live),'source_confirmed_sold':sum(p['status']=='sold_out' for p in live),'source_exceptions':sum(bool(p.get('stock_error')) or p['status']=='exception' for p in live),'price_edits_applied':7,'template_updates_applied':6,'changed_template_screenshots':12,'saved_link_image_checks_passed':True,'api_price_edits_blocked':7,'api_blocked_ids':sorted(p['id'] for p in plan['planned_template_updates']),'total_price_templates_blocked':8,'legacy_price_and_availability_templates_held':1,'offer_scope_holds':3,'remaining_current_use_reconciliation_records':len(pending),'named_current_use_candidates_source_checked':49,'named_candidate_active_properties':34,'named_candidate_sold_properties':15,'other_current_use_reconciliation_complete':False,'historical_body_sweep_resumed':False,'full_library_audit_complete':False,'new_or_worsened_problems':0,'sold_out_swaps':0,'slack_alerts_sent':0,'existing_canonical_task_corrections':1,'obsolete_investor_approval_alert_closed':True,'old_price_job_paused_confirmed':True,'emails_sent':0,'test_sends':0,'new_templates_created':0,'routing_changes':0,'generic_fallback_changes':0,'sheet_modified':False,'notification':'quiet;no new/worsened problems,sold swaps or decisions','next_run':schedule['cloud']['next_run'],'cloud_environment_attached':True}
write(ROOT/'last-run.json',summary);write(R/'summary.json',summary);write(R/'deduplication-proof.json',{'new_or_worsened_problems':0,'remaining_blocker_ids_previously_reported':True,'three_scope_hold_body_versions_unchanged':True,'old_Hobson_gate_closed':True,'known_Meadowville_sold_hold_unchanged':True,'historical_candidate_sales_not_alerted':15,'historical_body_sweep_resumed':False})
report=f'''# Price maintenance —7December2026

59eligible live/in-use templates covered by complete bodies at matching current server versions.46modern enquiry templates /184asking-price fields verified;59asking-price templates mapped,51current after7field corrections across6templates.35active Investment Pick investor templates remain complete/current. No historical-library audit claim.

Saved/read-back/metadata/native-token/fullDOM verification and safe static-link/image plus800/375render QA passed for all6changed templates(12screenshots). All snapshots committed before remote edits. Corrections retain non-Sold stock including Under Contract: Forsyth comparison539–555k→539–689k in Spreydon generic/Rosebery owner;Coe679–929k→679–939k in Oakridge owner/Rolleston generic;Warden509–639k→499–639k in GolfLinks owner;Auckland cardsMangahoe795–925k→680–925k andCoronation589k→589–879k. All designs/unrelated figures preserved.

Seven known legacy price-update plans remain blocked byNOT_SUPPORTED;subject-onlyKilmarnock retry rejected and full native body/subject unchanged on reread. Browser fallback again failed before openingZoho. Existing AllSpreydon older-editor hold includes stale prices and confirmed-soldMeadowville;remove/replace requires a working compatible editor and existing suburb-scope decision. Three unchanged legacy offer-scope holds remain. Coe and Bayfield under-contract upper bounds retained. Canonical task corrected/read back;obsolete investor-approval alert closed;no new problem alert/third task/DM.

{len(live)}exact live pages/public stock tables read:55active,16explicitly sold.18extraeligibility-source reads included15historical named-property sales;none treated as newly maintained sales or retirement alerts.49positive-use named candidates source-checked(34active,15sold);exact cached-body/advertised-offer reconciliation remains held separately,not blindly edited. {len(pending)}broader current-use discovery records remain pending,including metadata-only cases;no claim all are audited. One empty-stock exception on explicitly soldMeadowville is recorded independently;empty stock never established sale. Nine existing Jess request anchors/addresses unchanged;creation preserved separately,no creation or Sheet edits.

Old price job confirmed paused;cloud owner active,next{schedule['cloud']['next_run']}. No emails/test sends,new templates,routing/activation,generic-rule changes or website writes. Main is the permanent store.
'''
(R/'report.md').write_text(report)
exception_note=f'Latest price run7December2026 ({RID}):59eligible full bodies/59asking-price mappings;51current after6verifiedtemplateupdates,7legacy API plans plus1legacy card hold remain blocked;3scope decisions unchanged.46modern enquiry templates/184fields verified. No new/worsened problems;obsolete Hobson gate closed. Broad current-use reconciliation remains incomplete({len(pending)}records),not a historic body audit. See runs/{RID}/report.md.\n\n'
p=ROOT/'exceptions.md';p.write_text(exception_note+p.read_text());print(json.dumps(summary))
