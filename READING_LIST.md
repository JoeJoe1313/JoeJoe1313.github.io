# Automatic Goodreads updates

The **Pelican Build & Deploy** workflow checks Goodreads once during each deployment, immediately before building the site. A push to `master` or a manual run of the workflow triggers the check. Changes you make on Goodreads appear with the next successful refresh and deployment.

The refresh reads the public “Currently Reading” and “Favourite” bookshelf widgets and Joana’s public quotes page. It validates both shelves before replacing the reading list in the build workspace. The quotes are separate: if they can't be read, the shelves are still updated, the saved quotes stay, and the build logs a warning. New books use the cover supplied by the widget when available. For each book missing a summary, the refresh reads up to 25 words from its Goodreads description. It reuses saved excerpts across shelves and builds. If a description is unavailable, the book keeps its Goodreads link and the next refresh tries again.

GitHub Actions caches the reading list between builds. If a shelf is unavailable or incomplete, the build logs a warning and uses the cached list, or the copy in `content/data/reading-list.json` if the cache is unavailable. The **Refresh Goodreads shelves and quotes** step in the deployment log shows what happened.

Goodreads may answer the quotes page with an empty bot challenge (HTTP 202), as it has since December 2026. New quotes don't appear while that lasts.

For a local preview, run `uv run python scripts/sync_goodreads.py` to refresh the list, then `make html` to render `output/interests.html`.
