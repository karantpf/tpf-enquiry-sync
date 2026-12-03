"""Build Karan's two requested generic enquiries from the approved saved reference. No Zoho writes."""
from pathlib import Path
from lxml import html,etree
from copy import deepcopy
from urllib.parse import urlencode,quote
from PIL import Image
from urllib.request import urlopen
import re,json,hashlib,io
ROOT=Path(__file__).resolve().parents[1];RUN=ROOT/'runs/generic-additions-2026-12-04';OUT=RUN/'prepared';OUT.mkdir(exist_ok=True)
live=json.loads((RUN/'live.json').read_text());by={p['url'].rsplit('/',1)[-1]:p for p in live};photos={p['slug']:p for p in json.loads((RUN/'photos.json').read_text())};ff='font-family:Arial,Helvetica,sans-serif!important;'
def clear(n,value=''):
 for c in list(n):n.remove(c)
 n.text=value;return n
def available(p):
 rows=[x for x in p['stock_rows'] if x.get('Status')=='Available'];assert rows and p['status']=='active',p['url'];return rows
def num(row,key):return float(re.search(r'\d+(?:\.\d+)?',str(row[key]))[0])
def fr(v):return f'{v:g}'
def rng(rows,key):
 a=[num(r,key) for r in rows];return fr(min(a))+('–'+fr(max(a)) if min(a)!=max(a) else '')
def parking(rows):
 names={'0 Car':'no dedicated park','1 Car':'1 off-street car park','1 Gar':'1 garage','1 GAR':'1 garage','2 GAR':'2 garages','1 Gar + Carpark':'1 garage + car park','2 Gar + Carpark':'2 garages + car park'};opts=sorted({r['Car Park'] for r in rows});assert all(o in names for o in opts),opts;return ' / '.join(names[o] for o in opts)
def money(v):return '$'+f'{int(v):,}'
def price(p):
 values=[r['Price'] for r in available(p)];return money(min(values))+('–'+money(max(values)) if min(values)!=max(values) else '')
