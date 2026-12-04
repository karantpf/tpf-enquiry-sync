"""Compare fresh and saved bodies to exact reviewed price replacements, preserving metadata/DOM."""
from pathlib import Path
from lxml import html
import collections,hashlib,json,re,sys,datetime,os
from template_native_content import normalize_inline,body_fingerprint,inline_metadata,attachment_metadata
ROOT=Path(__file__).resolve().parents[1];RUN=ROOT/'runs'/os.environ.get('TPF_SYNC_RUN_ID','all-template-price-scope');id=sys.argv[1];stage=sys.argv[2]
p=next(x for x in json.loads((RUN/'dry-run.json').read_text())['planned_template_updates'] if x['id']==id)
before=json.loads((RUN/f'price-edits/{id}-before.json').read_text());body=before.get('mail_content') or before['content'];checks={}
def stamp(v):return int(datetime.datetime.fromisoformat(v.replace('Z','+00:00')).timestamp())
checks['server_version_matches']=stamp(before['modified_time'])==stamp(p['expected_modified_time'])
checks['full_body_matches']=body_fingerprint(before)==p['expected_native_body_fingerprint'] if p.get('expected_native_body_fingerprint') else hashlib.sha256(body.encode()).hexdigest()==p['expected_body_sha256']
checks['subject_matches']=before['subject']==p['expected_subject']
if stage=='saved':
 after=json.loads((RUN/f'price-edits/{id}-saved.json').read_text());expected=body;subject=before['subject']
 for r in p['replacements']:
  if r['field']=='content':expected=expected.replace(r['before'],r['after'])
  else:subject=subject.replace(r['before'],r['after'])
 actual=after.get('mail_content') or after['content'];checks['saved_subject_exact']=subject==after['subject']
 def dom(s):
  if before['content_type']=='plain_text':return s
  tree=html.fromstring(s)
  return [(n.tag,sorted(n.attrib.items()),' '.join((n.text or '').split()),' '.join((n.tail or '').split())) for n in tree.iter()]
 checks['only_planned_price_changes']=dom(normalize_inline(expected,before))==dom(normalize_inline(actual,after))
 checks['native_tokens_preserved']=collections.Counter(re.findall(r'\$\{[^}]+\}',body+' '+before['subject']))==collections.Counter(re.findall(r'\$\{[^}]+\}',actual+' '+after['subject']))
 for k in ['name','folder','category','primary_module','secondary_module','content_type']:checks[k+'_preserved']=before.get(k)==after.get(k)
 checks['inline_images_preserved']=inline_metadata(before)==inline_metadata(after)
 checks['attachments_preserved']=attachment_metadata(before)==attachment_metadata(after)
 # Cache the full current saved representation only after exact verification.
 if all(checks.values()):(ROOT/f'price-cache/{id}.json').write_text(json.dumps(after,indent=2)+'\n')
elif json.loads((ROOT/'price-policy.json').read_text()).get('scope_mode')=='live_active_in_use':
 inventory=json.loads((ROOT/'price-inventory.json').read_text())
 template=next(t for t in inventory['templates'] if t['id']==id)
 checks['current_use_and_live_scope_confirmed']=template.get('price_scope_state')=='eligible' and bool(template.get('price_scope_evidence'))
print(json.dumps({'passed':all(checks.values()),'checks':checks}))
