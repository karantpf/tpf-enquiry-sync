from pathlib import Path
from lxml import html
import json,sys,re
R=Path(__file__).parent;slug=sys.argv[1];p=next(p for p in json.loads((R/'build-plan.json').read_text()) if p['slug']==slug)
d=json.loads((R/(slug+'-saved.json')).read_text());a=html.fromstring((R/(slug+'-prepared.html')).read_text());b=html.fromstring((R/(slug+'-saved.html')).read_text())
assert d['subject']==p['subject'] and d['name']==p['name']
assert d['folder']['id']==p['folder']['id'] and d['content_type']=='html'
assert d['primary_module']['api_name']=='Contacts' and d['category']=='static'
for xp in ['//a/@href','//img/@src','//img/@alt']:assert a.xpath(xp)==b.xpath(xp),xp
for t in [a,b]:
 for n in t.xpath('//head|//style|//script|//comment()'):
  if n.getparent() is not None:n.getparent().remove(n)
assert ' '.join(a.text_content().split())==' '.join(b.text_content().split()),'Visible text changed'
s=(R/(slug+'-saved.html')).read_text();assert all(t in s for t in ['${!Contacts.First_Name}','${!Contacts.id}','${!userSignature}','${!Unsubscribe.Default}'])
assert '.compare-stack' in s and 'vardon' not in s.lower()
assert b.xpath('//h1/following-sibling::p[2]/span')[0].text_content()=='$'+f"{p['headline_price']['low']:,}"
for c in p['comparisons']:assert b.xpath(c['price_xpath'])[0].text_content()==c['price']
print(json.dumps({'visible_copy_links_images_tokens_prices_verified':True}))
