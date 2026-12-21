# Unsent GFW Data API access clarification

**Draft only. Do not send without the owner's explicit authorization.** The published API key guide identifies gfw@wri.org as a contact for quota questions.

Subject: HTTP 403 on a bounded integrated-alert coordinate query

Hello Global Forest Watch team,

I am assessing the GFW Data API for ForestProof, a small owner-run research project. We are not treating alerts as proof of illegal activity. Our research rectangle is provisional and is not an official forest boundary. I am not including its coordinates or any API key in this message.

On 21 December 2026, three calls to the pinned `gfw_integrated_dist_alerts/v20261220` query endpoint returned HTTP 403 when requesting raster point rows. The smallest request selected only `latitude`, `longitude`, alert date, and confidence, with a 25-row limit. Earlier requests using the same locally stored research key succeeded when selecting only date/confidence fields from `latest`, and when returning grouped date/confidence aggregates for exact releases. The key was created with an empty domain allowlist (`domains: []`). Failed response bodies were not retained. No data was saved from the refused requests.

Could you clarify:

1. Are the `latitude` and `longitude` fields available to this kind of API key for read-only raster queries, or does coordinate-level access require a different account permission or tier?
2. Is there a known request-format, client, or header requirement for this coordinate query when the key has no allowed domains?
3. What non-secret diagnostic or support reference can identify why the requests return HTTP 403?
4. What are the current API free allowances, request/rate limits, costs, and any overage charges for an owner-run research project?
5. What attribution and retention/redistribution terms apply to API responses and derived observations?
6. Is a similarly small, documented query supported for WUR RADD coverage cells, and how should those rows be queried?

Thank you.
