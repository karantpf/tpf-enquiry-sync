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
  # Separate adjacent HTML nodes so '$659,000' + '2 beds' never becomes $659,0002.
  text=' '.join(' '.join(t.itertext()).split());links=t.xpath('//a/@href')
 except Exception:text=content;links=[]
 urls=[]
 for url in links:
  full=urljoin('https://www.thepropertyfactory.co.nz/',url);p=urlsplit(full)
  if (p.hostname or '').endswith('thepropertyfactory.co.nz') and p.path.startswith('/property/'):
   canon=urlunsplit(('https','www.thepropertyfactory.co.nz',p.path.rstrip('/'),'',''))
   if canon not in urls:urls.append(canon)
 number=r'(?:\d{1,3}(?:[,\u0027\u2019]\d{3})+|\d+)(?:\.\d+)?(?:\s*[kKmM]\b)?'
 pattern=re.compile(r'(?:NZ\s*)?\$\s*'+number)
 amounts=[{'value':m.group().strip(),'context':text[max(0,m.start()-130):m.end()+130]} for m in pattern.finditer(text)]
 unmarked=re.compile(r'\b(?:asking(?: price)?|priced?(?: from| between| range)?|from)\s*[:–—-]?\s*(?:NZD?\s*)?('+number+r')',re.I)
 bare=[{'value':m[1],'context':text[max(0,m.start()-130):m.end()+130]} for m in unmarked.finditer(text) if re.search(r'[,\u0027\u2019]|[kKmM]\b',m[1]) or float(m[1])>=100000]
 merges=re.findall(r'\$\{!?[^}]+\}',content+' '+(subject or ''));dynamic=[v for v in merges if re.search(r'price|asking|\.amount',v,re.I)]
 subject_bare=[m[1] for m in unmarked.finditer(subject or '') if re.search(r'[,\u0027\u2019]|[kKmM]\b',m[1]) or float(m[1])>=100000]
 needs=bool(amounts or bare or pattern.search(subject or '') or subject_bare)
 return {'dynamic_price_merge_fields':sorted(set(dynamic)),'property_urls':urls,'body_amount_contexts':amounts,'unmarked_asking_price_contexts':bare,'subject_amounts':[m.group().strip() for m in pattern.finditer(subject or '')],'subject_unmarked_asking_prices':subject_bare,'requires_price_mapping':needs,'classification':'price_contexts_need_asking_price_scope_review' if needs else 'dynamic_price_binding_review_pending' if dynamic else 'no_static_currency_amounts'}
def stamp(value):
 try:return int(datetime.datetime.fromisoformat(str(value).replace('Z','+00:00')).timestamp())
 except (ValueError,TypeError):return str(value)
def main():
 p=ROOT/'price-inventory.json';index=json.loads(p.read_text());existing={}
 role_path=ROOT/'currency-role-register.json';roles={r['id']:r for r in json.loads(role_path.read_text()).get('templates',[])} if role_path.exists() else {}
 # Reuse only a full body with the same current server modification timestamp at list API precision.
 for f in [*ROOT.glob('price-cache/*.json'),*ROOT.glob('runs/**/*.json'),*ROOT.glob('snapshots/**/*.json'),*ROOT.glob('evidence/**/*.json')]:
  try:d=json.loads(f.read_text())
  except Exception:continue
  if isinstance(d,dict) and d.get('id') and ('mail_content' in d or 'content' in d) and d.get('modified_time'):
   existing[(str(d['id']),stamp(d['modified_time']))]=(d,str(f.relative_to(ROOT)))
 covered=0
 for m in index['templates']:
  m['price_check_enabled']=m.get('price_scope_state')=='eligible'
  freshcache=ROOT/'price-cache'/f"{m['id']}.json"
  if freshcache.exists():
   current=json.loads(freshcache.read_text())
   if isinstance(stamp(current.get('modified_time')),int) and isinstance(stamp(m.get('modified_time')),int) and stamp(current.get('modified_time'))>stamp(m.get('modified_time')):
    for key in ['name','subject','modified_time','folder','category','content_type','primary_module']:m[key]=current.get(key)
    m['metadata_reconciled_from_newer_full_read']=True
  cached=existing.get((m['id'],stamp(m.get('modified_time'))))
  if cached:
   d,path=cached;m.update(body_state='current_body_cached',body_cache=path,price_scan=inspect(d.get('mail_content') or d.get('content') or '',d.get('subject','')));covered+=1
   role=roles.get(m['id'])
   if role and stamp(role.get('server_modified_time'))==stamp(m.get('modified_time')) and not m['price_scan'].get('dynamic_price_merge_fields') and not m['price_scan'].get('property_urls'):
    m['price_scan'].update(classification=role['classification'],requires_price_mapping=False,currency_role_review='currency-role-register.json',reviewed_at=role['reviewed_at'])
    m.update(price_scope_state='reviewed_no_current_asking_price',price_check_enabled=False)
   elif role and m.get('price_scope_state')=='reviewed_no_current_asking_price':m.update(price_scope_state='needs_currency_role_reverification',price_check_enabled=False)
  else:m.update(body_state='needs_full_read',price_scan={'classification':'not_yet_body_checked'})
  if not cached and m['id'] in roles and m.get('price_scope_state')=='reviewed_no_current_asking_price':m.update(price_scope_state='needs_currency_role_reverification',price_check_enabled=False)
 scoped=json.loads((ROOT/'price-policy.json').read_text()).get('scope_mode')=='live_active_in_use'
 index.update(body_indexed_count=covered,unindexed_body_count=len(index['templates'])-covered,price_policy='live active properties and in-use templates; current-use evidence required; historical cache coverage retained separately' if scoped else 'all templates; cache only at matching server precision',indexed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='historical_sweep_stopped_current_use_scope_reconciliation_in_progress' if scoped else 'body_baseline_complete' if covered==len(index['templates']) else 'full_body_baseline_pending')
 temp=p.with_suffix('.next.json');temp.write_text(json.dumps(index,indent=2,ensure_ascii=False)+'\n');temp.replace(p);print(json.dumps({'discovered':len(index['templates']),'current_bodies_indexed':covered,'pending_full_bodies':len(index['templates'])-covered}))
if __name__=='__main__':main()
