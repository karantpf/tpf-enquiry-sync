"""GET every static href and image occurrence. Only inert recipient placeholder used."""
from pathlib import Path
from urllib.parse import urlsplit,urldefrag,unquote
from lxml import html
from PIL import Image
import urllib.request,json,re,io,concurrent.futures,sys,datetime,subprocess,tempfile
LEGACY=False
ROOT=Path(__file__).resolve().parents[1]
def check_one(entry):
 kind,url=entry;result={'kind':kind,'url':url}
 if kind=='exempt':return dict(result,status='native_merge_destination',verified='Recipient/action destination preserved; never requested')
 if re.search(r'\$\{!?Unsubscribe\.|unsubscribe|opt[-_]?out|manage[-_]?subscriptions',url,re.I):return dict(result,status='native_merge_destination',verified='Unsubscribe/action destination preserved; never requested')
 if url.startswith(('mailto:','tel:')):return dict(result,status='non_http_destination',passed=bool(url.split(':',1)[1]),verified='syntax only; no action invoked')
 if url.startswith(('cid:','data:')):return dict(result,status='native_embedded_image',passed=bool(url.split(':',1)[1]),verified='native embedded source retained; no public URL')
 safe=re.sub(r'\$\{!?Contacts\.(?:id|Contact Id)\}','TPF_LINK_CHECK',url)
 if re.search(r'\$\{[^}]+\}',safe):return dict(result,status='native_merge_destination',verified='Dynamic merge destination retained; real recipient never resolved')
 expected=urlsplit(url);request_url=urldefrag(safe)[0]
 for attempt in range(2):
  try:
   with tempfile.TemporaryDirectory(prefix='tpf-link-qa-') as tmp:
    target=Path(tmp)/'body'
    response=subprocess.run(['curl','--silent','--show-error','--location','--max-redirs','5','--connect-timeout','15','--max-time','35','--user-agent','TPF-Email-Link-QA/1.0','--output',str(target),'--write-out','%{json}',request_url],capture_output=True)
    assert response.returncode==0,response.stderr.decode('utf-8','replace')[:200]
    meta=json.loads(response.stdout);code=meta['http_code'];final=meta['url_effective'];mime=meta.get('content_type');data=target.read_bytes()
   assert code==200,f'HTTP {code}'
   if kind=='image':
    if not LEGACY:assert url.startswith('https://cdn.prod.website-files.com/'),'image not absolute Webflow CDN'
    image=Image.open(io.BytesIO(data));image.load();assert image.width>0 and image.height>0;result.update(width=image.width,height=image.height,mime=mime)
   else:
    landing=urlsplit(final)
    current_tpf={'www.thepropertyfactory.co.nz','thepropertyfactory.co.nz'}
    legacy_tpf={'www.thepropertyfactory.direct','thepropertyfactory.direct'}
    expected_path=unquote(expected.path).rstrip('/')
    landing_path=unquote(landing.path).rstrip('/')
    same_property_redirect=(expected.hostname in legacy_tpf and landing.hostname in current_tpf
                            and re.fullmatch(r'/[a-z0-9-]+',expected_path)
                            and landing_path=='/property'+expected_path)
    assert (landing.hostname==expected.hostname or {landing.hostname,expected.hostname}<=current_tpf
            or {landing.hostname,expected.hostname}<=legacy_tpf or same_property_redirect),'Unexpected landing host'
    assert landing_path==expected_path or same_property_redirect,f'Unexpected landing path {landing.path}'
    tree=html.fromstring(data);title=' '.join(tree.xpath('//title/text()'));h1=' '.join(tree.xpath('//h1//text()'));assert not re.search(r'404|page not found',title+' '+h1,re.I),'soft 404'
    if landing_path.startswith('/property/'):assert h1.strip(),'listing lacks heading'
    if expected.fragment:assert tree.xpath('//*[@id=$id or @name=$id]',id=expected.fragment),'missing fragment '+expected.fragment
    result.update(title=title,h1=h1,fragment_verified=expected.fragment or None)
   result.update(status=code,final_url=final,passed=True,attempts=attempt+1);return result
  except Exception as e:result.update(passed=False,error=str(e),attempts=attempt+1)
 return result

def check_file(file,report):
 tree=html.fromstring(file.read_text());entries=[('exempt' if re.search(r'unsubscribe|opt[ -]?out|manage (?:your )?subscriptions',a.text_content(),re.I) else 'href',a.get('href')) for a in tree.xpath('//a[@href]')]+[('image',x) for x in tree.xpath('//img/@src')]
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:results=list(pool.map(check_one,entries))
 result={'file':str(file.resolve().relative_to(ROOT)),'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'passed':all(r.get('passed',r['status']=='native_merge_destination') if 'status' in r else False for r in results),'href_occurrences':sum(k=='href' for k,_ in entries),'image_occurrences':sum(k=='image' for k,_ in entries),'results':results}
 report.parent.mkdir(exist_ok=True,parents=True);report.write_text(json.dumps(result,indent=2)+'\n');return result
if __name__=='__main__':
 LEGACY='--legacy' in sys.argv
 file=Path(sys.argv[1]);report=Path(sys.argv[2]);r=check_file(file,report);print(json.dumps({k:r[k] for k in ['file','passed','href_occurrences','image_occurrences']}));print(json.dumps([x for x in r['results'] if x.get('passed') is False]));sys.exit(0 if r['passed'] else 1)
