from pathlib import Path
from lxml import html,etree
from copy import deepcopy
import json,sys,re
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent;sys.path.insert(0,str(ROOT/'scripts'));from stack_mobile_property_photos import transform
live={p['url'].rsplit('/',1)[-1]:p for p in json.loads((R/'live.json').read_text())}
base=(R/'3992739000241225035-prepared.html').read_text();native={}
for lot,tid in [(16,'3992739000247181367'),(18,'3992739000246881030')]:
 d=json.loads((R/(tid+'-before.json')).read_text());native[lot]=html.fromstring(d.get('mail_content') or d['content']).xpath('//img/@src')[-1]
d=json.loads((R/'lot17-photo-evidence.json').read_text());native[17]=html.fromstring(d.get('mail_content') or d['content']).xpath('//img/@src')[-1]
generic=html.fromstring((R/'3992739000252046032-before.html').read_text());coron=generic.xpath('//a[contains(@href,"114-coronation-road") and .//img]')[0].xpath('.//img/@src')[0]
for lot,tid in [(16,'3992739000247181367'),(18,'3992739000246881030')]:
 slug=f'lot-{lot}-aarts-estate-tuakau-auckland';p=live[slug];assert p['status']=='active' and p['category']=='investment-picks';name=f'Lot {lot} Aarts Estate';campaign=f'lot-{lot}-aarts-estate-investor-enquiry';t=html.fromstring(base)
 for a in t.xpath('//a[@href]'):
  u=a.get('href').replace('raymond-meta-investor-enquiry',campaign).replace('43-raymond-street-fairview-downs-hamilton',slug).replace('/properties/hamilton','/properties/auckland').replace('browse-hamilton','browse-auckland');a.set('href',u)
 for n in t.iter():
  if n.text:n.text=n.text.replace('43 Raymond Street',name).replace('Raymond Street compares',name+' compares').replace('More homes to compare in Hamilton','More homes to compare in Auckland').replace('around Hamilton','around Auckland').replace('other Hamilton properties','other Auckland properties').replace('Explore more Hamilton homes','Explore more Auckland homes').replace('Fairview Downs, Hamilton','Tuakau, Auckland')
  if n.tail:n.tail=n.tail.replace('Raymond Street compares',name+' compares').replace('other Hamilton properties','other Auckland properties')
 heads=t.xpath('//title')
 if heads:heads[0].text=name+' — your investment details'
 hidden=t.xpath('//div[@aria-hidden="true" or contains(@style,"display: none") or contains(@style,"display:none")]')
 if hidden:hidden[0].text=f'{name}, Tuakau: a new-build investment from ${p["headline_price"]["low"]:,}. Compare the published figures.'
 price=t.xpath('//h1/following-sibling::p[2]')[0];price.text='Tuakau, Auckland · From ';price[0].text=f'${p["headline_price"]["low"]:,}'
 hero=t.xpath('//a[contains(@href,"utm_content=hero-image")]/img')[0];hero.set('src',native[lot]);hero.set('alt',f"Artist's impression of {name}, Tuakau, Auckland.")
 intro=t.xpath('//p[strong[contains(text(),"'+name+'")]]')[0];intro[0].text=name+', Tuakau.';intro[0].tail=' Here’s the property information and published investment overview for this house-and-land package.'
 metrics=[('Expected weekly rent','$760–$810' if lot==16 else '$740–$790','Rental appraisal range'),('Gross yield','4.71%' if lot==16 else '4.63%','Before ownership costs'),('Weekly cash flow','−$269' if lot==16 else '−$279','Estimated weekly shortfall'),('Historical capital growth','4.94%','Historical figure; not a forecast')]
 for td,vals in zip(t.xpath('//td[contains(@class,"investment-col")]'),metrics):
  for n,v in zip(td.xpath('.//p'),vals):n.text=v
 for a in t.xpath('//a[contains(@href,"property-cashflow")]'):a.set('href',a.get('href').replace('/pdfs/43-raymond-street.pdf',f'/pdfs/lot-{lot}-aarts-estate.pdf'))
 card=t.xpath('//td[contains(@class,"layout-col")]')[0];card.xpath('.//h3')[0].text='3 bedrooms + flexible room' if lot==16 else '4-bedroom home'
 for n in card.xpath('.//p'):
  if n.text_content()=='1 bathroom':n.text='2 bathrooms'
  if n.text_content()=='1 off-street car park':n.text='Double internal-access garage' if lot==16 else 'Single internal-access garage'
  if '57m² internal floor area' in n.text_content():n.text='An additional room can serve as a fourth bedroom, guest room or home office.' if lot==16 else 'Open-plan living, a separate laundry and a private main-bedroom ensuite.'
 feature=t.xpath('//p[contains(text(),"Engineered stone benchtops")]')[0];feature.text='A modern kitchen with a butler’s pantry, open-plan living and double internal-access garaging, close to Harrisville School and Tuakau College.' if lot==16 else 'Modern house-and-land living in a semi-rural Tuakau location, with open-plan spaces and convenient access to Tuakau and Pukekohe.'
 completion=t.xpath('//p[strong[contains(text(),"Estimated completion")]]')[0];completion.getparent().remove(completion)
 anchors=t.xpath('//td[contains(@class,"compare-copy")]/a');related=[18 if lot==16 else 16,17,'coronation']
 for a,other in zip(anchors,related):
  row=a.getparent().getparent();ps=a.getparent().xpath('./p')
  if other=='coronation':
   cs='114-coronation-road-mangere-bridge-auckland';cn='114 Coronation Road';sub='Mangere Bridge';photo=coron;cp='$589,000–$879,000';specs='2–4 beds · 1.5–3 baths · 0–1 car parks'
  else:
   cs=f'lot-{other}-aarts-estate-tuakau-auckland';cn=f'Lot {other} Aarts Estate';sub='Tuakau';photo=native[other];cp=f'${live[cs]["headline_price"]["low"]:,}';specs='3 beds + flexible room · 2 baths · Double garage' if other==16 else ('4 beds' if other==18 else '3 beds')+' · 2 baths · '+('Single garage' if other==18 else 'Double garage')
  placement='compare-'+('coronation' if other=='coronation' else 'lot-'+str(other))
  for link in row.xpath('.//a[@href]'):
   image=bool(link.xpath('.//img'));link.set('href','https://www.thepropertyfactory.co.nz/property/'+cs+'?utm_source=zoho&utm_medium=email&utm_campaign='+campaign+'&utm_content='+placement+('-image' if image else '')+'&pf_prop='+cs+'&pf_cid=${!Contacts.id}')
  image=row.xpath('.//img')[0];image.set('src',photo);image.set('alt',cn+', '+sub+', Auckland.');image.attrib.pop('height',None)
  for c in list(a):a.remove(c)
  parts=cn.rsplit(' ',1);a.text=parts[0]+' ';span=etree.SubElement(a,'span',style='white-space:nowrap;');span.text=parts[1]+'\u00a0→';ps[0].text=sub;ps[1].text=cp
  for c in list(ps[2]):ps[2].remove(c)
  ps[2].text=specs
 content='<!DOCTYPE html>\n'+html.tostring(t,encoding='unicode',method='html');content,_=transform(content);assert '57m²' not in content and 'Q3 2027' not in content and 'Hamilton homes' not in content and 'Raymond Street compares' not in content
 (R/(tid+'-prepared.html')).write_text(content)
 (R/(tid+'-subject.txt')).write_text(name+', Auckland | Investment Inquiry.')
(R/'aarts-source-review.json').write_text(json.dumps({'source':'Exact live listing/stock overview; no PDF figure override','Lot16':{'asking':866000,'rent':'760–810','yield':'4.71%','cashflow':'−269','growth':'4.94% historical','layout':'3bedrooms+flexible room;2baths;doublegarage','completion':'TBC, omitted'},'Lot18':{'asking':860000,'rent':'740–790','yield':'4.63%','cashflow':'−279','growth':'4.94% historical,period omitted because overview20year/narrative10–20year','layout':'4beds,2baths,singlegarage','omitted_conflicting_area':'Page141m²/402m²land versus stock155m²/404m²land; no area claims in email','completion':'TBC, omitted'},'photo_sources':'Verified existing Zoho property-specific Webflow JPEG counterparts of the listing AVIF artwork; links/images checked before save','comparisons':'Other Aarts lot,Lot17,Coronation; no Vardon'},indent=2)+'\n')
