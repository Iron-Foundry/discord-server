# Changelog

All notable changes to discord-server are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

`pyproject.toml` holds the version and is the single source of truth for it.
Bump with `uv version --bump patch|minor` (or `alpha|beta|rc` for a
prerelease, `stable` to drop the tag). A MAJOR bump is the maintainer's call
and is never made automatically.

## [Unreleased]

### Removed

- Parties: the party panel, the `/party` commands, the party notification DMs and the party models. The panel message the bot posted stays in its channel until someone deletes it.
- The competition schedule and the ballot booth: the scheduled competition polls, the vote buttons and the ballot token models. Another project now owns these systems.

### Added

- The calendar service keeps the website's calendar and the scheduled events of the server equal. It reports all scheduled events to api-backend after each change, and applies the changes staff make on the website. It makes one Discord event for each competition, PVM Frenzy and Tile Race that has not started, with its banner as the cover. It edits that event when the site event changes, puts back a change by hand, and cancels it when the site event is gone. It never changes an event that a member made. Two bots that run at once, as in a deploy, apply a staff change once and compare one at a time, and a leftover copy of a site event is closed. The bot needs the Create Events and Manage Events permissions.
- The frenzy service applies the website's frenzy Discord commands from Valkey `foundry:frenzy_discord`. It builds a read-only info category with #frenzy-rules, #frenzy-standings and #frenzy-announcements. It builds one category per team with `<team>-general`, `<team>-planning` and three voice channels, each open to the team role and staff only. A sync renames the objects after a team rename, keeps the team role equal to the roster, and posts or edits the rules message. A teardown deletes the objects of the event, or of one deleted team.
- Team roles can pin messages in their own frenzy channels.
- Each frenzy team has a `<team>-drops` channel, open to the team role and staff, where the team can type. The bot posts the team's feed lines there (Sent, Approved and Rejected) from the `feed` command. The first sync after an update makes the channel for each team that lacks it.
- A frenzy sync that finds no stored id for a text channel reuses the channel with that name in the team's or the event's category, so a lost id report makes no second channel.
- The frenzy rules channel shows "No rules yet." while the event has no rules.
- When the stored id of the frenzy rules message or standings card is missing or stale, the bot edits its own newest card in that channel. It posts a new one only when the channel has none.
- A frenzy setup claims the objects an earlier setup made when api-backend has no ids for them, so a setup whose report was lost links the existing channels instead of making a second set. A sync never claims a category or a role. An object counts only with the shape the bot gives it: a team category hidden from @everyone with its own bot and team-role overwrites, a team role that is not managed, not the staff role, below the bot's top role and with no permission @everyone lacks, and an info category where @everyone cannot post. An id another event holds (`claimed_ids` in the command) is never claimed, and two teams never claim one object.
- A frenzy setup reports its ids to api-backend after the info channels and after each team, so the site shows its progress while Discord rate limits slow it down.
- On start, the frenzy service asks api-backend for each event that has channels, then syncs it and redraws its standings card. A command published while the bot is down is dropped.
- The frenzy and tile race services start their Valkey listener once. discord.py can fire `on_ready` again after a reconnect, and each call started a second listener.
- A frenzy sync puts each managed object back in shape after a change by hand. It finds the object by id, renames it, moves a channel back into its category, and re-applies the overwrites of the default role, the bot, the team role and staff. An object deleted by hand comes back. A Discord error in the info channels or one team is logged, and the other parts still apply.
- The frenzy standings card in #frenzy-standings: the event heading, a graph of approved and pending points per team drawn with plotly on each update, the top three teams, the other teams, the update time and a link to the site. The bot edits the card in place, posts it again when it is gone, and draws a burst of updates once.
- The shared `core/guild_objects.py`, `core/provision_report.py` and `core/command_channel.py` hold the role, member, overwrite and delete steps, the id report to api-backend, and the Valkey command reader. The tile race service uses them too.

### Changed

- The service loaders live in `core/command_loaders.py` and `core/feature_loaders.py`. `core/service_loader.py` keeps the load order.
- The website address for links is `core/site_url.py`.

### Fixed

- A ticket type with Max open set to 0 has no limit, as the Ticket Config page states. The bot allowed one open ticket.
- A finished Sailing competition showed each gain as a kill count. The competition schedule now counts Sailing as a skill and shows its gains as XP.

### Security

- Ticket and tile race attachments reach Pillow only as JPEG, PNG, GIF, WebP or AVIF. A member can post any file, and most Pillow advisories sit in the decoders of other formats. A TIFF, BMP or other attachment keeps its Discord link and is not converted.
- The locked dependencies take the fixed releases of Pillow (13.0.0), aiohttp, certifi, anyio, urllib3 and multidict.
- setuptools is locked at 84.2.1, past GHSA-xmj3-9gf7-h52w. `upyloadthing` 0.2.1 pins it below 76 but never imports it, so a uv `override-dependencies` entry in `pyproject.toml` lifts the pin.

### Changed

