from pathlib import Path
import json,datetime,hashlib,sys
R=Path(__file__).resolve().parent;ROOT=R.parents[1];sys.path.insert(0,str(ROOT/'scripts'));from index_price_templates import inspect
now=datetime.datetime.now(datetime.timezone.utc).isoformat();run=R.name
old='https://www.thepropertyfactory.co.nz/property/28-warrington-street-st-albans-christchurch';rep=json.loads((R/'replacement.json').read_text());new=rep['url'];retired='3992739000252386167'
def load(n):return json.loads((ROOT/n).read_text())
def save(n,d):(ROOT/n).write_text(json.dumps(d,indent=2)+'\n')
def repl(v):
 if isinstance(v,str):return v.replace(old,new)
 if isinstance(v,list):return [repl(x) for x in v]
 if isinstance(v,dict):return {k:repl(x) for k,x in v.items()}
 return v
saved={f.stem:json.loads(f.read_text()) for f in (R/'saved').glob('*.json')};assert len(saved)==9
qa=json.loads((R/'saved-qa.json').read_text());assert len(qa)==9 and all(x['links_passed'] and all(y['passed'] for y in x['renders']) for x in qa)
manifest=load('design-manifests.json');register=load('register.json');scope=load('active-price-scope.json');inventory=load('price-inventory.json');reverse=load('reverse-price-mappings.json')
for id,d in saved.items():
 path=str((R/'saved'/f'{id}.html').relative_to(ROOT));sha=hashlib.sha256((d.get('mail_content') or d['content']).encode()).hexdigest()
 (ROOT/'price-cache'/f'{id}.json').write_text(json.dumps(d,indent=2)+'\n')
 m=next(x for x in manifest['templates'] if x['id']==id);matches=[i for i,c in enumerate(m['comparisons']) if c['url']==old];assert len(matches)==1;m['comparisons'][matches[0]]=rep.copy();m.update(saved_html=path,sha256=sha,verified_at=now,link_check=str((R/'saved-qa.json').relative_to(ROOT)),renders=[str((R/f'saved-{id}-{w}.png').relative_to(ROOT)) for w in [800,375]],last_comparison_swap_run=run,last_price_check_state='replacement_source_verified_other_sources_not_rechecked_this_edit')
 for entries in [register['templates'],scope['templates']]:
  x=next(x for x in entries if x['id']==id);x.update(related_urls=[new if u==old else u for u in x.get('related_urls',[])],current_snapshot=path,saved_html=path,last_comparison_swap_run=run)
  if entries is register['templates']:
   x.update(current_sha256=sha,last_verified_at=now);x['price_locations']=repl(x.get('price_locations',[]))
  else:x['current_server_modified_time']=d['modified_time'];x['last_live_evidence']=[e for e in x.get('last_live_evidence',[]) if e['url']!=old]+[{'url':new,'status':'active','checked_at':rep['source_checked_at']}]
 t=next(x for x in inventory['templates'] if x['id']==id)
 for k in ['name','subject','modified_time','folder','category','content_type','primary_module']:t[k]=d.get(k)
 t.update(body_state='current_body_cached',body_cache=f'price-cache/{id}.json',price_scan=inspect(d.get('mail_content') or d['content'],d['subject']),last_comparison_swap={'run_id':run,'verified_at':now,'source':new,'replacement_price':rep['price'],'outside_card_preserved':True,'saved_qa':str((R/'saved-qa.json').relative_to(ROOT))})
 t['price_audit']={'run_id':run,'checked_at':now,'state':'replacement_source_verified_only','source_evidence':str((R/'shirley-live.json').relative_to(ROOT)),'note':'Other saved prices preserved; this directed replacement is not a new full-portfolio price audit'}
 for url,items in list(reverse['properties'].items()):reverse['properties'][url]=[x for x in items if not (x.get('template_id')==id and url==old)]
 reverse['properties'].setdefault(new,[]).append({'template_id':id,'scope':'published development headline corroborated by unsold stock;Under Contract retained untilSold','xpath':rep['price_xpath'],'verified_price':rep['price'],'state':'verified_current','source_checked_at':rep['source_checked_at'],'run_id':run})
register['related_mapping']=repl(register.get('related_mapping',{}));register['suggestion_exclusions']=list(dict.fromkeys(register.get('suggestion_exclusions',[])+[old]));register['approved_comparison_replacements']={**register.get('approved_comparison_replacements',{}),old:{'url':new,'authority':'Karan10December2026','run_id':run}}
register['properties']=[x for x in register['properties'] if x['url']!=new]+[load(str((R/'shirley-live.json').relative_to(ROOT)))]
for x in register['properties']:
 if x['url']==old:x.update(status='user_confirmed_off_site',status_authority='Karan10December2026;not inferredSold',replacement_url=new)
