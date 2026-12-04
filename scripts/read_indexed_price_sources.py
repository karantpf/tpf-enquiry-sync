"""Read fresh exact public property URLs from the body index; cache only within this run."""
from pathlib import Path
import json,sys,concurrent.futures,collections
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_live_listing import read_live,RUN_DIR
ROOT=Path(__file__).resolve().parents[1];index=json.loads((ROOT/'price-inventory.json').read_text());scoped=json.loads((ROOT/'price-policy.json').read_text()).get('scope_mode')=='live_active_in_use'
if scoped:
 ids={t['id'] for t in index['templates'] if t.get('price_scope_state')=='eligible'}
 scope=json.loads((ROOT/'active-price-scope.json').read_text())
 urls={u for t in scope['templates'] if t['id'] in ids for u in ([t['primary_url']] if t.get('primary_url') else [])+t.get('related_urls',[])}
 for m in json.loads((ROOT/'design-manifests.json').read_text())['templates']:
  if m['id'] in ids:urls.update(c['url'] for c in m.get('cards',m.get('comparisons',[])))
else:urls={u for t in index['templates'] for u in t.get('price_scan',{}).get('property_urls',[])+t.get('exact_address_candidates',[])}
candidates=ROOT/'runs/all-template-price-scope/identity-candidates.json'
if not scoped and candidates.exists():urls.update(u for us in json.loads(candidates.read_text()).values() for u in us)
p=RUN_DIR/'live.json';existing=json.loads(p.read_text()) if p.exists() else []
if scoped:existing=[x for x in existing if x['url'] in urls]
# Retry only the bounded failures from earlier transport attempts, preserving evidence.
retry=[x for x in existing if x['status']=='exception' or x.get('stock_error') or (x['status']=='accessible' and not x.get('stock_table'))]
if retry:
 history=RUN_DIR/'source-retry-history.json'
 previous=json.loads(history.read_text()) if history.exists() else []
 history.write_text(json.dumps(previous+retry,indent=2)+'\n')
failed={x['url'] for x in retry};existing=[x for x in existing if x['url'] not in failed]
done={x['url'] for x in existing};new=sorted((urls|failed)-done)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as e:results=list(e.map(read_live,new))
RUN_DIR.mkdir(exist_ok=True,parents=True);allrows=existing+results;p.write_text(json.dumps(allrows,indent=2)+'\n');print(json.dumps({'new_sources':len(results),'total_sources':len(allrows),'statuses':dict(collections.Counter(p['status'] for p in allrows))}))
