"""Resolve exact legacy slugs to current sitemap entries; keep uncertainty explicit."""
import concurrent.futures,json,re
from urllib.parse import urlsplit
from lxml import html
from build_register import ROOT,fetch,dump
if (ROOT/'approvals.md').exists():raise RuntimeError('Historical legacy enrichment is disabled after scope approval')
r=json.loads((ROOT/'register.json').read_text());sitemap=re.findall(r'<loc>(.*?)</loc>',(ROOT/'evidence/sitemap.xml').read_text());props=[u for u in sitemap if '/property/' in u and 'vardon' not in u]
known={p['url'] for p in r['properties']};new=set()
for t in r['templates']:
 tree=html.fromstring((ROOT/t['snapshot']).read_text());legacy=list(dict.fromkeys(u for u in tree.xpath('//a/@href') if 'thepropertyfactory.direct/' in u))
 resolved=[];unresolved=[]
 for u in legacy:
  slug=urlsplit(u).path.rstrip('/').rsplit('/',1)[-1]
  if not slug or slug in ['rfc','learn','webinars-events','investment-capacity-report','christchurch-availability-list']:continue
  candidates=[p for p in props if p.rsplit('/',1)[-1]==slug or p.rsplit('/',1)[-1].startswith(slug+'-')]
  if len(candidates)==1:
   resolved.append({'legacy_url':u,'canonical_url':candidates[0],'basis':'exact legacy slug or exact slug prefix plus current sitemap suffix'});new.add(candidates[0])
  else:unresolved.append(u)
 t['resolved_legacy_links']=resolved;t['unresolved_legacy_links']=unresolved
 if not t['primary_url'] and 'Frankleigh' in t['name']:
  matches=[x['canonical_url'] for x in resolved if '/9-frankleigh-' in x['canonical_url']]
  if len(matches)==1:t['primary_url']=matches[0];t['primary_match']='exact named address and legacy link mapped to current sitemap'
 if t['scope']=='inventory_only':
  t['related_urls']=list(dict.fromkeys(t['related_urls']+[x['canonical_url'] for x in resolved if x['canonical_url']!=t['primary_url']]))
 if not t['primary_url']:
  t['identity_exception']='Generic multi-property route' if t['scope']=='generic_enquiry' else ('Non-property referral/general template; no single primary listing' if any(x in t['name'] for x in ['Mortgage Broker','Referral to Thrive','Getting ready','Introduction email']) else 'Legacy, multi-property or no exact current listing; manual match required before automated edits')
 with_prices=[]
 for node in tree.xpath('//text()[contains(.,"$")]'):
  amounts=re.findall(r'\$\s*[\d,]+(?:\.\d+)?',str(node))
  if amounts:with_prices.append({'amounts':amounts,'text_excerpt':str(node).strip()[:400],'locator':node.getparent().getroottree().getpath(node.getparent()),'property_url':t['primary_url'] if len(t['existing_property_links'])<=1 else None,'mapping_status':'requires unit/context verification'})
 t['price_locations']=with_prices
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:r['properties']+=list(ex.map(fetch,sorted(new-known)))
for t in r['templates']:
 for p in r['properties']:
  if p['url']==t['primary_url']:t['primary_published_price']=p.get('published_price')
 t['related_published_prices']=[{'url':u,'published_price':next((p.get('published_price') for p in r['properties'] if p['url']==u),None),'price_hold':any(x in u for x in r['frozen_price_properties'])} for u in t['related_urls']]
dump(ROOT/'register.json',r)
print(json.dumps({'properties':len(r['properties']),'unresolved_primary':[t['name'] for t in r['templates'] if t.get('identity_exception')],'fetch_exceptions':[p for p in r['properties'] if p['status']=='exception']}))
