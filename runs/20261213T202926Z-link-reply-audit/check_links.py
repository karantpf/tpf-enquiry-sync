from pathlib import Path
from lxml import html
import json,sys,re,concurrent.futures,datetime
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent;sys.path.insert(0,str(ROOT/'scripts'));import check_saved_links
check_saved_links.LEGACY=True
read=lambda p:json.load(open(p));coverage=read(R/'body-coverage.json');assert not coverage['pending'];templates=[];entries={}
for t in coverage['covered']:
 d=read(ROOT/t['body_cache']);body=d.get('mail_content') or d.get('content') or '';tree=html.fromstring(body);own=[]
 for a in tree.xpath('//a[@href]'):
  u=a.get('href');kind='exempt' if re.search(r'unsubscribe|opt[ -]?out|manage (?:your )?subscriptions',a.text_content(),re.I) else 'href';key=(kind,u);entries.setdefault(key,[]).append(t['id']);own.append(key)
 for u in tree.xpath('//img/@src'):
  key=('image',u);entries.setdefault(key,[]).append(t['id']);own.append(key)
 templates.append({**t,'content_type':d['content_type'],'entries':own,'zoho_edit_link':'https://crm.zoho.com/crm/org689609262/settings/templates?type=email&action=edit&templateId='+t['id']})
print(json.dumps({'templates':len(templates),'unique_entries':len(entries),'href_occurrences':sum(k=='href' for t in templates for k,u in t['entries']),'image_occurrences':sum(k=='image' for t in templates for k,u in t['entries'])}),flush=True)
checkpoint=R/'link-results-checkpoint.json'
results={(v['kind'],v['url']):v for v in read(checkpoint)} if checkpoint.exists() else {}
with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
 futures={pool.submit(check_saved_links.check_one,key):key for key in entries if key not in results}
 for f in concurrent.futures.as_completed(futures):
  key=futures[f];result=f.result();result['affected_template_ids']=sorted(set(entries[key]));results[key]=result
  if len(results)%50==0:print(json.dumps({'entries_checked':len(results),'of':len(entries)}),flush=True)
  (R/'link-results-checkpoint.json').write_text(json.dumps(list(results.values()),indent=2)+'\n')
def passed(v):return v.get('passed',v.get('status')=='native_merge_destination')
for t in templates:
 t['failures']=[results[key] for key in t['entries'] if not passed(results[key])];t['passed']=not t['failures'];t['unique_entries']=len(set(t['entries']));t.pop('entries')
report={'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'templates_checked':len(templates),'templates_passed':sum(t['passed'] for t in templates),'templates_with_issues':sum(not t['passed'] for t in templates),'unique_entries':len(results),'unique_http_passed':sum(bool(v.get('passed')) and v.get('status')==200 for v in results.values()),'native_or_action_exemptions':sum(v.get('status') in ['native_merge_destination','native_embedded_image','non_http_destination'] for v in results.values()),'failed_unique_entries':sum(not passed(v) for v in results.values()),'templates':templates,'results':list(results.values()),'scope':'88maintainedlive/in-use templates only;fullcurrentbody versions matchfreshmetadata;nohistoricalsweep;nativeunsubscribe/signatureactionsnotinvoked;realrecipientnotresolved'}
(R/'link-audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ['templates','results']}),flush=True);print(json.dumps([v for v in results.values() if not passed(v)]),flush=True)
