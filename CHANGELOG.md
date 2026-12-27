# Changelog

## 1.3.3
- Match competition and team aliases across sports, retain fixture identities during feed switches and suppress repeated events.

## 1.3.2
- Match NHL nicknames with full team names across feeds and treat NHL region labels consistently.

## 1.3.1
- Keep fixtures first in All sports. Show the race weekend and standings only when Formula 1 is the sole sport in view.

## 1.3.0
- Merge overlapping games and alerts on the dashboard. Add controls for pairing, failover, data supplementation and request frequency.
- Support optional SportsAPI Pro schedules with one shared allowance and a masked key field.
- Show competition countries and regions where known.
- Add Rugby League alongside Rugby Union using a shared API-Sports request. Enable Rugby League in Configure after upgrading.
- Add a Formula 1 weekend and standings view with a keyless Jolpica fallback.
- Query NFL by date, use ESPN as backup and explain provider failures on the dashboard.

## 1.2.1
- Use the most recently updated available sensor for sport tabs so an older selection cannot hide newly enabled sports during a reload.

## 1.2.0
- Select from 12 experimental API-Sports services with one key. Existing rugby keys carry over.
- Add daily allowance sensors and slow polling as remaining requests drop.
- Display Formula 1 schedules and rankings, volleyball sets, MMA results and selected football statistics.

## 1.1.1
- Use configured competitions to populate sport tabs and the competition menu during partial sensor loads.
- Keep selections visible on empty match days and return to All sports when the active sport is removed.

## 1.1.0
- Add optional CricketData and API-Sports rugby union snapshots, with masked keys and signup links in setup and Configure.
- Add optional NBA, WNBA, NFL and MLB scoreboards and sport filters.
- Select leagues in initial setup or Configure. Preserve existing choices during upgrades.
- Limit headline requests to selected competitions and interleave sources in the ticker.

## 1.0.0
- Add football dismissal counts and NHL situation labels, strength and power-play timers across all three match views.
- Allow fixtures, rotating league scoreboard and events to collapse independently. Remember selections locally.
- Poll live NHL scores approximately every 15 seconds.

## 0.3.2
- Cache team and competition badges in Home Assistant across devices and restarts.
- Refresh after 30 days, retry failures after one day, retain working artwork on errors and prune after 90 unused days.
- Add an admin refresh action and optional TheSportsDB lookup for missing team badges.

## 0.3.1
- Try alternate football badges and support optional card overrides. Show a club abbreviation when artwork is unavailable (issue #1).

## 0.3.0
- Added browser favourites, rotating featured games, pinning, competition and live filters.
- Added queued goal banners and temporary match highlights with pin priority.
- Added team gradients, larger badges, league logos, TV mode, transitions and ticker changes.
- Added simulated browser checks. Existing dashboard configuration remains compatible.

## 0.2.0
- HACS-compatible integration structure.
- Dashboard card bundled and automatically loaded with a versioned URL.
- Football requests use unfiltered ESPN scoreboard endpoints, as validated on the user's PC.
- Include exact HTTP error codes, with longer retry delays for 403 and 429.
- Prioritise live matches and today's results before later fixtures.
- Existing Sports Centre configuration and sensor IDs remain unchanged.

## 0.1.0
- Initial prototype: nine football competitions, NHL, rotating scoreboard, headlines, match events, and score-change highlights.
