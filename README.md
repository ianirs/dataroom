# Lulubit — Investor Data Room

Static site served by GitHub Pages. `index.html` is self-contained (data, styles and charts embedded).

## Files
- `index.html` — the data room. Rebuilt by the pipeline; do not edit by hand.
- `config.js` — site settings: Google Sheet endpoint for visitor emails and GA4 ID. Safe to edit on GitHub.
- `apps-script/Code.gs` — Google Apps Script that writes visitor emails (EMAILS DATAROOM) and per-visit engagement (VISITAS DATAROOM: active time, scroll depth, sections seen, interactions) into the Google Sheet.
- `pipeline/` — `extract.py` (reads the DATAROOM Google Sheet export + `bq.json` from BigQuery) and `build.py` (injects data into the template `pipeline/index.html`). SQL files hold the BigQuery queries (`PRODUCTS_SQL.sql` feeds the Products section).
- `CNAME` — custom domain for GitHub Pages (added when `dataroom.lulubit.app` is configured).

## Refresh
1. Export the Google Sheet "LULUBIT - DASHBOARD - DATAROOM INTERNO" as `dash.xlsx`.
2. Run the SQL files in BigQuery (project `lulubitapp`) and update `pipeline/bq.json`.
3. `python3 pipeline/extract.py dash.xlsx pipeline/data.json --companies N --bq pipeline/bq.json`
4. `python3 pipeline/build.py pipeline/index.html pipeline/data.json index.html`
5. Commit and push to `main`. GitHub Pages redeploys in about a minute.
- `disposable.txt` — disposable-email domain blocklist used by the email gate (from github.com/disposable-email-domains/disposable-email-domains). Refreshed by the daily task.
