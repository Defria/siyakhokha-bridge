# Changelog

## v0.3.2 (2026-11-28)

### Security fix: please update

Earlier releases saved bill PDFs in `www/siyakhokha_bridge/`. Home Assistant serves that folder at `/local/` without asking anyone to log in, and the files were named after the bill date. Anyone who could reach your Home Assistant and knew or guessed the address could download your municipal bills.

This release:

- Stores bill PDFs privately in `siyakhokha_bridge/<entry_id>/` in the config folder, outside `www`.
- Serves them only through the authenticated route `/api/siyakhokha_bridge/<entry_id>/<id>.pdf`. Dashboard links use signed URLs, so they still open from a normal link.
- Deletes the PDFs older versions left in `www/siyakhokha_bridge/` on startup, and removes the folder if it is empty. Other files are left alone. The log reports how many files were removed.
- Deletes an entry's private PDF cache when the integration entry is removed.

If Spook reported "Files anyone can download: /local/siyakhokha_bridge/", it will clear after you update and restart.

### Fixes

- Opening a bill PDF no longer triggers a full refresh against the Siyakhokha portal. Cached PDFs are served from disk, and a missing one is downloaded on demand.
- `latest.pdf` now works. Before, the per-bill route matched it first, so it always returned "Bill not found".
- If one bill PDF fails to download, the rest of the update still goes ahead instead of failing completely.
- Downloads are checked to be real PDFs and written atomically, so an expired session can no longer leave a broken file in the cache.
- Error responses no longer include internal error details.
- The `Latest Bill PDF URL` sensor state is now the short authenticated route. The signed link is in its attributes.

### Mobile JSON API (from the unreleased 0.3.1)

- Routine polling uses the current Siyakhokha mobile JSON API instead of scraping portal pages.
- Payment, debit-order and batch-order history come from a single API call per refresh.
- A portal session is opened only when needed, for PDF downloads and payment or debit-order submissions.
- The example dashboards format API dates directly.

### Upgrading

1. Update the integration and restart Home Assistant.
2. If you copied an example dashboard, use `HaPdfUrl` for bill links. `LocalPdfUrl` still works and now holds the same signed link. Hard-coded `/local/siyakhokha_bridge/...` links will stop working.
3. `LocalPdfPath` has been removed from bill rows.

