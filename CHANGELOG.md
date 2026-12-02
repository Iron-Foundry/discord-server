# Changelog

All notable changes to discord-server are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

`pyproject.toml` holds the version and is the single source of truth for it.
Bump with `uv version --bump patch|minor` (or `alpha|beta|rc` for a
prerelease, `stable` to drop the tag). A MAJOR bump is the maintainer's call
and is never made automatically.

## [Unreleased]

### Security

- Ticket and tile race attachments reach Pillow only as JPEG, PNG, GIF, WebP or AVIF. A member can post any file, and most Pillow advisories sit in the decoders of other formats. A TIFF, BMP or other attachment keeps its Discord link and is not converted.
- The locked dependencies take the fixed releases of Pillow (13.0.0), aiohttp, certifi, anyio, urllib3 and multidict. setuptools stays at 75.9.1, because `upyloadthing` 0.2.1, its latest release, holds it there.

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
