"""Deterministic pilot adaptation of Jonathan's archived reference. No Zoho writes."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs,urlencode,quote
from lxml import html,etree
import json,re,hashlib
ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'runs/hobson-reference-review-2026-12-03'
ID='3992739000251789033'
source=(ROOT/'reference/11-hobson-street-meta-enquiry.html').read_text();tree=html.document_fromstring(source)
before=json.loads((ROOT/'snapshots/hobson-reference-review-2026-12-03'/f'{ID}-before.json').read_text())
old=html.fromstring(before['mail_content'] or before['content'])
live=json.loads((RUN/'live.json').read_text());by={p['url'].rsplit('/',1)[-1]:p for p in live}
primary=by['11-hobson-street-maeroa-hamilton'];assert primary['status']=='active'
available=[r for r in primary['stock_rows'] if r.get('Status')=='Available']
assert {r['Beds'] for r in available}=={'2 BR'} and {r['Baths'] for r in available}=={'2 BA'} and {r['Car Park'] for r in available}=={'1 Car'}
old_link=next(x for x in old.xpath('//a/@href') if '/property/11-hobson-' in x);old_params=parse_qs(urlsplit(old_link).query)
campaign=old_params['utm_campaign'][0];prop='11-hobson-street-maeroa-hamilton';ff='font-family:Arial,Helvetica,sans-serif!important;'
def tracked(url,placement,slug=prop,fragment=''):
 params={k:v[0] for k,v in old_params.items()};params.update(utm_source='zoho',utm_medium='email',utm_campaign=campaign,utm_content=placement,pf_prop=slug,pf_cid='${!Contacts.id}')
 return url+'?'+urlencode(params,quote_via=quote,safe='${}!.')+fragment
shell=tree.xpath('//table[contains(concat(" ",@class," ")," email-shell ")]')[0];rows=shell.xpath('./tr');assert len(rows)==10
tree.xpath('//title')[0].text=before['subject']
header=rows[0];header.set('data-sync-block','header');hp=header.xpath('.//p')[0];hp.text='Maeroa, Hamilton  ·  From '
for c in list(hp):hp.remove(c)
value=etree.SubElement(hp,'span',{'style':ff,'data-sync-price':'header','data-property':prop});value.text='$'+f"{primary['headline_price']['low']:,}"
# Email-compatible JPEG from the reference is a verified rendition of live gallery g0
# (1600x1066 JPEG vs 2560x1705 AVIF, mean pixel difference 1.184 / 255 after resize).
hero=rows[1];hero.set('data-sync-block','hero');hero.xpath('.//a')[0].set('href',tracked(primary['url'],'hero-image'))
hero.xpath('.//img')[0].set('alt','Artist’s impression of the new homes at 11 Hobson Street, Maeroa, Hamilton.')
intro=rows[2].xpath('.//p')[1]
for c in list(intro):intro.remove(c)
approved=next(' '.join(p.text_content().split()) for p in old.xpath('//p') if p.text_content().startswith('Thanks for asking about'))
intro.text=approved.replace('The two- and three-bedroom designs both open','The currently available two-bedroom designs open')
layout_table=rows[3].xpath('.//table')[0];layout_row=layout_table.xpath('./tr')[0];cells=layout_row.xpath('./td')
assert len(cells)==3
for c in cells[1:]:layout_row.remove(c)
cells[0].xpath('.//p')[-1].text='An ensuite, a separate family bathroom and private outdoor space.'
cells[0].set('width','100%');cells[0].set('style',cells[0].get('style').replace('width:256px','width:100%'));cells[0].set('data-layout','2-bedroom-2-bathroom-1-carpark')
features=rows[4].xpath('./td/p');features[0].text='The open-plan living area is downstairs and connects outside.'
for c in list(features[0]):features[0].remove(c)
completion_tree=html.parse(str(RUN/'listings'/f'{prop}.html'));completion=completion_tree.xpath('(//*[@fs-list-field="completion"])[1]/text()')[0]
features[1].xpath('./strong')[0].text='Estimated completion: '+completion+'.'
rows[4].xpath('.//a')[0].set('href',tracked(primary['url'],'property-cta'))
rows[5].xpath('.//a')[0].set('href',tracked('https://www.thepropertyfactory.co.nz/calculator','quiz-cta',fragment='#quiz'))
compare_td=rows[7].xpath('./td')[0];templates=compare_td.xpath('./table');assert len(templates)==3
comparison_specs=[
 ('54-rutherford-street-chedworth-hamilton','54 Rutherford','Street','Chedworth','compare-rutherford','2 beds · 1.5–2 baths','1 off-street car park'),
 ('68-storey-avenue-forest-lake-hamilton','68 Storey','Avenue','Forest Lake','compare-storey','2–3 beds · 2 baths','1 off-street car park'),
 ('43-raymond-street-fairview-downs-hamilton','43 Raymond','Street','Fairview Downs','compare-raymond','2 beds · 1 bath','1 off-street car park')]
comparisons=[]
for table,(slug,name,last,suburb,placement,spec,park) in zip(templates,comparison_specs):
 p=by[slug];assert p['status']=='active' and p['headline_price']['low']
 page=html.parse(str(RUN/'listings'/f'{slug}.html'));photo=page.xpath('//meta[@property="og:image"]/@content')[0]
 assert photo.startswith('https://cdn.prod.website-files.com/') and photo.endswith(('.jpg','.jpeg','.png'))
 table.set('data-sync-comparison',slug);table.set('data-city','Hamilton')
 anchors=table.xpath('.//a');assert len(anchors)==2
 anchors[0].set('href',tracked(p['url'],placement+'-image',slug));anchors[1].set('href',tracked(p['url'],placement,slug))
 im=table.xpath('.//img')[0];im.set('src',photo);im.set('alt',p['title']+'.');im.set('height','132')
 a=anchors[1];a.text=name+' '
 for c in list(a):a.remove(c)
 span=etree.SubElement(a,'span',{'style':ff+'white-space:nowrap;'});span.text=last+'\u00a0→'
 ps=table.xpath('.//td[contains(@class,"compare-copy")]/p');ps[0].text=suburb
 low=p['headline_price']['low'];high=p['headline_price']['high'];price='$'+f'{low:,}'+('–$'+f'{high:,}' if high and high!=low else '')
 ps[1].text=price;ps[1].set('data-sync-price','comparison');ps[1].set('data-property',slug)
 for c in list(ps[2]):ps[2].remove(c)
 ps[2].text=spec;br=etree.SubElement(ps[2],'br');br.tail=park
 comparisons.append({'slug':slug,'url':p['url'],'city':'Hamilton','suburb':suburb,'photo':photo,'price':price,'specs':spec+' · '+park,'image_placement':placement+'-image','text_placement':placement,'source_checked_at':p['checked_at'],'source_rows':p['stock_rows']})
compare_td.xpath('./a')[0].set('href',tracked('https://www.thepropertyfactory.co.nz/properties/hamilton','browse-hamilton'))
serialized=html.tostring(tree,encoding='unicode',method='html',doctype='<!doctype html>')
for a,b in {'${Contacts.First Name}':'${!Contacts.First_Name}','${Contacts.Contact Id}':'${!Contacts.id}','${userSignature}':'${!userSignature}','${Unsubscribe.Default}':'${!Unsubscribe.Default}'}.items():serialized=serialized.replace(a,b)
assert 'vardon' not in serialized.lower()
assert 'Why people use' not in serialized and 'Looking in Hamilton' not in serialized
assert all(x in serialized for x in ['${!Contacts.First_Name}','${!Contacts.id}','${!userSignature}','${!Unsubscribe.Default}'])
assert '${Contacts.' not in serialized and '%24' not in serialized
assert serialized.count('data-sync-comparison=')==3
out=ROOT/'deliverables';out.mkdir(exist_ok=True);(out/'hobson-neutral-prepared.html').write_text(serialized)
manifest={'template_id':ID,'name':before['name'],'subject':before['subject'],'folder':before['folder'],'category':before['category'],'reference_sha256':hashlib.sha256(source.encode()).hexdigest(),'primary_url':primary['url'],'header_price':primary['headline_price']['low'],'header_price_locator':'[data-sync-price="header"]','layout_count':1,'layout_reason':'All three-bedroom rows explicitly Sold; available rows are 2 beds / 2 baths / 1 car park','intro_before':approved,'intro_after':intro.text,'hero':{'source_url':hero.xpath('.//img')[0].get('src'),'verified_live_gallery_url':completion_tree.xpath('//img[contains(@class,"hero-swiper__img")]/@src')[0],'rendition_pixel_mean_difference':1.1839611111111112},'comparisons':comparisons,'comparison_row_locator':'table[data-sync-comparison]','comparison_price_locator':'[data-sync-price="comparison"]','campaign':campaign,'merge_tokens':'verified Zoho internal syntax retained','saved':False}
(RUN/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'prepared':str(out/'hobson-neutral-prepared.html'),'header_price':manifest['header_price'],'layout_count':1,'comparisons':[x['slug'] for x in comparisons],'subject_unchanged':True}))
