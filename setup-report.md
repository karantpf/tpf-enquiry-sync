# TPF enquiry sync setup report

3 December 2026, Pacific/Auckland. No email was sent and no automation was activated.

## Changed

- Rebuilt from Zoho because no earlier ZIP/report was attached or in the empty repo. Enumerated all 1,583 accessible Contacts templates to identify all 53 in Dans Folder (3992739000110561098). Read full rendered HTML and metadata by ID for all 53; stored baseline snapshots and inventory.
- Built register.json with primary/related URLs, visible price mentions and node locations, live primary-sidebar prices, source excerpts/hashes, matching confidence and explicit unresolved identity flags. Read 44 distinct property URLs; 43 resolved, and the broken legacy /property/quil link returned 404. A page fetch does not establish unit-level inventory. Five initially blocked reads and one later Frankleigh read succeeded on retry.
- Added the requested current related links to all 16 existing listing enquiry templates in Dans Folder. Vardon Road is absent. Every existing price is unchanged; related cards show addresses/links, not new prices. The generic Spreydon template already has its four current related links and was not duplicated or edited.
- Each of the 16 edits has a separate committed fresh pre-edit HTML snapshot. All saves returned SUCCESS; all templates were reopened by ID. Saved subject, folder and category were retained; normalized text, all links and image URLs matched prepared HTML; native greeting/contact/signature/unsubscribe tokens remained intact. See evidence/edit-results.json and semantic-verification.json.
- Rendered all prepared and saved HTML at 800, 320, 375 and 414 pixels: 128 layout/image checks, zero overflow or broken images. Full screenshots retained. Reviewed representative full-length desktop/mobile pages and all changed related-card blocks. No merged preview, inbox test or Zoho UI preview was performed; API persistence and local saved-HTML rendering are distinct from those tests.
- Created an unsent system draft capability check (3992739000251752091), saved a draft edit and reopened it to verify persistence. It remains clearly labelled DO NOT SEND in Draft Templates and is not part of the 53-template folder inventory.
- Read the specified Slack brief. Updated and read back canonical existing Task List item Rec0CPR5UT932, assigned Karan; it carries progress, deduplicated price-hold alerts and approval gates. Older overlapping item Rec0CNKAWLV46 is unchanged. No third job task or disposable test item was created.
- Wrote sync.md with the exact scheduled-run procedure: live checks for all primary/related properties, safe price mapping, committed snapshots before each edit, save verification, related-card removal, deduplicated replacement alerts, primary-route pausing, timeout/missing-page exceptions and last-run.json commits. No schedule was created in this setup.
- Prepared nine INACTIVE LOCAL routing drafts in routing-drafts.json and listed every route/template pair in routing-approval.md. Enumerated exact observed Campaign values over all 7,022 matching Contacts, storing distinct campaign values only, without contact records. Investor, neutral fallback, opt-out, Rosebery precedence and event dedupe requirements are explicit.

## Blocked / held

- Warden, Coe and Forsyth price conflicts remain held. The earlier competing values are unavailable; current live amounts do not settle them. exceptions.md records the hold and the same Slack task alerts Karan. No prices were changed.
- Legacy templates with retired links, missing exact listings or multi-property identity remain explicitly unresolved/held; non-property referral/general templates have no single listing. See the register and appendix below. Do not infer sale status or rewrite their prices automatically. The broken Quill link is an exception, not a sale.
- The Slack connector has no list-item deletion operation. Existing task updates work, so a DM fallback was not used. The requested disposable add/update/delete lifecycle could not be fully verified; creating a test that could not be deleted was avoided.
- Zoho workflow-create schema omits inactive status. Creating active then disabling would violate the instruction. No new rule was created in Zoho; local disabled specs are reviewable drafts, not claims of saved server-side rules.
- Production event deduplication needs a stable upstream enquiry-event ID and atomic claim ledger. Existing Campaign values and Buyer_Type metadata are verified, but alias eligibility and upstream routing identifiers require approval. Workflow order or repeat=false alone cannot guarantee a single email.

## Karan must approve

1. Exclude all nine routes and approved exact aliases from active Auto Generic SP Email Snapshot (3992739000062082200), retaining its out-of-scope fallback (recommended), OR retire it with awareness of that lost fallback. Existing active rule is untouched. New routes remain inactive until duplicate-send tests pass.
2. Review all nine route/alias and neutral/investor selections in routing-approval.md and routing-drafts.json; confirm held event/open-home values remain excluded and approve the upstream event-dedupe design before deployment. Activation is outside this setup.
3. Approve merging Rec0CNKAWLV46 into canonical sync alert/progress item Rec0CPR5UT932.
4. Reconcile Warden, Coe and Forsyth prices before releasing those specific holds.

## Identity exceptions

- 3992739000251788094 — DO NOT SEND - 629 Great South Road, Lot 9 - Sold: Legacy, multi-property or no exact current listing; manual match required before automated edits.
- 3992739000251766105 — 1 Mangahoe Road - Owner Occupier and FHB - Review: Legacy, multi-property or no exact current listing; manual match required before automated edits.
- 3992739000251792041 — Enquiry - Spreydon New Builds - Generic: Generic multi-property route.
- 3992739000062937011 — Budget 2022 First Home Buyers Backup: Legacy, multi-property or no exact current listing; manual match required before automated edits.
- 3992739000191190650 — Referral to Thrive - Financial Plan: Non-property referral/general template; no single primary listing.
- 3992739000163998239 — 48 Tennessee Avenue, Māngere East, Auckland - tease: Legacy, multi-property or no exact current listing; manual match required before automated edits.
- 3992739000138757001 — Mortgage Broker - Chrissy referral: Non-property referral/general template; no single primary listing.
- 3992739000131435228 — Allen Street, Christchurch: Legacy, multi-property or no exact current listing; manual match required before automated edits.
- 3992739000117848191 — July - Top 3 Properties Christchurch: Legacy, multi-property or no exact current listing; manual match required before automated edits.
- 3992739000127182066 — Getting ready for your next purchase: Non-property referral/general template; no single primary listing.
- 3992739000123117502 — House and Land - Spring Grove: Legacy, multi-property or no exact current listing; manual match required before automated edits.
- 3992739000121503260 — Tauranga, Norfolk Rise: Legacy, multi-property or no exact current listing; manual match required before automated edits.
- 3992739000120793026 — 43 Whakatiki Street - Upper Hutt: Legacy, multi-property or no exact current listing; manual match required before automated edits.
- 3992739000120793001 — Completing Q2 2025: Legacy, multi-property or no exact current listing; manual match required before automated edits.
- 3992739000111181108 — Property Factory Introduction email - Affordability Cal: Non-property referral/general template; no single primary listing.
- 3992739000112745556 — Mortgage Broker - Todd Dixon: Non-property referral/general template; no single primary listing.

## Public-page credential exposure

GitHub blocked the first push because captured public TPF listing HTML embeds an Airtable token. The captured evidence and unpublished commit history were sanitized before retrying. Karan was alerted on the existing task to rotate/revoke it and remove the credential from browser-delivered code. No website changes were made. Future public-page capture redacts this token format before writing.
