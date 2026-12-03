// Run inside the authorized connector tool runtime, not Node. Fetch Zoho schemas first.
// Call applyPrepared with explicit reviewed manifest items. Never activates routes or sends email.
async function applyPrepared(items) {
 const repo="/workspace/tpf-enquiry-sync";
 const designGuard=await tools.exec_command({cmd:"test ! -f STANDARD.md",workdir:repo});
 if(designGuard.exit_code!==0)throw Error("Legacy link-only rollout disabled after Jonathan reference adoption");
 const unpack=r=>r.structuredContent??JSON.parse(r.content[0].text);
 const exec=async cmd=>{const r=await tools.exec_command({cmd,workdir:repo,max_output_tokens:22000});if(r.exit_code!==0)throw Error("Command failed: "+r.output);return r.output;};
 const readTemplate=async id=>unpack(await tools.mcp__codex_apps__zoho_crm_zohomcp_executetool({body:{tool_name:"ZohoCRM_getEmailTemplateById",arguments:{path_variables:{emailTemplateIdentifier:id}}}})).data.email_templates[0];
 const results=[];
 for(const item of items){
  if(!/^\d+$/.test(item.id))throw Error("Invalid template ID");
  const current=await readTemplate(item.id), before=current.mail_content??current.content;
  const baseline=await exec("cat snapshots/baseline/"+item.id+".html");
  if(before.trim()!==baseline.trim()){results.push({id:item.id,blocked:"Remote drift; rebase required"});continue;}
  await tools.apply_patch("*** Begin Patch\n*** Add File: "+repo+"/snapshots/pre-edit/"+item.id+".html\n+"+before.split("\n").join("\n+")+"\n*** End Patch");
  const commit=await exec("git add snapshots/pre-edit/"+item.id+".html; git commit -m 'Snapshot "+item.id+" before related links edit'; git rev-parse HEAD");
  const content=await exec("cat prepared/"+item.id+".html");
  const save=unpack(await tools.mcp__codex_apps__zoho_crm_zohomcp_executetool({body:{tool_name:"ZohoCRM_updateEmailTemplateById",arguments:{path_variables:{emailTemplateIdentifier:item.id},body:{email_templates:[{version_description:"Add current related-property links; exclude Vardon; preserve all prices",content}]}}}}));
  const d=await readTemplate(item.id), saved=d.mail_content??d.content;
  await tools.apply_patch("*** Begin Patch\n*** Add File: "+repo+"/snapshots/verified/"+item.id+".html\n+"+saved.split("\n").join("\n+")+"\n*** Add File: "+repo+"/evidence/verified/"+item.id+".json\n+"+JSON.stringify(d,null,2).split("\n").join("\n+")+"\n*** End Patch");
  const verified=saved.includes("Other properties to consider")&&item.related_urls.every(u=>saved.includes(u))&&!/vardon/i.test(saved)&&d.category===current.category&&d.folder.id===current.folder.id&&d.subject===current.subject&&["${!Contacts.First_Name}","${!Contacts.id}","${!userSignature}","${!Unsubscribe.Default}"].every(t=>saved.includes(t));
  const entry={id:item.id,verified,save:save.data,snapshot_commit:commit.trim().split("\n").at(-1)};
  results.push(entry);text({id:item.id,verified});
  if(!verified)throw Error("Read-back failed; stop and reconcile");
 }
 return results;
}
