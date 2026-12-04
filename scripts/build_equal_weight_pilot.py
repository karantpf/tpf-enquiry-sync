"""Prepare Auckland-only equal-prominence generic pilot. No Zoho writes."""
from pathlib import Path
from lxml import html,etree
from copy import deepcopy
from urllib.parse import urlsplit,parse_qs,urlencode,quote
import json,re
ROOT=Path(__file__).resolve().parents[1];RUN=ROOT/'runs/generic-equal-weight-pilot';ID='3992739000252046032';ff='font-family:Arial,Helvetica,sans-serif!important;'
before=json.loads((ROOT/'snapshots/generic-equal-weight-pilot'/f'{ID}-before.json').read_text());tree=html.document_fromstring(before.get('mail_content') or before['content']);shell=tree.xpath('//table[@class="email-shell"]')[0];parent=shell.xpath('./tbody')[0] if shell.xpath('./tbody') else shell;old=list(parent);assert len(old)==10
m=next(x for x in json.loads((ROOT/'design-manifests.json').read_text())['templates'] if x['id']==ID);live=json.loads((RUN/'live.json').read_text());by={p['url']:p for p in live}
def clear(n,s=''):
 for c in list(n):n.remove(c)
 n.text=s;return n
def money(x):return '$'+f'{int(x):,}'
def number(row,key):return float(re.search(r'\d+(?:\.\d+)?',str(row[key]))[0])
def ran(rows,key):
 a=[number(r,key) for r in rows];return f'{min(a):g}'+('–'+f'{max(a):g}' if min(a)!=max(a) else '')
def park(rows):
 mapping={'0 Carpark':'no dedicated park','1 Carpark':'1 off-street car park','1 Garage':'1 garage','0 Car':'no dedicated park','1 Car':'1 off-street car park','1 Gar':'1 garage'};return ' / '.join(dict.fromkeys(mapping[x['Car Park']] for x in rows))
urlparams=parse_qs(urlsplit(tree.xpath('//a[contains(@href,"header-logo")]/@href')[0]).query);params={k:v[0] for k,v in urlparams.items()}
def link(url,placement,slug):
 q=dict(params);q.update(utm_content=placement,pf_prop=slug);return url+'?'+urlencode(q,quote_via=quote,safe='${}!.')
