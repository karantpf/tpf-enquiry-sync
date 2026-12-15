from pathlib import Path
from sys import argv
import json,re
from lxml import html,etree
from urllib.parse import urlsplit,parse_qsl,urlencode
root=Path('runs/20261215-salesperson')
ref=Path(argv[1]).read_text()
live=json.loads((root/'live.json').read_text())
properties=[
 dict(address='84 Murray Place',suburb='St Albans',city='Christchurch',ask='Price on request',price_label='ASKING PRICE',
      specs=[('3','bedrooms'),('2','bathrooms + WC'),('1+','garages')],
      card='The listing shows internal-access garaging. Lift options vary by home.',
      pre='Three-bedroom homes in St Albans with internal-access garaging and a lift in selected homes.',
      intro=['If you’re looking for a three-bedroom home in St Albans, I thought 84 Murray Place was worth a look. These two-level homes have internal-access garaging, with a lift in selected homes.', 'If you’re comparing Christchurch new builds, 84 Murray Place in St Albans is worth a closer look. I can confirm current pricing and help you request rental information for the specific home you’re considering.'],
      sections=[('Layout and access','The plans include open-plan living, a main bedroom with ensuite and a separate guest toilet. Some homes include a lift or walk-in pantry.'),('St Albans location','The listing puts Merivale Mall and St George’s Hospital nearby. Reply with the home or layout you prefer and I’ll check the current availability.')]),
 dict(address='111 Settlers Avenue',suburb='Hobsonville',city='Auckland',ask='$595,000',price_label='FROM',
      specs=[('2','bedrooms'),('1','bathroom'),('0','car parks')],
      card='The featured $595,000 two-bedroom layout has no dedicated car park. Parking varies on other homes.',
      pre='The published $595,000 two-bedroom option in Hobsonville has no dedicated car park.',
      intro=['If a two-bedroom home in Hobsonville is on your shortlist, I thought you might like 111 Settlers Avenue. The published starting option is $595,000 and has no dedicated car park.', 'If you’re comparing Auckland new builds, 111 Settlers Avenue has two-bedroom homes from $595,000. That starting option has no dedicated car park. I can help you compare layouts and request the rental appraisal for the home you’re considering.'],
      sections=[('Other floor plans','The development also includes three-bedroom and dual-key options. Check each plan and parking allocation before comparing prices.'),('Hobsonville location','The listing places Woolworths Hobsonville nearby. Reply if you’d like the current plans and prices for the homes that fit your shortlist.')])]
def clear(x,s):
 for c in list(x):x.remove(c)
 x.text=s
