"""GET every static href and image occurrence. Only inert recipient placeholder used."""
from pathlib import Path
from urllib.parse import urlsplit,urldefrag,unquote
from lxml import html
from PIL import Image
import urllib.request,json,re,io,concurrent.futures,sys,datetime
ROOT=Path(__file__).resolve().parents[1]
def check_one(entry):
 kind,url=entry;result={'kind':kind,'url':url}
 if url=='${!Unsubscribe.Default}':return dict(result,status='native_merge_destination',verified='token retained; real recipient never resolved')
 expected=urlsplit(url);request_url=urldefrag(re.sub(r'\$\{!Contacts\.id\}','TPF_LINK_CHECK',url))[0]
 for attempt in range(2):
  try:
   with urllib.request.urlopen(urllib.request.Request(request_url,headers={'User-Agent':'TPF-Email-Link-QA/1.0'}),timeout=35) as response:
    data=response.read();final=response.url;code=response.status;mime=response.headers.get_content_type()
   assert code==200,f'HTTP {code}'
   if kind=='image':
    assert url.startswith('https://cdn.prod.website-files.com/'),'image not absolute Webflow CDN'
    image=Image.open(io.BytesIO(data));image.load();assert image.width>=100 and image.height>=40;result.update(width=image.width,height=image.height,mime=mime)
   else:
    assert urlsplit(final).hostname in ['www.thepropertyfactory.co.nz','thepropertyfactory.co.nz']
    assert unquote(urlsplit(final).path).rstrip('/')==unquote(expected.path).rstrip('/'),f'Unexpected landing path {urlsplit(final).path}'
    tree=html.fromstring(data);title=' '.join(tree.xpath('//title/text()'));h1=' '.join(tree.xpath('//h1//text()'));assert not re.search(r'404|page not found',title+' '+h1,re.I),'soft 404'
    if expected.path.startswith('/property/'):assert h1.strip(),'listing lacks heading'
    if expected.fragment:assert tree.xpath('//*[@id=$id or @name=$id]',id=expected.fragment),'missing fragment '+expected.fragment
    result.update(title=title,h1=h1,fragment_verified=expected.fragment or None)
   result.update(status=code,final_url=final,passed=True,attempts=attempt+1);return result
  except Exception as e:result.update(passed=False,error=str(e),attempts=attempt+1)
 return result

def check_file(file,report):
 tree=html.fromstring(file.read_text());entries=[('href',x) for x in tree.xpath('//a/@href')]+[('image',x) for x in tree.xpath('//img/@src')]
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:results=list(pool.map(check_one,entries))
 result={'file':str(file.resolve().relative_to(ROOT)),'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'passed':all(r.get('passed',r['status']=='native_merge_destination') if 'status' in r else False for r in results),'href_occurrences':sum(k=='href' for k,_ in entries),'image_occurrences':sum(k=='image' for k,_ in entries),'results':results}
 report.parent.mkdir(exist_ok=True,parents=True);report.write_text(json.dumps(result,indent=2)+'\n');return result
if __name__=='__main__':
 file=Path(sys.argv[1]);report=Path(sys.argv[2]);r=check_file(file,report);print(json.dumps({k:r[k] for k in ['file','passed','href_occurrences','image_occurrences']}));print(json.dumps([x for x in r['results'] if x.get('passed') is False]));sys.exit(0 if r['passed'] else 1)
