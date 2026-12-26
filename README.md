# Sports Centre for Home Assistant

A personal live sports dashboard with competition-wide football and NHL scores, rotating scoreboard, scrolling headlines, and match events. No separate server or paid API key needed.

**Version 1.0.0.** Live data depends on publicly accessible, unofficially documented upstream feeds, which may be incomplete or change. API access and updates are not guaranteed. The new card has been tested in Chromium with simulated scores.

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

## Updating from earlier versions

In HACS, open Sports Centre and use the update action or **⋮ → Redownload**. Select v1.0.0. Restart Home Assistant and reload the dashboard to refresh the bundled card. Existing YAML and sensors are compatible.

## Live indicators and sections

Use **Fixtures**, **Scoreboard** or **Events** to collapse and reopen sections. The featured game stays visible. Hiding the rotating league scoreboard pauses its rotation and frees the full width for the match centre. Choices are saved in this browser for cards with the same title and entity list.

- Football shows a red card beside the team and a count for multiple dismissals. Direct reds and explicit second yellows count during live play. A complete updated event list can correct the count.
- NHL shows PP (power play), PK (penalty kill), EN (empty net) and DP (delayed penalty) when supplied. Strength is home versus away. Skater counts alone never trigger a penalty label.
- The PP timer uses the NHL situation clock. It estimates elapsed time for up to 20 seconds after a running-clock report, pauses on a stopped clock and resynchronises on updates. Indicators depend on feed coverage and may lag live play.

## Matchday controls

- Open **★ Favourites** and tick teams from the current fixtures. Choices persist in this browser for cards with the same title, entities and defaults. Browser selections override YAML defaults. Live favourites take priority and rotate among themselves. Otherwise all live games rotate every 15 seconds. Without live games the first sorted fixture is featured.
- Tap a match in either scoreboard to pin it, even before kick-off. Tap it again or use **Unpin**. Changing sport, competition or **Live only** clears the pin and pending alerts.
- Score increases in the selected games trigger a seven-second goal banner and temporarily feature the match unless pinned. Alerts are local to the open dashboard and follow the feed refresh interval. Initial scores and repeated scorelines are silent. Corrections, missed updates and shootouts can affect detection.
- Select **TV mode** for larger text. Use the fullscreen button on supported devices. Colours and logos depend on feed coverage. Reduced motion follows the device setting.

Optional card settings (at the same indentation as `page_size`) include

```yaml
featured_seconds: 15
goal_alerts: true
tv_mode: false
favourites:
  - Hull
  - Liverpool
```

Use the exact displayed team names. The existing `rotation_seconds` still controls the side scoreboard independently.

## Club badges

Home Assistant downloads team and competition artwork in the background and shares it across dashboards. The first load can show abbreviations while images download. Scores continue polling independently. Home Assistant needs HTTPS access to ESPN’s image CDN and NHL assets. The integration tries the supplied badge, alternate artwork and ESPN’s soccer image by team ID.

The cache lives in `sports_centre_badges.sqlite3` in the Home Assistant configuration directory. During feed updates it checks successful downloads after 30 days, retries failures after 24 hours, keeps the last working image during outages and prunes entries unused for 90 days. The images are public to anyone with their local content URLs. Each download is limited to 1 MiB. Cached artwork still needs a fixture to display.

To recheck all current badges, open **Developer tools → Actions** and run **Sports Centre → Refresh badges** (`sports_centre.refresh_badges`) as an administrator. Downloads run in the background.

### Optional TheSportsDB lookup

If primary team images fail, Sports Centre can search TheSportsDB for an exact club and sport match. To enable it, check that your plan allows personal caching, then enter your own v1 API key under **Settings → Devices & services → Sports Centre → Configure**. Run **Refresh badges** afterwards. The key is stored in the Home Assistant config entry. Team names are sent to TheSportsDB only when enabled. Allow HTTPS access to www.thesportsdb.com and its image hosts. Lookup starts are spaced at least three seconds apart. Coverage varies, including for Tamworth and Kidderminster Harriers. Removing the key stops future lookups after any running batch finishes. Existing images expire normally.

### Manual overrides

Manual overrides bypass the automatic cache. If none loads, a shield shows the club abbreviation. To use your own images, place them in Home Assistant’s `/config/www/badges/` folder and add this optional setting alongside `page_size`. Match the displayed names exactly. Overrides take priority and can also use HTTPS URLs.

```yaml
badge_overrides:
  Tamworth: /local/badges/tamworth.png
  Kidderminster: /local/badges/kidderminster.png
```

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
- Live NHL scores poll about every 15 seconds and football about once per minute; imminent kickoffs every minute; quieter competitions and headlines every 10 minutes. Failed feeds back off and retain last known data in memory.
- England/London display timezone, recent events and score change highlights. Events vary with upstream coverage; NHL indicators use the scoreboard situation, without individual penalty histories or full play-by-play.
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

Tests require aiohttp and Pillow (both included in Home Assistant Core). Run `python -m unittest discover -s tests`; JS syntax: `node --check custom_components/sports_centre/www/sports-centre-card.js`. The tests use synthetic feed fixtures and do not require a running Home Assistant instance.

Optional frontend regression checks with Python Playwright and Chromium installed run via `python tests/card_smoke.py`.

Run `PYTHONPATH=. python tests/ha_badges_smoke.py` with Home Assistant Core 2025.1.4 for the coordinator and action checks with simulated feeds.
