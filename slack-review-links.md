# Slack review-link policy

Karan reported dead links shared in Slack on14December2026. This concerns review/navigation URLs posted in Slack, separately from URLs inside email bodies.

Use the Zoho review format directly observed in Karan/Jonathan's earlier manually shared links:

`https://crm.zoho.com/crm/org689609262/settings/templates?type=email&templateId=NUMERIC_ID`

Generate it with scripts/slack_review_links.py. Do not add action=edit or invent another preview/editor route. Confirm the ID/name/folder using Zoho GET-by-ID before first sharing it. This proves template identity/access,not that a logged-in browser deep link opens correctly. The Cloud browser currently fails before connection; signed-outHTTPsign-in is not successful template verification. Keep that limitation explicit until a real signed-in UI check is possible.

Use the exact template name and ID as a search fallback (Setup > Customization > Templates > Email,then the recorded folder). Share one plain review URL per line,or a plain URL in a table cell. Do not encode Markdown label pipes/backslashes into the URL,do not use shortened links,and do not assume a Markdown link label verifies the destination. Read the posted message back and inspect the full resulting target/ID;table-only structured records can omit cells,so also read the rendered channel transcript or canonical comment text.

Use the Slack List URL actually returned by slack_read_list:
https://thepropertyfactory.slack.com/lists/TFNM2DMFE/F0CJN2VCK63
Do not append the unverified record_id query. The audit record remains Rec0CPR5UT932.

Do not present known404 diagnostic URLs as working review links. Keep failedoriginalURLs in code/plain diagnostic text with404status,alongside an actual verified current template/listing reference. Do not infer Sold or choose a replacement from a broken link. Preserve affected-template tables,held statuses and original property context.

Repair historical agent-authored posts in place when permitted;preserve their original substantive content/status and thread replies. Do not edit other people's messages. Four historical edits were rejected by automatic review as reopening held/deferred issues;those originals were left unchanged. A clean corrected review-link index was posted instead,without restating the held issues. Do not retry/bypass rejected edits. No template content/prices/routes/sends were changed during this navigation-link repair.
