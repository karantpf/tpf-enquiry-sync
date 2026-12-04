// Authorized functions.exec tool-runtime helper. Fetch Zoho get-by-ID schema first.
// Read eight templates concurrently; checkpoint ten bodies per filesystem write.
// Never edits Zoho. Any failed body remains a visible coverage gap.
async function cachePriceTemplateBodies(items) {
 const repo="/workspace/tpf-enquiry-sync",results=[],queue=items.filter(m=>/^\d+$/.test(m.id));
 for(const m of items)if(!/^\d+$/.test(m.id))results.push({id:m.id,status:"exception",error:"Invalid template ID"});
 const check=await tools.exec_command({cmd:"python - <<'PY'\nfrom pathlib import Path\nimport json\nids="+JSON.stringify(queue.map(x=>x.id))+"\nprint(json.dumps([i for i in ids if (Path('price-cache')/(i+'.json')).exists()]))\nPY",workdir:repo,max_output_tokens:3000});
 const existing=new Set(JSON.parse(check.output));const unpack=r=>r.structuredContent??JSON.parse(r.content[0].text);let pending=[],writeChain=Promise.resolve(),written=0;
 async function writeBatch(batch){
  const old=batch.filter(d=>existing.has(d.id));
  if(old.length)await tools.apply_patch("*** Begin Patch\n"+old.map(d=>"*** Delete File: "+repo+"/price-cache/"+d.id+".json\n").join("")+"*** End Patch");
  const patch="*** Begin Patch\n"+batch.map(d=>"*** Add File: "+repo+"/price-cache/"+d.id+".json\n+"+JSON.stringify(d,null,2).replace(/pat[A-Za-z0-9]{10,}\.[A-Za-z0-9]{20,}/g,"[REDACTED_AIRTABLE_TOKEN]").split("\n").join("\n+")+"\n").join("")+"*** End Patch";
  await tools.apply_patch(patch);
  for(const d of batch)results.push({id:d.id,status:"cached",modified_time:d.modified_time});written+=batch.length;
  if(typeof notify==="function")notify({chunk_bodies_checkpointed:written,total_in_chunk:items.length});
 }
 function enqueue(d){pending.push(d);if(pending.length>=10){const batch=pending.splice(0,10);writeChain=writeChain.then(()=>writeBatch(batch));}}
 async function worker(){while(queue.length){const m=queue.shift();try{
  const r=unpack(await tools.mcp__codex_apps__zoho_crm_zohomcp_executetool({body:{tool_name:"ZohoCRM_getEmailTemplateById",arguments:{path_variables:{emailTemplateIdentifier:m.id}}}}));
  if(r.status!=="success"||!r.data?.email_templates?.[0])throw Error("Full-body fetch failed: "+(r.data?.code??r.error_code??"unknown"));
  const d=r.data.email_templates[0],body={id:d.id,name:d.name,subject:d.subject,modified_time:d.modified_time,folder:d.folder,category:d.category,content_type:d.content_type,primary_module:d.primary_module,content:d.mail_content||d.content};
  if(typeof body.content!=="string")throw Error("No complete body returned");enqueue(body);
 }catch(e){results.push({id:m.id,status:"exception",error:String(e)});}}}
 const settled=await Promise.allSettled(Array.from({length:Math.min(8,queue.length)},()=>worker()));
 for(const r of settled)if(r.status==="rejected")throw r.reason;
 if(pending.length){const batch=pending.splice(0);writeChain=writeChain.then(()=>writeBatch(batch));}await writeChain;
 return results;
}
