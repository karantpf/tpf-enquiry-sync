from pathlib import Path
from lxml import html,etree
from urllib.parse import urlencode,quote,urlsplit
from copy import deepcopy
import json,re
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent
live={p['url']:p for p in json.loads((R/'live.json').read_text())};url='https://www.thepropertyfactory.co.nz/property/vines-estate-swanson-auckland';p=live[url];assert p['status']=='active' and not p.get('stock_error');assert p['headline_price']=={'low':625000,'high':895000}
page=html.fromstring((R/'listings/vines-estate-swanson-auckland.html').read_text());hero=page.xpath('//meta[@property="og:image"]/@content')[0];assert hero.endswith('.jpg')
description=' '.join(page.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," w-richtext ")]')[0].text_content().split());assert 'Bosch' in description and 'completed' in description.lower()
stock=[r for r in p['stock_rows'] if str(r.get('Status','')).lower() not in ['','sold']]
groups=[{'beds':2,'baths':'1.5','parking':1,'area':'79–88','copy':'79–88m² of internal floor area, depending on the home.'},{'beds':4,'baths':'2.5','parking':2,'area':'134–135','copy':'134–135m² of internal floor area, depending on the home.'}]
for g in groups:
 rows=[x for x in stock if x['Beds']==str(g['beds'])+' BR' and x.get('Status')=='Available'];assert rows and {x['Baths'] for x in rows}=={g['baths']+' BA'} and {x['Car Park'] for x in rows}=={str(g['parking'])+' Car'}
known=next(x for x in stock if x.get('Price')==625000);assert known['Beds']=='2 BR' and known['Baths']=='1.5 BA'
old=json.loads((ROOT/'price-cache/3992739000252983010.json').read_text());base=old.get('mail_content') or old['content']
source_man=next(m for m in json.loads((ROOT/'design-manifests.json').read_text())['templates'] if m['id']=='3992739000252046032');photos={c['url']:c['photo'] for c in source_man.get('cards',source_man.get('comparisons',[]))}
compare_urls=['https://www.thepropertyfactory.co.nz/property/114-coronation-road-mangere-bridge-auckland','https://www.thepropertyfactory.co.nz/property/2-william-avenue-cole-place-manurewa-auckland','https://www.thepropertyfactory.co.nz/property/82-beach-haven-road-beach-haven-auckland']
ff='font-family:Arial,Helvetica,sans-serif!important;'
def clear(n,s=''):
 for c in list(n):n.remove(c)
 n.text=s
 return n
def money(n):return '$'+format(n,',')
def spanvals(rows,key):
 nums=sorted(set(float(re.search(r'\d+(?:\.\d+)?',str(x[key]))[0]) for x in rows));return f'{nums[0]:g}'+('–'+f'{nums[-1]:g}' if len(nums)>1 else '')
copy={
 'owner':{'subject':'Vines Estate, Auckland — Brochure & Availability.','preheader':'Completed two- and four-bedroom homes in Swanson, with allocated parking and a choice of layouts.','intro':' Choose from completed two- and four-bedroom homes in Swanson, with allocated parking and a choice of layouts. Here are the plans and property details to help you compare your first home or next move.','reply':'Reply with your budget, preferred home size and must-haves, or ask me for the plans and current home pricing at Vines Estate. I’ll help you narrow down the options.'},
 'investor':{'subject':'Vines Estate, Auckland | Investment Inquiry.','preheader':'Explore completed Swanson homes, published layouts and current home pricing at Vines Estate.','intro':' Here are the plans and current property details for these completed two- and four-bedroom homes in Swanson. I can also help you request the rental appraisal and investment figures for the home you are considering.','reply':'Reply with your budget, preferred home size or the Vines Estate home you are considering. I can help you request the rental appraisal and work through the property information.'}}
