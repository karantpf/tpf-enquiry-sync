# Approved routing — awaiting go live

Approved by Karan, 3 December 2026. No server rules created; no generic-rule changes applied. The exact ten Campaign values below are approved. All other aliases, open-home, event and EOI values remain excluded.

| Route | Neutral template | Investor template | Exact Campaign values |
|---|---|---|---|
| 44 Golf Links Road | 3992739000251769056 | 3992739000251784044 | 44 Golf Links Road \| Christchurch |
| 332 Oxford Terrace | 3992739000251790036 | 3992739000251808032 | 332 Oxford Terrace \| Christchurch |
| 4 Oakridge Street | 3992739000251809014 | 3992739000251809019 | 4 Oakridge Street \| Christchurch |
| 11 Hobson Street | 3992739000251789033 | 3992739000251776004 | 11 Hobson Street \| Hamilton |
| 60 Division Street | 3992739000251782039 | 3992739000251789038 | 60 Division Street \| Christchurch |
| 46–48 Rosebery Street | 3992739000251807006 | 3992739000251769061 | 46 Rosebery Street \| Christchurch |
| 300 Hereford Street | 3992739000251807011 | 3992739000251793008 | 300 Hereford Street \| Christchurch |
| 300 and 310 Manchester Street | 3992739000251784049 | 3992739000251766044 | 300 & 310 Manchester Street \| Christchurch; 300 Manchester Street \| Christchurch |
| Spreydon New Builds | 3992739000251792041 | neutral generic only | Spreydon New Builds \| Christchurch |

Use standard Zoho rules: Contact create or Campaign changes to the exact matching value; execute once per record. Unknown intent selects the neutral template. No upstream event ID or atomic ledger is required.

On the explicit instruction **go live**, perform in this order:
1. Read, snapshot and commit the current Auto Generic SP Email Snapshot configuration. Append exclusions for exactly the ten approved values, preserving all existing fallback criteria/actions; save and read back.
2. Create the nine rules with the approved template pairs and standard trigger behavior. Check connector schemas and module configuration at execution time; do not guess unsupported fields.
3. Read back every rule and verify ID, active status, trigger, exact criteria, once-per-record behavior, buyer-type branch and actual template association. Report all nine IDs. Never send test mail.

See approvals.md for the full current authorization.