override={'state':'user_confirmed_off_site','authority':'Karan10December2026 confirmed no longer on website','standalone_preserved':True,'registered_route':None,'route_action':'none;no registered route'}
t=next(x for x in register['templates'] if x['id']==retired);assert t.get('route_key') is None;t.update(sync_enabled=False,price_check_enabled=False,price_scope_state='user_confirmed_off_site',maintenance_override=override)
t=next(x for x in inventory['templates'] if x['id']==retired);t.update(price_check_enabled=False,price_scope_state='user_confirmed_off_site',maintenance_override=override)
t=next(x for x in scope['templates'] if x['id']==retired);t.update(state='user_confirmed_off_site',maintenance_override=override)
m=next(x for x in manifest['templates'] if x['id']==retired);m.update(maintenance_state='user_confirmed_off_site',historical_preserved=True)
for x in reverse['properties'].get(old,[]):x.update(state='historical_off_site_not_maintained',verified_price=None)
for d in [register,scope,manifest]:d['updated_at']=now
inventory['eligible_template_count']=sum(x.get('price_scope_state')=='eligible' for x in inventory['templates']);inventory['known_portfolio_count']=sum(next((t.get('price_scope_state')=='eligible' for t in inventory['templates'] if t['id']==m['id']),False) for m in manifest['templates'])
for n,d in [('register.json',register),('active-price-scope.json',scope),('design-manifests.json',manifest),('price-inventory.json',inventory),('reverse-price-mappings.json',reverse)]:save(n,d)
alerts=load('alerts.json');key='source-unavailable:28-warrington-street-st-albans-christchurch';a=alerts['open'].pop(key);a.update(state='resolved_by_karan_replacement',resolved_at=now,resolution='Nine comparison cards replaced by25Shirley;standaloneWarrington historical preserved,no registered route',resolution_run=run,resolution_comment_ts='1796844636.842469');alerts['closed'][key]=a;alerts['last_successful_update_at']=now;save('alerts.json',alerts)
# Keep the earlier scheduled audit separately; this is a user-directed availability edit.
prior=load('last-run.json');save(str((R/'previous-scheduled-last-run.json').relative_to(ROOT)),prior)
summary={'run_id':run,'kind':'user_directed_comparison_replacement','completed_at':now,'templates_changed':9,'replacement':rep,'all_saved_readback_preservation_passed':True,'safe_links_images_passed':True,'desktop_mobile_renders':18,'static_link_image_occurrences_checked':sum(len(x['results']) for x in qa),'standalone_off_site_preserved':retired,'registered_route':None,'eligible_template_count_after':inventory['eligible_template_count'],'new_full_portfolio_price_audit':False,'prior_scheduled_audit_run':prior['run_id'],'notification_policy':'deduplicated canonical Slack task alert on first missing exact listing;never inferSold','slack_completion_comment_ts':'1796844636.842469','emails_sent':0,'activation_or_generic_rule_changes':0,'templates':[{'id':id,'name':d['name'],'zoho_url':f'https://crm.zoho.com/crm/org689609262/settings/templates?type=email&action=edit&templateId={id}'} for id,d in sorted(saved.items())]}
save(str((R/'summary.json').relative_to(ROOT)),summary);save('last-run.json',summary)
p=ROOT/'exceptions.md';p.write_text('10December2026 — Warrington source exception resolved by Karan-approved comparison replacement with25ShirleyRoad in9templates. Standalone Warrington preserved historical/off-site,no registered route. Saved readback/all static hrefs+images/800+375renders passed. Other exceptions unchanged. Evidence:runs/'+run+'/summary.json.\n\n'+p.read_text())
report=['# Warrington replacement','', 'Replaced nine Warrington comparison cards in Zoho with25ShirleyRoad,Shirley,Christchurch. Live photo,headline/unsold range$485,000–$625,000,2–3beds,1–2baths,one off-street carpark; image/text tracked links.','', 'Nine fresh snapshots committed before editing. All nine saved/re-read; outside-card DOM,subjects,names,folders,modules,tokens,attachments and native content types preserved. All safe static links/images and18desktop/mobile renders passed. Native unsubscribe/signature destinations retained without recipient resolution or actions. No sends,activation or generic-rule edits.','', 'Standalone Warrington investor remains unchanged in Zoho,held out of active maintenance after Karan confirmed it off-site. No registered route exists. Missing-source notifications are explicit in sync.md and posted to the canonical Slack task.','', '| Updated template | Zoho |','|---|---|']+[f'| {x["name"]} | [Open]({x["zoho_url"]}) |' for x in summary['templates']]
(R/'report.md').write_text('\n'.join(report)+'\n');print(json.dumps({k:summary[k] for k in ['templates_changed','desktop_mobile_renders','static_link_image_occurrences_checked','eligible_template_count_after']}))
