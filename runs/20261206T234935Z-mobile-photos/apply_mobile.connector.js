// Authorized mobile-photo rollout and next two approved investor templates. No sends/routes.
async function applyMobileRollout(){
 const repo='/workspace/tpf-enquiry-sync',dir='runs/20261206T234935Z-mobile-photos',unpack=r=>r.structuredContent??JSON.parse(r.content[0].text);
 const run=async cmd=>{const r=await tools.exec_command({cmd,workdir:repo,max_output_tokens:24000});if(r.exit_code!==0)throw Error(r.output);return r.output;};
 const put=async(path,data)=>tools.apply_patch('*** Begin Patch\n*** Add File: '+repo+'/'+path+'\n+'+data.replace(/\n/g,'\n+')+'\n*** End Patch');
 const read=async id=>{const r=unpack(await tools.mcp__codex_apps__zoho_crm_zohomcp_executetool({body:{tool_name:'ZohoCRM_getEmailTemplateById',arguments:{path_variables:{emailTemplateIdentifier:id}}}}));if(r.status!=='success')throw Error('Read failed '+id);return r.data.email_templates[0];};
 const ids=JSON.parse(await run('cat '+dir+'/edit-ids.json'));let done=0;
 for(const id of ids){
  const before=JSON.parse(await run('cat '+dir+'/'+id+'-before.json')),fresh=await read(id),isNew=['3992739000247181367','3992739000246881030'].includes(id);
  if(fresh.modified_time!==before.modified_time){
   const existing=await tools.exec_command({cmd:'test -f '+dir+'/'+id+'-verification.json',workdir:repo});
   if(existing.exit_code===0){done++;continue;}throw Error('Remote drift '+id);
  }
  if(fresh.content!==before.content)throw Error('Body drift '+id);
  await put(dir+'/'+id+'-before.json',JSON.stringify(fresh,null,2));
  await put(dir+'/'+id+'-fresh-check.json',JSON.stringify({id,checked_at:new Date().toISOString(),version_matches:true},null,2));
  const commit=(await run('git add '+dir+'/'+id+'-before.json '+dir+'/'+id+'-before.html '+dir+'/'+id+'-fresh-check.json && git commit -qm "Snapshot '+id+' before mobile-photo rollout" && git rev-parse HEAD')).trim();
  const content=await run('cat '+dir+'/'+id+'-prepared.html');if(content.includes('Warning: truncated'))throw Error('Truncated HTML');
  const subject=isNew?(await run('cat '+dir+'/'+id+'-subject.txt')).trim():fresh.subject;
  const payload={content,version_description:isNew?'Approved investor batch: exact live site figures and full-width stacked mobile comparison photos':'Stack full-width comparison/card photos above details on mobile; preserve desktop/content/prices/tracking'};if(isNew)payload.subject=subject;
  const response=unpack(await tools.mcp__codex_apps__zoho_crm_zohomcp_executetool({body:{tool_name:'ZohoCRM_updateEmailTemplateById',arguments:{path_variables:{emailTemplateIdentifier:id},body:{email_templates:[payload]}}}}));if(response.status!=='success')throw Error('Save failed '+id+' '+JSON.stringify(response.data));
  const saved=await read(id);if(saved.subject!==subject)throw Error('Subject mismatch '+id);
  for(const key of ['name','folder','primary_module','category','content_type','attachments','inline_images'])if(JSON.stringify(fresh[key])!==JSON.stringify(saved[key]))throw Error('Metadata changed '+key+' '+id);
  await put(dir+'/'+id+'-saved.json',JSON.stringify(saved,null,2));await put(dir+'/'+id+'-saved.html',saved.mail_content??saved.content);
  await run("python - <<'PY'\nfrom pathlib import Path\nfrom lxml import html\nimport json\nr=Path('"+dir+"');a=html.fromstring((r/'"+id+"-prepared.html').read_text());b=html.fromstring((r/'"+id+"-saved.html').read_text())\nfor xp in ['//a/@href','//img/@src','//img/@alt']:assert a.xpath(xp)==b.xpath(xp),xp\nfor t in [a,b]:\n for n in t.xpath('//head|//style|//script|//comment()'):\n  if n.getparent() is not None:n.getparent().remove(n)\nassert ' '.join(a.text_content().split())==' '.join(b.text_content().split()),'Visible text changed'\ns=(r/'"+id+"-saved.html').read_text();assert all(t in s for t in ['${!Contacts.First_Name}','${!Contacts.id}','${!userSignature}','${!Unsubscribe.Default}']);assert '.compare-stack' in s\nPY");
  await put(dir+'/'+id+'-verification.json',JSON.stringify({id,snapshot_commit:commit,readback:true,metadata_preserved:true,visible_copy_links_images_tokens_verified:true,new_investor:isNew,modified_time:saved.modified_time},null,2));
  done++;notify({saved:done,total:ids.length,id,new_investor:isNew});
 }
 return {verified:done,total:ids.length};
}
