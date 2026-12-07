from pathlib import Path
from lxml import html
import json,re,unicodedata
R=Path(__file__).parent;ROOT=R.parents[1];meta=json.loads((R/'metadata.json').read_text());live={p['url']:p for p in json.loads((R/'live.json').read_text())};queue=json.loads((ROOT/'investment-picks-queue.json').read_text());reg=json.loads((ROOT/'register.json').read_text())['templates'];matches=[]
def norm(s):return re.sub('[^a-z0-9]+',' ',unicodedata.normalize('NFKD',s.replace('–','-').replace('—','-')).encode('ascii','ignore').decode().lower()).strip().replace(' and ',' ').replace(' ave ',' avenue ').replace(' rd ',' road ').replace(' st ',' street ')
for q in queue['items']:
 if q['state']=='saved_verified':continue
 p=live[q['url']];title=p.get('title') or q['url'].rsplit('/',1)[-1];address=title.split(',')[0];n=norm(address);nums=re.findall(r'\b\d+\b',n);words=[w for w in n.split() if not w.isdigit() and w not in ['street','road','avenue','place','drive','terrace','aarts','estate','lot']];c=[]
 for m in meta:
  if not re.search(r'investor|investment',m['name'],re.I):continue
  mn=norm(m['name'])
  if n in mn or all(w in mn.split() for w in nums+words) and bool(words):c.append(m)
 preferred=[m for m in c if any(t['id']==m['id'] and t.get('audience')=='investor' for t in reg)]
 # Original registered enquiry investor split is authoritative when there are older marketing copies.
 registered=[m for m in c if m['name'].startswith('Enquiry - ') and 'Investor' in m['name']]
 pick=preferred or registered or c
 item={'queue_order':q['order'],'url':q['url'],'title':title,'listing_status':p['status'],'category':p.get('category'),'candidates':[{'id':m['id'],'name':m['name'],'type':m['content_type'],'folder':m['folder']} for m in c],'selected':pick[0]['id'] if len(pick)==1 else None,'selection':'registered/current audience preferred' if preferred or registered else 'unique exact address/investor name' if len(c)==1 else 'needs review'};matches.append(item)
 print(q['order'],p['status'],p.get('category'),title,'=>',[(m['id'],m['name']) for m in pick])
(R/'target-matches.json').write_text(json.dumps(matches,indent=2)+'\n')
