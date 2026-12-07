from pathlib import Path
from lxml import html
import json,datetime,hashlib,sys,shutil,zipfile,collections
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent;RID=R.name;now=datetime.datetime.now(datetime.timezone.utc).isoformat();sys.path.insert(0,str(ROOT/'scripts'));from index_price_templates import inspect
def read(f):return json.loads((ROOT/f).read_text())
def write(f,d):(ROOT/f).write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
def upsert(items,item,key='id'):
 for i,x in enumerate(items):
  if x[key]==item[key]:items[i]=item;return
 items.append(item)
plan=read(str(R.relative_to(ROOT)/'ready-plan.json'));assert len(plan)==30
qa=read(str(R.relative_to(ROOT)/'qa-saved-30.json'));assert len(qa)==60 and all(not v['broken'] and v['scroll']<=v['width'] for v in qa)
links=read(str(R.relative_to(ROOT)/'saved-link-checks.json'));assert len(links['templates'])==30 and all(v['passed'] for v in links['templates'])
man=read('design-manifests.json');reg=read('register.json');scope=read('active-price-scope.json');idx=read('price-inventory.json');queue=read('investment-picks-queue.json');reverse=read('reverse-price-mappings.json');live={p['url']:p for p in read(str(R.relative_to(ROOT)/'live.json'))};ids=set();rows=[]
out=ROOT/'deliverables/investment-picks';out.mkdir(exist_ok=True)
for p in plan:
 slug=p['slug'];d=read(str(R.relative_to(ROOT)/(slug+'-saved.json')));tid=d['id'];ids.add(tid);v=read(str(R.relative_to(ROOT)/(slug+'-verification.json')));assert v['readback'] and v['visible_copy_links_images_tokens_prices_verified']
 body=(R/(slug+'-saved.html')).read_text();tree=html.fromstring(body);sha=hashlib.sha256(body.encode()).hexdigest();saved=str((R/(slug+'-saved.html')).relative_to(ROOT));cards=p['comparisons']
 for c in cards:c['source_checked_at']=live[c['url']]['checked_at']
 m={'id':tid,'name':d['name'],'subject':d['subject'],'folder':d['folder'],'category':d['category'],'audience':'investor','primary_url':p['url'],'primary_cta_url':p['url'],'primary_slug':slug,'city':p['city'],'campaign':slug+'-investor','header_price':p['headline_price']['low'],'header_price_xpath':'//h1/following-sibling::p[2]/span','hero':p['hero'],'layouts':p['layouts'],'comparisons':cards,'saved':True,'verified_at':now,'saved_html':saved,'sha256':sha,'mobile_photo_layout':'full_width_above_details_at_620px','link_check':str((R/'saved-link-checks.json').relative_to(ROOT)),'renders':[str((R/(slug+'-saved-'+str(w)+'.png')).relative_to(ROOT)) for w in [800,375]],'financial_source':'Exact live webpage overview; website authority over PDFs per Karan; historical growth is not a forecast','source_review':str((R/'facts.json').relative_to(ROOT)),'financial_metrics':p['metrics'],'price_scope':'Exact advertised development headline; non-Sold unit stock, including Under Contract until Sold'}
 assert tree.xpath(m['header_price_xpath'])[0].text_content()=='$'+f"{m['header_price']:,}"
 for c in cards:assert tree.xpath(c['price_xpath'])[0].text_content()==c['price']
 upsert(man['templates'],m)
 old=next((x for x in reg['templates'] if x['id']==tid),{})
 rr=old|{'id':tid,'name':d['name'],'subject':d['subject'],'folder_id':d['folder']['id'],'category':d['category'],'content_type':d['content_type'],'primary_url':p['url'],'related_urls':[c['url'] for c in cards],'scope':'listing_enquiry','audience':'investor','route_key':old.get('route_key'),'sync_enabled':True,'price_check_enabled':True,'price_scope_state':'eligible','design_manifest':'design-manifests.json','saved_html':saved,'current_snapshot':saved,'current_sha256':sha,'last_verified_at':now,'design_status':'approved_batch_saved_verified','mobile_photo_layout':m['mobile_photo_layout'],'price_locations':[]}
 if slug.startswith('296-shakespeare'):rr.update(replaces_design_template_id='3992739000240039457',original_preserved=True)
 upsert(reg['templates'],rr)
 scope_item={'id':tid,'name':d['name'],'state':'eligible','primary_url':p['url'],'related_urls':rr['related_urls'],'use_evidence':'explicit current enquiry portfolio selected/approved by Karan;7Dec2026 complete Investment Picks investor rollout','zoho_usage':{k:d.get(k) for k in ['active','associated','last_used_time']},'current_server_modified_time':d['modified_time'],'saved_html':saved,'last_live_evidence':[{k:live[u][k] for k in ['url','status','checked_at']} for u in [p['url']]+rr['related_urls']]}
 upsert(scope['templates'],scope_item)
 t=next((x for x in idx['templates'] if x['id']==tid),{'id':tid})
 for k in ['name','subject','modified_time','folder','category','content_type','primary_module','rid']:t[k]=d.get(k)
 t.update(body_state='current_body_cached',body_cache='price-cache/'+tid+'.json',price_scan=inspect(body,d['subject']),price_scope_state='eligible',price_check_enabled=True,price_scope_evidence=scope_item['use_evidence'],price_audit={'run_id':RID,'checked_at':now,'state':'verified_investor_rollout','source_evidence':str((R/'live.json').relative_to(ROOT))},last_design_update={'run':RID,'verified_at':now,'mobile_full_width_photos':True})
 upsert(idx['templates'],t);write('price-cache/'+tid+'.json',d)
 for q in queue['items']:
  if q['url']==p['url']:q.update(state='saved_verified',existing_investor_id=tid,saved_run=str(R.relative_to(ROOT)),saved_at=now)
 for src,dest in [(slug+'-saved.html',slug+'-investor.html'),(slug+'-saved-800.png',slug+'-investor-800.png'),(slug+'-saved-375.png',slug+'-investor-375.png')]:shutil.copy2(R/src,out/dest)
 rows.append({'id':tid,'name':d['name'],'subject':d['subject'],'url':p['url'],'operation':p['operation'],'folder':d['folder']['name'],'zoho_url':'https://crm.zoho.com/crm/org689609262/settings/templates?type=email&action=edit&templateId='+tid,'saved_html':saved,'readback_link_render_verified':True})
