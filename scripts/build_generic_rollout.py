"""Apply the approved Auckland equal-card structure to the other two generics. No remote writes."""
from pathlib import Path
from lxml import html,etree
from copy import deepcopy
from urllib.parse import urlsplit,parse_qs,urlencode,quote
import json,re
ROOT=Path(__file__).resolve().parents[1];RUN=ROOT/'runs/generic-approved-rollout';ff='font-family:Arial,Helvetica,sans-serif!important;';source=(ROOT/'runs/generic-equal-weight-pilot/saved.html').read_text();live={p['url']:p for p in json.loads((RUN/'live.json').read_text())};manifests=json.loads((ROOT/'design-manifests.json').read_text())['templates'];results=[]
def clear(n,s=''):
 for c in list(n):n.remove(c)
 n.text=s;return n
def money(v):return '$'+f'{int(v):,}'
def num(r,k):return float(re.search(r'\d+(?:\.\d+)?',str(r[k]))[0])
def ran(rows,k):
 vals=[num(r,k) for r in rows];return f'{min(vals):g}'+('–'+f'{max(vals):g}' if min(vals)!=max(vals) else '')
def park(rows):
 names={'Double Garage + 1 Carpark':'2 garages + 1 car park','1 Garage + 1 Carpark':'1 garage + 1 car park','Double Garage':'2 garages','Single Garage':'1 garage','0 Car':'no dedicated park','0 Carpark':'no dedicated park','1 Car':'1 off-street car park','1 Carpark':'1 off-street car park','1 GAR':'1 garage','2 GAR':'2 garages','1 Gar':'1 garage','1 Garage':'1 garage','1 Gar + Carpark':'1 garage + car park','2 Gar + Carpark':'2 garages + car park'};return ' / '.join(dict.fromkeys(names[r['Car Park']] for r in rows))
