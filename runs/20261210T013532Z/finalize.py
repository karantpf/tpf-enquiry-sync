from pathlib import Path
from lxml import html
import json,datetime,hashlib
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent;RID=R.name;now=datetime.datetime.now(datetime.timezone.utc).isoformat();PREV=ROOT/'runs/20261209T133527Z'
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def stamp(v):return int(datetime.datetime.fromisoformat(v.replace('Z','+00:00')).timestamp())
idx=read(ROOT/'price-inventory.json');byid={t['id']:t for t in idx['templates']};meta={m['id']:m for m in read(R/'metadata.json')};scope=read(ROOT/'active-price-scope.json');reg=read(ROOT/'register.json');man=read(ROOT/'design-manifests.json');manbyid={m['id']:m for m in man['templates']};live=read(R/'live.json');sources={p['url']:p for p in live};plan=read(R/'dry-run.json');mapped={t['id']:t for t in plan['mapped_templates']};blocked={t['id'] for t in plan['planned_template_updates']+plan['held_template_updates']};eligible=[t for t in idx['templates'] if t.get('price_scope_state')=='eligible'];assert len(eligible)==len(mapped)==64 and len(blocked)==8 and not plan['mapping_exceptions']
assert all(p.get('known_api_write_blocker') for p in plan['planned_template_updates'])
assert not sources.get('https://www.thepropertyfactory.co.nz/property/28-warrington-street-st-albans-christchurch')
fields=[];reverse={};current_ids=[]
for t in eligible:
 d=read(ROOT/t['body_cache']);assert stamp(d['modified_time'])==stamp(meta[t['id']]['modified_time']);body=d.get('mail_content') or d['content'];assert isinstance(body,str)
 state='source_verified_price_edit_blocked_by_api' if t['id'] in blocked else 'verified_current_asking_prices_copy_review_needed' if t['id']=='3992739000253005213' else 'verified_current'
 t['price_audit']={'run_id':RID,'checked_at':now,'state':state,'body_cache_reused_at_current_server_version':True,'fresh_current_body_read':False,'source_evidence':str(R.relative_to(ROOT)/'live.json')}
 if t['id'] not in blocked:current_ids.append(t['id'])
 if t['id'] in manbyid:
  m=manbyid[t['id']];tree=html.fromstring(body)
  for e in mapped[t['id']]['evidence']:
   assert e['old']==e['current'];xp=e.get('xpath') or m['header_price_xpath'];ns=tree.xpath(xp);assert len(ns)==1 and ns[0].text_content().strip()==e['current'];fields.append({'id':t['id'],'xpath':xp,'value':e['current'],'urls':e.get('urls',[e.get('url')])})
  m.update(last_price_check_run=RID,last_price_checked_at=now,last_price_check_state=state)
  for c in m.get('cards',m.get('comparisons',[])):c['last_price_source_checked_at']=sources[c['url']]['checked_at']
  for rr in reg['templates']:
   if rr['id']==t['id']:rr.update(last_price_check_run=RID,last_price_checked_at=now,last_price_check_state=state)
 for e in mapped[t['id']]['evidence']:
  for u in e.get('urls',[e.get('url')]):
   if u:reverse.setdefault(u,[]).append({'template_id':t['id'],'scope':e['scope'],'xpath':e.get('xpath'),'verified_price':e.get('current'),'state':state,'source_checked_at':sources[u]['checked_at']})
