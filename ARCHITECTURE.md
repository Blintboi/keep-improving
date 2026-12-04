# Architecture

## Browser observation freshness (2.50.3)

Website observations carry the time at which the extension sampled the active
tab. Native foreground samples retain an in-memory last-contradiction time per
browser. An observation preceding a proven app switch/lock cannot be reused on
return, even if its HTTP request arrives late. Newer observations are accepted
immediately; visit duration and return-gap thresholds are unchanged. Missing
native process information is not treated as proof of an application switch.
Older browser reports cannot overwrite newer ones or renew their expiry lease.
The extension invalidates a pending observation when a tab/window event occurs
during asynchronous work, then uses the existing immediate rerun mechanism.
Legacy workers without the optional timestamp remain compatible until reload.
No extra polling, history rewriting or synchronization-schema change is used.

## Tasks and dated completion history (2.50.0 / Android 0.7.0)

`todos.py` and `PhoneTodos` persist the same task-field and dated-receipt
registers in SQLite. Lamport clocks and device IDs resolve concurrent edits;
independent title, order, completion and promise fields do not overwrite each
other. A main-task check atomically completes its known children; child checks
never implicitly check a parent. Sibling ordering keeps children with a parent.
Deletion tombstones prevent stale replicas from resurrecting removed tasks.

Every completion has a day, title and parent-title receipt, including ordinary
tasks and subtasks. Same-day undo corrects that day's receipt; reopening later,
renaming or deleting a task retains prior days. Promises belong to their chosen
day; missed promises are derived by date without a midnight process. Daily
boundaries follow each device's existing reset setting. Lists and receipts are
connection-scoped and travel inside the existing encrypted statistics payload;
the server schema, grants, quota policy and service plan do not change.

Qt exposes a task page, statistics history and a separate compact window.
Explicit widget opening restores a minimized/closed window, recovers off-screen
placement and applies the main window's native Windows restore path.
Unchanged visible views use an in-memory revision/day key, and hidden views do
not read the task database. Android uses a native AppWidget list with explicit
PendingIntents, revision-based refreshes and one day-boundary alarm; the widget
does not poll the network or run a one-second background timer.

Android 0.7.7 uses a checklist on the launcher. Checking or reopening a task
updates the shared task model and its dated receipt. The widget retains today's
completed tasks so a mistaken check can be reversed. A heading, title or
background tap opens the Tasks page in the existing application. The launcher
keeps ownership of scrolling. List rows share a PendingIntent template. A
no-display activity routes a checkbox tap to the scoped receiver and a title tap
directly to MainActivity. The receiver checks the connection scope before writing.

Editing titles, adding subtasks, commitments, drag ordering and deletion use
the in-app Tasks list. Its list options also open the appearance picker for
each placed widget. The existing widget ID selects the background and the
retained completed-task preference. Custom images are local to the phone,
bounded to 20 MB and 80 megapixels at import, and scaled to a 640-pixel longest
edge for display. Atomic replacement and a bounded thumbnail cache keep image
processing outside ordinary widget refreshes. Removing a widget removes its
appearance preference and private picture.

Opening-choice transport failures release existing page covers and defer the
question for the current visit. Reconnection does not interrupt that visit;
future visits can still use configured questions. Other intentional budget and
focus restrictions retain their existing policy. Old extension-owned surfaces
can be removed after an upgrade without navigating or reloading the website.

## Opening choices (2.44.0, desktop)

Session-timed restriction steps can contain a validated `session_choice`
question and 2–8 stable-ID options. These steps are handled by
`qt_choice_runtime.py`, not the ordinary raw-session threshold engine.
The native cover surface gates each foreground visit to a matching app/site;
other limits keep priority. A committed choice consumes one local allowance.
`session_choices.py` stores idempotent visit receipts in SQLite with budget,
step, renewal day, choice ID and timestamp. Renaming an answer retains usage;
budget identity remapping retains receipts. Cached daily counts avoid repeated
queries while the question is visible. Leaving without choosing consumes none.

When several active steps ask the same question with the same set of unique
answer labels, the native and browser interfaces present one prompt. Its
remaining count is the lowest allowance among the matching steps. A single
transaction records the chosen label under each step's own option ID, activity
and renewal day. Distinct questions and ambiguous answer labels stay separate.

Browser focus recovery after the native question does not create another visit.
Without the desktop, opening choices wait for a future visit after reconnection;
they never substitute the aggregate session count for a choice or cover a page
merely because the connection is unavailable.
Each question can use a shared allowance or a separate allowance per member.
Every receipt retains its activity identity, so changing allocation keeps prior
usage. Explicit domains include their subdomains; the most specific configured
domain wins. Category members use each application/site/game identity. A site
match takes precedence over an overlapping browser-app match, avoiding two
questions for one step. Choice allowances are local, separate from synchronized measured-session totals.
The Android client is not updated by this desktop-only local delivery.

## Local device rules and update delivery (2.40.2 / Android 0.4.0)

`device_sharing.py` and `PhoneShared` exchange optional `scoped_rules` inside
the existing encrypted statistics envelope. Per-rule and per-group registers
converge by logical clock and writer ID, retain deletion tombstones, and use
stable native aliases so an echo cannot create another budget or reminder.
Group membership includes Android device IDs. Local-only rules retain existing
behavior until explicitly scoped. Credentials and native executable actions
are excluded; protected-game consent and advanced actions stay local.

Shared usage is keyed by measuring device, rule, period and renewal minute.
Imports replace that device's previous snapshot and are never exported as
local usage. PC disjoint foreground atoms and Android visible intervals avoid
double counting category/member overlaps. Cached peer usage contributes to
local restriction and browser-continuity decisions. Disconnected devices cannot
enforce an instantaneous global ceiling; forms show the last received sync.
Desktop projection uses the existing unsaved-draft gate. Android rejects a
saved draft if its shared revision changed while the editor was open.

Android's quiet ongoing budget notification uses the OS chronometer. Window,
screen and deadline events change its running/paused state; no one-second
background notification loop is needed.

The explicit update action uses `update_install.py` to download the official
installer, check the published size/SHA-256 and prepare its external setup.
The GUI exits only after starting setup, which retains the installation's
profile, waits for its processes to release files and restarts the updated app.
Since 2.40.3, upgrades resume in the background with startup reminders; only a
fresh installation opens the Hub automatically.
Automatic checks never start installation. Failed download/validation keeps
the running app available; unsaved settings block installation and keep the
verified package ready for a later click.

Notifications share title/icon selection across desktop and fullscreen rendering. The Notifications page owns immediate fullscreen and protected-game display switches; the latter is a versioned, local-only opt-in, separate from legacy per-game image-preview/minimization consent. Revocation stops active displays and clears RTSS authorizations. Desktop reminders keep a native close/drag title bar and reject mouse activation, preserving foreground keyboard input. Combo popups are positioned before Show, with the language selector opening upwards; cursor changes are event-driven.

