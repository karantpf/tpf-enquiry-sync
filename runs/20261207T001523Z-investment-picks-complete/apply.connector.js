async function applyInvestorBatch(limit=25){
 const repo='/workspace/tpf-enquiry-sync',dir='runs/20261207T001523Z-investment-picks-complete';
 const unpack=r=>r.structuredContent??JSON.parse(r.content[0].text);
 const shell=async cmd=>{let r=await tools.exec_command({cmd,workdir:repo,max_output_tokens:35000});if(r.exit_code!==0)throw Error(r.output);return r.output;};
 const put=async(path,data)=>{let r=await tools.apply_patch('*** Begin Patch\n*** Add File: '+repo+'/'+path+'\n+'+data.replace(/\n/g,'\n+')+'\n*** End Patch');if(r?.isError)throw Error('Write failed '+path);};
 const read=async id=>{const r=unpack(await tools.mcp__codex_apps__zoho_crm_zohomcp_executetool({body:{tool_name:'ZohoCRM_getEmailTemplateById',arguments:{path_variables:{emailTemplateIdentifier:id}}}}));if(r.status!=='success')throw Error('Read failed '+id);return r.data.email_templates[0];};
 const plan=JSON.parse(await shell('cat '+dir+'/ready-plan.json'));let done=0;
 for(const p of plan.slice(0,limit)){
  const exists=await tools.exec_command({cmd:'test -f '+dir+'/'+p.slug+'-verification.json',workdir:repo});if(exists.exit_code===0){done++;continue;}
  const content=await shell('cat '+p.prepared);if(content.includes('Warning: truncated')||content.length>280000)throw Error('Bad content '+p.slug);
  let fresh=null,id=p.id,commit=null;
  const checkpoint=await tools.exec_command({cmd:'test -f '+dir+'/'+p.slug+'-remote-id.json',workdir:repo});
  if(checkpoint.exit_code===0){id=JSON.parse(await shell('cat '+dir+'/'+p.slug+'-remote-id.json')).id;}
  else if(p.operation==='update'){
   fresh=await read(id);const cached=JSON.parse(await shell('cat '+dir+'/'+id+'-candidate.json'));
   if(fresh.content!==cached.content||fresh.subject!==cached.subject||fresh.name!==cached.name)throw Error('Remote drift '+id);
   if(fresh.content_type!=='html')throw Error('Unsupported editor '+id);
   await put(dir+'/'+p.slug+'-before.json',JSON.stringify(fresh,null,2));await put(dir+'/'+p.slug+'-before.html',fresh.mail_content??fresh.content);
   commit=(await shell('git add '+dir+'/'+p.slug+'-before.json '+dir+'/'+p.slug+'-before.html && git commit -qm "Snapshot '+id+' before approved investor rebuild" && git rev-parse HEAD')).trim();
   const r=unpack(await tools.mcp__codex_apps__zoho_crm_zohomcp_executetool({body:{tool_name:'ZohoCRM_updateEmailTemplateById',arguments:{path_variables:{emailTemplateIdentifier:id},body:{email_templates:[{content,subject:p.subject,version_description:'Approved Investment Pick rebuild: exact live website figures, approved subject, full-width stacked mobile photos'}]}}}}));
   await put(dir+'/'+p.slug+'-save-response.json',JSON.stringify(r,null,2));if(r.status!=='success')throw Error('Update failed '+id+' '+JSON.stringify(r.data));
   await put(dir+'/'+p.slug+'-remote-id.json',JSON.stringify({id,operation:p.operation,snapshot_commit:commit},null,2));
  }else{
   const r=unpack(await tools.mcp__codex_apps__zoho_crm_zohomcp_executetool({body:{tool_name:'ZohoCRM_createEmailTemplate',arguments:{body:{email_templates:[{name:p.name,subject:p.subject,content,content_type:'html',category:'static',primary_module:{api_name:'Contacts'},folder:{id:p.folder.id}}]}}}}));
   await put(dir+'/'+p.slug+'-save-response.json',JSON.stringify(r,null,2));if(r.status!=='success')throw Error('Create failed '+p.slug+' '+JSON.stringify(r.data));
   id=String(r.data.email_templates?.[0]?.details?.id??r.data.data?.[0]?.details?.id??'');if(!id)throw Error('Creation ID missing '+JSON.stringify(r.data));
   await put(dir+'/'+p.slug+'-remote-id.json',JSON.stringify({id,operation:p.operation,created_at:new Date().toISOString()},null,2));
  }
  const saved=await read(id);await put(dir+'/'+p.slug+'-saved.json',JSON.stringify(saved,null,2));await put(dir+'/'+p.slug+'-saved.html',saved.mail_content??saved.content);
  if(fresh)for(const k of ['name','folder','primary_module','category','content_type','attachments','inline_images'])if(JSON.stringify(saved[k])!==JSON.stringify(fresh[k]))throw Error('Metadata changed '+k+' '+id);
  await shell('python '+dir+'/verify_saved.py '+p.slug);
  await put(dir+'/'+p.slug+'-verification.json',JSON.stringify({id,slug:p.slug,operation:p.operation,snapshot_commit:commit,readback:true,metadata_preserved:true,visible_copy_links_images_tokens_prices_verified:true,modified_time:saved.modified_time},null,2));
  done++;notify({saved:done,total:plan.length,id,property:p.address});
 }
 return {saved:done,total:plan.length};
}
