"""Build a resumable all-template body/price index from fresh metadata and verified caches."""
from pathlib import Path
from lxml import html
from urllib.parse import urlsplit,urlunsplit,urljoin
import json,re,datetime,sys
ROOT=Path(__file__).resolve().parents[1]
def inspect(content,subject):
 try:
  t=html.fromstring(content or '<div></div>')
  for n in t.xpath('//style|//script'):n.getparent().remove(n)
  text=' '.join(t.text_content().split());links=t.xpath('//a/@href')
 except Exception:text=content;links=[]
 urls=[]
 for url in links:
  full=urljoin('https://www.thepropertyfactory.co.nz/',url);p=urlsplit(full)
  if (p.hostname or '').endswith('thepropertyfactory.co.nz') and p.path.startswith('/property/'):
   canon=urlunsplit(('https','www.thepropertyfactory.co.nz',p.path.rstrip('/'),'',''))
   if canon not in urls:urls.append(canon)
 pattern=re.compile(r'(?:NZ\s*)?\$\s*\d[\d,]*(?:\.\d+)?\s*[kKmM]?')
 amounts=[{'value':m.group().strip(),'context':text[max(0,m.start()-130):m.end()+130]} for m in pattern.finditer(text)]
 return {'property_urls':urls,'body_amount_contexts':amounts,'subject_amounts':[m.group().strip() for m in pattern.finditer(subject or '')],'requires_price_mapping':bool(amounts or pattern.search(subject or '')),'classification':'no_static_currency_amounts' if not amounts and not pattern.search(subject or '') else 'price_contexts_need_asking_price_scope_review'}
def stamp(value):
 try:return int(datetime.datetime.fromisoformat(str(value).replace('Z','+00:00')).timestamp())
 except (ValueError,TypeError):return str(value)
def main():
 p=ROOT/'price-inventory.json';index=json.loads(p.read_text());existing={}
 # Reuse only a full body with the same current server modification timestamp at list API precision.
 for f in [*ROOT.glob('price-cache/*.json'),*ROOT.glob('runs/**/*.json'),*ROOT.glob('snapshots/**/*.json'),*ROOT.glob('evidence/**/*.json')]:
  try:d=json.loads(f.read_text())
  except Exception:continue
  if isinstance(d,dict) and d.get('id') and ('mail_content' in d or 'content' in d) and d.get('modified_time'):
   existing[(str(d['id']),stamp(d['modified_time']))]=(d,str(f.relative_to(ROOT)))
 covered=0
 for m in index['templates']:
  m['price_check_enabled']=True
  freshcache=ROOT/'price-cache'/f"{m['id']}.json"
  if freshcache.exists():
   current=json.loads(freshcache.read_text())
   if isinstance(stamp(current.get('modified_time')),int) and isinstance(stamp(m.get('modified_time')),int) and stamp(current.get('modified_time'))>stamp(m.get('modified_time')):
    for key in ['name','subject','modified_time','folder','category','content_type','primary_module']:m[key]=current.get(key)
    m['metadata_reconciled_from_newer_full_read']=True
  cached=existing.get((m['id'],stamp(m.get('modified_time'))))
  if cached:
   d,path=cached;m.update(body_state='current_body_cached',body_cache=path,price_scan=inspect(d.get('mail_content') or d.get('content') or '',d.get('subject','')));covered+=1
  else:m.update(body_state='needs_full_read',price_scan={'classification':'not_yet_body_checked'})
 index.update(body_indexed_count=covered,unindexed_body_count=len(index['templates'])-covered,price_policy='all templates regardless of folder/module/design/approval; cache only if same current modified_time at list API precision',indexed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='body_baseline_complete' if covered==len(index['templates']) else 'full_body_baseline_pending')
 p.write_text(json.dumps(index,indent=2,ensure_ascii=False)+'\n');print(json.dumps({'discovered':len(index['templates']),'current_bodies_indexed':covered,'pending_full_bodies':len(index['templates'])-covered}))
if __name__=='__main__':main()
