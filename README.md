# Sports Centre for Home Assistant

A personal live sports dashboard with competition-wide football and NHL scores, rotating scoreboard, scrolling headlines, and match events. No separate server or paid API key needed.

**Version 0.2.0 — early prototype.** Live data depends on publicly accessible, unofficially documented upstream feeds, which may be incomplete or change. API access and updates are not guaranteed. The ESPN fix has been syntax checked, but must still be verified on a real Home Assistant instance.

## Install with HACS

1. In Home Assistant, open HACS > three-dot menu > Custom repositories.
2. Repository: `https://github.com/callumrollinson18-sudo/ha-sports-centre`. Type: **Integration**.
3. Add, find Sports Centre in HACS, and download the current version (default branch if no release is available).
4. Restart Home Assistant.
5. In Settings > Devices & services > Add integration, select Sports Centre, select competitions and optionally headlines.
6. Create a new dashboard. The card loads itself from the integration; no separate dashboard resource is required.

## Migrating from the original manual installation (0.1)

1. Back up Home Assistant.
2. Remove the old **dashboard resource** at Settings > Dashboards > three-dot menu > Resources: `/local/sports-centre-card.js?v=1` (or the matching old /local URL). Do not remove the Sports Centre integration or dashboard.
3. Add this GitHub repository to HACS as an Integration and download. If HACS asks to replace the old files, confirm after backing up. If HACS refuses because files already exist, rename only `custom_components/sports_centre` to a backup directory **outside** custom_components, then download via HACS. Do not delete your config entry.
4. Restart Home Assistant and hard refresh your browser (Ctrl+F5). Your existing dashboard YAML and integration settings remain unchanged. The old JS file in /config/www is no longer used; you can remove it once the migration is working.

## Dashboard

In a new dashboard's raw configuration editor, use:

```yaml
title: Sports Centre
views:
  - title: Live Sports
    path: live
    type: panel
    cards:
      - type: custom:sports-centre-card
        title: Sports Centre
        page_size: 12
        rotation_seconds: 12
```

Or add a manual card in an existing dashboard:

```yaml
type: custom:sports-centre-card
title: Sports Centre
page_size: 12
rotation_seconds: 12
```

## Data and features

- Football: Premier League, Championship, League One, League Two, National League, FA Cup, Carabao Cup, Champions League and Europa League.
- NHL: live scores and next available schedule if current scoreboard is empty.
- Live competitions poll approximately once per minute; imminent kickoffs every minute; quieter competitions and headlines every 10 minutes. Failed feeds back off and retain last known data in memory.
- England/London display timezone, recent events and score change highlights. Events vary with upstream coverage; NHL penalties and full play-by-play are not implemented.
- Right-hand scoreboard auto-rotates through leagues and pages. Main list prioritises live games and today's fixtures/results.
- BBC Football and ESPN NHL headlines; feeds attributed in the ticker.

## Troubleshooting

In Developer tools > States, search for `sensor.sports_centre`. Inspect `matches`, `stale`, `updated` and `error`. An HTTP status code indicates the upstream rejected the request. If card is not found, restart Home Assistant and hard refresh the browser; check that the old resource was removed when migrating.

In HA, keep your configuration backup. To reduce Recorder database growth optionally exclude `sensor.sports_centre_*` using `recorder.exclude.entity_globs`; merge this into existing recorder YAML instead of adding a duplicate recorder section.

The bundled card is served without secrets; no tokens, credentials or personal data are stored in the repository.

## Source endpoints
- ESPN football: `https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard`
- NHL: `https://api-web.nhle.com/v1/score/now`
- Headlines: BBC Football RSS and ESPN NHL news.

[Changelog](CHANGELOG.md) · [Report an issue](https://github.com/callumrollinson18-sudo/ha-sports-centre/issues)

Tests: `python -m unittest discover -s tests`; JS syntax: `node --check custom_components/sports_centre/www/sports-centre-card.js`. The tests use synthetic feed fixtures and do not require a running Home Assistant instance.
