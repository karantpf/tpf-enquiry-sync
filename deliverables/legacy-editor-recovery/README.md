# Background maintenance for legacy Zoho templates

The Zoho connector returned NOT_SUPPORTED on a link-only save to Bayfield (3992739000188322344), even with the original template format preserved and no content_type override. Read-back confirmed the original link remained. The Cloud browser again failed before it attached to Zoho with “the gaas-browser node_repl sandbox cannot be disabled.” Cloud diagnostics had no retained capture for the failure.

## Pilot

The Bayfield pilot source changes the one broken image-click link to the exact Bayfield listing. Local checks confirm that the visible text, image references and all other hyperlinks are unchanged. The remaining five templates have exact destination and folder mappings in scope.json. Zoho returned HTTP 204 on association lookups for all six. That response provides no evidence of linked workflows and does not account for people who select a template by name.

Bayfield’s source uses three embedded images. Their original Zoho identifiers are bound to the existing template. Before creating the pilot, retrieve the same images and verify that the new HTML template can reference them durably in the same folder. Preview URLs alone are insufficient. If an image cannot be preserved, stop the pilot before switching usage.

After approval, create one unsent HTML pilot with a distinct name in Sales Team Templates. Compare the rendering at 800 and 375 px and verify the exact image link, original images, subject, prices, merge fields and remaining links. Then exercise a meaningful connector update and read the new version back. A successful create alone does not prove the scheduled job can maintain it. Confirm staff can find the new template before adding it to the scheduled scope. Keep the existing version available during the pilot. Apply the same acceptance checks to each further migration before any production switch.

## In-place support request draft

Can Zoho CRM update the image-click href in an existing legacy drag-and-drop email template while retaining its template ID and embedded images? Template 3992739000188322344 returns NOT_SUPPORTED on a minimal update with content and version_description. The request omitted content_type. Read-back shows the previous version remained saved. Please identify a supported endpoint or an in-place migration path writable by the API.

A Cloud browser repair would restore a possible manual save path. It would still need verification in a scheduled run before it could be considered an unattended maintenance solution.