assert len(fields)==196 and len({f['id'] for f in fields})==49
write(R/'portfolio-verification.json',{'templates_attempted':49,'templates_fully_verified':49,'fields_total':196,'fields_verified':196,'fields_unverified':0,'fields':fields,'errors':[]})
discovery=read(R/'new-current-use-scope-review.json');newid=discovery['id'];reverse.setdefault(discovery['source'],[]).extend({'template_id':newid,'scope':x.get('scope') or ('exact unit'+x['unit']),'xpath':x.get('xpath'),'verified_price':x.get('quote'),'state':'verified_partial_template_scope','source_checked_at':sources[discovery['source']]['checked_at']} for x in discovery['verified_checks'])
reverse[discovery['source']].append({'template_id':newid,'scope':'StageTwo corner-unit group unspecified','verified_price':None,'last_saved_price':'$779,000','state':'exact_group_mapping_held','source_checked_at':sources[discovery['source']]['checked_at']})
write(ROOT/'reverse-price-mappings.json',{'run_id':RID,'properties':reverse})
write(R/'body-version-check.json',{'eligible':64,'fresh_eligible_full_bodies':0,'matching_complete_caches':64,'covered':64,'pending':[],'additional_new_current_use_body_reviewed':1,'additional_body_verified_price_occurrences':9,'additional_body_held_price_occurrences':1});write(R/'eligible-body-queue.json',[])
for h in scope['offer_scope_holds']:
 assert stamp(h['body_version'])==stamp(meta[h['id']]['modified_time']);h['last_checked_at']=now
write(R/'scope-holds.json',scope['offer_scope_holds'])
candidates=read(R/'current-use-candidates.json');reconciled=read(R/'current-use-reconciliation.json');nonasking=[x for x in reconciled if x['state']=='verified_non_asking_currency'];no_static=[x for x in reconciled if x['state']=='verified_no_static_asking_price'];pending=[x for x in candidates+reconciled if x['state'] not in ['verified_non_asking_currency','verified_no_static_asking_price'] and x['id'] not in mapped]
for item in pending:
 if item['id']==newid:item.update(state='asking_price_scope_hold',evidence=str(R.relative_to(ROOT)/'new-current-use-scope-review.json'),verified_price_occurrences=9,unresolved_price_occurrences=1)
for entry in scope['templates']:
 if entry['id'] not in mapped:continue
 entry['zoho_usage']={k:meta[entry['id']].get(k) for k in ['active','associated','last_used_time']};entry['last_live_evidence']=[{k:sources[u][k] for k in ['url','status','checked_at']} for u in ([entry['primary_url']] if entry.get('primary_url') else [])+entry.get('related_urls',[]) if u in sources]
scope.update(updated_at=now,last_run_id=RID,other_current_use_candidates=pending,other_current_use_verified_non_asking=nonasking,other_current_use_verified_no_static_price=no_static,price_edits_blocked_by_api=7,total_price_templates_blocked=8,legacy_price_and_availability_templates_held=1,price_maintenance_scope_complete=False,known_current_portfolio_price_check_complete=True,known_current_portfolio_checked=49,known_current_portfolio_fully_verified=49,source_unverified_templates=[],other_library_reconciliation_complete=False)
reg['properties']=[sources.get(p['url'],p) for p in reg['properties']];reg['last_sync_run']=RID;man['updated_at']=now;idx.update(eligible_template_count=64,count=len(meta),old_job_paused=True,additional_current_use_candidates=len(pending),last_scope_run=RID)
for name,d in [('active-price-scope.json',scope),('register.json',reg),('design-manifests.json',man),('price-inventory.json',idx)]:write(ROOT/name,d)
rows=read(R/'sheet-rows.json')['sheets'][0]['data'][0]['rowData'];comments={c['id']:c for c in read(R/'sheet-comments.json')['comments']};requests=read(PREV/'creation-requests-reconciled.json')
for q in requests:
 c=comments[q['comment_id']];address=q.get('current_row_address') or q['property'];matches=[(i+1,row['values']) for i,row in enumerate(rows) if len(row.get('values',[]))>1 and row['values'][1].get('formattedValue','').strip()==address.strip()];assert len(matches)==1,(q['property'],address);num,row=matches[0];q.update(checked_in_run=RID,row=num,current_cell='K'+str(num),current_row_address=row[1]['formattedValue'],current_email_template_checkbox=row[10].get('userEnteredValue',{}).get('boolValue'),current_comment_state={k:c.get(k) for k in ['resolved','content','anchor','modifiedTime']},creation_performed=False)
