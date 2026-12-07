from pathlib import Path
from lxml import html,etree
from copy import deepcopy
from urllib.parse import quote,urlsplit,unquote
import json,re,sys
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent;sys.path.insert(0,str(ROOT/'scripts'));from stack_mobile_property_photos import transform
facts=json.loads((R/'facts.json').read_text());byurl={p['url']:p for p in facts};queue=json.loads((ROOT/'investment-picks-queue.json').read_text());targets={p['url']:p for p in json.loads((R/'target-matches.json').read_text())};base=html.fromstring((ROOT/'deliverables/investment-picks/raymond.html').read_text())
features={
'lot-17':'Open-plan kitchen, dining and living with three bedrooms, two bathrooms and double internal-access garaging in Tuakau.',
'3-mountain':'A multi-stage Wānaka development with two- and three-bedroom configurations. Compare individual plans and stage availability.',
'14-whiteleigh':'One-bedroom apartments with private outdoor space, including ground-floor options, in established Addington.',
'11-kain':'Single-level layouts, open-plan living and dedicated car parking in Fenton Park, Rotorua.',
'296-shakespeare':'Two- and three-bedroom homes with practical contemporary layouts in established Leamington, Cambridge.',
'114-coronation':'Contemporary homes with practical layouts and private outdoor spaces in Mangere Bridge.',
'300-hereford':'One-bedroom townhouses with communal bike storage in central Christchurch.',
'60-division':'Completed two-bedroom townhouses with 1.5 bathrooms in convenient Riccarton.',
'138-simeon':'Architecturally designed Spreydon homes with internal-access garaging.',
'34-hillier':'Two-bedroom homes with off-street car park or internal-access garage options in Spreydon.',
'9-forsyth':'Architecturally designed homes with car park and garage options in well-connected Spreydon.',
'362-st-asaph':'Two- and three-bedroom configurations with contemporary finishes in Christchurch Central.',
'47-49-wychbury':'Two- and three-bedroom homes with off-street car park and garage options in Spreydon.',
'29-berry':'One-bedroom homes offering modern, low-maintenance living in a Christchurch city-fringe location.',
'2-eversley':'Three-bedroom, two-bathroom townhouses in established Waimataitai, Timaru.',
'111-haverstock':'Two- and three-bedroom freehold townhouses with modern design in connected Sandringham.',
'4-oakridge':'Architecturally designed homes in Halswell, with individual plans and parking configurations to compare.',
'28-warrington':'Two-bedroom, two-bathroom homes in established St Albans, Christchurch.',
'46-48-rosebery':'Two bedrooms, two bathrooms and dedicated car parking in well-connected Spreydon.',
'44-golf':'Two-bedroom, two-bathroom homes with a dedicated car park in Shirley.',
'6-8-lyndon':'Two- and three-bedroom townhouses with practical, low-maintenance layouts in Manurewa.',
'300-310-manchester':'Two-, three- and four-bedroom configurations in an architecturally designed Christchurch Central development.',
'fitzgerald-lane':'A multi-stage Earlsbrook development in Lincoln, with a variety of home and parking configurations.',
'27-29-kilmarnock':'The Junction brings contemporary townhouse living to a connected Riccarton city-fringe address.',
'118-mcfaddens':'City-fringe townhouses at the Cranford Street and McFaddens Road corner, with white plaster and contrasting black cladding.',
'30-seon':'Freehold townhouses with modern layouts in Birkdale on Auckland’s North Shore.',
'332-oxford':'Two-bedroom townhouses on the Oxford Terrace and Barbadoes Street corner in central Christchurch.',
'31-bayfield':'Two- and three-bedroom townhouses at the gateway to the Otago Peninsula.',
'canopy-55':'Townhouses, dual-key homes and apartments opposite Hagley Park, with private courtyards or balconies.',
'22-lancaster':'Modern Beach Haven homes with a variety of layouts, in an established North Shore neighbourhood.'}

