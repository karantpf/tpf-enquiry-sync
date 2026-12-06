"""Read the exact public TPF page and its published stock table. Never persists PATs."""
import html as stdhtml
import concurrent.futures,datetime,hashlib,json,os,re,time
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import quote,urlsplit,urlencode
from lxml import html
from build_register import ROOT,now,dump
from price_stock_scope import unsold_priced_rows
RUN_DIR=ROOT/'runs'/os.environ.get('TPF_SYNC_RUN_ID',datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
TOKEN=re.compile(r'pat[A-Za-z0-9]{10,}\.[A-Za-z0-9]{20,}')
def get(url,headers=None):
 # Use curl's proxy/TLS implementation: urllib CONNECT intermittently fails here.
 # Headers (including the deliberately public stock token) travel via stdin only.
 import subprocess
 for attempt in range(2):
  try:
   config='\n'.join('header = '+json.dumps(k+': '+v) for k,v in (headers or {'User-Agent':'TPF enquiry sync'}).items())+'\n'
   r=subprocess.run(['curl','--silent','--show-error','--location','--max-redirs','5','--connect-timeout','15','--max-time','35','--config','-','--write-out','\n__TPF_STATUS__%{http_code}\n__TPF_URL__%{url_effective}',url],input=config.encode(),capture_output=True)
   value=r.stdout.decode('utf-8');match=re.search(r'\n__TPF_STATUS__(\d+)\n__TPF_URL__(.*)\Z',value,re.S)
   if r.returncode or not match:raise ValueError('Source transport failed: '+TOKEN.sub('[REDACTED_AIRTABLE_TOKEN]',r.stderr.decode('utf-8','replace'))[:200])
   if match[1]!='200':raise ValueError('HTTP '+match[1]+' from source')
   return value[:match.start()],match[2].strip()
  except Exception:
   if attempt:raise
   time.sleep(1)

def read_live(url):
 checked=now();slug=urlsplit(url).path.rsplit('/',1)[-1]
 try:
  raw,final=get(url)
  if urlsplit(final).path.rstrip('/')!=urlsplit(url).path.rstrip('/'):raise ValueError('Listing redirected to a different path; identity review required')
  tree=html.fromstring(raw);redacted=TOKEN.sub('[REDACTED_AIRTABLE_TOKEN]',raw)
  path=RUN_DIR/'listings'/f'{slug}.html';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(redacted)
  titles=tree.xpath('//h1');title=' '.join(titles[0].text_content().split()) if titles else None
  side=tree.xpath('//*[contains(@class,"property-sidebar__block") and contains(@class,"mod--first")]')
  if not title or not side:raise ValueError('Missing primary title/sidebar; not a sale')
  def price(field):
   es=side[0].xpath('.//*[@fs-list-field=$f]',f=field);s=es[0].text_content().strip().replace(',','') if es else ''
   return int(s) if s.isdigit() else None
  cat=tree.xpath('//*[@id="cms-category"]/@data-category-slug');category=cat[0] if cat else None
  # Webflow now emits table variables and the shared renderer in separate script blocks.
  # Join the exact page's scripts; never borrow a stock table from another listing.
  script='\n'.join(tree.xpath('//script/text()'))
  table=re.search(r"var tableName\s*=\s*'([^']*)'",script);view=re.search(r"var tableViewName\s*=\s*'([^']*)'",script);pat=tree.xpath('//*[@at-pat]/@at-pat')
  rows=[];stock_error=None;table_name=stdhtml.unescape(table[1]) if table else None
  if table_name and pat:
   try:
    base=re.search(r'api\.airtable\.com/v0/(app[A-Za-z0-9]+)/',script)
    if not base:raise ValueError('No public stock-table base in page script')
    params={};offset=None
    if view and view[1]:params['view']=stdhtml.unescape(view[1])
    while True:
     if offset:params['offset']=offset
     endpoint='https://api.airtable.com/v0/'+base[1]+'/'+quote(table_name,safe='')+('?' +urlencode(params) if params else '')
     data,_=get(endpoint,{'Authorization':'Bearer '+pat[0]});data=json.loads(data)
     if data.get('error'):raise ValueError('Published stock table returned an API error')
     for record in data.get('records',[]):
      # Persist only fields rendered by the listing's public stock table.
      fields={k:v for k,v in record.get('fields',{}).items() if k!='Discount'}
      rows.append(fields)
     offset=data.get('offset')
     if not offset:break
   except Exception as e:stock_error=TOKEN.sub('[REDACTED_AIRTABLE_TOKEN]',str(e))
  if not table_name or not pat:stock_error='Published stock table identifier or read credential missing; not evidence of sale'
  elif not rows and not stock_error:stock_error='Published stock table empty; not evidence of sale'
  statuses=[str(x.get('Status','')).lower() for x in rows]
  sold=category=='sold-properties' or bool(rows) and all(s=='sold' for s in statuses)
  status='sold_out' if sold else ('active' if unsold_priced_rows({'stock_rows':rows}) else 'accessible')
  return {'url':url,'final_url':final,'checked_at':checked,'title':title,'status':status,'category':category,'headline_price':{'low':price('price'),'high':price('price-high')},'price_locator':'exact primary sidebar / published stock rows','stock_table':table_name,'stock_rows':rows,'stock_error':stock_error,'sale_status_evidence':'primary category sold-properties or every nonempty published stock row explicitly Sold' if sold else 'No explicit sold-out evidence; never inferred from absence','source_sha256':hashlib.sha256(raw.encode()).hexdigest(),'snapshot_sha256':hashlib.sha256(redacted.encode()).hexdigest(),'snapshot_redacted':redacted!=raw,'snapshot':str(path.relative_to(ROOT))}
 except Exception as e:return {'url':url,'checked_at':checked,'status':'exception','error':TOKEN.sub('[REDACTED_AIRTABLE_TOKEN]',str(e))}
def main():
 r=json.loads((ROOT/'register.json').read_text());urls=set()
 for t in r['templates']:
  if not t.get('sync_enabled',False):continue
  urls.update(t['related_urls'])
  if t['primary_url']:urls.add(t['primary_url'])
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:results=list(ex.map(read_live,sorted(urls)))
 dump(RUN_DIR/'live.json',results)
 print(json.dumps({'listings':len(results),'sold':[x['url'] for x in results if x['status']=='sold_out'],'exceptions':[{'url':x['url'],'error':x.get('error') or x.get('stock_error')} for x in results if x['status']=='exception' or x.get('stock_error')],'stock_rows':sum(len(x.get('stock_rows',[])) for x in results)}))
if __name__=='__main__':main()
