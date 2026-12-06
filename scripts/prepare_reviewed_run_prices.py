from price_stock_scope import unsold_priced_rows
"""Exact reviewed price scopes and the standing no-Vardon repair for this run."""
from pathlib import Path
from html.parser import HTMLParser
from lxml import html
import json,os,hashlib,datetime
ROOT=Path(__file__).resolve().parents[1];RUN=ROOT/'runs'/os.environ['TPF_SYNC_RUN_ID'];idx=json.loads((ROOT/'price-inventory.json').read_text());byid={t['id']:t for t in idx['templates']};live={p['url']:p for p in json.loads((RUN/'live.json').read_text())};plan=json.loads((RUN/'dry-run.json').read_text());scope=json.loads((ROOT/'active-price-scope.json').read_text());cs={c['id']:c for c in json.loads((RUN/'current-use-candidates.json').read_text())};rules=[]
def content(t):
 d=json.loads((ROOT/t['body_cache']).read_text());return d.get('mail_content') or d['content']
def promote(id,scope_note):
 t=byid[id];c=cs[id];p=live[c['primary_candidate']];assert p['status']=='active' and not p.get('stock_error');assert t['body_state']=='current_body_cached'
 e={'use':'fresh Zoho active association or actual use within30days','associated':c['associated'],'last_used_time':c['last_used_time'],'live':{'url':p['url'],'checked_at':p['checked_at']},'price_scope_review':scope_note}
 t.update(price_scope_state='eligible',price_check_enabled=True,price_scope_evidence=e)
 if not any(x['id']==id for x in scope['templates']):scope['templates'].append({'id':id,'name':t['name'],'state':'eligible','primary_url':p['url'],'related_urls':t['price_scan'].get('property_urls',[]),'use_evidence':e})
 return t,p
def add(id,scope_note,changes):
 t,p=promote(id,scope_note);s=content(t);subject=t['subject'];edits=[]
 for field,old,new in changes:
  v=s if field=='content' else subject;n=v.count(old);assert n,(id,old)
  edits.append({'field':field,'before':old,'after':new,'count':n})
  if field=='content':s=s.replace(old,new)
  else:subject=subject.replace(old,new)
 evidence=[{'url':p['url'],'scope':scope_note,'source_checked_at':p['checked_at'],'stock_rows':unsold_priced_rows(p),'preserved':'rents/deposits/yields/historical comparisons and unrelated copy'}]
 plan['planned_template_updates'].append({'id':id,'name':t['name'],'content_type':t['content_type'],'expected_modified_time':t['modified_time'],'expected_body_sha256':hashlib.sha256(content(t).encode()).hexdigest(),'expected_subject':t['subject'],'replacements':edits,'evidence':evidence});rules.append({'id':id,'scope':scope_note,'reviewed_replacements':edits,'source':p['url']})
def price(slug,which):
 p=live['https://www.thepropertyfactory.co.nz/property/'+slug];rs=[r['Price'] for r in unsold_priced_rows(p)];return '$'+f'{(min(rs) if which=="min" else max(rs)):,}'
add('3992739000237759036','current unsold including Under Contract development-wide2/3-bedroom asking-price range; both939k quotes are current upper bounds',[('content','$939,000',price('coe-street-halswell-christchurch','max'))])
add('3992739000206234913','development-wide unsold including Under Contract From asking price; no named unit restriction',[('content','$619,000',price('300-310-manchester-street-christchurch-central-christchurch','min'))])
add('3992739000191026200','current Oxford offer: development-wide From price;187Fitzgerald is historical referral copy and316million is preserved',[('content','$639,000',price('332-oxford-terrace-christchurch-central-christchurch','min'))])
add('3992739000188322344','unsold including Under Contract2/3-bedroom whole-development range; all599k/765k occurrences are current asking-price fields',[('content','$599,000',price('31-bayfield-road-andersons-bay-dunedin','min')),('content','$765,000',price('31-bayfield-road-andersons-bay-dunedin','max')),('subject','$599,000',price('31-bayfield-road-andersons-bay-dunedin','min'))])
add('3992739000216248174','unsold including Under Contract2-bedroom/2-bathroom current From price;10k cashback claim preserved separately',[('content',"$545'000",price('46-48-rosebery-street-spreydon-christchurch','min'))])
add('3992739000203336109','subject From price;659k struck-through historical body amount intentionally retained',[('subject','$659,000',price('27-29-kilmarnock-street-riccarton-christchurch','min'))])
add('3992739000211098161','unsold including Under Contract development-wide current asking price; single remaining price collapses old range;45k comparison/yield preserved',[('content','$529,000 – $569,000',price('44-golf-links-road-shirley-christchurch','min')),('content','$529,000',price('44-golf-links-road-shirley-christchurch','min'))])
add('3992739000219959636','unsold including Under Contract2-bedroom single-level current asking price; single remaining price collapses old range',[('content','$509,000 – $529,000',price('75-randolph-street-woolston-christchurch','min')),('content','$499,000',price('75-randolph-street-woolston-christchurch','min')),('subject','$499,000',price('75-randolph-street-woolston-christchurch','min'))])
class Rows(HTMLParser):
 def __init__(self,s):super().__init__(convert_charrefs=False);self.s=s;self.lines=[0];self.stack=[];self.spans=[];self.lines.extend(i+1 for i,c in enumerate(s) if c=='\n');self.feed(s)
 def bytepos(self):line,col=self.getpos();return self.lines[line-1]+col
 def handle_starttag(self,tag,attrs):
  if tag=='tr':self.stack.append(self.bytepos())
 def handle_endtag(self,tag):
  if tag=='tr' and self.stack:self.spans.append((self.stack.pop(),self.s.index('>',self.bytepos())+1))