write(R/'creation-requests-reconciled.json',requests)
cap=read(ROOT/'price-edit-capabilities.json');cap.update(current_blocked_plan_evidence=str(R.relative_to(ROOT)/'dry-run.json'),last_known_capability_result_reused_in_run=RID);write(ROOT/'price-edit-capabilities.json',cap)
alerts=read(ROOT/'alerts.json')
for value in alerts['open'].values():value['last_rechecked_at']=now
key='asking-price-scope:'+newid;assert key not in alerts['open'];receipt=read(R/'slack-new-scope-alert-verification.json');assert receipt['task_readback'] and receipt['dm_readback']
alerts['open'][key]={'state':'open','template_id':newid,'template_name':meta[newid]['name'],'source_url':discovery['source'],'first_seen_at':now,'last_rechecked_at':now,'problem':discovery['unresolved'][0]['reason'],'action_needed':discovery['unresolved'][0]['action'],'verified_price_occurrences':9,'held_price_occurrences':1,'comment_ts':receipt['task_comment_ts'],'dm_message_ts':receipt['dm_message_ts'],'dm_message_url':receipt['dm_message_url'],'task_delivery_verified':True,'dm_delivery_verified':True,'evidence':str(R.relative_to(ROOT)/'new-current-use-scope-review.json')}
alerts.update(last_scope_run_id=RID,last_successful_update_at=now,delivery_verified=True,method='One new exact-group scope decision on canonical task and Jonathan–Karan DM; both read back; existing holds not re-alerted');write(ROOT/'alerts.json',alerts)
summary={'run_id':RID,'completed_at':now,'scope':'Live active properties and confirmed in-use templates;creation separate;historical sweep stopped','metadata_discovered_including_drafts':len(meta),'confirmed_eligible_templates':64,'eligible_body_covered':64,'eligible_body_versions_match_fresh_metadata':True,'fresh_eligible_full_bodies_read':0,'reused_matching_full_bodies':64,'additional_current_use_bodies_read':1,'fresh_full_body_reads_total':1,'mapped_asking_price_templates':64,'source_verified_price_mapped_templates':64,'current_static_price_templates_verified':len(current_ids),'enquiry_portfolio_templates':49,'enquiry_price_fields_verified':196,'enquiry_price_fields_unverified':0,'additional_body_asking_price_occurrences_verified':9,'additional_body_asking_price_occurrences_held':1,'source_unverified_templates':0,'existing_nonprice_copy_review_holds':1,'additional_currency_templates_reviewed':len(nonasking),'additional_current_use_no_static_price_templates':len(no_static),'source_listings_checked':len(live),'source_active_verified':sum(p['status']=='active' for p in live),'source_confirmed_sold':sum(p['status']=='sold_out' for p in live),'source_exceptions':sum(bool(p.get('stock_error')) or p['status']=='exception' for p in live),'price_edits_applied':0,'template_updates_applied':0,'api_price_edits_blocked':7,'api_blocked_ids':sorted(p['id'] for p in plan['planned_template_updates']),'total_price_templates_blocked':8,'legacy_price_and_availability_templates_held':1,'offer_scope_holds':len(scope['offer_scope_holds']),'remaining_current_use_reconciliation_records':len(pending),'other_current_use_reconciliation_complete':False,'historical_body_sweep_resumed':False,'full_library_audit_complete':False,'new_or_worsened_problems':1,'sold_out_swaps':0,'slack_task_comments_sent':1,'slack_shared_dm_alerts_sent':1,'new_slack_tasks_created':0,'old_price_job_paused_confirmed':True,'emails_sent':0,'test_sends':0,'new_templates_created':0,'routing_changes':0,'generic_fallback_changes':0,'sheet_modified':False,'notification':'New actually-used MountainView Personal Email2:9price occurrences verified,1StageTwo corner group needs exact-unit mapping;no price mismatch established','notification_link':receipt['dm_message_url']}
write(ROOT/'last-run.json',summary);write(R/'summary.json',summary);write(R/'deduplication-proof.json',{'seven_price_plans_and_legacy_hold_unchanged':True,'warrington_off_site_override_retained':True,'new_problem_key':key,'canonical_comment_and_shared_dm_read_back':True,'new_sold_primary_or_comparison':False,'existing_three_scope_hold_versions_unchanged':True})
(ROOT/'exceptions.md').write_text(f'{now} — {RID}: new current-use MountainView Personal Email2 {newid} complete body reviewed;9asking-price occurrences verified,1StageTwo corner-group price scope held for unit identification (779000 numerically matches published units31/33/50/54/57;corner positions unverified). Not a price discrepancy or sale. Canonical task+Jonathan/Karan DM notified and read back.64maintained bodies current;49modern templates196price fields verified;7known API plans+1legacy hold unchanged. See runs/{RID}/report.md.\n\n'+(ROOT/'exceptions.md').read_text())
(R/'report.md').write_text(f'''# Scoped price maintenance — {RID}

64maintained live/current-use templates have complete cached bodies matching fresh Zoho timestamps at the published precision. All49modern enquiry templates and196asking-price fields match the exact live sources,including all nine approved Shirley replacement cards.56maintained templates have current asking prices;7older-editor corrections and1legacy Spreydon price/availability hold persist unchanged. Those8are source-verified pending corrections,not successful updates. The known StageOne campaign nonprice copy issue is unchanged.

54distinct exact listing/public stock sources checked:53active,1previously confirmed sold Meadowville. Its empty-stock exception remains separate from sale evidence. No newly missing/404 source,no new price change,no new sold comparison or primary,no replacement swap. Warrington remains user-confirmed off-site/historical and is not rediscovered from stale metadata. No registered route exists for that standalone template.

Additional actually-used MountainView Personal Email2 {newid} changed and was read in full.9of10asking-price occurrences were matched to exact unit/stage/development rows. The StageTwo779000corner-home comparison numerically matches units31,33,50,54,57,but the stock table does not identify corner positions. That1field remains a scope exception until exact intended units are confirmed. No lower-priced development minimum was substituted. Existing approved design and financial/legal/promotional copy were left untouched. This adds1scope hold(4total),not a price discrepancy or new template creation.

| Template | Version | Zoho review | Section | Live listing | Status |
|---|---|---|---|---|---|
| {meta[newid]['name']} | Personal/audience unspecified | [Open](https://crm.zoho.com/crm/org689609262/settings/templates?type=email&action=edit&templateId={newid}) | Intro,StageTwo corner-unit group | [MountainView]({discovery['source']}) |9price occurrences verified;1exact-group mapping needs decision |

One new decision alert posted to canonical task and Jonathan/Karan shared Slack DM,both read back:{receipt['dm_message_url']}. Existing price/editor/sold-source problems were deduplicated,not reposted. No replacements this run,so no replacement suggestion is presented as an applied edit.

Broad metadata discovery:{len(meta)}templates including drafts;new unused TEST Browsing follow-up remains unselected,not an instruction to edit. {len(pending)}broader current-use reconciliation records remain incomplete(including explicit scope holds);{len(nonasking)}verified non-asking-currency and{len(no_static)}no-price current-version reviews tracked separately. The historical full-body sweep was not resumed. Ten existing sheet requests reconciled separately;Vines request is now resolved and its completed checkbox remains true. No new Jess comment/request. No sheet writes or template creation.

Old price job freshly confirmed paused. No remote edits,so changed-template link/render QA not applicable;prior saved replacement evidence retained. No emails/test sends,new routes,activation or generic fallback changes. Commit/push on main required for this run.
''')
print(json.dumps(summary))
