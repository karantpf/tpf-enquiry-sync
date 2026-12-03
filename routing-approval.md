# Routing approval package

All nine drafts are INACTIVE local specifications. None is saved as a Zoho rule; no activation or email notification action was created.

| Route | Neutral template | Investor template | Primary Campaign |
|---|---|---|---|
|44 Golf Links Road|3992739000251769056|3992739000251784044|44 Golf Links Road | Christchurch|
|332 Oxford Terrace|3992739000251790036|3992739000251808032|332 Oxford Terrace | Christchurch|
|4 Oakridge Street|3992739000251809014|3992739000251809019|4 Oakridge Street | Christchurch|
|11 Hobson Street|3992739000251789033|3992739000251776004|11 Hobson Street | Hamilton|
|60 Division Street|3992739000251782039|3992739000251789038|60 Division Street | Christchurch|
|46–48 Rosebery Street|3992739000251807006|3992739000251769061|46 Rosebery Street | Christchurch|
|300 Hereford Street|3992739000251807011|3992739000251793008|300 Hereford Street | Christchurch|
|300 and 310 Manchester Street|3992739000251784049|3992739000251766044|300 & 310 Manchester Street | Christchurch; 300 Manchester Street | Christchurch|
|Spreydon New Builds|3992739000251792041|same generic neutral only|Spreydon New Builds | Christchurch|

Karan approvals required:

1. Keep Auto Generic SP Email Snapshot as an out-of-scope fallback and exclude the exact nine-route Campaign union plus approved aliases (recommended), or explicitly retire it. Do not rely on order. No active-rule change has been made.
2. Approve the exact Campaign values/aliases in routing-drafts.json, neutral/investor selection, unknown-intent fallback, and Rosebery precedence. Open-home/event/EOI values are held, not auto-included. Confirm upstream listing and event IDs and an atomic event claim before deployment.
3. Approve merging task Rec0CNKAWLV46 into canonical sync task Rec0CPR5UT932. No third task was created.
4. Reconcile Warden, Coe and Forsyth conflicts before releasing their price holds. Current live amounts alone do not resolve them.

The workflow-create tool cannot express inactive status. Deploy only through a verified create-as-inactive path; never create active then disable. A local enabled=false flag is not a Zoho server state.
