"""Rebuild inventory and fetch exact public listing evidence. Never writes Zoho."""
import concurrent.futures, datetime, hashlib, json, re
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.parse import urlsplit, unquote
from html import unescape
from lxml import html

ROOT=Path(__file__).resolve().parents[1]
BASE='https://www.thepropertyfactory.co.nz'
RELATED={
 '44 Golf Links Road':['103-warden','104-north-parade','28-warrington'],
 '332 Oxford Terrace':['300-310-manchester','328-330-armagh','300-hereford'],
 '4 Oakridge Street':['coe-street','52-creekside'],
 '11 Hobson Street':['54-rutherford','68-storey'],
 '60 Division Street':['27-29-kilmarnock','15-picton','canopy-55-deans'],
 '46–48 Rosebery Street':['34-hillier','138-simeon','9-forsyth'],
 '300 Hereford Street':['29-berry','2-138-fitzgerald','14-whiteleigh'],
 '300 and 310 Manchester Street':['328-330-armagh','332-oxford','287-barbadoes'],
 'Spreydon New Builds':['34-hillier','138-simeon','46-48-rosebery','9-forsyth']}
FROZEN=[]  # Released by Karan, 3 Dec 2026
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def dump(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def exact_url(u):
 u=unescape(u).replace('\\/','/'); p=urlsplit(u)
 if p.hostname not in ['www.thepropertyfactory.co.nz','thepropertyfactory.co.nz'] or not p.path.startswith('/property/'):return None
 if 'vardon' in p.path:return None
 return BASE+p.path.rstrip('/')
def fetch(u):
 slug=urlsplit(u).path.rsplit('/',1)[-1]; checked=now()
 try:
  with urlopen(Request(u,headers={'User-Agent':'TPF enquiry register audit'}),timeout=35) as r:
   raw=r.read().decode('utf-8');status=r.status; final=r.url
  (ROOT/'evidence/listings').mkdir(parents=True,exist_ok=True)
  redacted=re.sub(r'pat[A-Za-z0-9]{10,}\.[A-Za-z0-9]{20,}', '[REDACTED_AIRTABLE_TOKEN]', raw)
  (ROOT/'evidence/listings'/f'{slug}.html').write_text(redacted)
  t=html.fromstring(raw); h=t.xpath('//h1'); title=' '.join(h[0].text_content().split()) if h else None
  side=t.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," property-sidebar__block ") and contains(@class,"mod--first")]')
  side=side[0] if side else None
  def val(field):
   a=side.xpath('.//*[@fs-list-field=$f]',f=field) if side is not None else []
   return ' '.join(a[0].text_content().split()) if a else None
  prices={'low':val('price'),'high':val('price-high')}
  body=t.xpath('//body')[0]
  for e in body.xpath('.//script|.//style'):e.drop_tree()
  text=' '.join(body.text_content().split()); own=text.split('Explore Similar Properties')[0]
  # The category marker must be attached to the exact page, not its related cards/footer.
  sold_nodes=side.xpath('.//*[@data-tpf-sold-text]') if side is not None else []
  sold=any('sold' in e.text_content().lower() and not e.xpath('ancestor-or-self::*[contains(@class,"w-condition-invisible")]') for e in sold_nodes)
  categories=t.xpath('//*[contains(@class,"breadcrumbs") or contains(@class,"breadcrumb")]')
  category_text=' '.join(e.text_content() for e in categories)
  return {'url':u,'final_url':final,'checked_at':checked,'http_status':status,'title':title,'published_price':prices,'status':'sold_out' if sold else ('accessible' if title and side is not None else 'unknown'),'sale_status_evidence':'visible primary sidebar sold marker' if sold else 'No explicit primary sold marker; accessible is not unit-inventory confirmation','price_locator':'primary .property-sidebar__block.mod--first [fs-list-field=price/price-high]','primary_excerpt':own[:14000],'frozen_price':any(x in slug for x in FROZEN),'sha256':hashlib.sha256(raw.encode()).hexdigest(),'snapshot_sha256':hashlib.sha256(redacted.encode()).hexdigest(),'snapshot_redacted':redacted!=raw}
 except Exception as e:return {'url':u,'checked_at':checked,'status':'exception','error':str(e),'frozen_price':any(x in slug for x in FROZEN)}

def build():
 if (ROOT/'approvals.md').exists():raise RuntimeError('Baseline rebuild disabled after approvals; preserve approved scope and current snapshots')
 inv=json.loads((ROOT/'evidence/dans-inventory.json').read_text())
 sitemap=re.findall(r'<loc>(.*?)</loc>',(ROOT/'evidence/sitemap.xml').read_text())
 props=[x for x in sitemap if '/property/' in x and 'vardon' not in x]
 related={k:[next(x for x in props if x.rsplit('/',1)[-1].startswith(prefix)) for prefix in v] for k,v in RELATED.items()}
 templates=[];urls=set(u for v in related.values() for u in v)
 for m in inv:
  f=ROOT/'snapshots/baseline'/f'{m["id"]}.html'
  if not f.exists():continue
  s=f.read_text(); t=html.fromstring(s)
  links=list(dict.fromkeys(filter(None,(exact_url(x) for x in t.xpath('//a/@href')))))
  # Builder JSON snapshots may hold links as escaped JSON strings.
  links+= [u for u in dict.fromkeys(filter(None,(exact_url(x) for x in re.findall(r'https?[^\s"<>]+',s)))) if u not in links]
  key=next((k for k in RELATED if k in m['name']),None)
  primary=links[0] if links and key!='Spreydon New Builds' else None
  if not primary:
   # Only resolve a name when the numeric street prefix matches a unique sitemap slug.
   prefix=re.match(r'(\d+\s+[A-Za-z]+\s+(?:Road|Street|Avenue|Place))',m['name'])
   candidates=[u for u in props if prefix and prefix[0].lower().replace(' ','-') in u]
   if len(candidates)==1:primary=candidates[0]
  if primary:urls.add(primary)
  urls.update(links)
  templates.append({'id':m['id'],'name':m['name'],'subject':m['subject'],'category':m['category'],'associated':m['associated'],'content_type':m['content_type'],'folder_id':m['folder']['id'],'snapshot':str(f.relative_to(ROOT)),'primary_url':primary,'primary_match':'template property link' if primary in links else ('unique name match in sitemap' if primary else 'unresolved or non-property'),'existing_property_links':links,'related_urls':related.get(key,links[1:]),'route_key':key,'scope':'listing_enquiry' if key and key!='Spreydon New Builds' else ('generic_enquiry' if key else 'inventory_only'),'price_mentions':re.findall(r'\$\s*[\d,]+(?:\.\d+)?',' '.join(t.text_content().split())),'baseline_sha256':hashlib.sha256(s.encode()).hexdigest()})
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:results=list(ex.map(fetch,sorted(urls)))
 register={'schema_version':1,'created_at':now(),'folder':{'id':'3992739000110561098','name':'Dans Folder'},'slack':{'workspace':'TFNM2DMFE','list_id':'F0CJN2VCK63','record_id':'Rec0CPR5UT932','merge_candidate':'Rec0CNKAWLV46'},'excluded_properties':['83 Vardon Road','84 Vardon Road'],'frozen_price_properties':FROZEN,'templates':templates,'properties':results,'related_mapping':related}
 dump(ROOT/'register.json',register)
 print(json.dumps({'templates':len(templates),'listing_enquiry':sum(t['scope']=='listing_enquiry' for t in templates),'properties':len(results),'exceptions':[r for r in results if r['status']!='accessible']}))
if __name__=='__main__':build()
