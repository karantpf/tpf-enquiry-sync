// Load/evaluate inside functions.exec; schemas must already be fetched.
async function backfillPriceBaseline(maxBatches=1,chunkSize=160){
 const repo="/workspace/tpf-enquiry-sync";
 const policy=await tools.exec_command({cmd:"cat price-policy.json",workdir:repo,max_output_tokens:5000});
 if(JSON.parse(policy.output).scope_mode==='live_active_in_use')throw Error('Historical all-template sweep retired by Karan; use the reconciled active scope only');
 const run=async cmd=>{let r=await tools.exec_command({cmd,workdir:repo,max_output_tokens:12000,yield_time_ms:1000}),out=r.output;while(r.session_id){r=await tools.write_stdin({session_id:r.session_id,chars:"",yield_time_ms:1000,max_output_tokens:12000});out+=r.output;}if(r.exit_code!==0)throw Error(out);return out;};
 const helper=await run("cat scripts/cache_price_templates.connector.js");
 for(let batch=0;batch<maxBatches;batch++){
  const items=JSON.parse(await run("python - <<'PY'\nimport json\nfrom pathlib import Path\nx=json.loads(Path('price-inventory.json').read_text());p=Path('runs/all-template-price-scope/body-fetch-errors.json');e={r['id'] for r in json.loads(p.read_text())} if p.exists() else set();print(json.dumps([{'id':t['id']} for t in x['templates'] if t['body_state']=='needs_full_read' and t['id'] not in e][:"+chunkSize+"]))\nPY"));
  if(!items.length){text({baseline_read_queue_empty:true});return;}
  const results=await eval("(async()=>{"+helper+"\nreturn await cachePriceTemplateBodies("+JSON.stringify(items)+");})()");
  const errors=results.filter(r=>r.status!=="cached");
  if(errors.length){const old=JSON.parse(await run("cat runs/all-template-price-scope/body-fetch-errors.json 2>/dev/null || echo '[]'")),next=[...old,...errors];await tools.apply_patch("*** Begin Patch\n*** Add File: "+repo+"/runs/all-template-price-scope/body-fetch-errors-next.json\n+"+JSON.stringify(next,null,2).split("\n").join("\n+")+"\n*** End Patch");await run("mv runs/all-template-price-scope/body-fetch-errors-next.json runs/all-template-price-scope/body-fetch-errors.json");}
  text({batch_fetched:results.length-errors.length,errors,index:await run("python scripts/index_price_templates.py")});
  await run("git add price-cache price-inventory.json runs/all-template-price-scope && git commit -qm 'Checkpoint all-template body baseline progress'");
 }
}
