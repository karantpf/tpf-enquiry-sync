from pathlib import Path
from lxml import html,etree
import json
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent
live={p['url']:p for p in json.loads((R/'live.json').read_text())};url='https://www.thepropertyfactory.co.nz/property/54-rutherford-street-chedworth-hamilton';source=live[url];assert source['status']=='active' and not source.get('stock_error')
rows=[r for r in source['stock_rows'] if r.get('Status','').lower() not in ['','sold']]
assert {r['Beds'] for r in rows}=={'2 BR'} and {r['Baths'] for r in rows}=={'1.5 BA','2 BA'} and {r['Car Park'] for r in rows}=={'1 Car'}
assert source['headline_price']['low']==599000
donor=json.loads((R/'current-targets/3992739000245432759.json').read_text());tree=html.fromstring(donor.get('mail_content') or donor['content'])
def text(n,s):
 for c in list(n):n.remove(c)
 n.text=s
for a in tree.xpath('//a[@href]'):a.set('href',a.get('href').replace('rutherford-meta-investor-enquiry','rutherford-meta-owner-enquiry').replace('release-54-rutherford-street-chedworth-hamilton-investor','54-rutherford-street-chedworth-hamilton-owner-enquiry').replace('54-rutherford-street-chedworth-hamilton-investor','54-rutherford-street-chedworth-hamilton-owner-enquiry'))
eyebrow=tree.xpath('//h1/following-sibling::p[1]')[0];assert eyebrow.text_content()=='Investment Pick';eyebrow.getparent().remove(eyebrow)
subject='54 Rutherford Street, Hamilton — Brochure & Availability.'
for n in tree.xpath('//title'):text(n,subject)
hidden=tree.xpath('//div[contains(@style,"display:none") or contains(@style,"display: none")]')[0];text(hidden,'Two-bedroom homes in Chedworth, Hamilton, from $599,000, with off-street parking and a choice of bathroom layouts.')
intro=tree.xpath('//p[strong[contains(text(),"54 Rutherford Street")]]')[0];text(intro,'Thanks for your enquiry about ');s=etree.SubElement(intro,'strong');s.text='54 Rutherford Street.';s.tail=' These two-bedroom homes in Chedworth offer off-street parking and a choice of 1.5 or two bathrooms. Here are the plans and property details to help you compare your first home or next move.'
panel=tree.xpath('//h2[contains(text(),"Investment overview")]/ancestor::table[1]')[0];row=panel.getparent().getparent();assert row.tag=='tr';row.getparent().remove(row)
for p in tree.xpath('//p'):
 if p.text_content().startswith('These three are a starting point.'):text(p,'These three are a starting point. I can put together a Hamilton shortlist around your budget, preferred area and priorities.')
heading=tree.xpath('//h2[contains(text(),"Want to talk through the numbers?")]')[0];text(heading,'Tell me what would suit you.')
reply=tree.xpath('//p[strong[contains(text(),"What would you like to understand first?")]]')[0];text(reply,'Reply with your budget, preferred area and must-haves, or ask me for the floor plans and availability at 54 Rutherford Street. I’ll help you narrow down the homes that suit you.')
hero=tree.xpath('//a[contains(@href,"utm_content=hero-image")]/img')[0];hero.set('alt','Development rendering for 54 Rutherford Street in Chedworth, Hamilton.')
body='<!DOCTYPE html>\n'+html.tostring(tree,encoding='unicode',method='html');body=body.encode('ascii','xmlcharrefreplace').decode()
assert all('$'+'{'+t+'}' in body for t in ['!Contacts.First_Name','!Contacts.id','!userSignature','!Unsubscribe.Default'])
plain=tree.text_content().lower();assert 'investment overview' not in plain and 'rental appraisal' not in plain and 'investment shortlist' not in plain
assert body.count('utm_content=header-logo')==1 and 'utm_content=hero-image' in body
(R/'rutherford-owner-enquiry-prepared.html').write_text(body);(R/'rutherford-owner-enquiry-subject.txt').write_text(subject)
page=html.fromstring((R/'listings/54-rutherford-street-chedworth-hamilton.html').read_text());description=page.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," w-richtext ")]')[0].text_content();completion=page.xpath('//*[@fs-list-field="completion"]/text()')[0];assert completion=='Q4 2027'
review={'audience':'FHB/Owner Occupier','copy_purpose':'Direct enquiry reply; distinct from preserved property spotlight','featured_scope':'Current published unsold two-bedroom homes; development headline from599k, rear2bath homes599k and front1.5bath619k','source_url':url,'source_checked_at':source['checked_at'],'claims':{'2bedrooms_1_5_to_2bathrooms_1carpark':rows,'completion':completion,'standalone_fronts_and_rear_layouts':description,'appliances_and_finishes':'Fisher & Paykel appliances, timber batten feature walls, roller blinds and landscaping: exact primary listing description'},'editorial_review':'Buyer introduction, housing choices and reply prompt; no investor figures. Primary CTA after intro, mobile images stacked.','preserved_existing_ids':['3992739000245432756','3992739000245432759'],'new_name':'Enquiry - 54 Rutherford Street - FHB and Owner-Occupier','subject':subject,'new_folder':'Dans Folder','native_tokens_verified':True}
(R/'rutherford-owner-fact-review.json').write_text(json.dumps(review,indent=2)+'\n')
print(json.dumps({'name':review['new_name'],'subject':subject,'price':599000,'two_layouts':True}))

