// Authorized asking-price-only edits. Retrieve get/update schemas before evaluation.
async function applyMappedPrices(ids,runId='all-template-price-scope'){
 if(!/^[a-zA-Z0-9_-]+$/.test(runId))throw Error('Invalid run ID');
 const repo='/workspace/tpf-enquiry-sync',dir='runs/'+runId,unpack=r=>r.structuredContent??JSON.parse(r.content[0].text);
 const run=async cmd=>{let r=await tools.exec_command({cmd,workdir:repo,max_output_tokens:30000,yield_time_ms:1000}),out=r.output;while(r.session_id){r=await tools.write_stdin({session_id:r.session_id,chars:'',yield_time_ms:1000,max_output_tokens:30000});out+=r.output;}if(r.exit_code!==0)throw Error(out);return out;};
 const plan=JSON.parse(await run("python - <<'PY'\nimport json\nx=json.load(open('"+dir+"/dry-run.json'));print(json.dumps({'planned_template_updates':[{k:v for k,v in p.items() if k!='evidence'} for p in x['planned_template_updates']]}))\nPY"));
 const put=async(path,data)=>{await tools.apply_patch('*** Begin Patch\n*** Add File: '+repo+'/'+path+'\n+'+data.replace(/pat[A-Za-z0-9]{10,}\.[A-Za-z0-9]{20,}/g,'[REDACTED_AIRTABLE_TOKEN]').split('\n').join('\n+')+'\n*** End Patch');};
 const read=async id=>{const r=unpack(await tools.mcp__codex_apps__zoho_crm_zohomcp_executetool({body:{tool_name:'ZohoCRM_getEmailTemplateById',arguments:{path_variables:{emailTemplateIdentifier:id}}}}));if(r.status!=='success'||!r.data?.email_templates?.[0])throw Error('Template read failed '+id);return r.data.email_templates[0];};
 const result=[];
 for(const id of ids){
  if(!/^\d+$/.test(id))throw Error('Invalid ID');const p=plan.planned_template_updates.find(p=>p.id===id);if(!p)throw Error('No reviewed plan '+id);
  const currentHolds=JSON.parse(await run("python - <<'PY'\nimport json\nx=json.load(open('price-inventory.json'));print(json.dumps([t['id'] for t in x['templates'] if t.get('remote_edit_hold')]))\nPY"));
  if(p.remote_edit_hold||currentHolds.includes(id)){const blocked={id,blocked:'Explicit user keep-as-is remote edit hold; further Karan instruction required'};result.push(blocked);text(blocked);continue;}
  const d=await read(id),body=d.mail_content||d.content;
  await put(dir+'/price-edits/'+id+'-before.json',JSON.stringify(d,null,2));
  await put(dir+'/price-edits/'+id+'-before.html',body);
  const check=JSON.parse(await run('TPF_SYNC_RUN_ID='+runId+' python scripts/verify_mapped_price_edit.py '+id+' before'));
  if(!check.passed){result.push({id,blocked:check});text({id,blocked:check});continue;}
  const commit=(await run('git add '+dir+'/price-edits/'+id+'-before.json '+dir+'/price-edits/'+id+'-before.html && git commit -qm "Snapshot '+id+' before mapped asking-price edit" && git rev-parse HEAD')).trim();
  const payload={version_description:'Verified exact live asking-price update; preserve existing design and unrelated figures'};
  for(const field of ['content','subject']){
   const edits=p.replacements.filter(r=>r.field===field);if(!edits.length)continue;
   let value=field==='content'?d.content:d.subject;if(typeof value!=='string')throw Error('Missing editable '+field);
   if(field==='content'&&d.content_type==='drag_and_drop_json'){
    let model=JSON.parse(value);
    for(const r of edits){let count=0;const visit=v=>{if(typeof v==='string'){count+=v.split(r.before).length-1;return v.split(r.before).join(r.after);}if(Array.isArray(v))return v.map(visit);if(v&&typeof v==='object')return Object.fromEntries(Object.entries(v).map(([k,x])=>[k,visit(x)]));return v;};model=visit(model);if(!count)throw Error('Mapped value absent from native structured content '+id);}
    value=JSON.stringify(model);
   }else for(const r of edits){if(!value.includes(r.before))throw Error('Mapped value absent from native content '+id);value=value.split(r.before).join(r.after);}payload[field]=value;
  }
  const saved=unpack(await tools.mcp__codex_apps__zoho_crm_zohomcp_executetool({body:{tool_name:'ZohoCRM_updateEmailTemplateById',arguments:{path_variables:{emailTemplateIdentifier:id},body:{email_templates:[payload]}}}}));
  if(saved.status!=='success')throw Error('Save failed '+id+' '+JSON.stringify(saved.data));
  const after=await read(id);await put(dir+'/price-edits/'+id+'-saved.json',JSON.stringify(after,null,2));await put(dir+'/price-edits/'+id+'-saved.html',after.mail_content||after.content);
  const verified=JSON.parse(await run('TPF_SYNC_RUN_ID='+runId+' python scripts/verify_mapped_price_edit.py '+id+' saved'));
  await put(dir+'/price-edits/'+id+'-verification.json',JSON.stringify({id,snapshot_commit:commit,...verified},null,2));
  result.push({id,snapshot_commit:commit,...verified});text({id,price_readback:verified.passed});if(!verified.passed)throw Error('Saved verification failed; stop for reconciliation '+id);
  if(after.inline_images?.length){
   const preview=unpack(await tools.mcp__codex_apps__zoho_crm_zohomcp_executetool({body:{tool_name:'ZohoCRM_generateEmailTemplateContent',arguments:{body:{generate_content:[{source:'template',template_id:id,resolve_sender_info:false}]}}}}));
   const g=preview.data?.generate_content?.[0];if(preview.status!=='success'||typeof g?.content!=='string')throw Error('Native saved preview failed '+id);
   await put(dir+'/price-edits/'+id+'-preview.html',g.content);
  }
 }
 return result;
}