def sourcekey(slug):return next(k for k in features if slug.startswith(k))
def city(f):return f['title'].split(',')[-1].strip()
def address(f):return ' '.join((', '.join(f['title'].split(',')[:2]).strip() if f['slug'].startswith('canopy-') else f['title'].split(',')[0].strip()).split())
def locality(f):
 p=[x.strip() for x in f['title'].split(',')];return ', '.join(p[-2:]) if len(p)>=3 else p[-1]
def rows(f):return [r for r in f['stock_rows'] if str(r.get('Status','')).strip().lower() not in ['', 'sold']]
def number(raw):return re.sub(r'\s*(?:br|bed(?:room)?s?|ba|bath(?:room)?s?)\s*','',str(raw or ''),flags=re.I).strip()
def parking(raw):
 s=str(raw or '').strip()
 if re.search(r'^no|^0\b',s,re.I):return 'No off-street parking'
 s=re.sub(r'\bgar(?:age)?s?\b','garage',s,flags=re.I);s=re.sub(r'\bcar(?:park)?s?\b','car park',s,flags=re.I)
 return s

def group_layouts(f):
 groups={}
 for r in rows(f):
  b=number(r.get('Beds',r.get('Bed')));ba=number(r.get('Baths',r.get('Bath')));typ=str(r.get('Property Type',''))
  if not b or not ba:raise ValueError('Missing layout specs '+f['title'])
  key=(b,typ.split(' - ')[0] if f['slug'].startswith('canopy-') else '')
  groups.setdefault(key,[]).append(r)
 result=[]
 for (b,typ),rs in groups.items():
  baths=list(dict.fromkeys(number(r.get('Baths',r.get('Bath'))) for r in rs));parks=list(dict.fromkeys(parking(r.get('Car Park')) for r in rs))
  def range_text(vals):
   if all(re.fullmatch(r'\d+(?:\.\d+)?',s) for s in vals):
    a=sorted(set(map(float,vals)));return f'{a[0]:g}'+('–'+f'{a[-1]:g}' if len(a)>1 else '')
   return ' / '.join(vals)
  label=b+'-bedroom '+('homes' if not typ else typ.lower()+('s' if not typ.lower().endswith('s') else ''))
  if '+' in b:label=b+' bedroom dual-key homes'
  result.append({'label':label,'bathrooms':range_text(baths)+' bathroom'+('' if baths==['1'] else 's'),'parking':' / '.join(parks),'description':'Compare the individual plans and home pricing.'})
 return sorted(result,key=lambda r:r['label'])

def money(n):return '$'+f'{int(n):,}'
def price(f):
 h=f['headline_price'];return money(h['low'])+('–'+money(h['high']) if h.get('high') and h['high']!=h['low'] else '')
def metric_value(f,word,kind):
 value=next((v for k,v in f['metrics'].items() if word in k.lower()),'');nums=re.findall(r'\d+(?:\.\d+)?',value)
 if not nums:return 'Ask me','Reply for the current figures'
 if kind=='rent':return '–'.join('$'+s for s in nums),'Rental appraisal range'
 if kind=='percent':return '–'.join(s+'%' for s in nums),'Before ownership costs'
 if kind=='growth':return nums[0]+'%','Historical figure; not a forecast'
 negative='(' in value or '-' in value or '−' in value
 return ' to '.join(('−' if negative else '')+'$'+s for s in nums),('Estimated weekly shortfall' if negative else 'Indicative weekly cash flow')

def track(url,campaign,prop,content):return url+'?utm_source=zoho&utm_medium=email&utm_campaign='+campaign+'&utm_content='+content+'&pf_prop='+prop+'&pf_cid=${!Contacts.id}'
def settext(n,text):
 for c in list(n):n.remove(c)
 n.text=text

# Exact live AVIF source preserved behind the already used image service, pending Karan approval.
for f in facts:
 if f['status']=='active' and not f['hero']:
  raw=html.fromstring((R/'listings'/(f['slug']+'.html')).read_text());og=raw.xpath('//meta[@property="og:image"]/@content')[0]
  f['proposed_photo_source']=og;f['hero']='https://wsrv.nl/?url='+quote(og,safe='')+'&w=1200&output=jpg&q=90';f['photo_proxy_needs_approval']=True