manifest=[]
for audience,c in copy.items():
 t=html.fromstring(base);campaign='vines-estate-swanson-auckland-'+audience+'-enquiry';slug=url.rsplit('/',1)[-1]
 def tracked(target,placement,prop=slug,fragment=''):
  query={'utm_source':'zoho','utm_medium':'email','utm_campaign':campaign,'utm_content':placement,'pf_prop':prop,'pf_cid':'$'+'{!Contacts.id}'}
  return target+'?'+urlencode(query,quote_via=quote,safe='$'+'{}!.')+fragment
 for node in t.iter():
  if node.text:node.text=node.text.replace('54 Rutherford Street','Vines Estate')
  if node.tail:node.tail=node.tail.replace('54 Rutherford Street','Vines Estate')
 for n in t.xpath('//title'):clear(n,c['subject'])
 clear(t.xpath('//div[contains(@style,"display:none") or contains(@style,"display: none")]')[0],c['preheader'])
 h1=t.xpath('//h1')[0];clear(h1,'Vines Estate');local=h1.xpath('following-sibling::p[1]')[0];clear(local,'Swanson, Auckland · From ');etree.SubElement(local,'span').text='$625,000'
 if audience=='investor':
  eye=etree.Element('p',style=ff+'margin:16px 0 8px;font-size:13px;line-height:20px;font-weight:700;color:#afd4ff;');eye.text='For investors';h1.addprevious(eye)
 logo=t.xpath('//a[contains(@href,"utm_content=header-logo")]')[0];logo.set('href',tracked('https://www.thepropertyfactory.co.nz/','header-logo'))
 hero_a=t.xpath('//a[contains(@href,"utm_content=hero-image")]')[0];hero_a.set('href',tracked(url,'hero-image'));im=hero_a.xpath('./img')[0];im.set('src',hero);im.set('alt','Completed homes at Vines Estate in Swanson, Auckland.')
 intro=t.xpath('//p[strong[contains(text(),"Vines Estate")]]')[0];clear(intro,'Thanks for your enquiry about ');s=etree.SubElement(intro,'strong',style=ff);s.text='Vines Estate.';s.tail=c['intro']
 for a in t.xpath('//a[contains(@href,"utm_content=property-cta") or contains(@href,"utm_content=property-view")]'):a.set('href',tracked(url,'property-cta' if 'Info Pack' in a.text_content() else 'property-view'))
 # The secondary listing CTA may use a different inherited placement.
 for a in t.xpath('//a'):
  if a.text_content().strip().startswith('View listing'):a.set('href',tracked(url,'property-view'))
 cards=t.xpath('//td[contains(@class,"layout-col")]');assert len(cards)==2
 for card,g in zip(cards,groups):
  clear(card.xpath('.//h3')[0],str(g['beds'])+'-bedroom homes');ps=card.xpath('.//p');assert len(ps)==3;clear(ps[0],g['baths']+' bathrooms');clear(ps[1],str(g['parking'])+' allocated car park'+('s' if g['parking']!=1 else ''));clear(ps[2],g['copy'])
 feature=t.xpath('//p[contains(text(),"Fisher") or contains(text(),"timber batten")]')[0];clear(feature,'Completed homes with Bosch appliances, double glazing and a remote-controlled heat pump, close to Swanson Train Station and local amenities.')
 for n in t.xpath('//p[strong[contains(text(),"Estimated completion")]]'):n.getparent().remove(n)
 qh=t.xpath('//h2[contains(text(),"Could this fit your budget?")]')[0];panel=qh.getparent();qs=panel.xpath('./p');qb=panel.xpath('.//a')[0];grey=t.xpath('//p[contains(text(),"Already completed the quiz")]')[0]
 if audience=='investor':
  clear(qs[0],'Investment details');clear(qh,'Get the investment figures');clear(qs[1],'Ask for the current rental appraisal and investment numbers.');clear(qb,'Request the investment figures');qb.set('href',tracked(url,'investor-cta'));clear(grey,'Already have an investment budget or lending approval? Just reply with your budget and the type of home you are considering, and I’ll help you compare the options.')
 else:qb.set('href',tracked('https://www.thepropertyfactory.co.nz/calculator','quiz-cta',fragment='#quiz'))
 chead=t.xpath('//h2[contains(text(),"More homes to compare")]')[0];clear(chead,'More homes to compare in Auckland');ctd=chead.getparent();cp=ctd.xpath('./p')[0];clear(cp,'These three are a starting point. I can put together an Auckland shortlist around your budget, preferred area and home size.')
 comparisons=[]
 for table,u in zip(t.xpath('//table[contains(@class,"compare-stack")]'),compare_urls):
  source=live[u];assert source['status']=='active' and not source.get('stock_error');name,suburb,city=source['title'].rsplit(', ',2);assert city=='Auckland';cs=u.rsplit('/',1)[-1];placement='compare-'+cs;aa=table.xpath('.//a');aa[0].set('href',tracked(u,placement+'-image',cs));aa[1].set('href',tracked(u,placement,cs));clear(aa[1],name+' →');im=table.xpath('.//img')[0];im.set('src',photos[u]);im.set('alt',source['title']+'.');ps=table.xpath('.//td[contains(@class,"compare-copy")]/p');assert len(ps)==3;clear(ps[0],suburb);hp=source['headline_price'];price=money(hp['low'])+('–'+money(hp['high']) if hp.get('high') and hp['high']>hp['low'] else '');clear(ps[1],price);rs=[x for x in source['stock_rows'] if str(x.get('Status','')).lower() not in ['','sold']];parks={str(x.get('Car Park')) for x in rs};park='1 car park' if parks in [{'1 Car'},{'1 Carpark'}] else 'Parking varies by home';spec=spanvals(rs,'Beds')+' beds · '+spanvals(rs,'Baths')+' baths · '+park;clear(ps[2],spec);comparisons.append({'url':u,'slug':cs,'city':'Auckland','suburb':suburb,'photo':photos[u],'photo_evidence':'Existing approved Auckland generic exact-property JPEG copy; current live listing image identity retained','price':price,'specs':spec,'image_placement':placement+'-image','text_placement':placement,'price_xpath':'//a[contains(@href,"utm_content='+placement+'&")]/following-sibling::p[2]'})
 browse=t.xpath('//a[contains(text(),"Explore more Hamilton")]')[0];clear(browse,'Explore more Auckland homes →');browse.set('href',tracked('https://www.thepropertyfactory.co.nz/properties/auckland','city-browse'))
 end=t.xpath('//h2[contains(text(),"Tell me what would suit you.")]')[0]
 if audience=='investor':clear(end,'Want to talk through the details?')
 reply=end.xpath('following-sibling::p[1]')[0];clear(reply,c['reply'])
 result='<!DOCTYPE html>\n'+html.tostring(t,encoding='unicode',method='html');result=result.encode('ascii','xmlcharrefreplace').decode()
 assert all('$'+'{'+x+'}' in result for x in ['!Contacts.First_Name','!Contacts.id','!userSignature','!Unsubscribe.Default'])
 plain=t.text_content();assert not any(w in plain for w in ['Rutherford','Hamilton','Chartwell','Q4 2027','Fisher & Paykel'])
 assert 'Investment Pick' not in plain and 'Weekly cash flow' not in plain
 if audience=='investor':assert 'Could this fit your budget?' not in plain and 'Request the investment figures' in plain
 path=R/(audience+'-prepared.html');path.write_text(result)
 item={'key':audience,'name':'Enquiry - Vines Estate - '+('Investor' if audience=='investor' else 'FHB and Owner-Occupier'),'subject':c['subject'],'preheader':c['preheader'],'primary_url':url,'primary_slug':slug,'primary_cta_url':url,'audience':'investor' if audience=='investor' else 'owner/FHB','campaign':campaign,'header_price':625000,'header_price_xpath':'//h1/following-sibling::p[1]/span','hero':hero,'layouts':groups,'comparisons':comparisons,'prepared_html':str(path.relative_to(ROOT)),'financial_figures_published':False,'classification':'current-properties; not labelled Investment Pick'};manifest.append(item)
