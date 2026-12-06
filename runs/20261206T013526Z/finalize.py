"""Persist this no-new-problem run only after strict version/source/plan checks."""
from pathlib import Path
import json, datetime, sys
from lxml import html
ROOT=Path(__file__).resolve().parents[2]; RUN=Path(__file__).parent; RID=RUN.name
PREV=ROOT/'runs/20261205T133244Z'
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
assert all(p['status']=='active' and not p.get('stock_error') for p in live)
assert all(p['status']==oldsources[p['url']]['status'] and p.get('stock_rows')==oldsources[p['url']].get('stock_rows') for p in live), 'Source changed: review before quiet finalization'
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
   if u:reverse.setdefault(u,[]).append({'template_id':t['id'],'scope':e['scope'],'xpath':e.get('xpath'),'verified_price':e.get('current'),'state':'source_verified_api_edit_blocked' if t['state']=='change_planned' else 'verified_current'})
write(RUN/'portfolio-verification.json',{'fields_verified':len(fields),'errors':[],'fields':fields})
write(ROOT/'reverse-price-mappings.json',{'run_id':RID,'properties':reverse})
blocked={p['id'] for p in plan['planned_template_updates']};mapped={t['id'] for t in plan['mapped_templates']}
for t in eligible:
 t['price_audit']={'run_id':RID,'checked_at':now,'state':'source_verified_price_edit_blocked_by_api' if t['id'] in blocked else 'verified_current' if t['id'] in mapped else 'checked_no_static_asking_price','body_cache_reused_at_current_server_version':True,'source_evidence':str(RUN.relative_to(ROOT)/'live.json')}
idx.update(eligible_template_count=len(eligible),old_job_paused=True)
candidates=read(RUN/'current-use-candidates.json');reconciliation=read(RUN/'current-use-reconciliation.json');nonasking=[t for t in reconciliation if t['state']=='verified_non_asking_currency'];pending=candidates+[t for t in reconciliation if t['state']!='verified_non_asking_currency']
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
cap=read(ROOT/'price-edit-capabilities.json');cap.update(checked_at=now,last_probe_run=RID);write(ROOT/'price-edit-capabilities.json',cap)
alerts=read(ROOT/'alerts.json')
for k,a in alerts['open'].items():
 if k.startswith(('capability:','asking-price-scope:')):a['last_rechecked_at']=now
write(ROOT/'alerts.json',alerts)
schedule=read(RUN/'schedule-proof.json');assert not schedule[0]['enabled'] and schedule[1]['enabled']
summary=read(ROOT/'last-run.json');summary.update(run_id=RID,completed_at=now,metadata_discovered_including_drafts=len(meta),confirmed_eligible_templates=len(eligible),eligible_body_covered=len(eligible),mapped_asking_price_templates=len(mapped),current_static_price_templates_verified=len(mapped-blocked),no_static_price_templates=len(eligible)-len(mapped),enquiry_price_fields_verified=len(fields),additional_currency_templates_reviewed=len(nonasking),source_listings_checked=len(live),source_active_verified=len(live),remaining_current_use_reconciliation_records=len(pending),next_run=schedule[1]['next_run'])
write(RUN/'summary.json',summary);write(ROOT/'last-run.json',summary)
write(RUN/'deduplication-proof.json',{'checked_at':now,'price_plan_matches_previous_run':True,'all_source_stock_rows_match_previous_run':True,'scope_hold_template_versions_unchanged':True,'no_mapping_exceptions':True,'new_or_worsened_problems':0,'slack_write_needed':False,'historical_sweep_resumed':False})
(RUN/'report.md').write_text(f'''Price maintenance {RID}\n\n{len(eligible)} confirmed in-use/live templates checked against matching-version full bodies; {len(live)} exact public listing/stock sources active. {len(mapped-blocked)} asking-price templates already current; {len(blocked)} previously reported old-editor price corrections remain blocked by NOT_SUPPORTED, re-probed after a committed fresh snapshot. Browser fallback still fails before connection. Seven eligible templates contain no static asking prices. {len(fields)} modern enquiry/generic fields independently verified.\n\nThree unchanged offer-scope decisions remain held. {len(nonasking)} current-version financial/historical currency classifications remain preserved. {len(pending)} discovery/reconciliation records remain unresolved or require scope review; this is not full-library coverage and no historical body sweep was resumed. The discovery-window change is not retirement evidence. Sheet values refreshed read-only; no templates created.\n\nNo successful saves, no changed-template renders required, no sold swaps, no new alerts, no emails/test sends/routing/fallback changes. Old job paused; cloud job active, next {schedule[1]['next_run']}. Existing problems deduplicated; routine notification suppressed.\n''')
print(json.dumps({'eligible':len(eligible),'mapped':len(mapped),'blocked':len(blocked),'sources':len(live),'fields_verified':len(fields),'pending_reconciliation':len(pending),'new_problems':0}))