for id in ['3992739000251792041','3992739000252019012']:
 m=next(x for x in manifests if x['id']==id);before=json.loads((ROOT/'snapshots/generic-approved-rollout'/f'{id}-before.json').read_text());old=html.fromstring(before.get('mail_content') or before['content']);tree=html.document_fromstring(source);shell=tree.xpath('//table[@class="email-shell"]')[0];parent=shell.xpath('./tbody')[0] if shell.xpath('./tbody') else shell;rows=list(parent);assert len(rows)==7
 params={k:v[0] for k,v in parse_qs(urlsplit(next(x for x in old.xpath('//a/@href') if 'header-logo' in x)).query).items()};generic_slug=params['pf_prop']
 def tracked(url,placement,slug=generic_slug):
  q=dict(params);q.update(utm_content=placement,pf_prop=slug);u=urlsplit(url);return u._replace(query=urlencode(q,quote_via=quote,safe='${}!.')).geturl()
 header=rows[0];oldheader=old.xpath('//table[@class="email-shell"]//h1')[0];header.xpath('.//h1')[0].text=oldheader.text_content();header.xpath('.//a')[0].set('href',tracked('https://www.thepropertyfactory.co.nz/','header-logo'))
 hp=header.xpath('.//h1/following-sibling::p[1]')[0];area='Spreydon, Christchurch' if id.endswith('1792041') else 'Rolleston, Canterbury';clear(hp,area+' · From\u00a0');price_span=etree.SubElement(hp,'span',style=ff)
 intro=rows[1].xpath('.//p')[1];clear(intro,'Thanks for enquiring about ');etree.SubElement(intro,'strong',style=ff).text='Spreydon new builds' if id.endswith('1792041') else 'Rolleston house and land packages';intro[0].tail='. Compare the three options below, then tell me which homes you’d like to explore.' if id.endswith('1792041') else '. Compare the two Arbor Green packages below, alongside Coe Street in Halswell as a Christchurch alternative.'
 gridtd=rows[2].xpath('./td')[0];gridtd.xpath('./h2')[0].text='Three Spreydon options' if id.endswith('1792041') else 'Rolleston packages and a Halswell alternative';grid=gridtd.xpath('./table')[0];colbase=deepcopy(grid.xpath('./tr/td[contains(@class,"layout-col")]|./tbody/tr/td[contains(@class,"layout-col")]')[0]);clear(grid);cards=[];header_prices=[]
 for idx,c in enumerate(m['comparisons']):
  p=live[c['url']];ar=[r for r in p['stock_rows'] if r.get('Status')=='Available'];assert p['status']=='active' and ar;prices=[r['Price'] for r in ar];price=money(min(prices))+('–'+money(max(prices)) if min(prices)!=max(prices) else '')
  if id.endswith('1792041') or c['slug'].startswith('lot-'):header_prices+=prices
  if idx%2==0:tr=etree.SubElement(grid,'tr')
  else:etree.SubElement(tr,'td',{'class':'layout-gap','width':'16','style':ff+'width:16px;font-size:0;line-height:0;'}).text='\u00a0'
  col=deepcopy(colbase);card=col.xpath('.//table[contains(@class,"property-card")]')[0];anchors=card.xpath('.//a');assert len(anchors)==3
  anchors[0].set('href',tracked(c['url'],c['image_placement'],c['slug']));anchors[1].set('href',tracked(c['url'],c['text_placement'],c['slug']));anchors[2].set('href',tracked(c['url'],c['text_placement']+'-cta',c['slug']))
  image=card.xpath('.//img')[0];image.set('src',c['photo']);image.set('alt',p['title'].replace('–','-').replace('/',' ')+'.');name=p['title'].rsplit(', ',1)[0] if c['slug'].startswith('lot-') else p['title'].rsplit(', ',2)[0];clear(anchors[1],name);clear(card.xpath('.//td[@class="home-name"]/p')[0],c.get('area') or c.get('suburb'));clear(card.xpath('.//p[@class="home-price"]')[0],price);sp=clear(card.xpath('.//td[@class="home-spec"]/p')[0],ran(ar,'Beds')+' beds · '+ran(ar,'Baths')+' baths');etree.SubElement(sp,'br').tail=park(ar);tr.append(col)
  cards.append({**c,'price':price,'stock_rows':ar,'specs':ran(ar,'Beds')+' beds · '+ran(ar,'Baths')+' baths · '+park(ar),'button_placement':c['text_placement']+'-cta','price_xpath':'//table[contains(@class,"property-card")][.//a[contains(@href,"utm_content='+c['text_placement']+'&")]]//p[@class="home-price"]'})
 if len(cards)%2:etree.SubElement(tr,'td',{'class':'layout-gap','width':'16','style':ff+'width:16px;'});etree.SubElement(tr,'td',{'class':'empty-col','width':'256','style':ff+'width:256px;'})
 price_span.text=money(min(header_prices));browse=gridtd.xpath('./a')[0];city='christchurch';browse.set('href',tracked('https://www.thepropertyfactory.co.nz/properties/'+city,'browse-'+city));clear(browse,'Explore more Christchurch homes →');quiz=rows[3].xpath('.//a')[0];quiz.set('href',tracked('https://www.thepropertyfactory.co.nz/calculator','quiz-cta')+'#quiz')
 # Preserve exact footer reason and all original template metadata.
 footer=rows[-1].xpath('./td/p')[1];originalfooter=old.xpath('//table[@class="email-shell"]//p[contains(text(),"You received this because")]')[0];clear(footer,originalfooter.text_content());pre=tree.xpath('//body/div');
 if pre:pre[0].text='Compare three new-build options, with current available-home prices, layouts and parking.'
 tree.xpath('//style')[0].text=(tree.xpath('//style')[0].text or '')+'@media only screen and (max-width:620px){.empty-col{display:none!important;}}'
 content=html.tostring(tree,encoding='unicode',method='html',doctype='<!doctype html>');assert 'Auckland' not in content and 'Vardon' not in content;assert all(t in content for t in ['${!Contacts.First_Name}','${!Contacts.id}','${!userSignature}','${!Unsubscribe.Default}']);(RUN/f'{id}-prepared.html').write_text(content);results.append({'id':id,'name':before['name'],'subject':before['subject'],'cards':cards,'header_price':min(header_prices),'saved':False,'design':'approved equal-weight property cards','sync_enabled':False if id.endswith('2019012') else True})
(RUN/'manifest.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n');print(json.dumps([{'id':x['id'],'cards':len(x['cards']),'header':x['header_price']} for x in results]))
