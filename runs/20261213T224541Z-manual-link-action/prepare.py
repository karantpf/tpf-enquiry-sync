from pathlib import Path
import json,sys,concurrent.futures,re
ROOT=Path(__file__).resolve().parents[2];R=Path(__file__).parent;sys.path.insert(0,str(ROOT/'scripts'));import check_saved_links
check_saved_links.LEGACY=True
scope=json.load(open(ROOT/'active-price-scope.json'));lookup={t['id']:t['primary_url'] for t in scope['templates'] if t.get('primary_url')};plans=[]
for f in sorted(R.glob('*-before.json')):
 d=json.load(open(f));id=d['id'];old='https://www.thepropertyfactory.co.nz/property/2-allright-place-mount-wellington-auckland' if id=='3992739000253005213' else 'https://thepropertyfactory.direct/266-kilmore-street-christchurch-central-christchurch';new=lookup[id];model=json.loads(d['content']);changes=[]
 for key,block in model['elements'].items():
  if isinstance(block,dict) and isinstance(block.get('html'),str):
   before=block['html'];count=before.count('href="'+old+'"')
   if count:block['html']=before.replace('href="'+old+'"','href="'+new+'"');changes.append({'field_path':'elements.'+key+'.html','attribute':'href','before':old,'after':new,'count':count})
 assert len(changes)==(2 if id=='3992739000253005213' else 1)
 prepared=json.dumps(model,separators=(',',':'));(R/(id+'-prepared-native.json')).write_text(prepared);(R/(id+'-before.html')).write_text(d.get('mail_content') or d['content']);plans.append({'id':id,'name':d['name'],'primary_url':new,'old_target':old,'changes':changes,'expected_modified_time':d['modified_time'],'prices_copy_layout_images_tokens_unchanged':True,'authorization_reply_ts':['1797201803.720569','1797201814.644589'],'state':'Karan_only_edit_hold_requires_explicit_release' if id=='3992739000253005213' else 'approved_link_only_pending_compatible_editor'})
urls=sorted({p['primary_url'] for p in plans})
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:checks=list(pool.map(check_saved_links.check_one,[('href',u) for u in urls]))
assert all(c['passed'] for c in checks),checks
(R/'destination-checks.json').write_text(json.dumps(checks,indent=2)+'\n');(R/'link-only-plan.json').write_text(json.dumps(plans,indent=2)+'\n');print(json.dumps({'templates':len(plans),'hrefs_planned':sum(sum(c['count'] for c in p['changes']) for p in plans),'exact_destinations_verified':len(checks),'Karan_only_held_templates':1}))