def one(t,x):return t.xpath(x)[0]
manifest=[]
for n,(p,s) in enumerate(zip(properties,live,strict=True)):
 assert s['title']==f"{p['address']}, {p['suburb']}, {p['city']}" and not s['stock_error']
 available=[x for x in s['stock_rows'] if x['Status']=='Available']
 assert available
 if n:
  assert s['headline_price']['low']==595000 and any(x['Price']==595000 and x['Beds']=='2 BR' and x['Baths']=='1 BA' and x['Car Park']=='No Carpark' for x in available)
 else:
  assert s['headline_price']['low'] is None and not any(x.get('Price') for x in s['stock_rows'])
  assert all(x['Beds']=='3 BR' and x['Baths']=='2.5 BA' and x['Car Park'] in ['1 Gar','2 Gar + 1 Car'] for x in available)
 hero=one(html.parse(s['snapshot']),'//meta[@property="og:image"]').get('content')
 slug=s['url'].rsplit('/',1)[1];addr=p['address'];city=p['city'];suburb=p['suburb']
 for i,a in enumerate(['owner','investor']):
  t=html.document_fromstring(ref);paragraphs=t.xpath('//p')
  headings=t.xpath('//h2')
  sub=f'{addr}, {city} — '+('Homes & floor plans' if i==0 else 'Property investment overview')
  clear(one(t,'//h1'),addr)
  clear(one(t,'//td[contains(@class,"release-label")]/span[contains(@class,"muted")]'),f'{suburb.upper()}, {city.upper()}')
  if i:
   nudge=one(t,'//td[contains(@class,"release-label")]')
   for node in nudge.iter():
    if node.text and 'PROPERTY SPOTLIGHT' in node.text:node.text=node.text.replace('PROPERTY SPOTLIGHT','INVESTOR SPOTLIGHT')
    if node.tail and 'PROPERTY SPOTLIGHT' in node.tail:node.tail=node.tail.replace('PROPERTY SPOTLIGHT','INVESTOR SPOTLIGHT')
  pre=one(t,'//body/div[1]');clear(pre,p['pre'])
  clear(paragraphs[0],'Development image. Refer to the plans and specifications for the individual home.')
  clear(paragraphs[1],f'{suburb}, {city}');clear(paragraphs[2],p['price_label']);clear(paragraphs[3],p['ask']);clear(paragraphs[4],p['card'])
  clear(paragraphs[6],p['intro'][i])
  sup=paragraphs[7].getparent().getparent();sup.getparent().remove(sup)
  for k,(h,content) in enumerate(p['sections']):
   clear(headings[k],h);clear(paragraphs[8+k],content)
  clear(paragraphs[10], 'Reply for current asking prices, plans and the rental appraisal for the home you’re considering.' if i else 'Reply if you’d like the floor plans or want to talk through the available homes.')
  clear(headings[2],f'Looking in {city}, but this one isn’t right?')
  clear(paragraphs[-5],f'Any questions about {addr}? Just reply to this email.')
  clear(one(t,'//p[contains(text(),"Prices, sizes and availability")]'),'Prices and availability may change. Refer to the individual plans and specifications.')
  clear(one(t,'//p[contains(text(),"previously enquired")]'),'You’re receiving this property update from The Property Factory.')
  for spec,(num,label) in zip(t.xpath('//td[contains(concat(" ",normalize-space(@class)," ")," spec ")]'),p['specs'],strict=True):
   clear(spec.xpath('./strong')[0],num);clear(spec.xpath('./span')[0],label)
  image=one(t,'//a[contains(@href,"utm_content=hero-image")]/img');image.set('src',hero);image.set('alt',f'Development at {addr}, {suburb}')
  for link in t.xpath('//a[contains(@href,"utm_content=")]'):
   u=urlsplit(link.get('href'));q=dict(parse_qsl(u.query));target=urlsplit(s['url']) if '163-deans-avenue' in u.path else u
   q.update(utm_campaign=f'salesperson-{slug}-{a}',pf_prop=slug)
   link.set('href',target._replace(query=urlencode(q,safe='${}!.')).geturl())
  # Prevent the long suburb and spec labels from imposing the desktop table width on mobile.
  css=etree.SubElement(one(t,'//head'),'style',type='text/css')
  css.text='@media only screen and (max-width: 480px){.masthead table,.offer table{table-layout:fixed!important}.masthead .brand-img{max-width:100%!important;height:auto!important}.release-label,.release-label .muted,.spec .spec-label{white-space:normal!important;overflow-wrap:anywhere!important}.spec .spec-label{font-size:12px!important;margin-left:4px!important}.paper{max-width:100%!important}}'
  doc='<!DOCTYPE html>\n'+html.tostring(t,encoding='unicode')
  assert not any(z in doc.lower() for z in ['163 deans','163-deans','2,395,000','hagley park','wolfbrook','q2 2027','home 1','thanks for your enquiry'])
  assert all(x in doc for x in ['${!Contacts.First_Name}','${!Contacts.id}','${!userSignature}','${!Unsubscribe.Default}',s['url'],hero])
  key=f'{n+1}-{a}';file=root/(key+'.html');file.write_text(doc)
  manifest.append(dict(key=key,file=str(file),name=f'Salesperson - {addr} - '+('FHB and Owner-Occupier' if not i else 'Investor'),subject=sub,preheader=p['pre'],property=addr,audience=a,purpose='manual_salesperson',source=s['url'],hero=hero))
(root/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
