"""Prepare approved neutral rollout and Hobson investor pilot. Never writes Zoho."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs,urlencode,quote
from lxml import html,etree
from copy import deepcopy
import json,re,hashlib
ROOT=Path(__file__).resolve().parents[1];RUN=ROOT/'runs/neutral-rollout-2026-12-03';OUT=RUN/'prepared';OUT.mkdir(exist_ok=True)
source=(ROOT/'reference/11-hobson-street-meta-enquiry.html').read_text()
live=json.loads((RUN/'live.json').read_text());by={p['url'].rsplit('/',1)[-1]:p for p in live};photos={p['slug']:p['url'] for p in json.loads((RUN/'photos.json').read_text())}
def slug(prefix):return next(s for s in by if s.startswith(prefix))
comparisons={
 '3992739000251769056':['103-warden','104-north','28-warrington'],
 '3992739000251790036':['300-310','328-330','300-hereford'],
 '3992739000251809014':['coe-','52-creekside','34-hillier'],
 '3992739000251789033':['54-rutherford','68-storey','43-raymond'],
 '3992739000251776004':['54-rutherford','68-storey','43-raymond'],
 '3992739000251782039':['27-29','15-picton','canopy-'],
 '3992739000251807006':['34-hillier','138-simeon','9-forsyth'],
 '3992739000251807011':['29-berry','2-138','14-whiteleigh'],
 '3992739000251784049':['328-330','332-oxford','287-barbadoes'],
 '3992739000251792041':['34-hillier','46-48','9-forsyth']}
ff='font-family:Arial,Helvetica,sans-serif!important;'
def clear(n,text=''):
 for c in list(n):n.remove(c)
 n.text=text
 return n
def text(n):return ' '.join(n.text_content().split())
def money(v):return '$'+f'{v:,}'
def price(p):
 v=p['headline_price'];return money(v['low'])+('–'+money(v['high']) if v['high'] and v['high']!=v['low'] else '')
def available(p):
 rows=[r for r in p['stock_rows'] if r.get('Status')=='Available'];assert rows,p['url'];return rows
def number(r,key):
 v=r.get(key) or r.get({'Beds':'Bed','Baths':'Bath'}.get(key,key));assert v,(key,r)
 return float(re.search(r'\d+(?:\.\d+)?',str(v))[0])
def fmt(v):return f'{v:g}'
def rangeof(rows,key):
 vals=[number(r,key) for r in rows];return fmt(min(vals))+('–'+fmt(max(vals)) if min(vals)!=max(vals) else '')
def parking(rows):
 opts=sorted({str(r['Car Park']) for r in rows});names={'0 Carpark':'no dedicated park','0 Car':'no dedicated park','1 Car':'1 off-street car park','1 Carpark':'1 off-street car park','1 Gar':'1 garage','1 GAR':'1 garage','1 Garage':'1 garage','1 Gar + 1 Car':'1 garage + 1 car park','1 Gar + Carpark':'1 garage + car park','2 Gar + Carpark':'2 garages + car park'}
 assert all(o in names for o in opts),opts
 return ' / '.join(dict.fromkeys(names[o] for o in opts))
manifest=[]
for record in json.loads((RUN/'targets.json').read_text()):
 id=record['id'];before=json.loads((RUN/'before'/f'{id}.json').read_text());old=html.fromstring(before.get('mail_content') or before['content']);investor=id=='3992739000251776004';generic=id=='3992739000251792041'
 p=by[record['primary_url'].rsplit('/',1)[-1]] if not generic else by[slug('46-48')];prop=p['url'].rsplit('/',1)[-1] if not generic else 'spreydon-new-builds';city=p['title'].split(', ')[-1];name=p['title'].rsplit(', ',2)[0] if not generic else 'Spreydon New Builds';suburb=p['title'].rsplit(', ',2)[1] if not generic else 'Spreydon'
 if id=='3992739000251807006':name='46–48 Rosebery Street'
 comps=[by[slug(s)] for s in comparisons[id]];assert all(c['status']=='active' and c['title'].endswith(city) for c in comps)
 link=next(x for x in old.xpath('//a/@href') if 'utm_campaign=' in x);params={k:v[0] for k,v in parse_qs(urlsplit(link).query).items()};campaign=params['utm_campaign']
 def tracked(url,placement,s=prop,fragment=''):
  q=dict(params);q.update(utm_source='zoho',utm_medium='email',utm_content=placement,pf_prop=s,pf_cid='${!Contacts.id}');return url+'?'+urlencode(q,quote_via=quote,safe='${}!.')+fragment
 tree=html.document_fromstring(source);tree.xpath('//title')[0].text=before['subject'];rows=tree.xpath('//table[@class="email-shell"]/tr');assert len(rows)==10
 tree.xpath('//body/div')[0].text=f'Your {name} details and more {city} homes to compare.'
 header=rows[0].xpath('./td')[0];logo=header.xpath('./img')[0];a=etree.Element('a',href=tracked('https://www.thepropertyfactory.co.nz/','header-logo'),target='_blank',style=ff+'display:inline-block;text-decoration:none;');header.replace(logo,a);a.append(logo)
 header.xpath('./h1')[0].text=name
 if investor:
  eyebrow=etree.Element('p',style=ff+'margin:0 0 8px;font-size:13px;line-height:20px;font-weight:700;letter-spacing:1px;color:#afd4ff;');eyebrow.text='PROPERTY INVESTMENT';header.insert(list(header).index(header.xpath('./h1')[0]),eyebrow)
 hp=clear(header.xpath('./p')[-1],f'{suburb}, {city} · From ');low=min(c['headline_price']['low'] for c in comps) if generic else p['headline_price']['low'];etree.SubElement(hp,'span',style=ff).text=money(low)
 hero=rows[1];hero.xpath('.//a')[0].set('href',tracked(p['url'],'hero-image',p['url'].rsplit('/',1)[-1]));im=hero.xpath('.//img')[0];im.set('src',photos[p['url'].rsplit('/',1)[-1]]);im.set('alt','New homes at '+p['title']+'.');im.attrib.pop('height',None)
 approved=next(text(x) for x in old.xpath('//p') if text(x).startswith('Thanks'))
 intro=approved
 if generic:intro=intro.replace('four developments','three developments')
 if investor:intro=intro.replace('includes two- and three-bedroom layouts','currently has two-bedroom layouts available')
 if id=='3992739000251809014':intro=intro.replace('The development has two- and three-bedroom designs, so there’s a choice if you need another bedroom or want a smaller home to look after.','The currently available two-bedroom designs offer a smaller home to look after, with a choice of parking options.')
 intro_node=clear(rows[2].xpath('.//p')[1]);bold='new builds in Spreydon' if generic else name
 assert bold in intro,(bold,intro)
 lead,tail=intro.split(bold,1);intro_node.text=lead;strong=etree.SubElement(intro_node,'strong',style=ff);strong.text=bold;strong.tail=tail
 rs=[r for c in comps for r in available(c)] if generic else available(p);beds=sorted({number(r,'Beds') for r in rs})
 lt=rows[3].xpath('.//table')[0];lr=lt.xpath('./tr')[0];base=deepcopy(lr.xpath('./td')[0]);gap=deepcopy(lr.xpath('./td')[1]);clear(lt)
 cards=[]
 for idx,b in enumerate(beds):
  group=[r for r in rs if number(r,'Beds')==b]
  if idx%2==0:tr=etree.SubElement(lt,'tr')
  else:tr.append(deepcopy(gap))
  card=deepcopy(base);single=len(beds)==1 or (idx==len(beds)-1 and idx%2==0);card.set('width','100%' if single else '256');card.set('style',ff+('width:100%;' if single else 'width:256px;')+'vertical-align:top;padding:'+('12px 0 0;' if idx>=2 else '0;'))
  if single:card.set('colspan','3')
  card.xpath('.//h3')[0].text=f'{fmt(b)}-bedroom homes';ps=card.xpath('.//p');clear(ps[0]);etree.SubElement(ps[0],'strong',style=ff).text=rangeof(group,'Baths')+' bathrooms';clear(ps[1]);etree.SubElement(ps[1],'strong',style=ff).text='Parking:';ps[1][0].tail=' '+parking(group);desc='Available '+fmt(b)+'-bedroom plans with '+rangeof(group,'Baths')+' bathrooms.'
  if id.startswith('39927390002517890'):desc='An ensuite, a separate family bathroom and private outdoor space.'
  if investor:desc='Open-plan living and private outdoor space. Review the plan for the exact home.'
  clear(ps[2],desc);tr.append(card);cards.append({'beds':b,'bathrooms':rangeof(group,'Baths'),'parking':parking(group),'description':desc})
 # Preserve the existing approved editorial paragraphs, adapting sold layouts only.
 psold=[text(x) for x in old.xpath('//p')];start=next(i for i,x in enumerate(psold) if x.startswith('Thanks'))
 editorial=[text(x) for x in old.xpath('//td[contains(@class,"editorial-col")]/p')]
 if id=='3992739000251789033':editorial=['The open-plan living area is downstairs and connects outside.']
 if investor:editorial=['It’s worth reviewing the room layout and outdoor space for the exact home you’re considering.','Tell me your preferred layout and I can help you compare it with another Hamilton new build on the same basis.']
 if generic:editorial=['If you share your preferred size, budget and timing, I can help you put together a shortlist.']
 feature=rows[4].xpath('./td/p')[0];first,*rest=re.split(r'(?<=[.!?]) +',editorial[0],maxsplit=1);clear(feature,first);extra=' '.join(rest+editorial[1:])
 if extra:
  copy=deepcopy(rows[2].xpath('.//p')[1]);clear(copy,extra);copy.set('style',copy.get('style').replace('margin:0;','margin:12px 0 0;'));rows[2].xpath('./td')[0].append(copy)
 completion=html.parse(str(RUN/'listings'/f'{p["url"].rsplit("/",1)[-1]}.html')).xpath('(//*[@fs-list-field="completion"])[1]/text()')
 cp=rows[4].xpath('./td/p')[1]
 if generic or not completion:cp.getparent().remove(cp)
 else:
  clear(cp);etree.SubElement(cp,'strong',style=ff).text='Estimated completion: '+completion[0].rstrip('.')+'.';cp[-1].tail=' Check the listing for current layouts and individual pricing.'
 primary_url='https://www.thepropertyfactory.co.nz/properties/christchurch' if generic else p['url'];rows[4].xpath('.//a')[0].set('href',tracked(primary_url,'property-cta'))
 panelps=rows[5].xpath('.//p');panelh=rows[5].xpath('.//h2')[0];button=rows[5].xpath('.//a')[0]
 if investor:
  panelps[0].text='Investment details';panelh.text='Get the investment figures';panelps[1].text='Ask for the current rental appraisal and investment numbers';clear(button,'Request the investment figures');button.set('href',tracked(p['url'],'investor-cta'));clear(rows[6].xpath('.//p')[0],'Already have an investment budget or lending approval? Just reply with your budget and investment goals and I’ll help you compare the homes.')
 else:button.set('href',tracked('https://www.thepropertyfactory.co.nz/calculator','quiz-cta',fragment='#quiz'))
 ctd=rows[7].xpath('./td')[0];ctd.xpath('./h2')[0].text='More homes to compare in '+city;paragraphs=ctd.xpath('./p');clear(paragraphs[0],f'These three are a starting point. We have more new-build options around {city}, and I can put together a shortlist around your preferred area, home size and budget.')
 cm=[]
 for table,c in zip(ctd.xpath('./table'),comps):
  s=c['url'].rsplit('/',1)[-1];cname,csub,_=c['title'].rsplit(', ',2);placement='compare-'+s.split('-')[1] if re.match(r'^\d+-[a-z]',s) else 'compare-'+s.split('-')[0]
  if s.startswith('2-138'):placement='compare-fitzgerald'
  if s.startswith('328-330'):placement='compare-armagh'
  if s.startswith('300-310'):placement='compare-manchester'
  if s.startswith('27-29'):placement='compare-kilmarnock'
  if s.startswith('46-48'):placement='compare-rosebery'
  anchors=table.xpath('.//a');anchors[0].set('href',tracked(c['url'],placement+'-image',s));anchors[1].set('href',tracked(c['url'],placement,s));clear(anchors[1]);leading,last=cname.rsplit(' ',1);anchors[1].text=leading+' ';etree.SubElement(anchors[1],'span',style=ff+'white-space:nowrap;').text=last+'\u00a0→'
  image=table.xpath('.//img')[0];image.set('src',photos[s]);image.set('alt',c['title']+'.');image.attrib.pop('height',None)
  cps=table.xpath('.//td[contains(@class,"compare-copy")]/p');clear(cps[0],csub);clear(cps[1],price(c));ar=available(c);spec=rangeof(ar,'Beds')+' beds · '+rangeof(ar,'Baths')+' baths';park=parking(ar);clear(cps[2],spec);etree.SubElement(cps[2],'br').tail=park
  cm.append({'slug':s,'url':c['url'],'city':city,'suburb':csub,'photo':photos[s],'price':price(c),'specs':spec+' · '+park,'image_placement':placement+'-image','text_placement':placement,'price_xpath':f'//a[contains(@href,"utm_content={placement}&")]/following-sibling::p[2]'})
 browse=ctd.xpath('./a')[0];browse.set('href',tracked('https://www.thepropertyfactory.co.nz/properties/'+city.lower(),'browse-'+city.lower()));clear(browse,'Explore more '+city+' homes →')
 if investor:clear(rows[8].xpath('.//p')[0],'Tell me your preferred layout and I can help you compare it with another Hamilton new build on the same basis. Just hit reply with your budget, area and investment goals.')
 clear(rows[9].xpath('./td/p')[1],f'You received this because you enquired about {name} with The Property Factory.')
 for image in tree.xpath('//img[@alt]'):image.set('alt',image.get('alt').translate(str.maketrans({'–':'-','—':'-','’':"'",'/':' '})))
 output=html.tostring(tree,encoding='unicode',method='html',doctype='<!doctype html>')
 for a,b in {'${Contacts.First Name}':'${!Contacts.First_Name}','${Contacts.Contact Id}':'${!Contacts.id}','${userSignature}':'${!userSignature}','${Unsubscribe.Default}':'${!Unsubscribe.Default}'}.items():output=output.replace(a,b)
 assert 'vardon' not in output.lower() and all(t in output for t in ['${!Contacts.First_Name}','${!Contacts.id}','${!userSignature}','${!Unsubscribe.Default}'])
 (OUT/f'{id}.html').write_text(output)
 manifest.append({'id':id,'name':before['name'],'subject':before['subject'],'folder':before['folder'],'category':before['category'],'audience':'investor' if investor else 'neutral','primary_url':None if generic else p['url'],'primary_cta_url':primary_url,'primary_slug':prop,'city':city,'header_price':low,'header_price_xpath':'//h1/following-sibling::p[1]/span','layouts':cards,'hero':photos[p['url'].rsplit('/',1)[-1]],'intro_before':approved,'intro_after':intro,'comparisons':cm,'campaign':campaign,'generic_price_scope':'minimum across the three featured active Spreydon developments' if generic else None,'saved':False})
(RUN/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'prepared':len(manifest),'neutrals':sum(x['audience']=='neutral' for x in manifest),'investor_pilot':sum(x['audience']=='investor' for x in manifest)}))
