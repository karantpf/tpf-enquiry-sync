from pathlib import Path
from lxml import html, etree
from urllib.parse import urlsplit, parse_qsl, urlencode
import json
r=Path('runs/20261215-jess-listings')
source=json.loads(Path('/tmp/tpf-jess-20261215-live.json').read_text())
properties=[
 dict(name='84 Murray Place', city='Christchurch', suburb='St Albans', cells='K8', comment='doco.10mgVAzT_Uq8P0axF-bRWA',
      offer='Price on request', feature='The listing shows open-plan kitchens and living spaces, with an internal lift in selected homes.',
      layouts=[('Three-bedroom homes','Two bathrooms plus a separate toilet','Internal-access garage','Check the listing for each home’s parking and lift details.')],
      intros=['These two-level homes have three bedrooms, two bathrooms and a separate guest toilet. If you’re looking in St Albans, the floor plans are a good way to compare the garage and lift options.', 'These three-bedroom homes have internal-access garaging and a choice of layouts. I can help you compare the plans and request current pricing and rental information for the home you’re considering.']),
 dict(name='111 Settlers Avenue',city='Auckland',suburb='Hobsonville',cells='K9', comment='doco.E9dIEIWwyHvr1p8U027uaA',
      offer='From $595,000',feature='The development includes Bosch appliances and landscaped grounds. Refer to the listing for the plan and parking allocation of each home.',
      layouts=[('Two-bedroom homes','One bathroom','Parking varies by home','The $595,000 option has no dedicated car park.'),('Three-bedroom homes','Two or three bathrooms','One car park','Compare the floor plans for the layout that suits you.')],
      intros=['The development has two- and three-bedroom layouts in Hobsonville. The two-bedroom option from $595,000 has no dedicated car park, so check the plans if parking is important to you.', 'The listing includes two- and three-bedroom homes as well as dual-key layouts. I can help you compare current asking prices and request rental information for the specific home you’re considering.'])]
def set_text(node,value):
 for child in list(node): node.remove(child)
 node.text=value
manifest=[]
for props,live in zip(properties,source,strict=True):
 assert live['title']==f"{props['name']}, {props['suburb']}, {props['city']}" and not live['stock_error']
 rows=live['stock_rows']; available=[x for x in rows if x['Status']=='Available']
 assert available
 if props['cells']=='K8':
  assert live['headline_price']['low'] is None and not any(x.get('Price') for x in rows)
  assert all(x['Beds']=='3 BR' and x['Baths']=='2.5 BA' for x in available)
 else:
  assert live['headline_price']['low']==595000
  assert any(x.get('Price')==595000 and x['Beds']=='2 BR' and x['Car Park']=='No Carpark' for x in available)
 slug=live['url'].split('/')[-1]
 photo=html.parse(live['snapshot']).xpath('//meta[@property="og:image"]/@content')[0]
 for i,audience in enumerate(['owner','investor']):
  t=html.document_fromstring(Path(f'runs/20261209T021937Z-jess-request/{audience}-prepared.html').read_text())
  name,city,suburb=props['name'],props['city'],props['suburb']
  subject=f'{name}, {city}'+(' — Brochure & Availability.' if audience=='owner' else ' | Investment Inquiry.')
  preheader=f'Explore the floor plans and current property details for {name} in {suburb}.'
  etree.SubElement(t.find('head') if t.find('head') is not None else etree.SubElement(t,'head'),'title').text=subject
  set_text(t.xpath('//div[contains(@style,"display:none") or contains(@style,"display: none")]')[0],preheader)
  h1=t.xpath('//h1')[0];set_text(h1,name)
  line=h1.xpath('following-sibling::p[1]')[0]
  set_text(line,f'{suburb}, {city} · ')
  etree.SubElement(line,'span').text=props['offer']
  hero=t.xpath('//a[contains(@href,"utm_content=hero-image")]/img')[0]
  hero.set('src',photo);hero.set('alt',f'Listing image for {name}, {suburb}')
  intro=t.xpath('//p[strong[contains(text(),"Vines Estate")]]')[0]
  set_text(intro,'Thanks for your enquiry about '); strong=etree.SubElement(intro,'strong'); strong.text=name+'.';strong.tail=' '+props['intros'][i]
  cards=t.xpath('//td[contains(@class,"layout-col")]')
  for card,layout in zip(cards,props['layouts']):
   set_text(card.xpath('.//h3')[0],layout[0])
   for node,value in zip(card.xpath('.//p'),layout[1:],strict=True):set_text(node,value)
  if len(props['layouts'])==1:
   row=cards[0].getparent()
   for cell in list(row):
    if cell!=cards[0]:row.remove(cell)
   cards[0].set('width','100%');cards[0].set('style',cards[0].get('style','')+';width:100%;')
  set_text(t.xpath('//p[contains(text(),"Completed homes with Bosch")]')[0],props['feature'])
  compare=t.xpath('//h2[contains(text(),"More homes to compare")]')[0]
  compare.getparent().getparent().getparent().remove(compare.getparent().getparent())
  closing=t.xpath('//h2[contains(text(),"Tell me what would suit you") or contains(text(),"Want to talk through")]')[0]
  set_text(closing.xpath('following-sibling::p[1]')[0],f'Reply with the layout you prefer and I can help you get the plans and current details for {name}.')
  for node in t.iter():
   if node.text:node.text=node.text.replace('Vines Estate',name)
   if node.tail:node.tail=node.tail.replace('Vines Estate',name)
  campaign=f'{slug}-{audience}-enquiry'
  for anchor in t.xpath('//a[contains(@href,"utm_content=")]'):
   old=urlsplit(anchor.get('href'));q=dict(parse_qsl(old.query))
   target=urlsplit(live['url']) if 'vines-estate' in old.path else old
   q.update(utm_campaign=campaign,pf_prop=slug)
   anchor.set('href',target._replace(query=urlencode(q,safe='${}!.')).geturl())
  for node in t.xpath('//*[@style and contains(@style,"width:256px")]') if len(cards)==1 else []:pass
  portable='<!DOCTYPE html>\n'+html.tostring(t,encoding='unicode')
  for z,p in [('!Contacts.First_Name','Contacts.First Name'),('!Contacts.id','Contacts.Contact Id'),('!userSignature','userSignature'),('!Unsubscribe.Default','Unsubscribe.Default')]:
   portable=portable.replace('${'+z+'}','${'+p+'}')
  assert all(x not in portable for x in ('Vines Estate','vines-estate','625,000','Swanson'))
  path=r/f"{props['cells']}-{audience}.html";path.write_text(portable)
  manifest.append(dict(property=name,city=city,cell=props['cells'],comment=props['comment'],audience=audience,name=f"Enquiry - {name} - "+('Investor' if audience=='investor' else 'FHB and Owner-Occupier'),subject=subject,preheader=preheader,url=live['url'],price=live['headline_price']['low'],source_checked_at=live['checked_at'],image=photo,file=str(path)))
(r/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
(r/'source-facts.json').write_text(json.dumps(source,indent=2,ensure_ascii=False)+'\n')
