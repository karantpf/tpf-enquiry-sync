// Run only inside functions.exec's authorized tools runtime. Fetch Zoho get-by-ID schema first.
// Supply a bounded metadata chunk from price-inventory.json; keep calling chunks until every ID is covered.
// Persist checkpoints between chunks; an incomplete baseline is a reported coverage gap, never a success.
async function cachePriceTemplateBodies(items) {
 const repo="/workspace/tpf-enquiry-sync",results=[],queue=[...items];
 const unpack=r=>r.structuredContent??JSON.parse(r.content[0].text);
 async function worker(){while(queue.length){const m=queue.shift();if(!/^\d+$/.test(m.id)){results.push({id:m.id,status:"exception",error:"Invalid template ID"});continue;}
  try{const r=unpack(await tools.mcp__codex_apps__zoho_crm_zohomcp_executetool({body:{tool_name:"ZohoCRM_getEmailTemplateById",arguments:{path_variables:{emailTemplateIdentifier:m.id}}}}));
   if(r.status!=="success"||!r.data?.email_templates?.[0])throw Error("Full-body fetch failed: "+(r.data?.code??r.error_code??"unknown"));
   const d=r.data.email_templates[0];const body={id:d.id,name:d.name,subject:d.subject,modified_time:d.modified_time,folder:d.folder,category:d.category,content_type:d.content_type,primary_module:d.primary_module,content:d.mail_content||d.content};
   if(typeof body.content!=="string")throw Error("No complete template body returned");
   const path=repo+"/price-cache/"+m.id+".json";
   // Updating a local cache is not a Zoho edit. Never overwrite the remote body here.
   const old=await tools.exec_command({cmd:"test -f price-cache/"+m.id+".json",workdir:repo,max_output_tokens:30});
   if(old.exit_code===0)await tools.apply_patch("*** Begin Patch\n*** Delete File: "+path+"\n*** End Patch");
   await tools.apply_patch("*** Begin Patch\n*** Add File: "+path+"\n+"+JSON.stringify(body,null,2).replace(/pat[A-Za-z0-9]{10,}\.[A-Za-z0-9]{20,}/g,"[REDACTED_AIRTABLE_TOKEN]").split("\n").join("\n+")+"\n*** End Patch");results.push({id:m.id,status:"cached",modified_time:d.modified_time});if(typeof notify==="function"&&results.length%20===0)notify({chunk_bodies_cached:results.length});
  }catch(e){results.push({id:m.id,status:"exception",error:String(e)});}
 }}
 await Promise.allSettled(Array.from({length:Math.min(8,items.length)},()=>worker()));
 return results;
}
