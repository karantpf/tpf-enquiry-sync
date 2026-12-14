# Legacy Zoho templates rebuilt as HTML

Six replacement templates are saved in Zoho as HTML in their original folders and Contacts module. Each has a distinct name ending in `- HTML` and a new template ID. The original records are preserved. Zoho returned no associations for those originals. This covers the new template versions without linking them to workflows or changing which version staff select. No emails were sent.

[Open the replacement manifest](replacements.json) for exact old and new IDs, Zoho review links, listing destinations, verification evidence and price scope. The seven approved image-click links now go to the exact listings in the six replacements. TPF's Webflow image library serves byte-identical copies of the original embedded assets. Original subject, visible copy, prices, merge fields and link destinations outside the approved changes were preserved. The Bayfield exterior image also received descriptive alternative text.

## Connector test and scheduled maintenance

The connector created Bayfield as HTML, then updated the new template's exterior image alternative text and returned the exact saved HTML on read-back. The other five are the same supported HTML type. Price maintenance uses the new IDs, rechecks the exact live listing, snapshots before each update and verifies after saving. Bayfield, Oxford cloned marketing and Rosebery are enrolled for mapped price changes. Oxford Kim, Fitzgerald marketing and Mountain View Stage 1 retain the existing edit holds and are read-only while those holds apply.

The original legacy editor still rejects API saves. Its IDs remain in the audit record because staff may still select them. For any actual sending workflow, confirm and record which new ID it uses before marking the old ID replaced in production. Where staff select templates by name, use the version ending in `- HTML`. The other legacy templates in the wider library are outside this migration.

## Quality checks

The saved templates rendered the same as the prepared rebuilds at 800 and 375 px, with all images loaded. The legacy design itself uses a fixed 600 px table and overflows a 375 px viewport. That layout was preserved for this link-only migration. Link verification accepts a redirect from the legacy TPF domain only when it lands on the same exact property slug, or when the original logo already points to the brand homepage.

## Haverstock marketing version

Karan separately approved rebuilding 111 Haverstock Road as HTML. The new version in Sales Team Templates uses the live $750,000 asking price, a verified Haverstock hero and its correct listing link. The original marketing record remains selectable. The new ID is enrolled for price maintenance and carries over the fixed-width legacy layout. See the replacement manifest for the exact records and QA evidence.