Statistics defaults to Everything, with one daily bar split by computer and activity. Category, period and computer are independent filters; custom calendar drafts apply explicitly and live refresh uses the committed range. The chart retains every activity and full report totals. A day selector and searchable ranking replace the permanent day sidebar, and irrelevant table columns hide automatically. Computer/sync management is collapsible. The Focus page contains the timer and blacklist; application and website history lives in Statistics. Focus ticks do not query activity history. The visible blacklist reuses its items until settings or language change. Launchers are a collapsed library panel, loaded only when opened or explicitly refreshed; the old internal navigation index redirects to that panel.

The visible product name is Keep Improving. Executable/profile paths, instance
mutexes, protocol identifiers and the fixed GitHub installer URL retain their
GameTimeMonitor identifiers so upgrades preserve data and paired extensions.
The Windows product resource, main window, navigation brand and uninstall entry
use the new name. Owned legacy desktop/Start Menu shortcuts migrate to the new
name; unrelated shortcuts are preserved. The vector icon generator exports
matching antialiased PNG and nine Windows ICO sizes.

Statistics adds a category filter independently of its computer/date filters.
Games retain existing local/cloud history. Application and website views read
only the local activity ledger, classifying known game paths using retained
catalog/rules (including removed/excluded games). Everything combines recorded
game time with non-game activity, replacing browser time with website breakdowns
and the unclassified remainder. No activity data enters cloud payloads. Focus
settings migrate away from allowlists while preserving blacklist/preferences;
the desktop always sends blocklist policy in the existing extension wire shape.

`focus.py` owns a separate local activity ledger and Pomodoro state in the existing
profile. It reuses the one-second foreground sample, validates awake/wall-clock
continuity, splits at the shared local day boundary and buffers writes for ten seconds. Idle detection
uses GetLastInputInfo without reading input contents. Activity never becomes a
game catalog entry or contributes to game quotas/cloud payloads. Timer state
checkpoints resume paused after restart until a paired browser reconciles its
running timer journal; work starts breaks automatically, while
the next work interval requires an explicit start. App restrictions minimize only
the exact current process identity and retain the protected-game consent gate.

`browser_activity.py` is an opt-in, authenticated loopback bridge (default port
47853), started only after pairing setup. Its daemon serves bounded requests and
keeps a locked, short-lived domain observation/policy in memory; only the GUI
thread uses SQLite. It rejects ordinary web origins, foreign Host values and
unpaired requests. Pairing tokens are random and DPAPI-protected in the profile.
The MV3 extension uses tab/window events plus a ten-second heartbeat (two seconds
during focus, with a 30-second wake alarm). Session DNR rules redirect blocked
top-level navigations, and the extension rechecks already open tabs. Failed local
connections use the extension's cached browser rules and durable journal when
available. No content script or browsing-history
API is used. FocusPage does not query activity history during timer refreshes;
the explicit detected-application chooser queries the local item index on demand.

`website_identity.py` and extension `sites.js` normalize explicitly configured
loopback websites to `127.0.0.1:port`. Localhost/IPv6 aliases share that identity;
ports remain distinct and paths/parameters never enter activity keys. Budget
members and focus block lists opt local endpoints into observation. The paired
bridge port is always excluded. Local DNR conditions use exact-origin regexes
instead of domain filters; all-site rules include only configured local ports.
The `local_version` capability keeps old workers on public-only policy/snapshots
until their automatic extension reload completes.

`browser_continuity.py` reconciles authenticated, bounded `/continuity` batches
on the GUI thread. Native activity, wellbeing and timer writes commit coverage
intervals alongside their counters. A browser stream uses monotonically ordered
sequence numbers; its receipt, uncovered usage and timer transitions commit in
one SQLite transaction. Active native uptime owns foreground accounting, so
stale browser samples cannot credit time spent in another application. Timer
generation identifiers reject commands based on a stopped or replaced session.
Browser and site membership share one wellbeing atom. The extension journals
observed awake intervals, caches budget steps and presents Pomodoro controls
when disconnected. Chunked local storage survives worker restarts; acknowledged
chunks are removed, and pairing changes isolate the journal. Browser lifetime
identifiers and bounded sample gaps prevent guessed closed-browser/sleep time.
Browser-only operation does not monitor other Windows processes or replace
desktop scheduled reminders. Public URLs and provider credentials do not enter
this protocol. The browser journal is local and capped at 25,000 pending records;
storage errors are surfaced instead of silently dropping pending records.

`Settings.game_limits` stores optional per-game caps in seconds, separately
from countdown appearance. It uses the existing quota-period per-game totals,
including prior consumption, with the same reset schedule and no extra ledger or
polling. Caps can be exchanged through the encrypted preferences snapshot;
the shared game budget and per-game caps add the active group's last imported
daily game totals to local consumption without changing local history or exports.
Other activity budgets and restriction plans remain local. `gameplay_budget` bounds the overlay by the
shared allowance, game allowance and opted-in bedtime cap. Hub/tray shared time
retains its existing meaning; game cards add an independent remaining-time line.
The game menu and Settings open `qt_game_limits`, which saves only edited games
against current settings and preserves unrelated drafts. Discovery merges keep
the stricter cap alongside merged usage. Exclusions suspend the game cap.
Launches and delayed foreground minimization recheck both restriction policies,
retaining the existing save/quit grace and protected-game consent gate. Expiry
alerts carry the game ID and are discarded on game switches or cap changes.

`updates.py` reads a fixed public HTTPS release manifest (8 KiB, no redirects,
bounded version/schema/hash/size fields). A lazy single-request daemon returns
data through a queue; it never reads the profile or installs code. `qt_updates`
owns the GUI-thread cache and one single-shot daily deadline, polling only the
existing assets queue. `check_updates` defaults true and can be disabled without
disabling manual checks. Attempts persist across restarts; manual checks have
a short guard. The Hub notice and tray text/menu never activate a window or use
game notification delivery. Download is an explicit browser navigation to the
fixed README installer URL, retaining browser/Windows download checks. Main GUI
entry explicitly enables network checks; directly constructed test App fixtures
have no external updater unless a worker is injected.

The build adds truthful Windows file-version resources, audits the finished
installer, then derives `downloads/latest.json` from those exact bytes. The
manifest is a release output and is published with the source, canonical
installer, checksum and README changes. Its SHA-256 is integrity metadata,
not a substitute for a separately trusted publisher signature.

`budget.py` computes remaining time from the unused daily quota and an
optional bedtime deadline. `bedtime_caps_budget` defaults false and is a local
per-day schedule field, editable with the existing grouped-day controls. The
owning reminder day retains its bedtime and resume window across midnight;
the nearest enabled bedtime supplies the cap only when that night opts in.
Absolute timestamps handle overnight UTC-offset changes, including native
samples with a fixed current local offset. The Hub, tray and desktop/RTSS HUD
share the calculation; bedtime warning phase can select the warning palette.
Synthetic normal/warning previews retain their sample states. Measured usage,
quota alert keys, restriction grants and historical daily aggregates are retained.
Existing warning-message remaining tokens use the capped value. The option
adds no timer, background scan, database table or synchronization field.

