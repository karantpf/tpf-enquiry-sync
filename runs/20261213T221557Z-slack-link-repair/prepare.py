from pathlib import Path
import json,re
R=Path(__file__).parent;ROOT=R.parents[1]
read=lambda p:json.load(open(p))
text=read(R/'task-comments-before.json')['result'];parts=re.split(r'\n---\nKaran · comment_ts `([\d.]+)`\n',text);comments={parts[i]:parts[i+1].rstrip() for i in range(1,len(parts),2)}
base='https://crm.zoho.com/crm/org689609262/settings/templates?type=email&templateId='
list_url='https://thepropertyfactory.slack.com/lists/TFNM2DMFE/F0CJN2VCK63'
def repair(text):
 text=re.sub(r'https://crm\.zoho\.com/crm/org689609262/settings/templates\?type=email&action=edit&templateId=(\d+)',lambda m:base+m[1],text)
 text=text.replace(list_url+'?record_id=Rec0CPR5UT932',list_url)
 # Do not send link-label pipes through table-cell conversion. Raw URLs stay intact.
 text=re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)',lambda m:(m[1]+' (reported 404; original: `'+m[2]+'`)') if ('266-kilmore-street' in m[2] or '2-allright-place' in m[2]) else m[1]+': '+m[2],text)
 return text
mapping={'1796866814.809599':'1796866810.612769','1796910031.556659':'1796910027.891739','1796952774.203599':'1796952770.203819','1797083796.268509':'1797083790.856549','1797125841.703079':'1797125837.214929','1797168856.980629':'1797168849.793999','1797194242.002539':'1797194238.195479'}
originals={}
for path in ROOT.glob('runs/**/notification-delivery.json'):
 try:d=read(path)
 except Exception:continue
 ts=d.get('dm_message_ts') or (d.get('dm') or {}).get('message_ts')
 if ts in mapping and d.get('message'):originals[ts]=d['message']
messages=[]
for ts,cts in mapping.items():
 before=originals.get(ts) or '<@U01FGBW8CG2> <@U0BEDN1UV4L>\n\n'+comments[cts]
 after=repair(before);messages.append({'channel_id':'D0BEDN27RV2','message_id':ts,'before':before,'after':after,'original_task_comment_ts':cts})
comment_edits=[{'comment_ts':ts,'before':t,'after':repair(t)} for ts,t in comments.items() if '&action=edit&templateId=' in t]
for entry in messages+comment_edits:
 assert '&action=edit' not in entry['after']
 assert not re.search(r'\[[^\]]+\]\(https://crm',entry['after'])
 assert set(re.findall(r'templateId=(\d+)',entry['before']))==set(re.findall(r'templateId=(\d+)',entry['after']))
 if 'comment_ts' in entry:assert len(entry['after'])<=4000
ids=sorted({i for e in messages+comment_edits for i in re.findall(r'templateId=(\d+)',e['after'])})
plan={'scope':'Agent-authored TPF shared-DM alerts and canonical-task comments;preserve historical status and replythreads,repair review URL/format only','observed_reference':'Karan/Jonathan Slack review URLs from5/7December2026 use?type=email&templateId= withoutaction=edit','browser_verification':'Unavailable before connection:gaas-browser node_repl sandbox cannot be disabled;unauthHTTPsign-inisnotverifiedtemplateopening','messages':messages,'comments':comment_edits,'template_ids':ids};(R/'repair-plan.json').write_text(json.dumps(plan,indent=2)+'\n');print({'dm_edits':len(messages),'comment_edits':len(comment_edits),'distinct_template_ids':ids})
