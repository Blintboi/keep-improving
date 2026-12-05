# Verification after every change

Before calling any functional task complete, reproduce the reported failure
where feasible, verify the fix and run the regression checks. This applies to
local work as well as publication. Do not substitute a successful build, isolated
render, or a few tests of the changed function for checks of connected behavior.

- Use `./check.ps1` for the full Windows/Python, browser, Android and cross-language
  suite. It runs sequentially at reduced priority and writes logs and a JSON
  summary under `test-reports/regressions/`. Missing tooling and failed stages
  are failures, not implicit skips. `-Core` is for intermediate iterations;
  `-Platform desktop` or `android` is appropriate only when the other platform
  and the shared protocol are unaffected. Documentation-only edits do not need
  application tests. Test/workflow changes must exercise their own failure paths.
- Cover the changed path AND adjacent contracts: save/cancel/reopen and restart;
  accounting, warnings/breaks/restrictions; other budgets and settings; shared
  PC/phone state; and retained data through upgrade, as applicable. For bug fixes,
  add a regression that would have caught the reported behavior when practical.
- Review the final diff for unintended changes. Use fresh evidence from the
  final source; if it changes during checks, run the affected checks again. Never
  suppress a failure or weaken an assertion just to make the report green.
- Before local installation, use disposable profiles for behavioral tests and
  verify the actual package. After installation, inspect the changed real user
  flow and preserve the existing profile. Check widgets on the actual launcher,
  not only in a rendering fixture. Follow the delivery gates below.
- State what passed and any material gap in the final response. An automated
  pass does not prove every device/launcher path works, and a workaround is not
  a code fix. Investigate failures before declaring the changed behavior fixed;
  explicitly report unrelated blockers rather than hiding or reclassifying them.

# Version delivery

Develop and deliver changes locally first. After the relevant checks and
installer verification, update the user's actual local installation, preserve
their profile, and restart/open the updated application so they can try it.
Building an installer or updating the repository alone does not update the
user's running application. Use temporary profiles for automated tests before
updating the real installation; preserve history, settings, synchronization
credentials and per-game exclusions during the local upgrade.

Let the user try the local changes before publishing. Do not push a new version
or installer to GitHub until the user explicitly asks to publish those changes.
A local development or testing request is not permission to publish.

When the user requests publication, every new installable version must be
available directly from the GitHub repository's README. Publishing all the
matching files below is part of delivering that public version.

For each new application version:

1. Update the application version, run the relevant checks, and build and verify
   the Windows installer from the matching source.
2. Update `downloads/GameTimeMonitor-Setup.exe` with that verified installer.
   Regenerate `downloads/GameTimeMonitor-Setup.exe.sha256` using the stable
   download filename. Also update `downloads/KeepImproving-Windows-Setup.exe`
   with the exact same bytes and refresh its filename-specific SHA-256 file.
3. Update the version shown at the very beginning of both `README.md` and
   `README.hu.md`. Keep their direct installer links visible at the top and
   pointing to the branded file in `downloads/`. Keep the old fixed
   `GameTimeMonitor-Setup.exe` direct compatibility link in the opening lines for
   existing updater clients. Use full GitHub `/raw/refs/heads/main/downloads/`
   URLs. Before push and after publication, check that both installer paths give
   the same size and SHA-256 as `downloads/latest.json`. Do not use a
   relative installer link with `?raw=true`: it navigates through the blob page
   and the user has reported a GitHub error page during that download flow.
4. Keep `downloads/latest.json` matched to the verified installer (version,
   byte size, SHA-256 and the fixed compatibility download URL). The build generates it;
   include it in the same public delivery so older installed clients can detect
   the new version. Never point it at an unpublished or unverified installer.
5. Commit the matching source, installer, checksum, update manifest and README updates together,
   then push them to the GitHub default branch through the repository's allowed
   workflow. Verify that the remote README version and installer match.

Once the user asks to publish a version, these routine GitHub delivery steps
are authorized; do not ask for the same authorization again. The user authorized
public distribution on 2026-10-21; keep the repository public and use the README
download as the primary distribution path. For a public delivery, do not
substitute a local-only installer or a Releases-page-only download. Preserve
existing user history, settings and per-game exclusions during upgrades.

Documentation-only changes do not require a new application version or installer.