`background.py` tracks independent discovery/watcher and Hub shortcut failures.
Only repeated failures spanning at least 60 seconds become user-visible; paths,
exceptions and retry diagnostics stay in the log. Discovery queues issue-state
transitions, and the shared controller uses localized, actionable notices.
Recovery removes its own notice, retains other unresolved background problems,
and never replaces a newer user-action message. Healthy source refreshes are
silent. Failed scans and shortcut jobs retry with bounded exponential backoff;
successful scans cancel pending retries. Watcher construction and repair failures
keep the existing 30-second repair path alive, including registry watchers, with
no added healthy-state polling or catalog reads.

`overlay_consent.py` stores explicit local risk acknowledgements separately from
countdown drafts, keyed by a hash of game ID and normalized install location.
Only current-version, explicitly accepted records with a UTC timestamp authorize
protected image previews. The page-wide display permission uses its own local
record for countdowns and notifications. The modal confirmation has an unchecked checkbox
and disabled enable button; cancellation/Enter does not save permission.
Revocation clears active previews, cached image authorization and pending RTSS
preparation. Capture threads use an immutable consent snapshot, never SQLite.
The RTSS backend authorizes exact discovered paths and blocks known basename
collisions when another known game is excluded or uncheckable; exclusions do not
hide such collisions. Revocation disables the per-EXE hook and drains that work
during shutdown. No consent is synchronized, and it never authorizes automatic
Escape or anti-cheat helper processes. Invalid/unreadable installation checks
remain blocked.

The per-game editor allows appearance drafts while protected-game display is
off, but disables the live preview. It links to the Notifications page switch.
Image-preview permission remains separate. Uncheckable installations still hide
the controls. Merely viewing a game does not rewrite its saved preferences.

Countdown game selectors include only installed catalog entries. Manual
availability and launcher/Games discovery notify open editors when inventory
changes, without a polling timer or rebuilding unchanged selectors. Removing a
selected game clears its active preview and selects a remaining game; drafts and
saved preferences for the removed ID are retained for reinstalls. Empty lists
hide edit/preview/save actions. Exact EXE rules for retired records remain stored
but cannot resolve or replay new tracking intervals while the game is absent.

`MinimizeConsents` uses an independent, versioned local key namespace. Protected
game restrictions stay reminder-only without that permission; both delayed
restriction callbacks and the bedtime foreground callback recheck it. Native
minimization repeats the hard path/helper gate. Consent never enables Escape.

Notification routing samples the actual foreground at delivery time. Ordinary
games keep the existing Escape/focus behavior. Protected or uncheckable games use
nonactivating Qt/Tk windows (including WS_EX_NOACTIVATE) when the Windows
notification state allows it; otherwise only asynchronous sound is attempted.
Muted/failed audio leaves the alert queued, with failed sound retries throttled
to 30 seconds. A locked or unavailable desktop defers delivery. Sound-only
success commits the normal alert ledger once. Rendering failures retain pending
delivery and dispose the failed window; repeated requests do not duplicate a
visible popup. No fullscreen/window-mode or graphics-device setting is changed.

`game_safety.py` is the shared local anti-cheat compatibility gate for desktop
and RTSS countdowns, game-image capture, preview activation and automatic Escape.
Known IDs/names and bounded shallow installation-marker probes deny protected
games; unavailable/incomplete/network-root inspection fails closed. Results are
cached for up to 60 seconds, without recursive asset scanning or game-memory
inspection. Runtime gates override enabled global/per-game drafts unless current local display consent explicitly authorizes the countdown; image capture has separate per-game consent. Warning
popups remain available, and anti-cheat helpers are rejected before EXE rules.
New profiles default RTSS to off; saved choices remain subject to the gate.
The RTSS worker revokes known protected per-EXE hooking/OSD profiles before
preparing allowed games, preserves unrelated/global/performance settings, and
does not start RTSS for revocation. Backend configuration/presentation repeat
the gate, including cached configurations and basename profile collisions.
Failed revocation blocks further RTSS activation. See
[the anti-cheat review](docs/ANTICHEAT.hu.md) for sources and scope limitations.

The notification area icon uses a GUID derived from the normalized profile and
executable paths, so restarts and in-place upgrades retain its identity while
moved/side-by-side copies do not reuse a GUID bound to another binary location.
Accounting updates use
NIM_MODIFY with only tooltip flags; icon data and callbacks are not replaced.
TaskbarCreated recovery first modifies a surviving icon, adding only if absent.
The RTSS worker checks both its SDK mapping and an exact-path process in the
current Windows session before starting it; missing/inaccessible mapping or
process inspection cannot trigger a duplicate launch. Process checks run only
when needed and at most once per ten seconds. UI regression fixtures mock the
Shell notification boundary while retaining native HWND/message/menu behavior.


`game_preview.py` enumerates recognized, enabled game windows only on explicit
preview or visible editor/refresh events. HWND, PID, creation identity and path
are rechecked before capture/activation and while a live preview is displayed.
Preview activation is a single user-triggered request; switching away cancels it.
A short restore delay and bounded grace for the original settings window handle
asynchronous activation without repeating a focus request.
Desktop and RTSS rendering have an exclusive handoff. The desktop HWND hides
before an RTSS write can start. A missing health receipt leaves both the desktop
and warning-suppression state off until rendering is confirmed or the owned OSD
is withdrawn. The bridge clears owned slots under the SDK lock, then waits for
the target game's shared-memory frame receipt before permitting the desktop.
Busy locks, communication failures and helper restarts do not imply removal.
Foreground identity changes, hide and consent revocation advance a local worker
generation. Captured states require both matching values and generation before
publication/results, so rapid A/B/A and hide/resume cannot revive an earlier
receipt or latch an earlier error. A monotonic 200 ms compositor deadline also
guards repeated UI callbacks after desktop withdrawal, using the existing timer.
Native health probes preserve unchanged OSD text and ownership; an acknowledged
frame advances a heartbeat counter without clearing the slot. A pending frame
is not repeatedly advanced while the game is slow or paused.

Unhealthy RTSS falls back for the current foreground session; it does not keep
publishing over the desktop. Idle confirmed withdrawals sleep on the condition.

It follows the existing desktop/RTSS path with draft colors and never credits
usage or acknowledges warning keys. Real foreground accounting remains active.
The position editor uses a dim game-client-only PrintWindow snapshot, correctly
placed within its monitor; other desktop windows are never screen-grabbed.
A single daemon worker keeps synchronous foreign rendering off the GUI thread.
A 2.5-second UI timeout never starts a replacement while that worker is blocked.
Captures are bounded in size and remain in memory; no continuous screenshot
polling runs. `qt_game_preview.py` clears hidden views and rejects stale results.
Per-game palettes remain absent from synchronization snapshots.

