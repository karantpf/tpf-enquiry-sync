from pathlib import Path
from lxml import html
from urllib.parse import urlsplit,quote
import json,re,sys,datetime,hashlib,concurrent.futures,collections
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent;sys.path.insert(0,str(ROOT/'scripts'));from read_live_listing import get,TOKEN
SCRIPT='https://helpful-zuccutto-9a2f69.netlify.app/site-map.js';raw,_=get(SCRIPT)
# Published widget's anonymous read key is used only in memory; never written to evidence.
sb=re.search(r'var SB_URL\s*=\s*"([^"]+)"',raw)[1];key=re.search(r'var SB_KEY\s*=\s*"([^"]+)"',raw)[1]
plan=json.loads((R/'map-listing-plan.json').read_text())
def check(row):
 out=dict(row,checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat());url=row['candidate_urls'][0]
 try:
  page,final=get(url);assert urlsplit(final).path.rstrip('/')==urlsplit(url).path.rstrip('/'),'Listing redirected';t=html.fromstring(page);title=' '.join(t.xpath('//h1//text()'));assert title,'Missing listing heading';out.update(listing_url=url,listing_title=title,page_sha256=hashlib.sha256(page.encode()).hexdigest())
  mount=t.xpath('//*[@id="tpf-site-map"]');assert len(mount)==1,'Published unit-map embed missing/ambiguous';dev=mount[0].get('data-dev');assert dev,'Map development identity missing';scripts=t.xpath('//script[contains(@src,"site-map.js")]/@src');assert SCRIPT in scripts,'Different map implementation requires separate verification';out.update(map_development=dev,map_embed=html.tostring(mount[0],encoding='unicode'),map_script=SCRIPT)
  endpoint=sb+'/rest/v1/kv?select=value&key=eq.'+quote('sitemap-live:'+dev,safe='');doc=None;feedsource=None
  try:
   value,_=get(endpoint,{'apikey':key,'Authorization':'Bearer '+key});items=json.loads(value)
   if items and isinstance(items,list):doc=json.loads(items[0]['value']) if isinstance(items[0]['value'],str) else items[0]['value'];feedsource='published live-key feed'
  except Exception as e:out['live_feed_exception']=str(e)[:150]
  if not doc:
   try:value,_=get('https://'+urlsplit(SCRIPT).netloc+'/sitemaps/'+dev+'.json');doc=json.loads(value);feedsource='published static fallback'
   except Exception as e:out.update(state='no_working_published_map',reason='No published live or static map feed',static_exception=str(e)[:150]);return out
  assert isinstance(doc,dict) and all(k in doc for k in ['development','units','views']),'Incomplete map feed';out.update(feed_source=feedsource,feed_sha256=hashlib.sha256(json.dumps(doc,sort_keys=True).encode()).hexdigest(),map_name=doc['development'].get('name'),map_location=doc['development'].get('location'),units=len(doc['units']),status_counts=dict(collections.Counter(v.get('status','unmatched') for v in doc['units'].values())))
  views=[]
  for name,v in doc['views'].items():
   polys=v.get('polygons') or {};image=v.get('image');matched=[label for label in polys if (doc['units'].get(label) or {}).get('status') in ['available','under-contract','reserved','sold']]
   if image and polys and matched:views.append({'key':name,'label':v.get('label',name),'image':image if re.match(r'https?:',image) else 'https://'+urlsplit(SCRIPT).netloc+'/sitemaps/'+image,'polygons':len(polys),'matched_unit_labels':matched})
  out['views']=views;out['state']='runtime_check_pending' if views else 'no_working_published_map';out['reason']='Published map feed with image,unit geometry and matched statuses;runtime confirmation required' if views else 'No image/geometry/matched unit statuses in published feed'
 except Exception as e:out.update(state='not_verified',reason=TOKEN.sub('[REDACTED_AIRTABLE_TOKEN]',str(e))[:250])
 return out
targets=[r for r in plan if len(r['candidate_urls'])==1]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:results=list(ex.map(check,targets))
results += [r|{'state':'not_verified','reason':r['identity_basis'] if 'Excluded'in r['identity_basis'] else 'No unique exact live listing resolved;not guessed'} for r in plan if len(r['candidate_urls'])!=1]
(R/'published-map-audit.json').write_text(json.dumps(sorted(results,key=lambda r:r['row']),indent=2)+'\n');print(json.dumps({'checked_listings':len(targets),'states':dict(collections.Counter(x['state'] for x in results)),'runtime_candidates':[(x['row'],x['address'],x.get('map_name'),len(x.get('views',[]))) for x in results if x['state']=='runtime_check_pending']}))
