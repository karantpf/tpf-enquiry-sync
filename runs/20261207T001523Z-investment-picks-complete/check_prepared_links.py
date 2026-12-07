from pathlib import Path
from lxml import html
import sys,json,concurrent.futures,tempfile,subprocess
from urllib.parse import urlsplit,urldefrag
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'));import check_saved_links
check_saved_links.LEGACY=True;R=Path(__file__).parent;entries={};per={}
for tid in [p['slug'] for p in json.loads((R/'build-plan.json').read_text()) if p.get('prepared')]:
 t=html.fromstring((R/(tid+'-prepared.html')).read_text());es=[('exempt' if 'Unsubscribe' in a.get('href') else 'href',a.get('href')) for a in t.xpath('//a[@href]')]+[('image',u) for u in t.xpath('//img/@src')];per[tid]=es
 for e in es:entries[e]=None

def check(e):
 kind,url=e
 if kind=='href' and urlsplit(url).path.endswith('.pdf'):
  safe=url.replace('${!Contacts.id}','TPF_LINK_CHECK')
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder)/'pdf';p=subprocess.run(['curl','-sSL','--max-time','35','--output',str(path),'--write-out','%{json}',safe],capture_output=True);m=json.loads(p.stdout);return {'kind':kind,'url':url,'status':m['http_code'],'final_url':m['url_effective'],'passed':p.returncode==0 and m['http_code']==200 and m['url_effective']==safe and path.read_bytes().startswith(b'%PDF')}
 return check_saved_links.check_one(e)
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
 for e,result in zip(entries,pool.map(check,entries)):entries[e]=result
results=[]
for tid,es in per.items():
 row={'id':tid,'results':[entries[e] for e in es]};row['passed']=all(v.get('passed',v.get('status')=='native_merge_destination') for v in row['results']);results.append(row)
(R/'prepared-link-checks.json').write_text(json.dumps({'unique_urls_checked':len(entries),'templates':results},indent=2)+'\n');bad=[{'id':r['id'],'failures':[v for v in r['results'] if v.get('passed') is False]} for r in results if not r['passed']];print(json.dumps({'templates':len(results),'unique_urls':len(entries),'failures':bad}));assert not bad
