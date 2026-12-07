from pathlib import Path
from lxml import html
from urllib.parse import unquote,quote,urlsplit,urlunsplit
from copy import deepcopy
import re,json
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent;live=json.loads((R/'live.json').read_text());photos=json.loads((R/'known-photos.json').read_text());facts=[]
def clean(s):return ' '.join(s.split())
def weburl(u):
 p=urlsplit(u);return urlunsplit((p.scheme,p.netloc,quote(unquote(p.path),safe='/,()_-.'),p.query,p.fragment))
for p in live:
 slug=p['url'].rsplit('/',1)[-1]
 if p['status']=='exception':continue
 raw=unquote((R/'listings'/(slug+'.html')).read_text());t=html.fromstring(raw)
 for n in t.xpath('//script|//style'):n.getparent().remove(n)
 metrics={}
 for block in t.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," property-invest__block ")]'):
  b=deepcopy(block);labels=b.xpath('.//*[contains(concat(" ",normalize-space(@class)," ")," h6 ")]');label=clean(' '.join(n.text_content() for n in labels))
  for n in b.xpath('.//*[contains(@class,"w-condition-invisible")]|.//img')+labels:
   if n.getparent() is not None:n.getparent().remove(n)
  value=clean(b.text_content());metrics[label]=value
 rich=[clean(n.text_content()) for n in t.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," w-richtext ")]') if len(clean(n.text_content()))>70]
 completion=t.xpath('//*[@fs-list-field="completion"]/text()');completion=clean(completion[0]) if completion else None
 hero=photos.get(p['url']);og=t.xpath('//meta[@property="og:image"]/@content')
 if not hero and og and re.search(r'\.(?:jpe?g|png)$',og[0],re.I):hero=og[0]
 # Exact-property images linked by existing same-city designs have already been validated.
 # Filename candidates must contain the property's unique street words; never borrow a neighbour.
 if not hero:
  words=slug.split('-');key=next((w for w in words if not w.isdigit() and w not in ['canopy','lot']),None)
  jpgs=list(dict.fromkeys(re.findall(r'https://cdn\.prod\.website-files\.com/[^<>"\n]+?\.(?:jpg|jpeg|png)',raw,re.I)))
  candidates=[u for u in jpgs if key in unquote(u).lower() and (not re.search(r'\d+',p['title']) or re.search(r'\d+',p['title'])[0] in unquote(u))]
  if slug.startswith('canopy'):candidates=[u for u in jpgs if 'deans' in u.lower() and '-p-' not in u]
  if candidates:hero=candidates[0]
  if not hero:
   # Use exact public photo references in the property's existing full-body template when available.
   for file in R.glob('*-candidate.json'):
    d=json.loads(file.read_text());name=d.get('name','').lower();address=p['title'].split(',')[0].lower();basekey=next((w for w in slug.split('-') if len(w)>3 and w not in ['street','road','avenue']),None)
    if not basekey or basekey not in name:continue
    z=html.fromstring(d.get('mail_content') or d['content']);urls=z.xpath('//img/@src');external=[u for u in urls if u.startswith('https://cdn.prod.website-files.com/6909cf2a') and re.search(r'\.(?:jpe?g|png)(?:\?|$)',u,re.I)]
    if external:hero=external[0];break
 if hero:hero=weburl(hero);photos[p['url']]=hero
 pdf=t.xpath('//a[contains(@href,".pdf")]/@href');pdf=next((u for u in pdf if '/pdfs/' in u and 'cloudfront' in u),None)
 f={'url':p['url'],'slug':slug,'title':p.get('title'),'status':p['status'],'category':p.get('category'),'headline_price':p.get('headline_price'),'stock_table':p.get('stock_table'),'stock_rows':p.get('stock_rows',[]),'metrics':metrics,'completion':completion,'hero':hero,'cashflow_pdf':pdf,'description':rich[0] if rich else '', 'investment_description':next((s for s in rich if 'rental' in s.lower() or 'capital growth' in s.lower()),'')};facts.append(f)
 if p['status']=='active':print(slug,'PRICE',p['headline_price'],'METRICS',metrics,'COMPLETION',completion,'HERO',bool(hero),'DESCRIPTION',f['description'][:360])
(R/'facts.json').write_text(json.dumps(facts,indent=2)+'\n');(R/'known-photos.json').write_text(json.dumps(photos,indent=2)+'\n')