for q in queue['items']:
 if q['url'].endswith('/36-marlow-street-st-kilda-dunedin'):q.update(state='excluded_confirmed_sold',source_evidence=str((R/'live.json').relative_to(ROOT)),excluded_at=now,reason='Explicit sold-properties category / live stock; no promotional template rebuilt')
for url,entries in list(reverse['properties'].items()):reverse['properties'][url]=[x for x in entries if x.get('template_id') not in ids]
for m in man['templates']:
 if m['id'] not in ids:continue
 for u,xp,price in [(m['primary_url'],m['header_price_xpath'],'$'+f"{m['header_price']:,}")]+[(c['url'],c['price_xpath'],c['price']) for c in m['comparisons']]:
  reverse['properties'].setdefault(u,[]).append({'template_id':m['id'],'scope':'Exact live development headline; unsold stock includes Under Contract until Sold','xpath':xp,'verified_price':price,'state':'verified_current','verified_at':now})
for p in live.values():upsert(reg['properties'],p,'url')
man['updated_at']=scope['updated_at']=queue['updated_at']=now;reverse['run_id']=RID
queue['workflow']='All35 active Investment Pick investor templates saved/verified;36Marlow explicitly sold and excluded. Approved subject formula and photo-first mobile. No sends/activation. New collection members require separate creation authorization.'
queue['completed_active_count']=sum(q['state']=='saved_verified' for q in queue['items']);queue['sold_excluded_count']=sum(q['state']=='excluded_confirmed_sold' for q in queue['items']);queue['remaining_active_count']=sum(q['state'] not in ['saved_verified','excluded_confirmed_sold'] for q in queue['items']);assert queue['completed_active_count']==35 and queue['remaining_active_count']==0
idx['count']=len(idx['templates']);idx['eligible_template_count']=sum(t.get('price_scope_state')=='eligible' for t in idx['templates']);idx['known_portfolio_count']=len([t for t in reg['templates'] if t.get('sync_enabled')]);idx['body_indexed_count']=sum(t.get('body_state')=='current_body_cached' for t in idx['templates']);idx['unindexed_body_count']=len(idx['templates'])-idx['body_indexed_count'];idx['indexed_at']=now
for f,d in [('design-manifests.json',man),('register.json',reg),('active-price-scope.json',scope),('price-inventory.json',idx),('investment-picks-queue.json',queue),('reverse-price-mappings.json',reverse)]:write(f,d)
write(str((R/'completed-templates.json').relative_to(ROOT)),rows)
proof={'run_id':RID,'completed_at':now,'task':'User-authorized Investment Picks investor production; separate from price-only scheduled run','collection_count':36,'active_completed':35,'previously_completed':5,'saved_verified_this_run':30,'existing_investor_updates':10,'new_unsent_investor_templates':20,'sold_excluded':['36 Marlow Street, St Kilda, Dunedin'],'remaining_active':0,'source_listings_read':len(live),'source_prices_layouts_investment_figures_verified':True,'saved_desktop_mobile_renders':60,'links_images_unique_checked':links['unique_urls_checked'],'all_saved_links_passed':True,'enquiry_price_fields_verified_this_run':120,'templates_in_price_owner_scope_verified_this_run':30,'old_price_job_paused_confirmed':True,'emails_sent':0,'test_sends':0,'routing_changes':0,'generic_fallback_changes':0,'historical_body_sweep_resumed':False,'schedule_changed':False,'shakespeare_original_preserved':'3992739000240039457','shakespeare_replacement_id':next(x['id'] for x in rows if '/296-shakespeare-' in x['url'])}
write(str((R/'completion.json').relative_to(ROOT)),proof);write('last-run.json',proof)
report='''# Investment Picks investor rollout completed —7December2026

35active collection templates are saved and verified:5previously complete and30completed in this run.36MarlowStreet is explicitly Sold and excluded; no promotional rebuild or route changes. This run updated10existing investor templates and created20missing investor versions, including the separately approved Shakespeare HTML replacement. Original Shakespeare3992739000240039457 is untouched.

Each exact live listing/public stock table supplied the current headline price, unsold configurations, completion and investment overview. Under Contract is retained until Sold. Website financial figures take precedence over differing PDFs; financial figures are not changed by price-only maintenance. TBCcompletion, disputed areas and contradictory historical-growth periods are omitted. Cranford/McFaddens uses the live title278–280CranfordStreet. Approved same-photo JPEG delivery is used for StAsaph,Eversley,Haverstock,Cranford. No borrowed hero photos or invented figures. Same-city comparisons were used where3verified alternatives existed; otherwise headings/browse links truthfully describe a wider shortlist.

All30saved bodies passed exact subject,name,folder,module,category,native-token,copy,price,href and image readback;60screenshots at800/375 verify mobile full-width proportional photos above details and desktop176pxside-by-side comparisons. Every static href/image was GET-checked:430distinct URLs passed,including quiz fragments and PDF content. Recipient-dependent unsubscribe/signature destinations were preserved and exempt; no recipient selected. Desktop/mobile screenshots are browser renders, not delivered email tests. Full before snapshots were committed before each existing-template edit and every corrective re-save. Final visual review caught collapsed multi-row layout grids in Manchester,Fitzgerald and Canopy; all3were corrected with full-table mobile block rules and re-read/rendered. Mobile QA now checks layout-card width as well as comparison photos. Zoho stripped one slash-containing image alt; corrected to descriptive “at” wording. One separator transport encoding issue was corrected and verified using HTML character references.

The30templates have full current caches, design/price manifests, current-use eligibility evidence and reverse asking-price mappings. Old whole-body numeric mappings are skipped for redesigned templates so unrelated comparison/financial amounts cannot be changed by obsolete rules. The cloud price owner stays active every12hours; the other job remains paused. Future asking-price changes use the live site; the scheduled price task does not create templates. No sends, tests, routing activation, generic-rule changes, website edits or historic-library sweep.

## Saved this run

|Property|Zoho ID|Operation|Subject|
|---|---|---|---|
'''
for p,row in zip(plan,rows):report+='|'+p['title']+'|'+row['id']+'|'+row['operation']+'|'+row['subject'].replace('|','\\|')+'|\n'
(R/'report.md').write_text(report);shutil.copy2(R/'report.md',out/'completion-report.md');shutil.copy2(R/'completed-templates.json',out/'completed-templates.json')
(ROOT/'investment-picks.md').write_text('Completed7December2026:35active Investment Pick investor templates saved and verified;36MarlowStreet explicitly Sold and excluded.30completed this run(10existing updates,20new unsent investor versions),5previously completed. No remaining active queue items. Full report:'+str((R/'report.md').relative_to(ROOT))+'.\n\nApproved standard: exact live-site prices/figures;UnderContract retained untilSold;approved subjects;availability CTA after intro;full-width mobile comparison photos;native Zoho tokens. Shakespeare replacement approved and original preserved. Four exact-photo JPEG delivery URLs approved. No sends,routing or fallback changes. Scheduled price maintenance includes these current templates and remains separate from creation.\n')
with zipfile.ZipFile(out/'completed-investment-picks.zip','w',zipfile.ZIP_DEFLATED) as z:
 for f in [out/'completion-report.md',out/'completed-templates.json']+[out/(p['slug']+'-investor.html') for p in plan]:z.write(f,f.name)
print(json.dumps(proof))
