from pathlib import Path
from lxml import html
from urllib.parse import urlsplit,parse_qs,urldefrag
import json,re,sys,concurrent.futures,subprocess
R=Path(__file__).parent;d=json.load(open(R/'link-audit.json'));targets=[x for x in d['results'] if not x.get('passed',x.get('status')=='native_merge_destination') and x.get('error','').startswith('Unexpected landing')]
def review(x):
 url=re.sub(r'\$\{!?Contacts\.(?:id|Contact Id)\}','TPF_LINK_CHECK',x['url']);p=subprocess.run(['curl','--silent','--show-error','--location','--connect-timeout','15','--max-time','35','--write-out','\n__META__%{json}',urldefrag(url)[0]],capture_output=True);body,sep,meta=p.stdout.rpartition(b'\n__META__');out={'url':x['url'],'affected_template_ids':x['affected_template_ids']}
 if not sep:return {**out,'passed':False,'error':'No HTTP metadata','stderr':p.stderr.decode()[:150]}
 m=json.loads(meta);tree=html.fromstring(body);out.update(http_code=m['http_code'],final_url=m['url_effective'],title=' '.join(tree.xpath('//title/text()')),h1=' '.join(tree.xpath('//h1//text()')));expected=urlsplit(url);final=urlsplit(m['url_effective']);valid=False
 if expected.hostname=='thepropertyfactory.direct' and final.hostname in ['www.thepropertyfactory.co.nz','thepropertyfactory.co.nz']:
  ep=expected.path.rstrip('/');fp=final.path.rstrip('/');valid=m['http_code']==200 and (fp==ep or fp=='/property'+ep) and (not ep or bool(out['h1'])) and not re.search('404|page not found',out['title']+' '+out['h1'],re.I);out['validation']='Legacy TPF domain redirects to same exact property slug on current brand domain;root redirects tobrandroot'
 elif expected.hostname=='drive.google.com':
  fileid=parse_qs(expected.query).get('id',[None])[0];out['same_folder_id']=bool(fileid and final.path.rstrip('/').endswith('/'+fileid));out['login_page']=bool(re.search('sign in|request access|access denied',out['title']+' '+out['h1'],re.I));valid=m['http_code']==200 and out['same_folder_id'] and not out['login_page'];out['validation']='Drive open?id must preserve exact same folder ID and show folder content rather than sign-in/error'
 out['passed']=bool(valid);return out
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:res=list(pool.map(review,targets))
(R/'redirect-review.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res))
