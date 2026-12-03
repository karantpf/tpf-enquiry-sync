# Design review gate

Latest user design instruction overrides prior design rules. Read STANDARD.md and approvals.md. Only Hobson neutral may be rebuilt now. Deliver saved HTML plus 800px/375px screenshots and stop for Karan approval. Cloud schedule stays paused until approved rollout is complete. No other template rebuild, no send, no route/generic changes. Future comparison swaps replace the whole same-city row, with photos/prices/specs/links, never plain links.

# TPF enquiry sync

Read approvals.md and sync.md before work. They supersede the historical setup-report.md. Karan owns the decisions; main is the only branch. Commit and push every run on main. Use the connected Zoho and Slack tools, discovering schemas before execution. Never send email from a sync run.

The register's sync_enabled flags define scope. Generic Spreydon is included; 15 explicit legacy/referral/general exceptions are excluded from reads, edits and alerts. Vardon is excluded. Preserve all existing Zoho template names and IDs. Live TPF pages and their published unit tables are the price source, including Warden/Coe/Forsyth. No special holds remain.

Fresh template snapshot committed BEFORE every remote edit; reopen and verify after. Save dry-run plan, results and last-run.json even for unchanged/failed runs. Source timeouts/missing pages are exceptions, never sales. Related sold-outs remove cards and trigger deduplicated replacement suggestions. Primary sold-outs pause their existing registered route; no route means report it, never create one to pause.

Do not create the nine routing rules or edit the generic fallback until explicit “go live”. On go live, apply the exact ten-value exclusions first, create nine approved rules second, read back criteria/templates third. No additional aliases. Standard Zoho create/Campaign-change trigger, execute once per record; no upstream event ID or atomic ledger requirement. Unknown intent selects neutral. Never broaden routing scope.

Public Airtable token is intentional: do not rotate/revoke or alert about it. Keep it in memory only for the page's published stock table and redact every captured copy before persistence. Never bypass GitHub push protection.

Canonical Slack item: F0CJN2VCK63 / Rec0CPR5UT932 / workspace TFNM2DMFE. Duplicate Rec0CNKAWLV46 is a completed pointer. Notify only new/worsened problems, sold-out swaps and decisions. Log routine success/no-change runs quietly. Use Karan DM only if list writes fail.

schedule.json records the active hosted cloud schedule and selected configuration. Never substitute the desktop. scripts/read_live_listing.py reads only enabled entries; set TPF_SYNC_RUN_ID to the current run ID. The baseline reconstruction/related-link setup scripts are historical tools, not a periodic runner: do not reset scope or reapply baseline content with them.
