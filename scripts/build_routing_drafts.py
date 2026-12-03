"""Build review-only routing specifications. Deliberately not a Zoho POST payload."""
import json,re
from pathlib import Path
from build_register import ROOT,dump
r=json.loads((ROOT/'register.json').read_text())
campaigns=json.loads((ROOT/'evidence/route-campaign-values-complete.json').read_text())['campaigns']
common={
 '44 Golf Links Road':['44 Golf Links Road | Christchurch'],
 '332 Oxford Terrace':['332 Oxford Terrace | Christchurch'],
 '4 Oakridge Street':['4 Oakridge Street | Christchurch'],
 '11 Hobson Street':['11 Hobson Street | Hamilton'],
 '60 Division Street':['60 Division Street | Christchurch'],
 '46–48 Rosebery Street':['46 Rosebery Street | Christchurch'],
 '300 Hereford Street':['300 Hereford Street | Christchurch'],
 '300 and 310 Manchester Street':['300 & 310 Manchester Street | Christchurch','300 Manchester Street | Christchurch'],
 'Spreydon New Builds':['Spreydon New Builds | Christchurch']}
patterns={
 '44 Golf Links Road':r'44 Golf Links Road',
 '332 Oxford Terrace':r'332 Oxford Terrace',
 '4 Oakridge Street':r'4 Oakridge Street',
 '11 Hobson Street':r'11 Hobson Street',
 '60 Division Street':r'60 Division Street',
 '46–48 Rosebery Street':r'46(?:-48)? Rosebery Street',
 '300 Hereford Street':r'300 Hereford Street',
 '300 and 310 Manchester Street':r'300(?: & 310)? Manchester Street',
 'Spreydon New Builds':r'^Spreydon New Builds \| Christchurch$'}
routes=[]
for i,(key,values) in enumerate(common.items(),1):
 ts=[t for t in r['templates'] if t['route_key']==key]
 owner=next((t for t in ts if 'FHB' in t['name'] or t['scope']=='generic_enquiry'),None)
 investor=next((t for t in ts if t['name'].endswith('Investor')),None)
 candidates=[v for v in campaigns if re.search(patterns[key],v,re.I) and v not in values]
 # Events/EOIs/open-home registration are intentionally not treated as initial listing enquiries.
 held=[v for v in candidates if re.search(r'Open Home|Open Day|Event|EOI|Coming Soon',v,re.I)]
 aliases=[v for v in candidates if v not in held]
 routes.append({'route_key':key,'name':'TPF Enquiry '+key,'enabled':False,'deployment':'local_review_draft_only','module':{'api_name':'Contacts','id':'3992739000000002179'},'trigger':{'type':'create_or_edit','repeat':False,'pre_activation_review':'Require stable enquiry event ID and atomic event claim; field updates must not resend'},'match':{'Campaign_exact_reviewed_values':values,'candidate_aliases_require_approval':aliases,'held_event_campaigns_do_not_route':held,'Email_Opt_Out':False,'Contact_Status_actual_value':'Campaign Follow Up','Contact_Status_display_value':'New Campaign Inquiry'},'selection':{'investor':{'Buyer_Type_in':['First Time Investor','Existing Investor'],'template_id':investor['id'] if investor else None},'otherwise_neutral_template_id':owner['id'],'unknown_buyer_intent':'neutral; never two versions','generic_spreydon_guard':'only exact generic Campaign and no resolved specific listing; explicit Rosebery takes precedence'},'preconditions':['Primary is not confirmed sold; unknown fetch status holds deployment','Approved Generic SP exclusions or approved retirement read back before activation','All aliases and source IDs approved','Atomic one-event-one-email claim and opt-out checks verified without sending'],'recipient':'existing contact only after separately approved activation; no sends in setup'})
draft={'schema_version':1,'enabled':False,'saved_in_zoho':False,'reason':'Zoho create-workflow input schema exposes no active-status field. Do not create active then deactivate.','routes':routes,'generic_rule_proposal':{'rule_id':'3992739000062082200','recommended':'Retain fallback; AND existing criteria with Campaign not_equal exact union of approved route campaign values and aliases. Include routes that are paused so generic cannot send instead. For ambiguous or unknown route keys, hold for review.','alternative':'Retire only with Karan approval of loss of out-of-scope fallback.','applied':False},'idempotency':{'key':'upstream stable enquiry event ID + contact ID','implementation_status':'design only; no verified atomic ledger currently','on_retry':'skip claimed/sent event; ambiguous transport outcome requires reconciliation before retry','not_sufficient':['workflow execution order','contact ID alone','repeat=false alone','Last_Inquiry_Date alone']}}
dump(ROOT/'routing-drafts.json',draft)
lines=['# Routing approval package','','All nine drafts are INACTIVE local specifications. None is saved as a Zoho rule; no activation or email notification action was created.','','| Route | Neutral template | Investor template | Primary Campaign |','|---|---|---|---|']
for route in routes:
 lines.append('|'+route['route_key']+'|'+route['selection']['otherwise_neutral_template_id']+'|'+str(route['selection']['investor']['template_id'] or 'same generic neutral only')+'|'+'; '.join(route['match']['Campaign_exact_reviewed_values'])+'|')
lines+=['','Karan approvals required:','','1. Keep Auto Generic SP Email Snapshot as an out-of-scope fallback and exclude the exact nine-route Campaign union plus approved aliases (recommended), or explicitly retire it. Do not rely on order. No active-rule change has been made.','2. Approve the exact Campaign values/aliases in routing-drafts.json, neutral/investor selection, unknown-intent fallback, and Rosebery precedence. Open-home/event/EOI values are held, not auto-included. Confirm upstream listing and event IDs and an atomic event claim before deployment.','3. Approve merging task Rec0CNKAWLV46 into canonical sync task Rec0CPR5UT932. No third task was created.','4. Reconcile Warden, Coe and Forsyth conflicts before releasing their price holds. Current live amounts alone do not resolve them.','','The workflow-create tool cannot express inactive status. Deploy only through a verified create-as-inactive path; never create active then disable. A local enabled=false flag is not a Zoho server state.']
(ROOT/'routing-approval.md').write_text('\n'.join(lines)+'\n')
print('Built nine inactive local routing drafts')
