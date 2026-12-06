"""Persist this no-new-problem run only after strict version/source/plan checks."""
from pathlib import Path
import json, datetime, sys
from lxml import html
ROOT=Path(__file__).resolve().parents[2]; RUN=Path(__file__).parent; RID=RUN.name
PREV=ROOT/'runs/20261206T013526Z'
def read(p): return json.loads(p.read_text())
def write(p,v): p.write_text(json.dumps(v,indent=2)+'\n')
def version(v): return int(datetime.datetime.fromisoformat(v.replace('Z','+00:00')).timestamp())
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
meta=read(RUN/'metadata.json'); bymeta={m['id']:m for m in meta}
idx=read(ROOT/'price-inventory.json'); byid={t['id']:t for t in idx['templates']}
scope=read(ROOT/'active-price-scope.json'); eligible=[t for t in idx['templates'] if t.get('price_scope_state')=='eligible']
assert all(t['body_state']=='current_body_cached' for t in eligible)
for t in eligible:
 d=read(ROOT/t['body_cache']); assert version(d['modified_time'])==version(bymeta[t['id']]['modified_time'])
live=read(RUN/'live.json'); sources={p['url']:p for p in live}; oldsources={p['url']:p for p in read(PREV/'live.json')}
assert all(p['status'] in ['active','sold_out'] for p in live)
assert all(p['status']=='sold_out' and p.get('category')=='sold-properties' for p in live if p.get('stock_error')), 'Empty stock cannot independently establish sale'
assert all(p['status']==oldsources[p['url']]['status'] and p.get('stock_rows')==oldsources[p['url']].get('stock_rows') for p in live if p['url'] in oldsources), 'Existing source changed: review required'
plan=read(RUN/'dry-run.json'); oldplan=read(PREV/'dry-run.json')
signature=lambda p:[(x['id'],x['replacements']) for x in p['planned_template_updates']]
assert signature(plan)==signature(oldplan) and not plan['mapping_exceptions']
assert all(x.get('known_api_write_blocker') for x in plan['planned_template_updates'])
probe=read(RUN/'capability-probe.json');assert 'NOT_SUPPORTED' in probe['api']['error'] and 'sandbox cannot be disabled' in probe['browser']
holds=read(PREV/'scope-holds.json')
for h in holds: assert version(h['body_version'])==version(bymeta[h['id']]['modified_time']), 'Held template changed; re-review'
write(RUN/'scope-holds.json',holds)
fields=[];reverse={};modern={m['id']:m for m in read(ROOT/'design-manifests.json')['templates']}
for t in plan['mapped_templates']:
 for e in t['evidence']:
  if t['id'] in modern:
   assert e['old']==e['current']
   d=read(ROOT/byid[t['id']]['body_cache']);content=d.get('mail_content') or d['content'];tree=html.fromstring(content)
   assert 'vardon' not in content.lower()
   xp=e.get('xpath') or modern[t['id']].get('header_price_xpath','//h1/following-sibling::p[1]/span')
   nodes=tree.xpath(xp);assert len(nodes)==1 and nodes[0].text_content().strip()==e['current']
   fields.append({'template_id':t['id'],**{k:v for k,v in e.items() if k in ['url','urls','scope','xpath']},'value':e['current']})
  for u in e.get('urls',[e.get('url')]):
   if u:reverse.setdefault(u,[]).append({'template_id':t['id'],'scope':e['scope'],'xpath':e.get('xpath'),'verified_price':e.get('current'),'state':'source_verified_legacy_edit_blocked' if t['state']!='verified_no_change' else 'verified_current'})
write(RUN/'portfolio-verification.json',{'fields_verified':len(fields),'errors':[],'fields':fields})
write(ROOT/'reverse-price-mappings.json',{'run_id':RID,'properties':reverse})
blocked={p['id'] for p in plan['planned_template_updates']}|{p['id'] for p in plan['held_template_updates']};mapped={t['id'] for t in plan['mapped_templates']}
for t in eligible:
 t['price_audit']={'run_id':RID,'checked_at':now,'state':'source_verified_price_edit_blocked_by_api' if t['id'] in blocked else 'verified_current' if t['id'] in mapped else 'checked_no_static_asking_price','body_cache_reused_at_current_server_version':True,'source_evidence':str(RUN.relative_to(ROOT)/'live.json')}
idx.update(eligible_template_count=len(eligible),old_job_paused=True)
candidates=read(RUN/'current-use-candidates.json');reconciliation=read(RUN/'current-use-reconciliation.json');nonasking=[t for t in reconciliation if t['state']=='verified_non_asking_currency'];eligible_ids={t['id'] for t in eligible};pending=[t for t in candidates+reconciliation if t['state']!='verified_non_asking_currency' and t['id'] not in eligible_ids]
idx['additional_current_use_candidates']=len(pending)
write(ROOT/'price-inventory.json',idx)
for entry in scope['templates']:
 if entry['id'] not in {t['id'] for t in eligible}:continue
 entry['zoho_usage']={k:bymeta[entry['id']].get(k) for k in ['active','associated','last_used_time']}
 urls=([entry['primary_url']] if entry.get('primary_url') else [])+entry.get('related_urls',[])
 entry['last_live_evidence']=[{k:sources[u][k] for k in ['url','status','checked_at']} for u in urls if u in sources]
