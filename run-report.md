# Approval sync run — 3 December 2026

Dry run shown, then authorized changes applied. One Zoho template changed: **11 Cargill - Excellent value** (3992739000246688421), four asking-price references $549,000 → $539,000, using the live primary sidebar and exact Units 2/4 rows. Stale reduction wording now describes the current price. Fresh before snapshot committed before save; full read-back and semantic verification passed. Names, subject, folder/category, links, image references and merge fields are preserved. $550k comparison, hypothetical $10k cashback request and $520 rental estimate were untouched.

38 enabled templates were read; 15 explicit exclusions were not read or edited. Generic Spreydon remains included. Warden, Coe and Forsyth have no quoted price text in these templates; no new prices were inserted. Their live prices were checked and special holds released. No related sold-out cards were found, so no swaps were made. No email was sent. Generic fallback and all nine new routes remain untouched pending **go live**.

## Problems

- Explicit sold-out primaries: **16 Sladden Street, 266 Kilmore Street, 867 Colombo Street, 888 Colombo Street, 9 Frankleigh Street, 9 Grant Street and 13 Warrington Street**. All seven template-association lookups returned 204; none has a registered route to pause. Existing template names/content remain unchanged. These findings are on the canonical Slack task.
- Quill Lane's existing /property/quil link returns 404. Its canonical property page is accessible. The broken link was logged, not treated as a sale or changed during price maintenance.
- Cargill Excellent value has existing 568px-wide mobile content at 320/375/414px. Before/after checks show no new layout regression; fixing its old fixed-width image/table is a separate decision.

## Schedule and durable state

Cloud schedule is active, every 12 hours in Pacific/Auckland. Next run **4 December 2026 at 02:30 NZDT**, then 14:30. The schedule read-back explicitly includes this managed cloud environment and /workspace; no desktop is selected. The old ChatGPT Sync Zoho Property Prices job is unchanged; Karan can pause it now.

Approvals and clarified 15 exclusions are recorded. The duplicate Slack task is a completed pointer to the canonical sync task; the public read-token alert is closed without rotating/revoking anything. All captured evidence remains redacted. Work history is retained on main; future runs commit there. Routing uses only ten exact Campaign values across nine approved pairs, no extra aliases, unknown intent neutral, standard Zoho once-per-record triggers. No event-ID or atomic ledger gate remains.