ms=json.loads((ROOT/'design-manifests.json').read_text())
for id in ['3992739000251789033','3992739000251776004']:
 t=byid[id];s=content(t);m=next(m for m in ms['templates'] if m['id']==id);c=next(c for c in m['comparisons'] if 'raymond' in c['slug']);p=live[c['url']];assert p['status']=='active';assert price(c['slug'],'min')=='$599,000';parser=Rows(s);spans=[(a,b) for a,b in parser.spans if 'compare-vardon' in s[a:b] and '<img' in s[a:b] and '$669,000' in s[a:b]];a,b=min(spans,key=lambda v:v[1]-v[0]);old=s[a:b];tree=html.fromstring(old);oldsrc=tree.xpath('.//img/@src')[0]
 new=old.replace(oldsrc,c['photo']).replace('83-vardon-road-st-andrews-hamilton',c['slug']).replace('compare-vardon','compare-raymond').replace('83 Vardon Road','43 Raymond Street').replace('83 Vardon ','43 Raymond ').replace('>Road&nbsp;','>Street&nbsp;').replace('St Andrews','Fairview Downs').replace('$669,000','$599,000');assert 'vardon' not in new.lower() and s.count(old)==1
 plan['planned_template_updates'].append({'id':id,'name':t['name'],'content_type':t['content_type'],'expected_modified_time':t['modified_time'],'expected_body_sha256':hashlib.sha256(s.encode()).hexdigest(),'expected_subject':t['subject'],'replacements':[{'field':'content','before':old,'after':new,'count':1}],'evidence':[{'approval':'standing no-Vardon instruction; restore previously approved complete Raymond comparison without redesign','url':c['url'],'stock_rows':unsold_priced_rows(p),'source_checked_at':p['checked_at']}]})
 # These locator exceptions are resolved by the complete approved row repair.
plan['mapping_exceptions']=[e for e in plan['mapping_exceptions'] if not (e['id'] in ['3992739000251789033','3992739000251776004'] and 'raymond' in e.get('property',''))]
# Preserve the user's deliberate Oakridge comparison removal; never re-add a deleted row.
om=next(m for m in ms['templates'] if m['id']=='3992739000251809014');om['comparisons']=[c for c in om['comparisons'] if 'hillier' not in c['slug']];plan['mapping_exceptions']=[e for e in plan['mapping_exceptions'] if not (e['id']==om['id'] and 'hillier' in e.get('property',''))]
plan['scope']='live active and confirmed in-use templates only; exact reviewed price fields plus standing approved no-Vardon repair'
(RUN/'reviewed-price-rules.json').write_text(json.dumps(rules,indent=2)+'\n');(RUN/'dry-run.json').write_text(json.dumps(plan,indent=2)+'\n');(ROOT/'price-inventory.json').write_text(json.dumps(idx,indent=2)+'\n');(ROOT/'active-price-scope.json').write_text(json.dumps(scope,indent=2)+'\n');(ROOT/'design-manifests.json').write_text(json.dumps(ms,indent=2)+'\n')
print(json.dumps({'planned_edits':len(plan['planned_template_updates']),'ids':[p['id'] for p in plan['planned_template_updates']],'exceptions':plan['mapping_exceptions']}))