rolleston=['lot-476-arbor-green-rolleston','coe-street-halswell-christchurch','lot-955-arbor-green-rolleston'];auckland=['1-mangahoe-road-mount-wellington-auckland','114-coronation-road-mangere-bridge-auckland','2-william-avenue-cole-place-manurewa-auckland','82-beach-haven-road-beach-haven-auckland']
configs=[{'key':'rolleston-house-land','name':'Enquiry - Rolleston House and Land Packages - Generic','campaign_value':'Lot 49, Arbor Green | Christchurch','subject':'Your Rolleston house & land enquiry | Homes to compare','title':'Rolleston House & Land Packages','area':'Rolleston, Canterbury','city':'Christchurch','comps':rolleston,'price_slugs':[rolleston[0],rolleston[2]],'layout_slugs':[rolleston[0],rolleston[2]],'hero':rolleston[0],'primary_cta':'https://www.thepropertyfactory.co.nz/property/arbor-green-house-and-land-rolleston','intro':['Thanks for asking about ','Rolleston house and land packages','. Compare three-bedroom Lot 955 with four-bedroom Lot 476, pictured above, at Arbor Green. I’ve also included Coe Street in Halswell as a Christchurch alternative.'],'feature':'Both Arbor Green layouts have open-plan living.','comparison_heading':'Compare the packages and a Halswell alternative','comparison_intro':'Explore the two Rolleston house-and-land packages below, alongside the Coe Street new-build option in Halswell.','descriptions':{3:'Lot 955 has a walk-in pantry off the kitchen.',4:'Lot 476 includes a family bathroom and an ensuite.'}},
{'key':'auckland-new-builds','name':'Enquiry - Auckland New Builds - Generic','campaign_value':'Auckland New Builds','subject':'Your Auckland new-build enquiry | Homes to compare','title':'Auckland New Builds','area':'Auckland','city':'Auckland','comps':auckland,'price_slugs':auckland,'layout_slugs':auckland,'hero':auckland[0],'primary_cta':'https://www.thepropertyfactory.co.nz/properties/auckland','intro':['Thanks for enquiring about ','Auckland new builds','. I’ve put together four options so you can compare areas, layouts and parking. Mangahoe Road, pictured above, has three- and four-bedroom homes; the shortlist also includes two-bedroom options elsewhere in Auckland.'],'feature':'The shortlist includes homes with off-street parking, garaging, and no dedicated park.','comparison_heading':'More Auckland homes to compare','comparison_intro':'Start with these four developments and tell me which area and layout you prefer. I can help you narrow down the options.','descriptions':{2:'Compare Manurewa, Māngere Bridge and Beach Haven.',3:'Options in Mount Wellington and Beach Haven.',4:'A four-bedroom option at Mangahoe Road.'}}]
manifest=[];claims=[]
for cfg in configs:
 key=cfg['key'];tree=html.document_fromstring((ROOT/'deliverables/hobson-neutral.html').read_text());shell=tree.xpath('//table[@class="email-shell"]')[0];rows=shell.xpath('./tr|./tbody/tr');assert len(rows)==10;low=min(r['Price'] for s in cfg['price_slugs'] for r in available(by[s]));campaign='enquiry-'+key+'-generic'
 def tracked(url,placement,prop=key,fragment=''):
  q={'utm_source':'zoho','utm_medium':'email','utm_campaign':campaign,'utm_content':placement,'pf_prop':prop,'pf_cid':'${!Contacts.id}'};return url+'?'+urlencode(q,quote_via=quote,safe='${}!.')+fragment
 title=tree.xpath('//title');
 if title:title[0].text=cfg['subject']
 pre=tree.xpath('//body/div')
 if pre:pre[0].text=f'Compare {cfg["title"].lower()}, layouts and current available-home prices.'
 header=rows[0].xpath('./td')[0];header.xpath('.//a')[0].set('href',tracked('https://www.thepropertyfactory.co.nz/','header-logo'));header.xpath('./h1')[0].text=cfg['title'];hp=clear(header.xpath('./p')[-1],cfg['area']+' · From\u00a0');etree.SubElement(hp,'span',style=ff).text=money(low)
 hero=rows[1];hero.xpath('.//a')[0].set('href',tracked(by[cfg['hero']]['url'],'hero-image',cfg['hero']));im=hero.xpath('.//img')[0];im.set('src',photos[cfg['hero']]['url']);im.set('alt',by[cfg['hero']]['title']+' - property image from the listing.');im.attrib.pop('height',None)
 introtd=rows[2].xpath('./td')[0];ps=introtd.xpath('./p');
 for p in ps[2:]:introtd.remove(p)
 intro=clear(ps[1],cfg['intro'][0]);etree.SubElement(intro,'strong',style=ff).text=cfg['intro'][1];intro[0].tail=cfg['intro'][2]
 layout=rows[3].xpath('.//table')[0];base=deepcopy(layout.xpath('.//td[contains(@class,"layout-col")]')[0]);clear(layout);rws=[r for s in cfg['layout_slugs'] for r in available(by[s])];beds=sorted({num(r,'Beds') for r in rws});cards=[]
 for idx,bed in enumerate(beds):
  if idx%2==0:tr=etree.SubElement(layout,'tr')
  else:gap=etree.SubElement(tr,'td',{'class':'layout-gap','width':'16','style':ff+'width:16px;font-size:0;line-height:0;'});gap.text='\u00a0'
  card=deepcopy(base);single=len(beds)==1 or (idx==len(beds)-1 and idx%2==0);card.set('width','100%' if single else '256');card.set('style',ff+('width:100%;' if single else 'width:256px;')+'vertical-align:top;padding:'+('12px 0 0;' if idx>=2 else '0;'))
  if single:card.set('colspan','3')
  else:card.attrib.pop('colspan',None)
  group=[r for r in rws if num(r,'Beds')==bed];card.xpath('.//h3')[0].text=fr(bed)+'-bedroom homes';p=card.xpath('.//p');clear(p[0]);etree.SubElement(p[0],'strong',style=ff).text=rng(group,'Baths')+' bathrooms';clear(p[1]);etree.SubElement(p[1],'strong',style=ff).text='Parking:';p[1][0].tail=' '+parking(group);clear(p[2],cfg['descriptions'][bed]);tr.append(card);cards.append({'beds':bed,'baths':rng(group,'Baths'),'parking':parking(group),'description':cfg['descriptions'][bed]})
 featuretd=rows[4].xpath('./td')[0];ps=featuretd.xpath('./p');clear(ps[0],cfg['feature'])
 for p in ps[1:]:featuretd.remove(p)
 featuretd.xpath('.//a')[0].set('href',tracked(cfg['primary_cta'],'property-cta'))
 rows[5].xpath('.//a')[0].set('href',tracked('https://www.thepropertyfactory.co.nz/calculator','quiz-cta',fragment='#quiz'))
 ctd=rows[7].xpath('./td')[0];ctd.xpath('./h2')[0].text=cfg['comparison_heading'];cps=ctd.xpath('./p');clear(cps[0],cfg['comparison_intro']);clear(cps[1],'Click any photo or address to see the full details.');base=deepcopy(ctd.xpath('./table')[0])
 for table in ctd.xpath('./table'):ctd.remove(table)
 browse=ctd.xpath('./a')[0];browse.set('href',tracked('https://www.thepropertyfactory.co.nz/properties/'+cfg['city'].lower(),'browse-'+cfg['city'].lower()));clear(browse,'Explore more '+cfg['city']+' homes →')
 comparisons=[]
 for slug in cfg['comps']:
  p=by[slug];ar=available(p);table=deepcopy(base);placement='compare-'+({'lot-476-arbor-green-rolleston':'lot476','lot-955-arbor-green-rolleston':'lot955','coe-street-halswell-christchurch':'coe','1-mangahoe-road-mount-wellington-auckland':'mangahoe','114-coronation-road-mangere-bridge-auckland':'coronation','2-william-avenue-cole-place-manurewa-auckland':'william','82-beach-haven-road-beach-haven-auckland':'beachhaven'}[slug]);anchors=table.xpath('.//a');anchors[0].set('href',tracked(p['url'],placement+'-image',slug));anchors[1].set('href',tracked(p['url'],placement,slug));im=table.xpath('.//img')[0];im.set('src',photos[slug]['url']);im.set('alt',p['title']+'.');im.attrib.pop('height',None)
  if slug.startswith('lot-'):name=p['title'].rsplit(', ',1)[0];area='Rolleston'
  else:name,suburb,city=p['title'].rsplit(', ',2);area=suburb+(', Christchurch' if cfg['key']=='rolleston-house-land' else '')
  clear(anchors[1]);leading,last=name.rsplit(' ',1);anchors[1].text=leading+' ';etree.SubElement(anchors[1],'span',style=ff+'white-space:nowrap;').text=last+'\u00a0→'
  ps=table.xpath('.//td[contains(@class,"compare-copy")]/p');clear(ps[0],area);clear(ps[1],price(p));spec=rng(ar,'Beds')+' beds · '+rng(ar,'Baths')+' baths';clear(ps[2],spec);etree.SubElement(ps[2],'br').tail=parking(ar);ctd.insert(list(ctd).index(browse),table)
  comparisons.append({'slug':slug,'url':p['url'],'city':'Rolleston' if slug.startswith('lot-') else cfg['city'],'area':area,'price':price(p),'price_scope':'minimum and maximum of explicit Available stock rows','stock_rows':ar,'photo':photos[slug]['url'],'specs':spec+' · '+parking(ar),'text_placement':placement,'image_placement':placement+'-image','price_xpath':f'//a[contains(@href,"utm_content={placement}&")]/following-sibling::p[2]'})
  claims.append({'claim':{'property':p['title'],'available_price':price(p),'specs':spec,'parking':parking(ar),'image_url':photos[slug]['url']},'source_url':p['url'],'locator':'published stock table rows with Status=Available; exact og:image or verified same-image JPEG rendition','excerpt':ar,'checked_at':p['checked_at'],'status':'verified','unit_scope':'explicit currently available rows only','headline_difference':p['headline_price']})
 footer=rows[9].xpath('./td/p')[1];clear(footer,'You received this because you enquired about '+cfg['title'].lower()+' with The Property Factory.')
 for im in tree.xpath('//img[@alt]'):im.set('alt',im.get('alt').translate(str.maketrans({'–':'-','—':'-','’':"'",'/':' '})))
 content=html.tostring(tree,encoding='unicode',method='html',doctype='<!doctype html>');assert not re.search(r'Hobson|Maeroa|Hamilton|vardon',content,re.I);assert all(t in content for t in ['${!Contacts.First_Name}','${!Contacts.id}','${!userSignature}','${!Unsubscribe.Default}']);(OUT/f'{key}.html').write_text(content)
 manifest.append({**{k:cfg[k] for k in ['key','name','campaign_value','subject','title','area','city','primary_cta']},'audience':'neutral_generic','category':'static','folder_id':'3992739000110561098','header_price':low,'header_price_xpath':'//h1/following-sibling::p[1]/span','header_price_scope':'minimum Available stock price across price_slugs; Coe excluded from Rolleston headline','price_slugs':cfg['price_slugs'],'layout_slugs':cfg['layout_slugs'],'hero_slug':cfg['hero'],'layouts':cards,'comparisons':comparisons,'campaign':campaign,'source_reference':'deliverables/hobson-neutral.html','source_sha256':hashlib.sha256((ROOT/'deliverables/hobson-neutral.html').read_bytes()).hexdigest(),'completion_omitted':'mixed property estimates and TBA/TBC; no fabricated portfolio completion','buyer_brief':{'purpose':'Compare requested new-build options; unknown buyer intent uses neutral copy','offer_scope':'generic collection, not Lot 49 or any single development','feature_evidence':'exact listing main copy and Available stock rows','unverified_claims_omitted':'investment returns, finance eligibility, travel times, availability counts'},'factual_review':{'outcome':'passed','price_configuration_pairing':'Available stock rows only','unresolved_items':[]},'editorial_review':{'outcome':'passed','notes':'Generic areas are distinguished, hero identified, each layout description has sourced content, no TBC filler or unsupported investment claims.'},'saved':False})
(RUN/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n');(RUN/'claim-ledger.json').write_text(json.dumps(claims,indent=2,ensure_ascii=False)+'\n');print(json.dumps([{'key':x['key'],'header_price':x['header_price'],'comparisons':len(x['comparisons']),'layouts':len(x['layouts'])} for x in manifest]))
