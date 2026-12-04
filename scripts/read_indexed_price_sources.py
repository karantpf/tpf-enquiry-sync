"""Read fresh exact public property URLs from the body index; cache only within this run."""
from pathlib import Path
import json,sys,concurrent.futures,collections
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_live_listing import read_live,RUN_DIR
ROOT=Path(__file__).resolve().parents[1];index=json.loads((ROOT/'price-inventory.json').read_text());urls={u for t in index['templates'] for u in t.get('price_scan',{}).get('property_urls',[])}
p=RUN_DIR/'live.json';existing=json.loads(p.read_text()) if p.exists() else [];done={x['url'] for x in existing};new=sorted(urls-done)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as e:results=list(e.map(read_live,new))
RUN_DIR.mkdir(exist_ok=True,parents=True);allrows=existing+results;p.write_text(json.dumps(allrows,indent=2)+'\n');print(json.dumps({'new_sources':len(results),'total_sources':len(allrows),'statuses':dict(collections.Counter(p['status'] for p in allrows))}))
