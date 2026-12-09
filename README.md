# Thailand Tourism Dashboard

Interactive dashboard for Thailand international tourist arrivals, with monthly, quarterly, annual views and MoM/QoQ/YoY growth.

## Online dashboard

After GitHub Pages deploys, open the project page URL shown in the repository Pages settings or the latest `Refresh and Deploy Dashboard` workflow run.

## Data refresh

The GitHub Actions workflow in `.github/workflows/deploy-pages.yml` refreshes the dashboard on the 15th day of every month at 09:17 Asia/Bangkok (`02:17 UTC`) and can also be run manually with `workflow_dispatch`.

## Sources

- MOTS tourism statistics category 411
- data.go.th `stattourism`
- data.go.th `trend_inbound_tourists`
- World Bank `ST.INT.ARVL` annual arrivals API

## Local rebuild

```powershell
python -X utf8 .\work\fetch_tourism_data.py --refresh
python -X utf8 .\work\build_dashboard.py
```

For a requested historical reporting endpoint, add `--through-month 2026-09`
to the fetch command, or set the manual workflow's `through_month` input.
This retains the latest official revisions through that month. Push deployments
reuse the reviewed cutoff recorded in `outputs/source_metadata.json`. Scheduled
runs leave the input empty and continue to fetch the latest available month.

## Pre-deployment UI gate

Every push, monthly scheduled run, and manual refresh tests the newly built
dashboard in an isolated loopback server before uploading a Pages artifact.
Playwright checks desktop/mobile widths (1440, 768, 390, 320), graph labels,
text overflow, both charts, point selection, country/continent filters,
period/growth modes, and returning to the national view. Negative tests verify
that overlap, overflow, missing charts, broken filters, and JavaScript errors
are rejected. Playwright is pinned by `package-lock.json`.

A failed test stops the build, skips deployment, and leaves the published site
unchanged. Screenshots and JSON diagnostics are retained as a GitHub Actions
artifact for 14 days. The existing URLs, local shortcut, and monthly schedule
remain unchanged.

```powershell
npm ci
npx playwright install chromium
python tests/run_browser_qa.py --suite guards
python tests/run_browser_qa.py
```

The manual workflow's `ui_failure_probe` option deliberately overlaps labels
only in the test browser. It must fail before Pages upload/deployment; it never
edits the candidate HTML or the live dashboard.