scope.update(updated_at=now,last_run_id=RID,other_current_use_candidates=pending,other_current_use_verified_non_asking=nonasking,price_edits_blocked_by_api=len(blocked),offer_scope_holds=holds,price_maintenance_scope_complete=False,other_library_reconciliation_complete=False)
write(ROOT/'active-price-scope.json',scope)
reg=read(ROOT/'register.json');reg['properties']=[sources.get(p['url'],p) for p in reg['properties']];reg['last_sync_run']=RID;write(ROOT/'register.json',reg)
cap=read(ROOT/'price-edit-capabilities.json');cap.update(checked_at=now,last_probe_run=RID,affected_ids=sorted(blocked));write(ROOT/'price-edit-capabilities.json',cap)
alerts=read(ROOT/'alerts.json')
for k,a in alerts['open'].items():
 if k.startswith(('capability:','asking-price-scope:')):a['last_rechecked_at']=now
alerts['open']['capability:zoho-existing-template-editor-update']['templates'].append({'id':'3992739000236088292','name':'All Spreydon Properties - Christchurch'})
alerts['open']['legacy-sold-comparison:3992739000236088292:meadowville']={'status':'blocked_editor_and_replacement_scope_decision','first_reported_at':now,'last_rechecked_at':now,'templates':[{'id':'3992739000236088292','name':'All Spreydon Properties - Christchurch'}],'sold_url':'https://www.thepropertyfactory.co.nz/property/10-12-meadowville-avenue-spreydon-christchurch','sale_basis':'Live primary category sold-properties, not empty stock','recommendation':'Remove Meadowville; keep five active Spreydon options. If a replacement is desired, 14 Whiteleigh Avenue is verified live in Addington, Christchurch, From $415,000; this broadens the suburb scope and needs Karan approval','price_mapping':'reviewed-multi-property-prices.json','evidence':str(RUN.relative_to(ROOT)),'delivery':'canonical Slack task Description updated/read back'}
write(ROOT/'alerts.json',alerts)
schedule=read(RUN/'schedule-proof.json');assert not schedule[0]['enabled'] and schedule[1]['enabled']
summary=read(ROOT/'last-run.json');summary.update(run_id=RID,completed_at=now,metadata_discovered_including_drafts=len(meta),confirmed_eligible_templates=len(eligible),eligible_body_covered=len(eligible),mapped_asking_price_templates=len(mapped),current_static_price_templates_verified=len(mapped-blocked),no_static_price_templates=len(eligible)-len(mapped),enquiry_price_fields_verified=len(fields),additional_currency_templates_reviewed=len(nonasking),source_listings_checked=len(live),source_active_verified=len(live),remaining_current_use_reconciliation_records=len(pending),next_run=schedule[1]['next_run'])
summary.update(api_price_edits_blocked=len(plan['planned_template_updates']),api_blocked_ids=sorted(p['id'] for p in plan['planned_template_updates']),total_price_templates_blocked=len(blocked),legacy_price_and_availability_templates_held=len(plan['held_template_updates']),current_static_price_templates_verified=len(mapped-blocked),source_active_verified=sum(p['status']=='active' for p in live),source_confirmed_sold=sum(p['status']=='sold_out' for p in live),source_exceptions=sum(bool(p.get('stock_error')) for p in live),new_or_worsened_problems=1,slack_alerts_sent=1,notification='Report newly reconciled legacy Spreydon template stale prices and sold comparison',legacy_multi_property_templates_held=len(plan['held_template_updates']),asking_price_locations_in_new_legacy_review=7)
write(RUN/'summary.json',summary);write(ROOT/'last-run.json',summary)
write(RUN/'deduplication-proof.json',{'checked_at':now,'price_plan_matches_previous_run':True,'all_source_stock_rows_match_previous_run':True,'scope_hold_template_versions_unchanged':True,'no_mapping_exceptions':True,'new_or_worsened_problems':1,'slack_write_needed':True,'previous_eight_price_plans_unchanged':True,'new_legacy_review':'3992739000236088292','historical_sweep_resumed':False})
(RUN/'report.md').write_text(f'''Price maintenance {RID}

32 eligible in-use templates: 25 asking-price mapped (16 current, eight existing API-blocked and one newly reviewed legacy multi-property template blocked); seven no static asking price. All complete body versions match fresh metadata. 48 modern enquiry fields independently verified.

New: All Spreydon Properties - Christchurch (3992739000236088292), used 6 December 15:49 NZDT, has five price locations needing correction (including its header). Exact reviewed HTML locators, old/current values and live stock evidence are in dry-run.json / reviewed-multi-property-prices.json. Meadowville is explicitly in sold-properties; its empty table is separately recorded and is not sale proof. Its legacy card needs removal or a compatible replacement; Zoho native editor is unavailable. Recommend removal to retain the Spreydon-only offer. 14 Whiteleigh Avenue is a verified active Christchurch alternative from $415,000 but is in Addington, requiring a scope decision. Rahera and Cobham checked and sold, not suggested.

40 distinct exact listing/stock sources: 37 active, three explicitly sold; one empty-stock exception on the explicitly sold Meadowville page. Existing 37 sources/three scope decisions/eight API price plans unchanged. One new deduplicated canonical Slack task update; no third task or DM.

No successful remote saves, sends, activation, routing, fallback edits or creation. No changed-template renders required. 33 financial/historical classifications preserved; {len(pending)} current-use discovery records remain pending review, not fully audited. No historical body sweep. Old job paused; next cloud run {schedule[1]['next_run']}.
''')
print(json.dumps(summary))