(R/'copy.json').write_text(json.dumps(copy,indent=2)+'\n');(R/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
review={'source_url':url,'source_checked_at':p['checked_at'],'buyer_brief':{'scope':'Completed two- and four-bedroom layouts from live primary copy and Available stock; header from published development minimum paired with 2bed1.5bath priced home','featured_priced_home':known,'owner_hook':'Completed homes and a choice of home size in Swanson','investor_hook':'Completed homes and exact plans/prices; request appraisal/figures, no speculative returns','completion':'Completed','classification':'Current Properties, not Investment Picks'},'claim_ledger':[{'claim':'From $625,000','evidence':p['headline_price'],'unit_evidence':known},{'claim':'2beds/1.5baths/1carpark/79–88m2;4beds/2.5baths/2carparks/134–135m2','evidence':stock},{'claim':'Completed;Bosch appliances;double glazing;remote-controlled heatpump;nearSwansonTrainStation','evidence':description}],'not_guessed':{'individual_unit_prices_missing':len([x for x in stock if not x.get('Price')]),'handling':'Only development From price and the verified625k2-bedroom entry are relied on; no guessed individual4-bedroom price or upper-price allocation','rent_yield_cashflow':'Not published in primary investment overview; omitted, investor requests figures','3bedrows':'Under Contract, not described as Available; no unpriced3-bedroom offer promoted'},'copy_review':'Audience-specific enquiry introductions;primaryCTAafterintro;2/4layoutchoices;no urgency, return guarantees, garage substitution or unsupported dates'}
(R/'fact-and-copy-review.json').write_text(json.dumps(review,indent=2)+'\n');print(json.dumps({'prepared':2,'primary_price':625000,'layouts':2,'individual_prices_not_published_for':review['not_guessed']['individual_unit_prices_missing'],'no_invented_investment_metrics':True}))

