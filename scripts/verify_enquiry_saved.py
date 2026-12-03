"""Verify Zoho read-back versus prepared HTML, allowing documented sanitizer changes."""
from pathlib import Path
from lxml import html
import json,sys,re,hashlib
ROOT=Path(__file__).resolve().parents[1];RUN=ROOT/'runs/neutral-rollout-2026-12-03';id=sys.argv[1]
before=json.loads((RUN/'before'/f'{id}.json').read_text());after=json.loads((RUN/'saved'/f'{id}.json').read_text());saved=after.get('mail_content') or after['content'];prepared=(RUN/'prepared'/f'{id}.html').read_text();a=html.fromstring(prepared);b=html.fromstring(saved)
for key in ['name','subject','folder','category','content_type','attachments','inline_images']:
 assert before.get(key)==after.get(key),(key,'metadata changed')
for xpath in ['//a/@href','//img/@src','//img/@alt']:
 assert a.xpath(xpath)==b.xpath(xpath),(xpath,'changed')
def bodytext(t):return ' '.join(t.xpath('//body')[0].text_content().split()) if t.xpath('//body') else ' '.join(t.text_content().split())
# Comments/CSS normalization and preheader nonbreaking spaces are expected; visible copy must match.
def visible(t):
 for n in t.xpath('//head|//style|//script|//comment()'):n.getparent().remove(n)
 return ' '.join(t.text_content().split())
assert visible(a)==visible(b),'text changed'
assert all(t in saved for t in ['${!Contacts.First_Name}','${!Contacts.id}','${!userSignature}','${!Unsubscribe.Default}'])
assert not re.search('vardon|Why people use|Looking in Christchurch',saved,re.I)
assert len(b.xpath('//td[contains(@class,"compare-copy")]'))==3
r={'id':id,'verified':True,'saved_sha256':hashlib.sha256(saved.encode()).hexdigest(),'metadata_unchanged':True,'visible_copy_links_images_tokens_verified':True,'mso_wrapper_retained':'<!--[if mso]>' in saved,'mso_properties_retained':bool(re.search(r'mso-[a-z-]+\s*:',saved)),'mso_attempt':'reference conditional 600px wrapper and mso styles included in this save'}
(RUN/'verification').mkdir(exist_ok=True);(RUN/'verification'/f'{id}.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
