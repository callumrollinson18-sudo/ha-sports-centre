# Sports Centre for Home Assistant

A personal live sports dashboard with football, NHL, NBA, WNBA, NFL and MLB scores, rotating scoreboard, scrolling headlines, and match events. The default sports require no account. Optional CricketData, SportsAPI Pro and API-Sports feeds require provider keys.

**Version 1.3.3.** Live data depends on publicly accessible, unofficially documented upstream feeds, which may be incomplete or change. API access and updates are not guaranteed. The new card has been tested in Chromium with simulated scores.

## Install with Home Assistant Marketplace

1. In Home Assistant, open **Marketplace** and find **Custom repositories**.
2. Add `https://github.com/callumrollinson18-sudo/ha-sports-centre` as an **Integration**.
3. Find **Sports Centre** in **Marketplace** and download the latest release.
4. Restart Home Assistant.
5. In Settings > Devices & services > Add integration, select Sports Centre, select competitions and optionally headlines.
6. Create a new dashboard. The card loads itself from the integration; no separate dashboard resource is required.

## Migrating from the original manual installation (0.1)

1. Back up Home Assistant.
2. Remove the old **dashboard resource** at Settings > Dashboards > three-dot menu > Resources: `/local/sports-centre-card.js?v=1` (or the matching old /local URL). Do not remove the Sports Centre integration or dashboard.
3. Add this repository to **Marketplace** as an **Integration** and download Sports Centre. If prompted, confirm replacement after backing up. If existing files block installation, move only `custom_components/sports_centre` to a backup directory **outside** `custom_components` and retry. Keep your integration entry.
4. Restart Home Assistant and hard refresh your browser (Ctrl+F5). Your existing dashboard YAML and integration settings remain unchanged. The old JS file in /config/www is no longer used; you can remove it once the migration is working.

## Updating from earlier versions

Open **Marketplace → Sports Centre** and install the latest release. Restart Home Assistant and reload the dashboard to refresh the bundled card. Existing YAML and sensors are compatible.

## Choose sports and competitions

Open **Settings → Devices & services → Sports Centre → Configure**. Tick individual leagues, keep at least one selected and submit. Home Assistant reloads the integration. New installations have the same selector during setup. Upgrading preserves your previous choices.

The default card shows All sports and one tab per configured sport, even when no fixtures are available or some sensors are still loading. If you see only the old tabs after upgrading, restart Home Assistant and fully reload your browser or companion app. Remove obsolete manually registered Sports Centre dashboard resources if present. Use **Basketball** and the competition dropdown to switch between NBA and WNBA. If your YAML explicitly restricts `entities`, add the new sensors to that list. The default dashboard discovers them automatically.