Local personalization is stored in the existing configuration JSON without a
schema change. `schedule.py` resolves per-weekday budgets and restrictions
by local recording date. Legacy Saturday/Sunday settings remain a fallback.
`qt_schedule.py` keeps seven independent day drafts; group edits patch only
changed fields, while an explicit copy action unifies a selected group. Saving
a schedule edit preserves all effective day plans before retiring the legacy
weekend switch. Unedited schedules are never materialized by unrelated saves.
The settings and budget pages expose an explicit Back without saving action.
Cancelling a budget editor restores only that budget from saved settings (or
removes its unsaved creation), including its weekly schedule; drafts for other
budgets and the general settings page remain intact. Cancelling the budget list
discards all budget drafts. General-settings cancellation resets its own fields
and returns to the originating page without changing saved configuration.
Countdown, message and focus editors also expose a top-level back action; their
existing reject/cancel cleanup releases previews without committing drafts.
Bedtime windows retain their reminder day's plan
through their own resume time, including overlapping next-day reminders; daily
foreground accounting still splits at the shared local day boundary. `sound.py` uses asynchronous
Windows aliases or a user-selected WAV, with silent mode and a default-sound
fallback; it adds no playback process or polling. `qt_personalization.py` edits
per-game countdown drafts without overwriting other unsaved
controls. Game IDs map only countdown visibility, monitor, position, size and normal/warning colors;
tracking/exclusions and warning fallback remain independent. Discovery merges
migrate these preferences with existing history. Desktop and RTSS use the same
resolved settings, and RTSS preparation skips games with a disabled countdown.
These preferences and sound paths are absent from outgoing statistics snapshots.

Additional publisher support lives in `launcher_defs.py`, `platforms.py` and
`battlenet.py`. Client identities are shared by the launcher page, Hub shortcut
collection and foreground exclusions. EA, GOG, Battle.net and Rockstar use
installation registrations in user/machine and 32/64-bit registry views.
Battle.net also reads a bounded subset of its local Agent protobuf index;
Amazon's installation database is opened read-only and closed after each scan.
Only installed records with existing dedicated local directories become games.
Registry notifications and narrowly scoped directory watches trigger debounced
discovery; these sources add no periodic disk scans or network requests.
Previously measured folder/manual games and reidentified publisher entries
retain their usage, rules, hidden state and exclusions when their exact root
becomes a recognized publisher game. Existing Steam/Epic/etc. roots take
priority over duplicate publisher registrations.

Xbox discovery reads current-user package registrations and bounded manifests.
GDK configuration or Xbox Live declarations distinguish games from ordinary
Store apps. Package roots are resolved to their physical installation location;
launches use the registered application identity. Only an installed
`Microsoft.GamingApp` package creates the packaged Xbox client entry. Provider
arguments are structured argv, with proper Windows quoting when creating Hub
links. EA/Amazon URLs are reconstructed as launch-only operations; GOG can use
its bounded local primary play task without Galaxy. Publisher removals open
Windows Installed apps and retain publisher/Windows confirmation.