Before every GitHub publication, verify these release gates against the exact
installer and APK being delivered, using temporary profiles first. Record the
commands and results in TESTING.md; do not publish while a gate is failing:

- An older installed Windows client detects the candidate as an available update,
  downloads the matching installer, and upgrades while preserving history,
  settings, synchronization credentials, exclusions and unfinished edits. Check
  the visible update notification as well as the version comparison. After
  publication, verify the public latest.json, both README links, installer size
  and SHA-256; a local-only build is not available to the user's other computers.
  Run `python packaging/verify_delivery.py` before pushing the prepared files,
  then `python packaging/verify_delivery.py --online` after publication. Run
  `test_updates` and `test_update_install` for notification and install behavior.
- PC and Android exchange app inventories, common budget membership, limits,
  action order and complete warning/break/restriction plans in both directions.
  Verify shared usage accounting, selected device scope and phone enforcement.
  Never assume that transferring the quota also transfers its actions.
  Check the previous public client's snapshot reader as well: new optional
  protocol data must not make older linked clients reject history or budgets.
- Saving or synchronizing an edited budget preserves its timing mode and exact
  values, warning addition order, active break and remaining repeat interval,
  and any already granted save allowance. Include regression coverage for a
  one-minute break becoming a session count or 1440 minutes.
- Install the verified local builds on the user's actual PC and connected phone
  without uninstalling or clearing their data, reopen them, and let the user try
  the changes before publication. Keep the Android signing key stable.
- After an Android upgrade, inspect the existing widget on the actual home
  screen, including after leaving and reopening the app. Verify visible task
  rows and scrolling. Check that the heading, task titles and widget background
  open the app's Tasks page. Exercise checking and reopening with disposable
  tasks, preserving the user's tasks and history. A unit render of individual
  rows does not establish that the launcher's existing widget loads correctly.
  Preserve the widget ID, placement, appearance and task data. Never clear the
  launcher's data or delete/recreate the user's widget merely to pass the check.
  If a stale launcher view requires recovery, record it explicitly instead of
  reporting it as an application code fix or an ordinary successful upgrade.

# Resource usage

Run Windows GUI tests on the private test desktop used by `./check.ps1`, and
browser checks in a headless disposable profile. Keep automated input away from
the user's active desktop, including mouse movement, focus changes and opening
visible test windows. Verify live installations using background or read-only
checks while the user is working.

After every computer-use check, release all screen-capture sessions started for
the task so the Windows yellow capture border does not remain visible. The user
explicitly requires this cleanup every time. Prefer test-window renders or
read-only checks that do not start desktop capture. Stop capture itself rather
than disabling the operating system's capture indicator, and do not start a new
capture merely to verify that the border disappeared.

Keep CPU, memory, disk and network usage low, especially while the Hub is hidden
or minimized during gameplay. Prefer event-driven work and cached results;
poll fast only while work is pending or a visible countdown requires it. Preserve
foreground time accounting, warning/restriction responsiveness, synchronization
and upgrade durability when optimizing. Avoid repeatedly rebuilding unchanged
widgets or reading the catalog for a hidden window.

# Documentation

Keep both READMEs focused on the product and essential setup. Do not use them as
changelogs or describe ordinary interface conventions such as save feedback,
remembered filters or routine button behavior. Put development changes and
verification evidence in TESTING.md.

# Interface consistency

Make every new or changed interface fit the application's existing visual style,
language and interaction patterns. Prefer familiar, user-friendly placement and
behavior for navigation, actions and dialogs. Use the application's styled
components for confirmations, keep destructive actions clear and cancellable,
and visually check changed interfaces with representative window sizes and
both supported languages when relevant. Keep primary flows concise; place longer
explanations in contextual Help that opens in place. Show immediate progress
and a clear result for user-initiated saves and loading operations. Prefer
direct actions and avoid redundant clicks.

# Statistics service

Use the existing Supabase **Game Monitor** project `jtvdbqwmejrckjejjrdl` on its
Free plan. The user explicitly does not want Sites for this feature. Do not
create a replacement project, switch to paid hosting, or embed provider admin
credentials in the client. Server code and schema are in `sync_backend/`.
Preserve per-user code isolation, client-side encryption, local daily budgets
and history, and the server-only database grants when updating synchronization.
