"""Targeted maintenance of existing approved enquiry HTML; no copy/layout rewrite."""
import hashlib,json,re,zipfile
from pathlib import Path
from html import escape
from urllib.parse import urlsplit,parse_qs
from lxml import html
from build_register import ROOT,dump

def prepare():
 if (ROOT/"STANDARD.md").exists():raise RuntimeError("Legacy link-only renderer disabled; use Jonathan reference after pilot approval")
 r=json.loads((ROOT/'register.json').read_text()); facts={p['url']:p for p in r['properties']};out=[]
 for t in r['templates']:
  if t['scope']!='listing_enquiry':continue
  s=(ROOT/t['snapshot']).read_text(); tree=html.fromstring(s)
  assert 'vardon' not in s.lower()
  assert all(facts[u]['status']=='accessible' for u in [t['primary_url']]+t['related_urls']),t['name']
  hero=next(u for u in tree.xpath('//a/@href') if '/property/' in u)
  q=parse_qs(urlsplit(hero).query); campaign=q['utm_campaign'][0]; primary=q['pf_prop'][0]
  rows=[]
  for i,u in enumerate(t['related_urls'],1):
   f=facts[u];address=f['title'];assert address
   dest=u+'?utm_source=zoho&utm_medium=email&utm_campaign='+campaign+'&utm_content=related-'+str(i)+'&pf_prop='+primary+'&pf_cid=${!Contacts.id}'
   rows.append('<tr><td style="font-family:Arial,Helvetica,sans-serif !important;padding:0 0 12px"><a href="'+escape(dest,quote=True)+'" target="_blank" style="font-family:Arial,Helvetica,sans-serif !important;display:block;padding:14px 16px;border:1px solid #d9e2ed;border-radius:8px;background-color:#f0f4f9;color:#0f234d;font-size:15px;line-height:24px;font-weight:700;text-decoration:underline">'+escape(address)+' &nbsp;→</a></td></tr>')
  block='\n<!-- TPF-RELATED-START -->\n<tr><td class="pad paper" bgcolor="#ffffff" style="font-family:Arial,Helvetica,sans-serif !important;padding:28px 32px 0;background-color:#ffffff"><h2 style="font-family:Arial,Helvetica,sans-serif !important;margin:0 0 15px;color:#0f234d;font-size:23px;line-height:30px;font-weight:700">Other properties to consider</h2><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="font-family:Arial,Helvetica,sans-serif !important;width:100%">'+''.join(rows)+'</table></td></tr>\n<!-- TPF-RELATED-END -->\n'
  marker='<tr><td class="paper" bgcolor="#ffffff"'
  assert s.count(marker)==1
  result=s.replace(marker,block+marker)
  assert re.findall(r'\$[\d,]+',s)==re.findall(r'\$[\d,]+',result)
  assert all(token in result for token in ['${!Contacts.First_Name}','${!Contacts.id}','${!userSignature}','${!Unsubscribe.Default}'])
  path=ROOT/'prepared'/f'{t["id"]}.html';path.parent.mkdir(exist_ok=True);path.write_text(result)
  out.append({'id':t['id'],'name':t['name'],'path':str(path.relative_to(ROOT)),'source_sha256':hashlib.sha256(s.encode()).hexdigest(),'prepared_sha256':hashlib.sha256(result.encode()).hexdigest(),'related_urls':t['related_urls'],'verified':False})
 dump(ROOT/'prepared/manifest.json',out)
 with zipfile.ZipFile(ROOT/'tpf-enquiry-setup-staging.zip','w',zipfile.ZIP_DEFLATED) as z:
  for f in (ROOT/'prepared').glob('*'):z.write(f,'prepared/'+f.name)
 print(f'Prepared {len(out)} templates; unchanged prices; no Vardon links')
if __name__=='__main__':prepare()