header=deepcopy(old[0]);intro=deepcopy(old[2]);greeting=intro.xpath('.//p')[0];clear(intro.xpath('.//p')[1],'Thanks for enquiring about ');p=intro.xpath('.//p')[1];etree.SubElement(p,'strong',style=ff).text='Auckland new builds';p[0].tail='. Compare the areas, prices, layouts and parking below, then tell me which homes you’d like to explore.'
for p in intro.xpath('./td/p')[2:]:p.getparent().remove(p)
# Four identical table cards in a two-column desktop grid, stacking in the approved mobile classes.
gridrow=etree.Element('tr');outer=etree.SubElement(gridrow,'td',{'class':'pad','bgcolor':'#ffffff','style':ff+'padding:24px 24px 0;background-color:#ffffff;'});h=etree.SubElement(outer,'h2',{'class':'h2','style':ff+'margin:0 0 16px;font-size:21px;line-height:29px;color:#0e2240;font-weight:700;'});h.text='Four Auckland options'
grid=etree.SubElement(outer,'table',{'role':'presentation','width':'100%','border':'0','cellpadding':'0','cellspacing':'0','style':ff+'width:100%;table-layout:fixed;'})
pricevalues=[];cards=[]
for idx,c in enumerate(m['comparisons']):
 p=by[c['url']];rows=[r for r in p['stock_rows'] if r.get('Status')=='Available'];assert rows and p['status']=='active';prices=[r['Price'] for r in rows];price=money(min(prices))+('–'+money(max(prices)) if min(prices)!=max(prices) else '');pricevalues+=prices
 if idx%2==0:tr=etree.SubElement(grid,'tr')
 else:etree.SubElement(tr,'td',{'class':'layout-gap','width':'16','style':ff+'width:16px;font-size:0;line-height:0;'}).text='\u00a0'
 col=etree.SubElement(tr,'td',{'class':'layout-col','width':'256','valign':'top','style':ff+'width:256px;vertical-align:top;padding:0 0 20px;'})
 card=etree.SubElement(col,'table',{'class':'property-card','role':'presentation','width':'100%','border':'0','cellpadding':'0','cellspacing':'0','style':ff+'width:100%;table-layout:fixed;border:1px solid #dfe6ef;border-radius:12px;border-collapse:separate;background-color:#ffffff;'})
 def cell(height,style):return etree.SubElement(etree.SubElement(card,'tr'),'td',{'height':str(height),'valign':'top','style':ff+style})
 photo=cell(180,'height:180px;text-align:center;vertical-align:middle;background-color:#f2f5f9;border-radius:11px 11px 0 0;padding:0;');photo.set('valign','middle');a=etree.SubElement(photo,'a',href=link(c['url'],c['image_placement'],c['slug']),target='_blank',style=ff+'display:block;text-decoration:none;');etree.SubElement(a,'img',{'class':'home-photo','src':c['photo'],'width':'256','alt':p['title'].translate(str.maketrans({'–':'-','’':"'",'/':' '}))+'.','style':ff+'display:block;width:256px;max-width:100%;height:auto;border:0;margin:0 auto;color:#0e2240;'})
 name=p['title'].rsplit(', ',2)[0];details=cell(96,'height:96px;padding:16px 16px 0;vertical-align:top;');details.set('class','home-name');a=etree.SubElement(details,'a',href=link(c['url'],c['text_placement'],c['slug']),target='_blank',style=ff+'display:block;font-size:18px;line-height:25px;font-weight:700;color:#1c5fbf;text-decoration:underline;');a.text=name
 etree.SubElement(details,'p',style=ff+'margin:6px 0 0;font-size:14px;line-height:21px;color:#5a6b87;').text=c['area']
 pricecell=cell(34,'height:34px;padding:8px 16px 0;vertical-align:top;');etree.SubElement(pricecell,'p',{'class':'home-price','style':ff+'margin:0;font-size:18px;line-height:26px;font-weight:700;color:#0e2240;'}).text=price
 spec=cell(72,'height:72px;padding:8px 16px 0;vertical-align:top;');specs=ran(rows,'Beds')+' beds · '+ran(rows,'Baths')+' baths';spec.set('class','home-spec');sp=etree.SubElement(spec,'p',style=ff+'margin:0;font-size:14px;line-height:22px;color:#33476f;');sp.text=specs;etree.SubElement(sp,'br').tail=park(rows)
 cta=cell(64,'height:64px;padding:12px 16px 16px;vertical-align:top;');bt=etree.SubElement(cta,'table',{'role':'presentation','width':'100%','border':'0','cellpadding':'0','cellspacing':'0','style':ff+'width:100%;'});btd=etree.SubElement(etree.SubElement(bt,'tr'),'td',{'align':'center','bgcolor':'#0e2240','style':ff+'background-color:#0e2240;border-radius:8px;'});etree.SubElement(btd,'a',{'class':'button home-button','href':link(c['url'],c['text_placement']+'-cta',c['slug']),'target':'_blank','style':ff+'display:block;padding:12px 8px;background-color:#0e2240;border:1px solid #0e2240;border-radius:8px;color:#ffffff;font-size:15px;line-height:22px;font-weight:700;text-align:center;text-decoration:none;'}).text='View home & availability'
 cards.append({**c,'price':price,'specs':specs+' · '+park(rows),'stock_rows':rows,'button_placement':c['text_placement']+'-cta','price_xpath':'//table[contains(@class,"property-card")][.//a[contains(@href,"utm_content='+c['text_placement']+'&")]]//p[@class="home-price"]'})
browse=deepcopy(old[7].xpath('./td/a')[0]);browse.set('style',ff+'display:inline-block;padding:0 0 24px;color:#1c5fbf;font-size:15px;line-height:23px;font-weight:700;text-decoration:underline;');outer.append(browse)
# Put the properties first; retain the approved quiz, reply prompt, signature and navy footer.
for row in list(parent):parent.remove(row)
for row in [header,intro,gridrow,deepcopy(old[5]),deepcopy(old[6]),deepcopy(old[8]),deepcopy(old[9])]:parent.append(row)
header.xpath('.//h1/following-sibling::p[1]/span')[0].text=money(min(pricevalues))
pre=tree.xpath('//body/div')
if pre:pre[0].text='Four Auckland developments, each with photos, available-home prices, layouts and parking to compare.'
tree.xpath('//style')[0].text=(tree.xpath('//style')[0].text or '')+'@media only screen and (max-width:620px){.home-name,.home-spec{height:auto!important;}.home-name{padding-bottom:8px!important;}}'
content=html.tostring(tree,encoding='unicode',method='html',doctype='<!doctype html>');assert 'pictured above' not in content;assert content.count('class="property-card"')==4;assert content.count('View home &amp; availability')==4;assert all(x in content for x in ['${!Contacts.First_Name}','${!Contacts.id}','${!userSignature}','${!Unsubscribe.Default}']);(RUN/'prepared.html').write_text(content)
(RUN/'manifest.json').write_text(json.dumps({'id':ID,'name':before['name'],'subject':before['subject'],'status':'design pilot awaiting Karan review','design':'four equal property cards, two columns desktop, stacked mobile; no single-property hero or combined layout section; properties before quiz','cards':cards,'header_price':min(pricevalues),'header_price_xpath':'//h1/following-sibling::p[1]/span','sync_enabled':False,'other_templates_changed':0,'source':'current exact live listings / Available stock rows','native_tokens':'unchanged'},indent=2,ensure_ascii=False)+'\n');print(json.dumps({'prepared':str(RUN/'prepared.html'),'cards':4,'header_price':min(pricevalues)}))