These optional ESPN Site API feeds need no score API key. The routes follow the [unofficial ESPN client](https://www.npmjs.com/package/@alex-kaffetzakis/espn-api). Free access has no uptime guarantee. The four new feeds have been tested with simulated responses only.

| Sport | Competition and scoreboard | Display |
| --- | --- | --- |
| Basketball | [NBA](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard) and [WNBA](https://site.api.espn.com/apis/site/v2/sports/basketball/wnba/scoreboard) | Points and quarter |
| American football | [NFL](https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard) | Points and quarter |
| Baseball | [MLB](https://site.api.espn.com/apis/site/v2/sports/baseball/mlb/scoreboard) | Runs and inning |

Quarter, inning and clock text follow the provider. Off-season scoreboards can be empty. Score increases appear in the event list. Goal banners remain specific to football and NHL.

### Combining feeds

Leave **Merge duplicate fixtures** enabled to see one dashboard fixture when multiple feeds agree on sport, competition, team names (including common aliases) and kick-off within 15 minutes. Known league nicknames and unique team initials can match across feeds. Conflicting countries, unknown teams or ambiguous matches can remain separate. The competition filter can still show the fixture under either feed. Individual Home Assistant sensors retain their own records.

Keyless scores take priority at the same game stage by default. A healthy provider can take over when another fails. Supplementation fills missing badges and adds statistics and match events where available. **Automatically pair** is opt-in and adds the corresponding API-Sports schedule to selected ESPN and NHL competitions. Worldwide schedules may include additional leagues. The conservation option polls paired services hourly.

Football competitions show their country or region in setup. Multi-country feeds show competition geography on the dashboard when supplied or recognised, including domestic cricket and cross-border rugby. Unknown locations are left blank.

### Optional accounts

Select a feed during setup or in **Settings → Devices & services → Sports Centre → Configure** and enter the corresponding key in its masked field. Leave all key fields blank if you only use ESPN and NHL scores.

| Selection | Get a key | Coverage |
| --- | --- | --- |
| Pro schedules | [SportsAPI Pro](https://sportsapipro.com/docs/introduction) | Football, basketball, baseball, American football, ice hockey, Rugby League, Rugby Union and cricket. Private dashboards only. |
| Cricket | [CricketData](https://cricketdata.org/) | First page of current matches, including available innings, wickets and overs. The main score shows each side’s latest matched innings. |
| API-Sports | [API-Sports dashboard](https://dashboard.api-sports.io/register) | Choose Football, AFL, Baseball, Basketball, Formula 1, Handball, Ice hockey, MMA, NBA, NFL, Rugby Union, Rugby League or Volleyball. |
| Alternative badges | [TheSportsDB](https://www.thesportsdb.com/api.php) | Optional v1 badge lookup, independent of the score feeds. |

**SportsAPI Pro** requires its own key in Configure. Select only the Pro schedules you want. Both rugby codes share one request. The documented free allowance is 100 requests per UTC day across all sports. The integration spaces polls to target at most 90 daily requests in continuous operation by default. Reloads, restarts and other apps can use extra calls. The shared diagnostic sensor shows remaining requests when headers are available. Keep data private and review [data rights](https://sportsapipro.com/docs/data-rights) before use.

**Rugby League** is a new selection under **Settings → Devices & services → Sports Centre → Configure**. The original rugby selection maps to Rugby Union. Select both to see separate tabs sharing one daily allowance and one request per refresh. The integration recognises competition names such as NRL, Super League and State of Origin. Unrecognised names default to Union. Coverage depends on the provider and ambiguous names can be misclassified.

**Formula 1** can use [Jolpica](https://github.com/jolpica/jolpica-f1) without a key. Choose Formula 1 in the API-Sports group. By default Sports Centre tries Jolpica first and can fall back to API-Sports with a saved key. Turn off keyless preference to try API-Sports first for recent results. Jolpica provides this season’s schedule and championship standings, without race results or live timing. Session times are UTC. NFL uses ESPN as backup if the API-Sports request fails and ESPN NFL is not already enabled.

One shared API-Sports key covers the selected services. Existing rugby keys work automatically. Leave the key blank when editing to keep it. Deselect all API-Sports services to remove it. Enable only services covered by your plan. Automatic pairing requires an API-Sports key. Disable it before removing the key.

Account feeds are experimental snapshots without headlines. Live responses, subscription coverage and free plans remain unverified. Each game service shows up to 16 fixtures for the UTC date, prioritising live games then nearby starts. Volleyball includes sets and MMA shows winners when supplied. Football requests statistics for one live fixture per refresh. Formula 1 shows sessions, recent results and top ten rankings when available, without live timing.

CricketData and API-Sports game feeds normally refresh every 30 minutes (about 48 requests per day, up to 96 for football). Formula 1 refreshes every three hours with up to five calls. Failures back off for at least an hour. Each API-Sports service has a requests remaining diagnostic sensor. Daily headers control polling and zero pauses calls until UTC midnight. Missing headers mean unknown allowance. The local request count resets at UTC day change or HA restart. Reloads and restarts can add requests.

Home Assistant stores keys in the integration’s options. Protect configuration backups. A blank field keeps a saved key. Deselect a score feed and save to remove its key. Use the separate removal checkbox for TheSportsDB. A missing key blocks setup only for its selected sport. Provider access is checked on the first refresh. CricketData receives the key as a query parameter over HTTPS, so redact request URLs before sharing network logs.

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
- Live NHL scores poll about every 15 seconds and live ESPN scoreboards about once per minute; imminent kickoffs every minute; quieter competitions and headlines every 10 minutes. Failed feeds back off and retain last known data in memory.
- England/London display timezone, recent events and score change highlights. Events vary with upstream coverage; NHL indicators use the scoreboard situation, without individual penalty histories or full play-by-play.
- Right-hand scoreboard auto-rotates through leagues and pages. Main list prioritises live games and today's fixtures/results.
- BBC Football and selected ESPN league headlines; feeds attributed in the ticker.

## Troubleshooting

In Developer tools > States, search for `sensor.sports_centre`. Inspect `matches`, `stale`, `updated` and `error`. An HTTP status code indicates the upstream rejected the request. If card is not found, restart Home Assistant and hard refresh the browser; check that the old resource was removed when migrating.

In HA, keep your configuration backup. To reduce Recorder database growth optionally exclude `sensor.sports_centre_*` using `recorder.exclude.entity_globs`; merge this into existing recorder YAML instead of adding a duplicate recorder section.

The bundled card is served without secrets; no tokens, credentials or personal data are stored in the repository.

## Source endpoints
- ESPN football: `https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard`
- NHL: `https://api-web.nhle.com/v1/score/now`
- Headlines: BBC Football RSS and ESPN league news at the corresponding ESPN score URL with `news` in place of `scoreboard` (NHL uses `hockey/nhl/news`).

[Changelog](CHANGELOG.md) · [Report an issue](https://github.com/callumrollinson18-sudo/ha-sports-centre/issues)

Tests require aiohttp and Pillow (both included in Home Assistant Core). Run `python -m unittest discover -s tests`; JS syntax: `node --check custom_components/sports_centre/www/sports-centre-card.js`. The tests use synthetic feed fixtures and do not require a running Home Assistant instance.

Optional frontend regression checks with Python Playwright and Chromium installed run via `python tests/card_smoke.py`.

Run `PYTHONPATH=. python tests/ha_badges_smoke.py` with Home Assistant Core 2025.1.4 for the coordinator and action checks with simulated feeds.