Installation format references: [MicrosoftGame.config](https://learn.microsoft.com/en-us/gaming/gdk/docs/features/common/game-config/microsoftgameconfig-overview),
[Battle.net index schema](https://github.com/overtools/TACTLib/blob/master/TACTLib/Agent/Protobuf/ProtoDatabase.cs),
and the independently implemented local registration/launch formats documented
by the [Playnite library integrations](https://github.com/JosefNemec/PlayniteExtensions/tree/master/source/Libraries).
Clients not present on this development machine are covered with synthetic
registry, package, protobuf, SQLite and launch-boundary fixtures; compatibility
with every protected game or publisher build is not implied.

The local bedtime schedule (`bedtime.py`) shares the existing one-second monitor
tick; it adds no resident process, fast timer, network request or catalog scan.
Reminder/bedtime/resume times form a validated daily interval across midnight.
Delivery markers use the existing alert store and a cached per-cycle ledger.
Sleep, lock and clock discontinuities suppress missed reminders and reset the
ten-awake-second minimization grace. Bedtime is independent of game budgets and
exclusions. Its direct popup and guarded foreground minimization never inject
Escape; the app's own windows and desktop/taskbars are excluded so settings stay
accessible. Only the canonical user profile attempts one-time migration of the
known SID/marker/action-matched legacy reminder task, backing up its XML and
persisting the integrated setting before disabling it. Other profiles never
touch that task.

The app combines a Qt Widgets interface (PySide6 Essentials) with the existing standard-library tracker and native Windows APIs. QApplication owns UI state on its main thread. Workers communicate through queues; the native tray callback must never invoke widgets directly. CLI diagnostics/configuration commands do not import Qt.

The one-second tracker continues while the Hub is hidden/minimized, including alerts, restrictions, discovery/Hub result handling and tray totals. Its Qt render hook skips library queries and widget refreshes in that state; show/restore events refresh the current view immediately. Hidden statistics and launcher pages do not run periodic presentation refreshes. Worker result polling uses 100 ms only while artwork, client discovery or sync is pending, otherwise 1000 ms; the existing synchronization interval is unchanged. The 200 ms countdown timer starts for tracked gameplay/preview and stops while idle or disabled; the tracker detects gameplay start. RTSS clears once on hide, then its condition variable sleeps until resumed or stopped, preserving active receipt refreshes. Unchanged tray tooltips and budget-ring values cause no native update/repaint. Explicit shutdown signals QApplication directly instead of a separate 100 ms exit-poll timer.

| Module | Responsibility |
| --- | --- |
| `main.py` | CLI, per-profile mutex, logging, diagnostics and lifecycle; frozen builds separate writable data from program files. |
| `model.py` | Stable IDs, path matching, helper blocking, exact EXE rules and tracking policy. Legacy internal `Kézi` source values display as Manual. |
| `store.py` | SQLite WAL, configuration/history, overrides, visibility and discovery merges. Schema v2 adds `game_preferences` idempotently. |
| `discovery.py`, `ubisoft.py`, `riot.py`, `minecraft.py` | Local metadata readers; only successful scans retire installations. |
| `service.py` | Debounced file/registry watches, retries and repair scans. |
| `tracker.py` | Foreground intervals, shared daily totals, late classification, checkpointing and threshold/process-session alerts. |
| `win32.py` | Native process/session identity, file/registry watches, queued tray events, instance mutex and guarded Escape/topmost behavior. |
| `hub.py`, `hub_links.ps1` | Shortcut planning/COM, root ownership, locking, hashes and safe retirement of unchanged owned links. |
| `launch.py` | Read-only launch preparation on a lazy worker, canonical game-launch URIs, preserved shortcut arguments and explicit EXE choices; execution follows Play on the GUI thread. |
| `qt_ui.py`, `qt_widgets.py` | Default Qt library/settings, responsive painted cards, local artwork, independent alerts/removal dialogs and lifecycle. |
| `clients.py` | Background installed-client discovery, validated persistent launcher cache and explicit revalidated client opening, independent of game budgets. The page loads cached clients on its first visit; discovery runs only without a valid cache or on explicit refresh, with no periodic rescan. |
| `artwork.py` | Bounded local asset lookup and thumbnail decoding on a worker; no widget/pixmap, game execution or archive extraction. |
| `activity_identity.py`, `activities.py` | Portable application identity by executable name (including named, versioned installers), website identity without the `www.` alias, and one library entry across local installations and the active linked-computer group. Historical paths and usage stay intact. Legacy appearance keys and budget paths resolve to the same activity. |
| `qt_activity_icons.py` | Executable/package-logo icons and asynchronous HTTPS favicons, including self-contained static SVGs. Preload the entire open activity list, prioritize visible rows, reuse surviving installations and the persistent image cache, and retain icons while scrolling. Only changed icons repaint; two concurrent requests, bounded decoding, and immediate pause on hide/minimize. |
| `controller.py` | Shared UI-neutral tracking/discovery/tray/launch actions; all callbacks use the GUI scheduler. |
| `overlay.py` | Unparented, translucent, non-activating countdown and the Hub's draggable position editor. |
| `ui.py`, `statistics_ui.py` | Retained Tk regression fixtures; not imported by the production entry point or collected into the binary. |
| `i18n.py` | English/Hungarian presentation catalog; language is a saved setting and never changes IDs or paths. |
| `statistics.py`, `qt_statistics.py` | Inclusive date-range history summaries, zero days, daily chart, drilldown and per-game shares. All recorded rows remain eligible, regardless of current visibility or installation state. |
| `removal.py` | Side-effect-free removal plans and explicitly confirmed execution; no raw registry command execution or direct game deletion. |
| `packaging/` | Frozen runtime build, per-user bootstrap and owned-file uninstaller. |

Visibility is a stable-ID preference, independent of tracking and Hub eligibility. Manual/pending entries becoming launcher entries migrate history, rules, overrides and visibility. Removed entries with today's history remain viewable unless hidden.

Popup alerts are marked delivered only after they become visible. Its independent window avoids minimized-parent withdrawal. Foreground identity guards Escape; failed presentations remain queued. Explicitly suppressed warning/expiry alerts are persisted without Escape, sound or a dialog. Game exclusions use saved per-game or exact-executable preferences. Upgrades preserve user thresholds and Hub location.

Only during interactive account sign-in, an ephemeral loopback callback listens on 127.0.0.1. There is no persistent local server, administrator service or kernel hook. Optional multi-PC statistics exchange uses the encrypted relay. The default desktop overlay does not inject into games. The optional, separately installed RTSS component provides its own in-game rendering for tracked foreground games. Unknown standalone games outside known roots require explicit assignment rather than a whole-drive EXE scan.

`statistics_sync.py` keeps imported daily measurements in separate SQLite tables keyed by connection group and computer UUID. The game budget combines the local quota totals with cached remote daily game totals from the active group; warnings, restrictions and overlays share that calculation. Each computer exports only its local history as a complete versioned snapshot, never imported data. A newer snapshot transactionally replaces that computer's prior rows; repeated or stale revisions are ignored. Launcher IDs remain stable across computers, and manual/standalone titles use a normalized source/title key. The statistics page can select local, all linked or one remote computer and uses the selected computers' earliest monitoring date for averages.

`statistics_cloud.py` exchanges compressed AES-256-GCM snapshots over HTTPS with the Supabase Edge Function in `sync_backend`. A random 128-bit connection code derives separate encryption and authorization keys with domain-separated HMAC-SHA-256; only the authorization key is transmitted. The server selects a group using its SHA-256 hash, stores opaque ciphertext, and has no code/encryption key. Per-device revisions are decimal strings on the wire to retain 64-bit precision in JavaScript. Unchanged snapshots are not reuploaded and known remote revisions are omitted. Only the GUI thread prepares snapshots or applies queue results to SQLite; network I/O and authenticated bounded decompression run in a daemon worker. Invalid responses retain the cache, redirects are refused, configuration generations discard retired results, and shutdown has a bounded join. Protocol v2 runs at startup and on tracked foreground transitions, plus manual requests; while a game remains active, successful exchanges schedule another. A one-shot timer coalesces transitions and waits out the 15-second per-computer guard or server Retry-After. The guard persists across restarts and the service's request quotas still apply. Ciphertext format and associated data remain v1 so existing codes/caches remain compatible. Daily application and website aggregates and supported preference registers are optional fields in the encrypted snapshot; older clients ignore them. Imports stay separate from local usage and are not republished. Browser time is allocated per computer when aggregating activities. Application block/exclusion paths can be included, but account credentials, per-game consent, local folders, launch metadata and monitor names remain local. Legacy folder codes remain usable only for cached history and require a new opt-in internet code. SQLite is always local.

`preferences_sync.py` tracks changes per field with logical clocks and device IDs, merging independent changes deterministically. Related warning/limit and bedtime fields are grouped to retain valid combinations; per-game settings use the same cross-device identity as statistics. It stages remote changes until no settings drafts or dialogs are being edited, then validates the complete result before updating the local profile. Preference metadata rides on existing sync snapshots and does not schedule extra network requests. Local time consumption and activity history never enter preference synchronization.

The Supabase database denies `anon` and `authenticated` all six app tables and management/exchange RPCs. Invoker functions use explicit server/Auth-only grants. The Auth signup hook has only `supabase_auth_admin` execution and narrow budget-column grants/RLS policies; it reserves at most 25 signup slots/day and 500 total before allocating new Auth users. Token/session and Auth-state guards are described below; upstream provider logs and invocations remain separately limited. `statistics-account` requires a JWT, verifies Auth /user, verified GitHub identity and a live session row, then hashes the submitted capability. It admits one current group per owner, 100 active groups overall, 25 new owners/day and three creations/claims/rotations per owner/month. Existing capability holders can link but cannot take over another account's ownership. Rotation/revocation retires old codes and removes only their server ciphertext, retaining owner quotas and local history.

The lock order is budget → owner (if any) → group → device, with a two-second timeout. Monotonic snapshots, device/group/IP throttles, global/group/owner storage and monthly/daily request/traffic budgets, bounded response pagination and a kill switch limit resource consumption. Hourly pg_cron maintenance retires 90-day inactive server copies. Service-role credentials and the GitHub OAuth client secret stay server-side; the Windows app contains only a public publishable Auth key. Rejected requests still consume provider resources, so Free hosting is not a DDoS availability guarantee. See `SECURITY.md`.

`statistics_auth.py` performs native PKCE S256 in a lazily started blocking-queue worker. Its random loopback callback validates Host, path and absent Origin, has a finite lifetime and never reflects codes/errors into HTML. Token responses are whitelisted, discarding GitHub provider tokens. The GUI alone persists DPAPI-protected sessions and pending replacement codes, including refreshed tokens when the following management request fails or its dialog has closed. `qt_account.py` requires sign-in for generated codes, confirms destructive rotation/revocation, retains code-only linking and merges only sync settings after asynchronous completion. Account management uses the existing one-second result timer and does no idle background refresh.


`secrets.py` protects the persisted connection code with user-scoped Windows DPAPI. `Store` unwraps it only for the in-memory settings, reuses unchanged ciphertext and preserves an unreadable encrypted credential while disabling sync. `StatisticsData` migrates plain group routing labels and snapshot-state keys to domain-separated hashes, preserving higher revisions and cached rows. Secure SQLite deletion and a checkpoint retire active plaintext records; historical upgrade backups are deliberately preserved and remain confidential. `CloudSyncWorker` honors bounded server retry hints, applies exponential backoff with jitter, caps response/decompression work, refuses redirects and sleeps on its queue while idle.

The first page is the integrated Gaming Hub; search and source filters affect presentation only. Play does not depend on optional shortcut-folder synchronization or tracking exclusions. `settings` rows named `launch_exe:<game ID>` store explicit executable choices, validated against the exact tracking rule. Rule removal/reassignment clears a stale choice; discovery merges transfer it transactionally. The launch worker never invokes widgets, SQLite or game execution, and closing the app cancels preparation. Launch requests are executed by the GUI thread after rechecking installation state. Protocol links are canonicalized to launch actions; original `.lnk` arguments are preserved and file hashes are rechecked before opening. The `--hub` entry point requests `show-hub.request` when another instance owns the profile, returning to the Library page in that instance. Setup migrates the former folder shortcut and removes only the old owned duplicate monitor desktop shortcut. A redirected desktop folder supports isolated installation tests.

Language switching rebuilds the main widgets on the GUI thread and finalizes retired Tcl variables there. It preserves the current statistics dates and does not restart tracking. The visible statistics page flushes pending measurements before querying SQLite at most about every 10 seconds. Historical days use the same local date keys already recorded by the tracker. Averages use the intersection of the selected range with the profile's installation day through today, including zero-activity days. `settings.tracking_started_on` is stored separately from the user configuration and preserved on upgrade. Legacy profiles use the earlier available filesystem creation day or first recorded usage; restored earlier history can move the marker backwards. The installer stores the Hub shortcut icon in retained user data rather than relying on a program file that disappears during uninstall.

Qt notifications are unparented topmost dialogs, avoiding hidden/minimized parent suppression. They use the existing guarded Escape and native foreground presentation, and remain queued if presentation fails. Qt timers service the tracker and dispatch native tray events without toggling an already-open window. Local artwork loading is staggered; Qt pixmaps and shell icons are created only on the GUI thread. Cards retain their colored background and use a shared 156-pixel rounded tile with a 144-pixel image area. Icons are fitted completely without distortion; suitable cover images use a centered square crop. Covers take priority over incidental installation icons, while small or extreme-aspect posters can fall back to a native icon. A transparent accessible button covers the image area and launches on a single click; its play cue appears on hover or keyboard focus. The options button is beside the title in the footer. Double clicks do not issue a second launch, and the existing busy/restriction checks disable the image button. Source labels, filtering and sorting do not change catalog IDs or measurement policy.

The Windows packager isolates its process PATH while freezing, avoiding dependencies from unrelated developer tools. `-FreezeOnly` supports validating the actual GUI before producing Setup. Windows ICU remains an OS dependency. Upgrades back up and remove unchanged obsolete files listed in the previous payload; changed obsolete executable/runtime files cause a clear failure and remain preserved. All retired paths and backup destinations are checked against their roots, and reparse points are rejected.

Native shell icon pixmaps are normalized to device pixel ratio 1 before logical card/selection sizing; some Windows shell icons otherwise carry a size-dependent DPR that would shrink them when painted. Image and icon aspect ratios remain unchanged.

Both initial artwork and asynchronous results use the same native-icon normalization: crop the transparent mask bounds, then reset DPR before card sizing. The launcher page uses it too. This avoids a small mark inside a much larger shell bitmap being scaled into an unreadable dot after a worker update.

The Library contains a collapsed launcher panel below the daily budget. Its two-column grid expands to show every client at full height; the Library shares one scroll area for the budget, clients and game cards. A lazy client worker reads shortcut targets and known installation records; only recognized client basenames with no game-specific shortcut arguments become entries. Explicit opening revalidates a local absolute EXE and uses an argv list with shell=False and no extra flags. Client access remains available under play restriction; actual game launches remain subject to the tracker policy. The worker closes its own PowerShell bridge when the Hub exits; failures retain the previous client snapshot and show a refresh message.

Local artwork searches run on one worker, with per-game limits of 80 folders, depth four, 6000 entries and a 750 ms search budget. Whole-drive roots, reparse points and personal save/screenshot/log/mod folders are excluded. Candidates are ranked by product-specific Steam cache association or artwork filename; arbitrary hashed cache images are accepted only inside that exact Steam app's folder. `steam_appid.txt` is read only as a bounded numeric ID. Minecraft supports the fixed `pack.png` icon and title-logo entries in existing version JARs; file/central-directory/entry limits precede decoding and no archive entry is extracted. Other packed game formats are not parsed. Game EXEs are inspected for icons, never executed by artwork discovery, and bootstrapper/helper icons are avoided. Results are QImages transferred by queues; QPixmap creation, native shell icons and card updates stay on the GUI thread. [QImageReader](https://doc.qt.io/qt-6/qimagereader.html) is reentrant and supports scaled decoding; the worker uses a 64 MiB allocation limit, a 20 MiB ordinary-file limit, a 32-million-pixel dimension limit and 640×420 aspect-preserving thumbnails, downscaling only and retaining the native resolution of small images. Tokens/generations discard retired results on refresh or rule changes. Refresh invalidates both successful and missing-art caches; shutdown cancels the bounded worker.

The optional countdown is a separate Qt Tool window with translucent background, WindowTransparentForInput, WindowDoesNotAcceptFocus and ShowWithoutActivating. Native WS_EX_LAYERED, WS_EX_TRANSPARENT, WS_EX_NOACTIVATE and WS_EX_TOOLWINDOW are checked before presentation. ShowWindow(SW_SHOWNOACTIVATE) and SetWindowPos(SWP_NOACTIVATE) maintain visibility/topmost order without foreground activation. Windows documents mouse pass-through for [transparent layered windows](https://learn.microsoft.com/en-us/windows/win32/winmsg/window-features#layered-windows). No game hooks, injection, global input handlers or game-process modifications are used. Exclusive fullscreen can occlude desktop windows; the renderer does not force a game out of fullscreen.

A 200 ms GUI timer rechecks the interactive desktop, exact foreground process identity and catalog tracking policy before showing the countdown. It hides outside tracked gameplay, including Alt-Tab/lock/exclusions, independently of Hub visibility. The display interpolates at most 1.5 seconds beyond the last tracker sample; only the existing tracker writes usage. The shared daily total determines the remaining time and warning color. Renderer errors restore early warning popups. A ten-second settings preview uses unsaved placement/opacity without crediting time or changing alert markers. Only the miniature inside Settings accepts dragging/arrow keys; the real HUD always passes input through. Monitor choice uses native device names mapped to Qt logical screen geometries; the desktop overlay and miniature both use the full screen geometry rather than the taskbar-reduced work area. Normalized placement survives DPI/resolution changes, with primary-screen fallback when a selected screen disconnects. New/legacy profiles leave the overlay off until enabled; expiry popups remain independently configurable.

Optional play restriction uses the existing tracker total and an independent persisted threshold (default 7500 seconds, disabled until enabled). The one-second tracker tick first requires a ten-second foreground grace, then gates guarded Escape and schedules exact-process minimization after 200 ms. Grace state includes date, normalized path, process creation identity and the previous sample; focus loss, lock, a sample gap over three awake seconds or wall/awake divergence resets it. No input is sent during grace. Before minimization, configuration, date, interactive foreground identity/path and current catalog inclusion are rechecked; native code rechecks PID creation time and window focus immediately before ShowWindowAsync(SW_MINIMIZE). [ShowWindowAsync](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-showwindowasync) posts the window-state request without waiting on a hung game. Completion clears the grace even if minimization fails, so every return/retry allows a fresh full ten seconds. Escape is not repeatedly sent to the same process/day in that resident session. Launch preparation and final execution both reject tracked games while restricted. The Hub exposes a persistent banner and always-accessible Settings; no process termination/suspension, global input lock, Windows lock or admin elevation is involved. Exclusions are honored, hidden games remain tracked, and midnight naturally resets the daily policy. Queued reminders are silently acknowledged once restriction is reached, avoiding conflicting popups. The feature is voluntary and does not guarantee that online gameplay pauses or that elevated/protected apps accept minimization.


Optional RTSS: `rtss.py` owns a single background worker and a pipe-connected `rtss_bridge.exe` child. The helper is built from `rtss_bridge.cs` using the Windows .NET Framework 4 compiler; no compiler or SDK is downloaded. It opens only an existing RTSSSharedMemoryV2 mapping, validates signature/version/array bounds/alignment/overlap, and uses CLR Interlocked on the SDK busy field. Slot zero, foreign slots, unknown fields and foreign locks are preserved. Own text/ownership are cleared on hide, lock, disable, normal exit and parent-pipe EOF. The helper never opens or terminates a game process. No SQLite access occurs in either worker. A stalled helper receipt expires, so it cannot suppress an early warning.

Automatic RTSS defaults off for new profiles. When enabled, it uses tracked foreground executables allowed by the anti-cheat compatibility gate; legacy selected-path lists remain readable but do not gate automatic routing. One bounded background queue prepares profiles from exact rules and already discovered artwork EXEs, revalidating tracking policy and avoiding additional directory scans. Other profiles are prepared while idle; an active game's profile takes priority. Unchanged profiles are neither rewritten nor reloaded. Per-game OSD/detection settings are merged; global settings, framerate limits and display-mode settings are preserved. RTSS profiles use basenames, so the additional exact-path/identity publishing gate is essential. The existing SDK mapping is checked before starting RTSS, with a ten-second start throttle and no additional Windows startup registration. RTSS runs with the monitor's existing privileges through the child-only [RunAsInvoker compatibility fix](https://learn.microsoft.com/en-us/windows/deployment/planning/compatibility-fixes-for-windows-8-windows-7-and-windows-vista); system/UAC policy and executable manifests are not changed. Desktop preview never publishes to RTSS. Unavailable or stale RTSS receipts fall back to the desktop countdown. Early-popup replacement still requires a fresh matching renderer receipt or a desktop overlay outside the Windows fullscreen/busy state. Disabling automatic RTSS/overlay cancels queued preparation; no game or foreign RTSS process is stopped.

RTSS placement uses its native per-game PositionX/PositionY properties with signed edge anchors and CoordinateSpace=1 (whole framebuffer). Absolute hypertext P/L layers were removed after the Stardew trial showed displaced text. The worker changes native profile placement only when the normalized position or render resolution changes, preserves that placement during profile preparation, and reloads it through the documented SDK API. OSD coordinates are shared by RTSS clients within that game.


### 2.12 event-driven sync and Auth storage guards

Qt uses startup, tracked gameplay transitions and manual requests. Nearby transitions
share one single-shot timer, which also waits for the durable ten-minute guard.
The existing visible GUI timer updates the countdown without rebuilding statistics.
Protocol negotiation rejects old automatic clients with HTTP 426 before reading
bodies or querying SQL. The service-only limited RPC adds an atomic ten-minute
device cooldown and daily 20/monthly 600 request limits per group AND owner.
Dedicated UTC-day ledgers survive code rotation. Rejected cooldown/quota requests
do not write payloads or accounting tuples. The existing core RPC remains
service-role-only for internal validation and traffic/storage budgets. Backend admission allows
100 groups, with dynamic fair request/egress shares and persistent owner ledgers.
Saturated SQL counters stop writing tuple versions. Bounded Edge maps reject
excess traffic before database/body work; they are isolate-local.

An invoker Custom Access Token hook bounds session/token creation and removes
metadata from JWT claims. Invoker Auth-table triggers bound account metadata and
the combined OAuth/PKCE state registry, covering orphan client state. A separate
five-minute cron job removes old state, leaving active flows/sessions intact.
These provider-schema integrations require post-upgrade compatibility checks.
Upstream Edge/Auth invocations and network floods remain provider concerns;
see SECURITY.md for exact limits, estimates and the remaining availability risk.

### 2.16 in-place UI translation

`qt_translation.py` retains translation keys only for application-owned text.
Ordinary names, paths and edited input remain plain strings. Language changes
block control signals while updating existing widgets and combo items, retain
scroll positions and use the cached statistics report; they do not rebuild the
window, enumerate the catalog or request artwork. Combo sizing follows translated
text. Failed language saves restore the previous selection. Launcher cards reuse
unchanged client records and shell icons; returning library cards immediately
use cached pixmaps. Statistics refreshes keep date, legend and table items when
their identities are unchanged and retain table selections by game/computer.

### 2.17 precise countdown position and text size

Pixel editors use Qt display coordinates, including Windows scaling.
Stored overlay coordinates remain normalized for resolution/monitor changes;
the UI maps pixel fields and 1 px/Shift-10 px keyboard movement through the same
placement and font metrics as the desktop overlay. The miniature projects the
actual HUD rectangle into the selected display. Geometry synchronization blocks
signals and never quantizes untouched axes. Size changes preserve interior pixel
positions and edge anchors, clamping to the new bounds. Font metrics are cached
until size/DPI changes. The validated 8–72 pt size defaults to the previous 25 pt
for old profiles and is included in the existing unsaved preview/settings flow.
RTSS receives the matching FNT height and scales its interior position bounds;
its worker retains four-field position compatibility, resolution feedback,
cached profile writes and signed edge anchors. Preview never publishes to RTSS.

### 2.18 local personal messages and countdown palette

Settings validate four optional, 1000-character plain-text messages and two
RGB colors. `notification_text.py` preserves the default translations and
substitutes only exact named tokens in custom text, once; unknown braces and
markup stay literal. Tracker thresholds/keys and bedtime schedule/ledger rules
are unchanged. Bedtime reads the existing local time total only if its custom
text actually uses the game-minutes token. The separate message editor keeps
drafts until Save; preview goes straight to the popup with no ledger keys,
Escape or minimization. Longer popups keep their acknowledgement button outside
a scrollable text area. User text never participates in UI translation.

Desktop paint state includes the selected RGB color; RTSS validates and encodes
the same palette in its existing ARGB/FNT payload. The GUI miniature and a
normal/warning preview switch share those colors without changing live warning
thresholds. Swatch icons update only on explicit palette changes; language
changes reuse them. Empty messages and white/red defaults retain old behavior.
Personalization remains in local settings; current encrypted snapshots can also
include message text and colors. Diagnostics expose only a message count.

### Statistics day and independent budget boundaries

`Settings.budget_reset_minute` defines one local start time for every day (00:00
by default). The per-page gear menus expose a single “Day starts at” dialog.
Game, application and website history, focus completions and daily reminder keys
use this boundary, as do budgets without their own reset. Today/yesterday and live
statistics use the same logical date. Legacy weekday reset overrides remain
readable; weekday limits still apply.
Bedtime and scheduled messages retain their wall-clock times, with weekday
plans selected by the shared day. Settings edits preserve consumed allowances
and delivered reminders. Existing daily history is not re-bucketed because it
contains no interval timestamps. `budget_periods.py` stores buffered per-budget
counters when an override is used, carrying current consumption and markers when
the clock changes. Restriction state and activity warnings use the budget's own
logical day. Encrypted statistics snapshots optionally carry bounded game quota
period totals and portable reset preferences; activity rules remain local. Old
peers without period data contribute all overlapping daily totals conservatively
until upgraded. The server continues to store encrypted opaque snapshots.

### Multi-stage restrictions (2.35.0)

All new budget action selectors use one Restriction choice, including site-only budgets. The site-only editor stores the compatible `cover` action; applications use `restrict`, which closes immediately when allowance is zero or consumed and otherwise offers the existing one-time save prompt. Saved legacy actions remain readable without automatic destructive migration.

Budget countdowns reuse the appearance dialog through `BudgetCountdownTargets`. Dialog Save writes only the current budget draft; budget Save commits it, and cancellation restores its prior appearance. Shared-game appearance uses the global fields, individual games use `game_overlays`, and activity budgets use `counter_overlays` plus the rule's overlay flag. Optional per-budget `overlay_rtss_auto` is supported by the game and counter profiles; activity-specific styles retain precedence. RTSS profile preparation considers enabled game budgets, keeps existing consent checks and does no new periodic work. Non-game countdowns retain the desktop renderer.

`restriction_policy` validates local per-budget plans and owns the SQLite ledger
for expiry, delivered warnings and the once-per-logical-day save allowance.
Grant transactions recheck consumption under an immediate transaction. Game
identity merges and day-boundary edits preserve consumed rights. Existing custom
plans retain their legacy-replacement behavior; newly created plans retain legacy
enforcement unless it is removed. Legacy individual-game enforcement can be removed independently of its existing alert; existing activity-rule enforcement stays unchanged until its action is removed. Focus remains independent. New action blocks trigger after an absolute amount of accumulated use, even before the budget expires. Existing expiry-relative offsets retain their original semantics until explicitly converted. Applications have one new restriction action with a configurable save allowance; existing action kinds retain their behavior. Recurring break steps start only while their budget has time remaining, including its optional bedtime cap. They persist their next use threshold and active wall-clock deadline, carry across day boundaries and restarts, and remain independent of saving. A simultaneous regular restriction takes precedence and its save grant is honored while the break continues. Save grants bind to the exact process identity and can cross renewal. `qt_restriction_steps` edits and sorts blocks inline; opening or cancelling the editor does not migrate legacy settings.
`qt_restrictions` reuses the foreground sampler and existing game
countdown renderers. Closures run off the GUI thread and bind to a verified
process handle. `restriction_audio` owns target Core Audio session mutes in a
short-lived child; pipe EOF restores them when the GUI exits or crashes.

The Chromium extension redirects matching tabs to its block page, retaining
return URLs only in browser session storage. The authenticated loopback bridge
accepts domain/token allowance requests, queued to the GUI thread for SQLite
access. DNR grants are scoped to the requesting tab and domain, and never bypass
another active budget or focus policy. See the [restriction guide](docs/RESTRICTION-PLAN.hu.md)
for behavior, fullscreen fallback and native audio/anti-cheat limitations.

Website break steps may instead send the affected tab to a user-selected HTTP(S)
destination or, when the field is empty, the browser's new-tab page. The extension retains the original URL only in session storage and
allows the exact destination only in that tab and only when no independent rule
blocks it. During the redirect it reports the active budget key alongside the
domain; disjoint wellbeing atoms exclude that one budget while the ordinary
activity statistics and other budgets continue to count the destination.

The Overview stores its display, activity, period, computer, selected-day and list-search preferences in a separate local SQLite settings record. Explicit changes are saved without rewriting the application configuration or scheduling synchronization; search typing is debounced and flushed on exit. Relative periods are resolved against the current logical day at startup.

The website activity list owns the browser-connection entry point. Individual and shared budget editors show usage and an editable daily renewal time directly, without a separate options disclosure. The same local browser bridge continues to serve activity measurement and focus rules.


Responsive companion synchronization (2.41 / Android 0.4.3) uses 30-second lightweight polls of the last published revision. Full usage snapshots are refreshed after 15 minutes or a relevant local event. Settings and focus transitions request an immediate upload, subject to the 15-second guard and server Retry-After. Android uses a persisted one-shot job for pending edits and OS-batched periodic background sync. The encrypted companion includes remote focus display state and bounded cached icons; it never starts a second local timer. Automatic installer/helper exclusions preserve discovery and historical rows, and explicit restore overrides the default.
