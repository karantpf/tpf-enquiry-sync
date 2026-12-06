from pathlib import Path
from lxml import html,etree
from copy import deepcopy
import json,shutil
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent
shutil.copy2(ROOT/'deliverables/investment-picks/raymond-preview.html',R/'3992739000241225035-prepared.html')
text=(R/'3992739000241225035-prepared.html').read_text().replace('43-raymond-street-fairview-downs-hamilton','54-rutherford-street-chedworth-hamilton').replace('raymond-meta-investor-enquiry','rutherford-meta-investor-enquiry').replace('43 Raymond Street','54 Rutherford Street').replace('Fairview Downs','Chedworth').replace('Raymond Street compares','Rutherford Street compares')
t=html.fromstring(text);t.xpath('//title')[0].text='54 Rutherford Street — your investment details';t.xpath('//div[@aria-hidden="true"]')[0].text='A Hamilton Investment Pick from $599,000, with two bathroom options and published investment figures.'
hero=t.xpath('//a[contains(@href,"utm_content=hero-image")]/img')[0];hero.set('src','https://cdn.prod.website-files.com/6909cf2af329db1b34712d1c/6ad1376dda0cb8440d795347_01_-_Road_front_shot.jpg');hero.set('alt',"Artist's impression of 54 Rutherford Street, Chedworth, Hamilton.")
intro=t.xpath('//p[strong[contains(text(),"54 Rutherford Street")]]')[0];intro[0].tail=' Here’s the property information and published investment overview for these two-bedroom homes, with a choice of 1.5 or two bathrooms.'
metrics=[('Expected weekly rent','$600–$630','Rental appraisal range'),('Gross yield','5.17%–5.34%','Before ownership costs'),('Weekly cash flow','−$166 to −$147','Estimated weekly shortfall'),('Historical capital growth','3.94%','Historical 20-year average; not a forecast')]
for td,values in zip(t.xpath('//td[contains(@class,"investment-col")]'),metrics):
 for p,value in zip(td.xpath('.//p'),values):p.text=value
for a in t.xpath('//a[contains(@href,"property-cashflow")]'):a.set('href',a.get('href').replace('/pdfs/43-raymond-street.pdf','/pdfs/54-rutherford-street.pdf'))
layout=t.xpath('//td[contains(@class,"layout-col")]')[0];second=deepcopy(layout)
for card,bath,desc in [(layout,'2','75.6–76.4m² internal floor area with a two-bathroom layout.'),(second,'1.5','71.6m² internal floor area with a 1.5-bathroom layout.')]:
 card.set('width','256');card.set('style',card.get('style').replace('width: 100%','width: 256px'));card.xpath('.//h3')[0].text='2-bedroom homes'
 for p in card.xpath('.//p'):
  if p.text_content()=='1 bathroom':p.text=bath+' bathrooms'
  if '57m² internal floor area' in p.text_content():p.text=desc
parent=layout.getparent();gap=html.Element('td',{'class':'layout-gap','width':'16','style':'width:16px;font-size:1px;line-height:1px;'});gap.text='\u00a0';parent.append(gap);parent.append(second)
feature=t.xpath('//p[contains(text(),"Engineered stone benchtops")]')[0];feature.text='Fisher & Paykel appliances, timber batten feature walls, roller blinds and landscaping, in Chedworth near Chartwell Shopping Centre.'
t.xpath('//p[strong[contains(text(),"Estimated completion")]]/strong')[0].text='Estimated completion: Q4 2027.'
a=t.xpath('//a[contains(@href,"utm_content=compare-rutherford&")]')[0];row=a
while row.tag!='tr':row=row.getparent()
for a in row.xpath('.//a[@href]'):a.set('href',a.get('href').replace('54-rutherford-street-chedworth-hamilton','43-raymond-street-fairview-downs-hamilton').replace('compare-rutherford','compare-raymond'))
img=row.xpath('.//img')[0];img.set('src','https://cdn.prod.website-files.com/6909cf2af329db1b34712d1c/6abaf9400bec50990d5f1378__1_of_5_Render_1.jpg');img.set('alt','43 Raymond Street, Fairview Downs, Hamilton.');img.attrib.pop('height',None)
a=row.xpath('.//td[contains(@class,"compare-copy")]/a')[0]
for c in list(a):a.remove(c)
a.text='43 Raymond Street →';ps=row.xpath('.//td[contains(@class,"compare-copy")]/p');ps[0].text='Fairview Downs';ps[1].text='$599,000'
for c in list(ps[2]):ps[2].remove(c)
ps[2].text='2 beds · 1 bath · 1 off-street car park'
content='<!DOCTYPE html>\n'+html.tostring(t,encoding='unicode',method='html');assert '57m²' not in content and 'single-level' not in content and 'vardon' not in content.lower();(R/'3992739000245432759-prepared.html').write_text(content)
(R/'rutherford-source-review.json').write_text(json.dumps({'url':'https://www.thepropertyfactory.co.nz/property/54-rutherford-street-chedworth-hamilton','source':'Exact live webpage/stock; financial overview preferred over PDF per Karan','category':'investment-picks','headline':599000,'range':[599000,619000],'rent':'600–630','yield':'5.17%–5.34%','weekly_cashflow':'−166 to −147','historical_growth':'3.94%,20year','completion':'Q4 2027','layouts':[{'beds':2,'baths':2,'parking':1,'internal':'75.6–76.4m²'},{'beds':2,'baths':1.5,'parking':1,'internal':'71.6m²'}],'features':'Fisher & Paykel appliances,timber batten feature walls,roller blinds,landscaping;Chartwell nearby','cashflow':'https://d17jyufd8xz0ah.cloudfront.net/pdfs/54-rutherford-street.pdf','subject':'Preserve current Zoho subject pending proposed-subject approval'},indent=2)+'\n')
