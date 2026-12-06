from pathlib import Path
from lxml import html,etree
from copy import deepcopy
from urllib.parse import urlsplit,parse_qsl,urlencode,urlunsplit
import json
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent
source=html.fromstring((ROOT/'runs/20261206T194353Z-hobson-investor-save/prepared.html').read_text())
# Reuse the approved Hobson structure; all listing-specific content is set below.
rows=[]
for a in source.xpath('//a[contains(@href,"utm_content=compare-") and not(contains(@href,"-image&"))]'):
 row=a
 while row.tag!='tr':row=row.getparent()
 rows.append(deepcopy(row))
t=deepcopy(source)
old='11-hobson-street-maeroa-hamilton';slug='43-raymond-street-fairview-downs-hamilton';campaign='raymond-meta-investor-enquiry'
for a in t.xpath('//a[@href]'):
 u=a.get('href');u=u.replace(old,slug).replace('hobson-meta-investor-enquiry',campaign);a.set('href',u)
t.xpath('//title')[0].text='43 Raymond Street — your investment details'
t.xpath('//div[@aria-hidden="true"]')[0].text='A single-level Hamilton Investment Pick from $599,000. Compare the published investment figures.'
t.xpath('//h1')[0].text='43 Raymond Street'
price=t.xpath('//h1/following-sibling::p[2]')[0];price.text='Fairview Downs, Hamilton · From ';price[0].text='$599,000'
hero=t.xpath('//a[contains(@href,"utm_content=hero-image")]/img')[0];hero.set('src','https://cdn.prod.website-files.com/6909cf2af329db1b34712d1c/6abaf9400bec50990d5f1378__1_of_5_Render_1.jpg');hero.set('alt',"Artist's impression of the single-level homes at 43 Raymond Street, Fairview Downs, Hamilton.")
intro=t.xpath('//p[strong[contains(text(),"11 Hobson Street")]]')[0]
for child in list(intro):intro.remove(child)
intro.text='Thanks for your enquiry about ';bold=etree.SubElement(intro,'strong');bold.text='43 Raymond Street, Fairview Downs.';bold.tail=' Here’s the property information and published investment overview for these single-level, two-bedroom homes.'
metrics=[('Expected weekly rent','$570–$590','Rental appraisal range'),('Gross yield','5.04%','Before ownership costs'),('Weekly cash flow','−$177','Estimated weekly shortfall'),('Historical capital growth','5.71%','Historical figure; not a forecast')]
for td,values in zip(t.xpath('//td[contains(@class,"investment-col")]'),metrics):
 ps=td.xpath('.//p');assert len(ps)==3
 for p,value in zip(ps,values):p.text=value
for a in t.xpath('//a[contains(@href,"property-cashflow")]'):a.set('href',a.get('href').replace('/pdfs/11-hobson-street.pdf','/pdfs/43-raymond-street.pdf'))
layout=t.xpath('//td[contains(@class,"layout-col")]')[0];layout.set('width','100%');layout.set('style',layout.get('style').replace('width: 256px','width: 100%'))
layout.xpath('.//h3')[0].text='2-bedroom, single-level homes'
for p in layout.xpath('.//p'):
 text=p.text_content()
 if text=='2 bathrooms':p.text='1 bathroom'
 if 'Upstairs bedrooms' in text:p.text='57m² internal floor area with open-plan kitchen, dining and living.'
for n in t.xpath('//td[contains(@class,"layout-gap")]|//td[contains(@class,"layout-col")][position()>1]'):n.getparent().remove(n)
feature=t.xpath('//p[contains(text(),"Both layouts have private outdoor space")]')[0];feature.text='Engineered stone benchtops, landscaping and window coverings, with Chartwell Shopping Centre, The Base and Te Rapa accessible from this established Hamilton suburb.'
completion=t.xpath('//p[strong[contains(text(),"Estimated completion")]]')[0];completion.xpath('./strong')[0].text='Estimated completion: Q3 2027.'
# Keep comparison structure and change the first card to Hobson; no self-comparison.
containers=[]
for a in t.xpath('//a[contains(@href,"utm_content=compare-") and not(contains(@href,"-image&"))]'):
 row=a
 while row.tag!='tr':row=row.getparent()
 containers.append(row)
# Rutherford and Storey are existing approved same-city rows. Raymond row becomes Hobson.
replacement=rows[2]
for a in replacement.xpath('.//a[@href]'):
 a.set('href',a.get('href').replace('43-raymond-street-fairview-downs-hamilton',old).replace('compare-raymond','compare-hobson').replace('hobson-meta-investor-enquiry',campaign))
img=replacement.xpath('.//img')[0];img.set('src','https://cdn.prod.website-files.com/6909cf2af329db1b34712d1c/6b08d454dca8643b64e97aa3_6b08d3a985746393c2344bff_11-hobson-street-maeroa-hamilton-hero.jpeg');img.set('alt','11 Hobson Street, Maeroa, Hamilton.');img.attrib.pop('height',None)
a=replacement.xpath('.//td[contains(@class,"compare-copy")]/a')[0]
for child in list(a):a.remove(child)
a.text='11 Hobson Street →';ps=replacement.xpath('.//td[contains(@class,"compare-copy")]/p');ps[0].text='Maeroa';ps[1].text='$599,000–$629,000';ps[2].clear(keep_tail=True);ps[2].set('style','font-family:Arial,Helvetica,sans-serif!important;margin:0;font-size:14px;line-height:22px;color:#33476f');ps[2].text='2 beds · 2 baths · 1 off-street car park'
containers[2].getparent().replace(containers[2],replacement)
for n in t.xpath('//p|//strong'):
 if n.text:n.text=n.text.replace('Hobson Street compares','Raymond Street compares').replace('enquired about 11 Hobson Street','enquired about 43 Raymond Street')
 if n.tail:n.tail=n.tail.replace('Hobson Street compares','Raymond Street compares')
content='<!DOCTYPE html>\n'+html.tostring(t,encoding='unicode',method='html')
assert 'vardon' not in content.lower() and '3-bedroom homes' not in content and 'Upstairs bedrooms' not in content
(R/'preview.html').write_text(content)
(R/'copy-and-evidence.json').write_text(json.dumps({'property':'43 Raymond Street, Fairview Downs, Hamilton','subject':'43 Raymond Street | Hamilton investment enquiry','preheader':'A single-level Hamilton Investment Pick from $599,000. Compare the published investment figures.','source':'https://www.thepropertyfactory.co.nz/property/'+slug,'price':599000,'layout':'2bed/1bath/1off-street carpark;single-level','completion':'Q3 2027','rent':'570–590/week','gross_yield':'5.04%','weekly_cashflow':'−177','historical_growth':'5.71%','growth_period_warning':'Live overview labels5.71% as20-year, while narrative says10-year5.71%/20-year5.16%; preview avoids choosing a period and labels it a published historical figure, not a forecast','cashflow_link':'https://d17jyufd8xz0ah.cloudfront.net/pdfs/43-raymond-street.pdf','primary_hero':'Existing verified Raymond Webflow JPEG of the same exterior artwork; current main hero is AVIF','existing_investor_template':'3992739000241225035','existing_buyer_template':'3992739000241225038','zoho_changes':0},indent=2)+'\n')