- General, Rank Up and Join CC tickets now grant channel access to the
  Tickets & Support role and ping it on creation, alongside Staff
  (`TICKET_SUPPORT_ROLE_ID`, required).

- The integration suite builds its schema once per worker and empties the tables
  between tests, instead of running `create_all` and `drop_all` around every
  single one. It also takes its Postgres from the test runner when offered
  (`TEST_DATABASE_URL`), carving out its own database so it can run alongside
  the api-backend suite on one shared container.

## [1.4.1] - 2026-08-01

### Fixed

- The submission card no longer presents an "any one of" tile as several
  outstanding requirements. It counted the unticked leaves itself, which cannot
  tell a choice from a checklist; the count and the indented requirement lines
  now both come from api-backend, and the dropdown offers the leaves the API
  marks as still worth proving.

## [1.4.0] - 2026-08-01

### Added

- Roll feedback in each team's own channel: a Components V2 card naming the
  member who rolled, the dice and their total, the tile reached, and that tile's
  title, description, icon and requirements. Traps, bonus rolls and reaching the
  end pad are called out under the tile. A skipped turn says so instead. The
  wording comes from api-backend, so the bot keeps holding no tile race state,
  and a channel it cannot see is logged rather than raised.

## [1.3.1] - 2026-08-01

### Fixed

- The tile race Submit panel is posted on a sync, not only on the first setup.
  An event provisioned before the submissions channel existed can only gain it
  from a sync, which left the new channel empty with no button. Posting is
  idempotent, so an existing panel is never buried under a second one.

## [1.3.0] - 2026-08-01

### Added

- Tile race submissions. Provisioning now builds an event-wide `#submissions`
  channel and posts a persistent Submit panel in it. Pressing Submit asks
  api-backend which tile the caller's team is standing on and which requirements
  still need proof, then opens a private thread for that submission.
- Screenshots posted in the thread are converted to WebP and re-hosted on
  UploadThing before the submission is recorded, so proof outlives the Discord
  CDN link and stays viewable in the website's review queue.
- Approve/Reject buttons in each thread, restricted to staff and persistent
  across restarts via `DynamicItem`. Rejecting takes a reason in a modal, and
  both verdicts apply to every requirement submitted in that thread.

## [1.2.0] - 2026-08-01

### Added

- Tile race commands carry the event's elevated channel permissions, and a sync
  applies them to the channels that already exist. The team role's overwrite is
  reconciled with `set_permissions`, which replaces only that role's entry: a
  channel is never recreated, its history is kept, and an overwrite added by
  hand in Discord survives. An unchanged channel costs no API call.
- `pin_messages` uses Discord's own narrow permission (discord.py 2.7) rather
  than `manage_messages`, so a team can pin without also gaining the ability to
  delete each other's messages. `manage_messages` is its own toggle.

## [1.1.1] - 2026-08-01

### Security

- aiohttp 3.13.1 -> 3.14.3, pillow 12.1.1 -> 12.3.0, idna 3.11 -> 3.18 and
  python-dotenv 1.1.1 -> 1.2.2, clearing 49 Dependabot advisories. Lockfile
  only - no declared constraint moved, and `kaleido==0.2.1` / `plotly<6` are
  untouched, neither being a dependant of any upgraded package.
- setuptools stays at 75.9.1 against advisories GHSA-5rjg-fvgr-3xxf and
  GHSA-h35f-9h28-mq5c, which need 83.0.0. `upyloadthing 0.2.1` caps it at
  `<76.0.0` and is already the latest release, so the cap is upstream's. The
  high advisory is a path traversal in `PackageIndex.download`, reachable only
  when setuptools fetches from a package index, which this bot never does.

### Changed

- The valkey dependency drops its non-existent `asyncio` extra. valkey ships
  `valkey.asyncio` in the base package and provides only `libvalkey` and
  `ocsp`, so `valkey[asyncio]` resolved to the same thing while making uv warn
  on every lock.

## [1.1.0] - 2026-07-31

### Added

- Tile race Discord provisioning, driven entirely from the website's Controls
  tab over Valkey pubsub - the bot registers no slash commands for it. One
  category per event holds a captains channel plus a text and voice channel per
  team, each locked to that team's own role; members get their team role and
  captains get the captains role. Setup and re-sync run the same idempotent
  pass, so a team added after the first build is created on the next sync and a
  renamed team has its role and both channels renamed rather than rebuilt. Role
  membership is reconciled in both directions, so dropping someone from a roster
  on the site takes their channel access away instead of only granting it.
  Deleting one team removes just that team's objects, and teardown removes
  everything the event owns.
- The bot holds no tile race state of its own: every command carries the full
  desired shape and the resulting ids are POSTed back to api-backend with the
  shared service key. A run that fails part-way still reports what it managed to
  create, so a half-built event can be re-synced or torn down rather than
  leaving orphaned roles and channels nothing points at.

## [1.0.0] - 2026-07-28

Versioning baseline. The bot has been in production; 1.0.0 is adopted as the starting point rather than reconstructing its history.
