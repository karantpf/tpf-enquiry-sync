"""Suggest exact unique address matches from the live TPF sitemap. Never edits templates."""
from pathlib import Path
import json,re,unicodedata,sys
from lxml import etree,html
sys.path.insert(0,str(Path(__file__).resolve().parent));from read_live_listing import get
ROOT=Path(__file__).resolve().parents[1];RUN=ROOT/'runs/all-template-price-scope';p=RUN/'public-sitemap.xml'
if not p.exists():p.write_text(get('https://www.thepropertyfactory.co.nz/sitemap.xml')[0])
urls=[u for u in etree.fromstring(p.read_bytes()).xpath('//*[local-name()="loc"]/text()') if '/property/' in u]
suffixes={'street':'street','st':'street','road':'road','rd':'road','avenue':'avenue','ave':'avenue','place':'place','pl':'place','lane':'lane','ln':'lane','terrace':'terrace','drive':'drive','dr':'drive','way':'way','crescent':'crescent','close':'close','court':'court','parade':'parade','grove':'grove','esplanade':'esplanade','boulevard':'boulevard','rise':'rise'}
def tokens(s):return re.findall('[a-z0-9]+',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower())
def addrkey(s):
 ts=tokens(s)
 for i,t in enumerate(ts):
  if t in suffixes and i>0:return tuple(ts[:i]+[suffixes[t]])
 return tuple(ts[:4]) if len(ts)>3 and ts[0]=='lot' and ts[1].isdigit() else ()
bykey={}
for u in urls:
 k=addrkey(u.rsplit('/',1)[-1])
 if k and any(t.isdigit() for t in k[:3]):bykey.setdefault(k,[]).append(u)
idx=json.loads((ROOT/'price-inventory.json').read_text());resolved=0
for t in idx['templates']:
 scan=t.get('price_scan',{})
 if not scan.get('requires_price_mapping'):continue
 name=tokens(t['name']+' '+(t.get('subject') or '')+' '+' '.join(c['context'] for c in scan.get('body_amount_contexts',[])));candidates=[]
 # Exact contiguous address tokens. Street abbreviations normalize; numbers never fuzz.
 normalized=[suffixes.get(x,x) for x in name]
 for key,us in bykey.items():
  if len(us)!=1:continue
  if any(normalized[i:i+len(key)]==list(key) for i in range(len(normalized)-len(key)+1)):candidates.append(us[0])
 t['exact_address_candidates']=sorted(set(candidates));t['identity_candidate_method']='unique exact public-sitemap address tokens in name/subject/body currency context; final page/unit scope still requires validation'
 if candidates:resolved+=1
(RUN/'identity-candidates.json').write_text(json.dumps({t['id']:t.get('exact_address_candidates',[]) for t in idx['templates'] if t.get('exact_address_candidates')},indent=2)+'\n');print(json.dumps({'public_property_urls':len(urls),'templates_with_exact_address_candidates':resolved}))