# Additional comparison properties have no investment-data requirement; choose only compatible photos.
active=[f for f in facts if f['status']=='active' and f.get('hero') and not f.get('photo_proxy_needs_approval')]
plan=[]
for q in queue['items']:
 if q['state']=='saved_verified' and q.get('saved_run')!=str(R.relative_to(ROOT)):continue
 f=byurl[q['url']];slug=f['slug'];target=targets[q['url']]
 if f['status']=='sold_out':plan.append({'url':f['url'],'slug':slug,'state':'excluded_confirmed_sold','evidence':'Explicit sold-properties category/live stock; no promotional template rebuilt'});continue
 if f['status']!='active' or not f['headline_price'].get('low'):raise ValueError('Primary source unavailable '+slug)
 selected=target['selected']
 if slug.startswith('296-shakespeare'):selected='3992739000240039457'
 before=json.loads((R/(selected+'-candidate.json')).read_text()) if selected else None
 subtype='update' if selected else 'create';name=before['name'] if before else 'Enquiry - '+address(f).replace('&','and').replace(',',' -')+' - Investor';assert len(name)<=75,name
 c=city(f);a=address(f);subject=a+', '+c+' | Investment Inquiry.';campaign=slug+'-investor';t=deepcopy(base)
 # Rebind authored links; no recipient selected or resolved.
 for link in t.xpath('//a[@href]'):
  u=link.get('href')
  if 'Unsubscribe' in u:continue
  u=u.replace('raymond-meta-investor-enquiry',campaign).replace('43-raymond-street-fairview-downs-hamilton',slug);link.set('href',u)
 t.xpath('//h1')[0].text=a;pp=t.xpath('//h1/following-sibling::p[2]')[0];settext(pp,locality(f)+' · From ');span=etree.SubElement(pp,'span');span.text=money(f['headline_price']['low'])
 hidden=t.xpath('//div[contains(@style,"display: none") or contains(@style,"display:none")]')
 if hidden:settext(hidden[0],a+': compare the published investment figures, layouts and home pricing.')
 h=t.xpath('//a[contains(@href,"utm_content=hero-image")]/img')[0];h.set('src',f['hero']);h.set('alt','Property imagery for '+f['title'].replace('/',' at ')+'.')
 intro=t.xpath('//p[strong[contains(text(),"43 Raymond Street")]]')[0];settext(intro,'Thanks for your enquiry about ');strong=etree.SubElement(intro,'strong');strong.text=a+'.';strong.tail=' Here’s the property information and published investment overview to help you compare the homes, layouts and figures.'
 vals=[('Expected weekly rent',*metric_value(f,'rent','rent')),('Gross yield',*metric_value(f,'yield','percent')),('Weekly cash flow',*metric_value(f,'cashflow','cashflow')),('Historical capital growth',*metric_value(f,'growth','growth'))]
 for td,values in zip(t.xpath('//td[contains(@class,"investment-col")]'),vals):
  for p,value in zip(td.xpath('.//p'),values):settext(p,value)
 cash=t.xpath('//a[contains(@href,"utm_content=property-cashflow")]')[0]
 if f.get('cashflow_pdf'):cash.set('href',track(f['cashflow_pdf'],campaign,slug,'property-cashflow'))
 else:cash.set('href',track(f['url'],campaign,slug,'investor-cta'));settext(cash,'Request the investment figures')
 template=t.xpath('//td[contains(@class,"layout-col")]')[0];row=template.getparent();parent=row.getparent();pos=parent.index(row);layouts=group_layouts(f)
 if len(layouts)>2:
  grid=parent.getparent() if parent.tag=='tbody' else parent;grid.set('class','layout-grid')
  style=etree.SubElement(t.xpath('//head')[0],'style');style.text='@media only screen and (max-width:620px){.layout-grid,.layout-grid>tbody,.layout-grid>tbody>tr{display:block!important;width:100%!important;box-sizing:border-box!important}.layout-grid .layout-col>table{width:100%!important}}'
 for oldrow in list(parent):
  if oldrow.xpath('.//td[contains(@class,"layout-col")]'):parent.remove(oldrow)
 for offset in range(0,len(layouts),2):
  if offset:
   gaprow=html.Element('tr');et=etree.SubElement(gaprow,'td',{'colspan':'3','height':'16','style':'height:16px;line-height:16px;font-size:1px;'});et.text='\u00a0';parent.insert(pos+offset-1,gaprow)
  tr=html.Element('tr')
  for j,layout in enumerate(layouts[offset:offset+2]):
   if j:gap=etree.SubElement(tr,'td',{'class':'layout-gap','width':'16','style':'width:16px;font-size:1px;line-height:1px;'});gap.text='\u00a0'
   card=deepcopy(template);single=len(layouts[offset:offset+2])==1;card.set('width','100%' if single else '256');
   if single and len(layouts)>1:card.set('colspan','3')
   card.set('style','font-family:Arial,Helvetica,sans-serif!important;width:'+('100%' if single else '256px')+';vertical-align:top;padding:0;');card.xpath('.//h3')[0].text=layout['label']
   ps=card.xpath('.//p');assert len(ps)==3,len(ps);settext(ps[0],layout['bathrooms']);settext(ps[1],layout['parking']);settext(ps[2],layout['description']);tr.append(card)
  parent.insert(pos+offset,tr)
 feature=t.xpath('//p[contains(text(),"Engineered stone benchtops")]')[0];settext(feature,features[sourcekey(slug)])
 completion=t.xpath('//p[strong[contains(text(),"Estimated completion")]]')[0]
 if not f.get('completion') or f['completion'].lower() in ['tbc','to be confirmed']:completion.getparent().remove(completion)
 else:
  settext(completion,'');st=etree.SubElement(completion,'strong');st.text=('Completion: ' if f['completion'].lower().startswith('complete') else 'Estimated completion: ')+f['completion']+'.';st.tail=' Check the listing for individual plans and current home pricing.'
 same=[g for g in active if g['url']!=f['url'] and city(g)==c];other=[g for g in active if g['url']!=f['url'] and city(g)!=c]
 key=lambda g:abs(g['headline_price']['low']-f['headline_price']['low'])
 chosen=sorted(same,key=key)[:3]
 if len(chosen)<3:chosen+=sorted(other,key=key)[:3-len(chosen)]
 assert len(chosen)==3
 anchors=t.xpath('//td[contains(@class,"compare-copy")]/a');comparisons=[]
 for link,g in zip(anchors,chosen):
  row=link.getparent().getparent();placement='compare-'+g['slug'];gs=group_layouts(g);rs=rows(g);beds=list(dict.fromkeys(number(r.get('Beds',r.get('Bed'))) for r in rs));baths=list(dict.fromkeys(number(r.get('Baths',r.get('Bath'))) for r in rs));parks=list(dict.fromkeys(parking(r.get('Car Park')) for r in rs))
  def compact(values):
   if all(re.fullmatch(r'\d+(?:\.\d+)?',v) for v in values):
    ns=sorted(set(map(float,values)));return f'{ns[0]:g}'+('–'+f'{ns[-1]:g}' if len(ns)>1 else '')
   return ' / '.join(values)
  specs=compact(beds)+' beds · '+compact(baths)+' baths · '+('Parking options vary by home' if len(parks)>1 else parks[0])
  if g['slug'].startswith('canopy-'):specs='Townhouse, dual-key and apartment configurations · Parking options vary by home'
  for item in row.xpath('.//a[@href]'):item.set('href',track(g['url'],campaign,g['slug'],placement+('-image' if item.xpath('.//img') else '')))
  img=row.xpath('.//img')[0];img.set('src',g['hero']);img.set('alt','Property imagery for '+g['title'].replace('/',' at ')+'.');img.attrib.pop('height',None);namepart=address(g);settext(link,'');parts=namepart.rsplit(' ',1);link.text=parts[0]+' ';tail=etree.SubElement(link,'span',style='white-space:nowrap;');tail.text=parts[1]+'\u00a0→'
  ps=link.getparent().xpath('./p');settext(ps[0],locality(g));settext(ps[1],price(g));settext(ps[2],specs);comparisons.append({'url':g['url'],'slug':g['slug'],'city':city(g),'suburb':locality(g),'photo':g['hero'],'price':price(g),'specs':specs,'image_placement':placement+'-image','text_placement':placement,'price_xpath':'//a[contains(@href,"utm_content='+placement+'&")]/following-sibling::p[2]'})
 for n in t.xpath('//h2'):
  if 'More homes to compare' in n.text_content():settext(n,'More homes to compare'+(' in '+c if all(city(g)==c for g in chosen) else ''))
 for n in t.xpath('//p'):
  if n.text_content().startswith('These three are a starting point.'):settext(n,'These three are a starting point. I can put together an investment shortlist around your budget, preferred area and priorities.')
 for n in t.xpath('//p|//strong'):
  if n.text:n.text=n.text.replace('around Hamilton','around '+c).replace('other Hamilton properties','other properties').replace('how Raymond Street compares','how '+a+' compares').replace('enquired about 43 Raymond Street','enquired about '+a)
  if n.tail:n.tail=n.tail.replace('how Raymond Street compares','how '+a+' compares').replace('other Hamilton properties','other properties')
 browse=t.xpath('//a[contains(@href,"utm_content=browse-hamilton")]')[0];routes={'Auckland':'auckland','Christchurch':'christchurch','Hamilton':'hamilton','Dunedin':'dunedin','Wanaka':'wanaka'};route='https://www.thepropertyfactory.co.nz/properties/'+routes[c] if c in routes and all(city(g)==c for g in chosen) else 'https://www.thepropertyfactory.co.nz/properties';browse.set('href',track(route,campaign,slug,'browse-more'));settext(browse,'Explore more '+(c+' homes' if '/properties/' in route else 'homes')+' →')
 content='<!DOCTYPE html>\n'+html.tostring(t,encoding='unicode',method='html');content,_=transform(content);assert 'vardon' not in content.lower() and all(token in content for token in ['${!Contacts.First_Name}','${!Contacts.id}','${!userSignature}','${!Unsubscribe.Default}'])
 file=R/(slug+'-prepared.html');file.write_text(content.encode('ascii','xmlcharrefreplace').decode());holds=[]
 # Exact-photo JPEG delivery approved by Karan in current turn.
 if before and before['content_type']!='html':
  subtype='create';selected=None;name='Enquiry - '+a.replace('&','and')+' - Investor';before=None
 item={'url':f['url'],'slug':slug,'title':f['title'],'address':a,'city':c,'operation':subtype,'id':selected,'name':name,'subject':subject,'folder':before['folder'] if before else {'id':'3992739000110561098','name':'Dans Folder'},'prepared':str(file.relative_to(ROOT)),'hero':f['hero'],'headline_price':f['headline_price'],'layouts':layouts,'comparisons':comparisons,'metrics':vals,'completion':f['completion'],'holds':holds,'state':'held_for_approval' if holds else 'prepared','audience_review':'Dedicated investor exact-name matched; general marketing/owner versions retained' if selected else 'No dedicated investor version found; general/owner/stage-specific versions retained'};plan.append(item)
(R/'build-plan.json').write_text(json.dumps(plan,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'prepared':sum(bool(p.get('prepared')) for p in plan),'ready':sum(p['state']=='prepared' for p in plan),'held':[(p['title'],p['holds']) for p in plan if p.get('holds')],'sold_excluded':[p['slug'] for p in plan if p['state']=='excluded_confirmed_sold']},ensure_ascii=False))
