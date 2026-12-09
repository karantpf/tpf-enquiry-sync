import json,re,sys
from pathlib import Path
from lxml import html
R=Path(__file__).resolve().parent;ROOT=R.parents[1]
old='28-warrington-street-st-albans-christchurch';new='25-shirley-road-shirley-christchurch';url='https://www.thepropertyfactory.co.nz/property/'+new
page=html.parse(str(R/'listings'/f'{new}.html'));photo=page.xpath('//img[contains(@class,"map-card__img") and contains(@src,"25-shirley")]/@src')[0]
source=json.loads((R/'shirley-live.json').read_text());rows=[x for x in source['stock_rows'] if x['Status'].lower()!='sold'];assert min(x['Price'] for x in rows)==485000 and max(x['Price'] for x in rows)==625000
replacement={'slug':new,'url':url,'city':'Christchurch','suburb':'Shirley','photo':photo,'price':'$485,000–$625,000','specs':'2–3 beds · 1–2 baths · 1 off-street car park','image_placement':'compare-shirley-image','text_placement':'compare-shirley','price_xpath':'//a[contains(@href,"utm_content=compare-shirley&")]/following-sibling::p[2]','source_checked_at':source['checked_at'],'stock_rows':rows}
(R/'replacement.json').write_text(json.dumps(replacement,indent=2)+'\n');(R/'prepared').mkdir(exist_ok=True)
plans=[]
for f in sorted((R/'before').glob('*.json')):
 d=json.loads(f.read_text());s=d['content'];assert d['content_type']=='html' and old in s
 # Work on the exact comparison inner table only, preserving all surrounding bytes.
 tree=html.fromstring(s);a=tree.xpath('//a[contains(@href,$s)]',s=old);tables={id(x):x for x in [a[0].xpath('ancestor::table[contains(concat(" ",normalize-space(@class)," ")," compare-stack ")]')[0]]};assert len(a)==2
 # Locate inner table by nearest preceding table start and its own closing table.
 idx=s.index(old);start=s.rfind('<table',0,idx);end=s.index('</table>',idx)+len('</table>');block=s[start:end];t=html.fromstring(block)
 assert 'compare-stack' in t.get('class','') and len(t.xpath('.//a[contains(@href,$s)]',s=old))==2
 for el in t.xpath('.//a[contains(@href,$s)]',s=old):el.set('href',el.get('href').replace(old,new).replace('compare-warrington','compare-shirley').replace('compare-'+new,'compare-shirley'))
 img=t.xpath('.//img')[0];img.set('src',photo);img.set('alt','25 Shirley Road, Shirley, Christchurch')
 copy=t.xpath('.//td[contains(@class,"compare-copy")]')[0];name=copy.xpath('./a')[0]
 for c in list(name):name.remove(c)
 name.text='25 Shirley Road →';ps=copy.xpath('./p');assert len(ps)==3
 for p,value in zip(ps,['Shirley',replacement['price'],replacement['specs']]):
  for c in list(p):p.remove(c)
  p.text=value
 updated=html.tostring(t,encoding='unicode',method='html');out=s[:start]+updated+s[end:];assert old not in out and 'Warrington' not in out
 (R/'prepared'/f'{d["id"]}.html').write_text(out)
 plans.append({'id':d['id'],'name':d['name'],'old_url':'https://www.thepropertyfactory.co.nz/property/'+old,'replacement':replacement,'before_modified_time':d['modified_time'],'only_comparison_block_changed':True})
(R/'dry-run.json').write_text(json.dumps(plans,indent=2)+'\n');print('Prepared',len(plans),'comparison swaps; price range and specs match unsold live stock.')
