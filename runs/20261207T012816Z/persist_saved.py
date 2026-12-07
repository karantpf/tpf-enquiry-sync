from pathlib import Path
from lxml import html
import json,datetime,hashlib,sys,shutil
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent;now=datetime.datetime.now(datetime.timezone.utc).isoformat();sys.path.insert(0,str(ROOT/'scripts'));from index_price_templates import inspect
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
idx=read(ROOT/'price-inventory.json');byid={t['id']:t for t in idx['templates']};man=read(ROOT/'design-manifests.json');reg=read(ROOT/'register.json');scope=read(ROOT/'active-price-scope.json');meta={t['id']:t for t in read(R/'metadata.json')};qa=read(R/'price-edits/qa-results.json');assert len(qa)==6
for q in qa:
 assert q['links_passed'] and len(q['renders'])==2 and all(not v.get('error') and not v.get('broken') and v['scroll']<=v['width'] for v in q['renders'])
 tid=q['id'];d=read(R/'price-edits'/f'{tid}-saved.json');body=d.get('mail_content') or d['content'];tree=html.fromstring(body);saved=str((R/'price-edits'/f'{tid}-saved.html').relative_to(ROOT));v=read(R/'price-edits'/f'{tid}-verification.json');assert v['passed']
 t=byid[tid]
 for k in ['name','subject','modified_time','folder','category','content_type','primary_module']:t[k]=d[k];meta[tid][k]=d[k]
 t.update(body_cache='price-cache/'+tid+'.json',body_state='current_body_cached',price_scan=inspect(body,d['subject']))
 for m in man['templates']:
  if m['id']!=tid:continue
  for c in m.get('cards',m.get('comparisons',[])):c['price']=tree.xpath(c['price_xpath'])[0].text_content().strip()
  m.update(header_price=int(tree.xpath(m['header_price_xpath'])[0].text_content().strip().replace('$','').replace(',','')),saved_html=saved,sha256=hashlib.sha256(body.encode()).hexdigest(),verified_at=now,link_check=str((R/'price-edits'/f'{tid}-links.json').relative_to(ROOT)),renders=[str((R/'price-edits'/f'{tid}-{w}.png').relative_to(ROOT)) for w in [800,375]])
  for t in reg['templates']:
   if t['id']==tid:t.update(saved_html=saved,current_snapshot=saved,current_sha256=m['sha256'],last_verified_at=now)
  for t in scope['templates']:
   if t['id']==tid:t.update(saved_html=saved,current_server_modified_time=d['modified_time'])
man['updated_at']=now;scope['updated_at']=now
for name,d in [('price-inventory.json',idx),('design-manifests.json',man),('register.json',reg),('active-price-scope.json',scope)]:write(ROOT/name,d)
write(R/'metadata-after-saves.json',list(meta.values()));shutil.copy2(R/'dry-run.json',R/'dry-run-before.json');print('Persisted6verifiedprice-onlysaves')
