from pathlib import Path
from lxml import html,etree
import json,datetime,zipfile
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent
read=lambda p:json.loads(p.read_text());live={p['url']:p for p in read(R/'live.json')};url='https://www.thepropertyfactory.co.nz/property/2-eversley-street-waimataitai-timaru';source=live[url];assert source['status']=='active' and not source.get('stock_error')
rows=[s for s in source['stock_rows'] if s['Status'].lower()!='sold'];assert all((s['Price'],s['Beds'],s['Baths'],s['Car Park'],s['Internal'])==(575000,'3 BR','2 BA','1 Carpark',106) for s in rows)
donor=read(R/'3992739000252299182-existing.json');t=html.fromstring(donor['content']);old='2-eversley-street-waimataitai-timaru-investor';campaign='2-eversley-street-waimataitai-timaru-owner-enquiry'
for a in t.xpath('//a[@href]'):a.set('href',a.get('href').replace(old,campaign))
def text(n,value):
 for c in list(n):n.remove(c)
 n.text=value
header=t.xpath('//h1/following-sibling::p[1]')[0];assert header.text_content()=='Investment Pick';header.getparent().remove(header)
title=t.xpath('//title');subject='2 Eversley Street, Timaru — Brochure & Availability.'
if title:text(title[0],subject)
hidden=t.xpath('//div[contains(@style,"display:none") or contains(@style,"display: none")]')[0];text(hidden,'Three bedrooms, two bathrooms and an off-street car park in Waimataitai, Timaru. From $575,000.')
intro=t.xpath('//p[strong[contains(text(),"2 Eversley Street")]]')[0];text(intro,'Thanks for your enquiry about ');strong=etree.SubElement(intro,'strong');strong.text='2 Eversley Street.';strong.tail=' Three bedrooms give you room for family, guests or a home office, with two bathrooms and an off-street car park. Here are the plans and property details to help you compare your next home.'
panel=t.xpath('//h2[contains(text(),"Investment overview")]/ancestor::table[1]')[0];pad=panel.getparent();assert pad.tag=='td' and pad.getparent().tag=='tr';assert len(pad.xpath('./table'))==1;pad.getparent().getparent().remove(pad.getparent())
card=t.xpath('//td[contains(@class,"layout-col")]')[0];ps=card.xpath('.//p');text(ps[1],'1 off-street car park');text(ps[2],'106m² of internal floor area, with three bedrooms and two bathrooms.')
feature=t.xpath('//p[contains(text(),"Three-bedroom, two-bathroom townhouses")]')[0];text(feature,'New-build townhouses in established Waimataitai, with access to central Timaru and Caroline Bay.')
page=html.fromstring((R/'listings/2-eversley-street-waimataitai-timaru.html').read_text());completion=page.xpath('//*[@fs-list-field="completion"]/text()');completion=' '.join(completion[0].split()) if completion else ''
note=t.xpath('//p[strong[contains(text(),"Estimated completion")]]')[0]
if completion and completion.lower() not in ['tbc','to be confirmed']:
 text(note,'');s=etree.SubElement(note,'strong');s.text='Estimated completion: '+completion+'.';s.tail=' Check the listing for individual plans and current home pricing.'
else:note.getparent().remove(note)
for n in t.xpath('//p'):
 if n.text_content().startswith('These three are a starting point.'):text(n,'These three are a starting point. I can put together a shortlist around your budget, preferred area and priorities.')
heading=t.xpath('//h2[contains(text(),"Want to talk through the numbers?")]')[0];text(heading,'Tell me what would suit you.')
reply=t.xpath('//p[strong[contains(text(),"What would you like to understand first?")]]')[0];text(reply,'Reply with your budget, preferred area and must-haves, or ask me for the floor plans and availability at 2 Eversley Street. I’ll help you narrow down the homes that suit you.')
hero=t.xpath('//a[contains(@href,"utm_content=hero-image")]/img')[0];hero.set('alt','Artist’s impression of the townhouses at 2 Eversley Street, Waimataitai, Timaru.')
body='<!DOCTYPE html>\n'+html.tostring(t,encoding='unicode',method='html');assert all(x in body for x in ['${!Contacts.First_Name}','${!Contacts.id}','${!userSignature}','${!Unsubscribe.Default}']);assert 'rental appraisal' not in t.text_content().lower() and 'investment shortlist' not in t.text_content().lower()
(R/'eversley-owner-prepared.html').write_text(body.encode('ascii','xmlcharrefreplace').decode());(R/'eversley-owner-subject.txt').write_text(subject)
for key,tid in [('eversley-investor','3992739000252299182'),('rutherford-owner','3992739000245432756'),('rutherford-investor','3992739000245432759')]:
 d=read(R/(tid+'-existing.json'));(R/(key+'-prepared.html')).write_text(d.get('mail_content') or d['content'])
brief={'audience':'combined first-home-buyer/owner-occupier','featured_group':'Unsold3-bedroom,2-bathroom,106m2homes with1off-streetcarpark;UnderContract retained untilSold','asking_price':575000,'hook':'Three-bedroom flexibility in established Waimataitai','differentiators':['three bedrooms for family/guests/homeoffice','two bathrooms','106m2internal area and off-street parking'],'optional_omissions':['freehold tenure not reasserted without current source','garage claim in older general email rejected by current stock:carpark','unverified employment/port/economic statistics omitted'],'hero':'Exact approved JPEG delivery of live listing AVIF;artist impression labelled in alt','completion':completion}
claims=[('3bedrooms;2bathrooms;106m2;1off-streetcarpark;$575000','exact published unsold stock rows',str(rows)),('Established Waimataitai;access to centralTimaru andCarolineBay','primary property description','development in established suburb;easy access to centralTimaru;coastline aroundCarolineBay'),('Estimated completion:'+completion,'fs-list-field=completion',completion)]
ledger=[{'claim':c,'audience':'owner/FHB','unit_scope':'matching unsold3bedroomgroup','source_url':url,'source_locator':loc,'excerpt':ex,'checked_at':source['checked_at'],'status':'verified'} for c,loc,ex in claims]
(R/'fact-and-copy-review.json').write_text(json.dumps({'buyer_brief':brief,'claim_ledger':ledger,'feature_benefit_inference':'Three bedrooms can be used for family,guests orhomeoffice;no new physical feature implied','editorial_review':'Owner copy omits investor figures/financial outcomes;CTA followsintro;no garage orunsupported employmentclaims','existing_template_audience_decision':'Legacy general Eversley combines buyer and investor/economic copy and incorrectly saysgarage;preserved as separate general email. No dedicated owner/FHB template found across unrestricted metadata/drafts. Rutherford pair and Eversley investor already exist;do not duplicate.','existing_ids':{'eversley_investor':'3992739000252299182','rutherford_owner':'3992739000245432756','rutherford_investor':'3992739000245432759'}},indent=2)+'\n')
print(json.dumps({'new_owner_name':'Enquiry - 2 Eversley Street - FHB and Owner-Occupier','subject':subject,'completion':completion,'other_requested_versions_already_exist':3}))
