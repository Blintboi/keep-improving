# Testing

## GitHub delivery of Windows and extension 2.50.36 with Android 0.7.52

The exact local builds below were selected for publication. The 120-stage source fingerprint was checked again before staging. Release evidence is under `test-reports/allow-2536/publication`.

- `upgrade-trial.py` installed the previous public 2.50.35 package in a disposable profile and matched its updater modules to `9b3b6ce`. Its private desktop notification showed the candidate. The old downloader read the candidate manifest and installer through a local test transport. The upgrade retained history, exclusions, language, the protected connection, a draft, a one-minute break, an opening balance and the reminder countdown. `python -m unittest -v test_updates test_update_install` passed 29 tests on the previous revision. The current run including `test_device_sharing test_target_actions test_early_break test_session_choices` passed 77 tests.
- Gradle `:app:testPreviewUnitTest` with `protocol.gradle` passed 72 tests including two encrypted exchange probes. `validate-return.py` verified both focus permissions, independent time accounting and a one-minute break with a phone-side save allowance edit from three to four minutes. The app and site values stayed at one and two minutes. `check-mixed.py` verified four member types, shared device scope and a 15-minute limit. `reader.py` and `read-previous.py` verified the previous reader against seven Android exports and three synthetic exchanges. The full suite covered inventories, action order, usage, enforcement, active breaks and retained save grants.
- `python packaging/release_manifest.py`, `python packaging/verify_delivery.py` and `python download_links.py` checked both Windows download names, the signed Android package, the three filename-specific checksums, the update manifest and the four README introductions before publication.
- After pushing `32e12a9` to public `main`, `python packaging/verify_delivery.py --online` verified the live update manifest and both Windows installers. `python download_links.py --online` followed the links in all four README introductions. Both Windows names returned 48,222,208 bytes matching the manifest, the Android download matched the verified 308,702-byte APK, and all three public SHA-256 files matched.

### Local installation and verification

The local build adds a per-answer focus exception, per-break save time and a foreground preference for reminders with an application button. Long lists in the focus, application and budget editors use more of the available space. The local installation preceded publication.

- `./check.ps1 -ReportDir test-reports/regressions/allow-2536-final` passed all 120 stages with 1,797 tests, including 124 browser and 248 Android tests, zero skips and the Python/Android interoperability check. The source fingerprint stayed unchanged. Earlier runs were superseded during development. A prior test expected a hidden field on cover breaks and a shared daily value. It now verifies that the field stays visible, the target-specific value survives reopening and the daily allowance stays unchanged.
- The initial native and website reproductions returned no save time. The new tests check a fresh allowance after a full break, stale requests, process and tab isolation, expiration, priority of independent restrictions and offline journal validation. `previous-reader.py` verified that the 2.50.35 reader at `9b3b6ce` accepted an encrypted synthetic snapshot with separate focus and metering flags and per-target break durations.
- `packaging/build.ps1 -LocalOnly` produced a 48,222,208-byte installer with SHA-256 `c25f377ae826e996e1210d2ee5d6abe8bae887286cc6e192b2737abfa16adf09`. The extracted payload matched the build. `package-qa.ps1` verified 170 source checks, 107 installer checks and 22 RTSS checks. Windows PowerShell refused the script during the unrelated-directory negative case. A separate PowerShell 7 invocation of the same extracted script confirmed explicit rejection and preserved the unrelated file.
- `packaged.py` ran 183 tests against the packaged modules. The private desktop probes covered 1000×700 Hungarian and 1380×920 English layouts. A transient browser run lost the unsaved linking field. The live polling path now keeps an open editor during a disconnect. Headless Brave checked the reminder switch, permissions, break minutes after reopening, scrolling, timers and automatic reload with pairing and tab retained.
- `install-local.ps1` backed up the installed 2.50.35 program and profile, upgraded in place and restarted in the background. All 35 profile and payload checks passed. `actual.py` verified 39 extension files, registration in Brave, 12 budgets, three opening questions and six conditions. `piano.py` saved only the requested foreground preference through the revision-checked local control endpoint. No user application was launched for the reminder test.
- `android/build.ps1` checked lint, signing and interoperability. The APK is 308,702 bytes with SHA-256 `a7eb53da06acb36471a6c11a13be96b8b2e706c45e46148d35fce05207de71d1`. On the headless emulator, System UI initially stalled before the upgrade. Once the launcher recovered, `emu-widget.py replace` upgraded 0.7.51 in place, verified the existing widget and tested checking, reopening and navigation. The installed APK hash matched. `emu-time.py` observed the overlay return at 62.5 seconds, release at 122.3 seconds and a fresh offer at 181.1 seconds with one-minute test intervals. During focus only the permitted work answer appeared, and selecting it released the application. Outside focus both choices returned.
- The installed desktop UI probes and `browser-installed.cjs` passed on isolated profiles. The 1000×700 Hungarian layout showed 11 complete rows in the budget member picker, nine in the unlock picker and 13 in the focus group picker. The 1380×920 English budget picker showed 16 rows. The live reminder preference was verified again after the probes.
- On the OPPO, `phone-identity.py`, `verify_phone_upgrade.py` and `install-phone.ps1` confirmed an in-place 0.7.51 to 0.7.52 upgrade with the verified bytes, original installation identity and all 13 profile checks passing. `widget_final_probe.py`, `widget_disposable.py` and `restore-scroll.py` passed all 15 launcher checks. The existing widget loaded without recovery, retained its appearance and position and opened Tasks from the heading, titles and background. The disposable task was checked, reopened and deleted. `oppo-flow.py` verified the focus checkbox and zero default break allowance on a new unsaved draft, then discarded it and returned to Home. Timed break enforcement and focus transitions were exercised on the emulator.

## GitHub delivery of Windows and extension 2.50.35 with Android 0.7.51

The verified local builds below are the public candidates. The final source fingerprint matched the 120-stage, 1,774-test run of `./check.ps1 -ReportDir test-reports/regressions/earned-2535`. The update trial used the previous public 2.50.30 client, its visible notification, the exact new installer and a temporary profile. The retained one-minute break, action order, active breaks, remaining repeat intervals and save allowances were checked by the upgrade and regression tests.

Additional checks are under `test-reports/earned-2535/publication/`. On a private desktop, `python -B -m unittest -v test_updates test_update_install test_device_sharing test_budget_unlock` passed 56 tests. Both update test modules also passed all 29 tests on the previous public revision. `reader.py` verified seven Android exports with the old Windows reader. Gradle `:app:testPreviewUnitTest` with `protocol.gradle` passed 50 tests across the two encrypted exchange probes, memberships, unlocks, shared plans, device scopes and phone choices. `read-previous.py`, `validate-return.py` and `check-mixed.py` confirmed backward reading, four mixed members, the selected devices, a 15-minute limit, a phone-edited prerequisite, and origin-only accounting. The full cross-language checks covered application inventories and enforcement.

The OPPO was unlocked for the remaining checks after the in-place upgrade. `phone-identity.py after` confirmed the installed APK hash. The existing launcher widget matched the preceding 0.7.50 launcher sample in ID, host, bounds and background. `widget_final_probe.py`, `widget_disposable.py` and `restore-scroll.py` passed all 15 checks. Five rows were initially visible. Scrolling, task navigation by heading, title and background, checking, reopening and deleting a disposable task, and returning from the app worked. No launcher recovery was needed. `oppo-repeat.py` checked all three unlock options and discarded only the new draft.

`check-phone.py` compared an encrypted USB export with the preceding 0.7.50 export. The first comparison of shared rules failed because the transport records stored unlocks separately. `full-profile.py` reconstructed the complete records on both snapshots, checked unchanged or newer same-writer revisions against the paired desktop and verified all 12 records exactly matched. Five newer edits changed only unlock settings. All 13 profile checks passed.

`python packaging/release_manifest.py`, `python packaging/verify_delivery.py` and `python download_links.py` verified both Windows filenames, Android, all three checksums, the update record and four README introductions before publication.

After pushing `9b3b6ce` to public `main`, `python packaging/verify_delivery.py --online` verified the live update manifest, both README links and the two 48,209,920-byte installers (SHA-256 `cef3b8f01c4acf364ad040cbee9f7e7d30553564d701019883c4a82dc39a8714`). `python test-reports/earned-2535/publication/download_links.py --online` independently verified all four README introductions, the Windows binaries, the 306,974-byte Android APK (SHA-256 `18ae9cf4bca8a09c1c51760214b735ef0a9e1f7ec45b3e74b6f4ad4e488b9cbc`) and all three checksum files. The published extension manifest reports version 2.50.35.

## Local Windows and extension 2.50.35 with Android 0.7.51 (66)

A choice using a completed prerequisite now spends it once per member or once across the whole budget. By default it follows the question's session allowance. The explicit choice is independent of the daily allowance. Work answers, active visits, breaks and daily renewal retain their previous semantics. The editors present this setting only for a specific opening answer. The Windows list describes the effective scope.

- Reproduced a completed Pomodoro followed by a casual visit to one site. Another member showed 4/4 visits available with an unmet 0/1 Pomodoro. The new browser request regression failed on the old behavior (`test-reports/earned-2535/before.log`). Read-only checks with the frozen 2.50.34 and 2.50.35 modules against the same profile confirmed that only the second, unused member gained access. No user history or opening receipt was rewritten.
- Additional encrypted snapshot fields carry the optional scope, hashed local receipt identities and local subtotals at different cutoffs. Legacy fields still carry the whole-budget cutoff and clipped totals. Both runtimes test independent allowances, paired app/site balances, retries, freshness, clipping of overlapping intervals and malformed snapshots. An early test used a fractional start time for an exact comparison with a millisecond cutoff. The deterministic fixture uses a whole-second start within the budget day and retains the exact assertion.
- Evidence under `test-reports/earned-2535/` uses private Windows desktops, disposable profiles and headless Brave. `python header-views.py` checked Hungarian and English, narrow windows, cancel, save, reopen and restart. `node tests/browser_panel_smoke.cjs` verified the selector after a reload and budget edits. `node reload.cjs --dashboard` checked automatic reload from version 2.50.34 with the existing pairing, open tab and covered address.
- `packaging/build.ps1 -LocalOnly` produced `dist/earned-2535/GameTimeMonitor-2.50.35-Setup.exe` (48,209,920 bytes, SHA-256 `cef3b8f01c4acf364ad040cbee9f7e7d30553564d701019883c4a82dc39a8714`). Defender and secret checks passed. `package-qa.ps1` matched all 170 module and extension checks and passed 107 installer checks and 22 RTSS checks. Windows PowerShell refused the script during the intentional unowned-folder failure test. We separately invoked the extracted setup with PowerShell 7 in a fresh fixture, verified the existing file was unchanged and checked the installer log for the explicit unowned-folder refusal. `python upgrade-trial.py` used the actual public 2.50.30 update notice with a local manifest fixture, downloaded the exact candidate, tested the upgrade and verified settings, credentials, history, exclusions, unfinished edits and the legacy client's acceptance of the new Android export. `python packaged.py` passed 100 tests on frozen modules.
- `android/build.ps1` passed unit tests, lint, interop, APK signature and certificate comparison. The SHA-256 of `dist/KeepImproving-Android-0.7.51.apk` is `18ae9cf4bca8a09c1c51760214b735ef0a9e1f7ec45b3e74b6f4ad4e488b9cbc`. `python emu-widget.py replace` initially could not find the existing widget during a System UI restart on the cold emulator before installation. After startup the full upgrade from 0.7.50 preserved widget ID, bounds, titles and status, and passed checking, reopening and navigation. The on-device APK hash matched. `emu-scope.py` and `resume-scope.py` verified the editor in English and Hungarian on the disposable emulator, including a 720 × 1520 display. The first English probe assumed a minimum height for the text inside a spinner. Reading the label directly resolved the probe failure. The temporary draft was discarded and the emulator display and language restored.
- `./check.ps1 -ReportDir test-reports/regressions/earned-2535` passed 120 stages with the same source fingerprint. All 1,774 tests passed (1,407 desktop, 123 browser, 244 Android), with zero skips. The interop test consumed the Android-generated member export and verified the desktop retained the other member's available round without re-exporting received usage.
- `install-local.ps1` backed up the existing profile and upgraded the local PC from 2.50.34 to 2.50.35 in the background. All 35 data and file integrity checks passed again after restart, including saved receipts, Pomodoro timestamps and reset boundaries. `python installed-scope.py` verified the actual stored balances using the installed modules read-only. `python installed-scope.py views` verified the editor using the same installed code in an isolated profile. `python actual.py` checked the local API, all 39 installed Brave extension files and the enabled registration. Headless Brave loaded version 2.50.35 from the installation and passed `node browser-installed.cjs`. `python packaged.py --installed` passed all 100 tests again.
- `python phone-identity.py before` saved the installed Android APK, package identity and launcher registration. `install-phone.ps1` performed an in-place `adb install -r` upgrade from 0.7.50 to 0.7.51 on the connected OPPO with the screen locked. `python phone-identity.py after` confirmed matching candidate bytes, version, application UID, original install time and widget registration. The app process and monitoring service were running and the accessibility service was bound. `python live-peer.py` verified a subsequent real peer sync included the new member-aware data and matched the original aggregate reset boundary. The phone remained locked. Opening the actual editor, comparing the live phone profile in detail, and verifying task rows, scrolling and interactions on the original OPPO launcher remain unverified. Only the emulator received those interactive checks. Local installation only, no GitHub publication.

## Local Windows and extension 2.50.34

The saved one-round condition and the selected answer were present in storage, the local API and the synchronized rule. There were two similarly named groups. Read-only inspection found the other group open in the native editor on one check. The original observation cannot be attributed conclusively to a specific click. A direct Edit by name did not lose the saved setting in a 2.50.33 test profile, even with a pending synchronization. The condition and the name could scroll out of sight separately. The Windows list now shows the saved condition, and the editor keeps the budget name and a shortcut to its condition visible.

- The PC statistics shortcut previously opened a new individual budget for a member of a group. A browser save moved an existing group to the end of the list. A sync could reorder shared and local groups. New regressions failed on these cases before correction (`test-reports/retain-2534/before.log`, `sync-before.log`). In headless Brave, the current-site shortcut for an explicitly listed subdomain and a site in two groups both opened blank forms. The shortcut now respects subdomain boundaries and offers the actual matching groups. The list preserves local order. No sync protocol or Android client change was required.
- The initial regression run was stopped when the native editor heading was added. The following evidence uses the final build under `test-reports/retain-2534-final/`, with private Windows desktops and disposable profiles. `python twelve.py` opened both similarly named budgets by their own Edit buttons in a 12-budget profile at 1380 × 920, saved, navigated between them, restarted and verified the heading and selected answer. `python stat-sync.py` checked immediate reentry after clicking Save, deferred synchronization, a second profile applying the shared condition, an unrelated edit from that profile, editor reconstruction and restart. An earlier disposable synchronization fixture held a test database open during cleanup. Closing it before temporary folder removal fixed teardown. `python header-views.py` exercised Hungarian and English, narrow windows, long names, renaming and cancellation.
- `packaging/build.ps1 -LocalOnly` produced `dist/retain-2534-final/GameTimeMonitor-2.50.34-Setup.exe` (48,201,728 bytes, SHA-256 `8c534293316c908c64a02e2983d6afab9c4b5870889f13971b9ed8209531cb72`). Defender and secret checks passed. `package-qa.ps1` verified 170 bundled module and asset comparisons, 107 installer checks and 22 RTSS checks. `python packaged.py` passed 76 tests against frozen modules. `python upgrade-trial.py` exercised the public 2.50.30 update notice and candidate download through a local fixture, actual installation, retention of credentials, history, exclusions, language, remaining visits, a one-minute break and an unfinished draft, and reading the Android exports with the old client. `node reload.cjs --dashboard` verified automatic 2.50.33 to 2.50.34 extension reload with the pairing, open tab and covered URL preserved.
- `node tests/browser_panel_smoke.cjs` covered the saved answer, reopen by key, separately tracked subdomains, and selection among several matching budgets. The `--member-layout` run passed in Hungarian and English at three sizes. `./check.ps1 -ReportDir test-reports/regressions/retain-2534-final` passed all 120 stages on the final source, including diff and cross-language checks. All 1,769 tests passed (1,405 desktop, 123 browser, 241 Android), with zero skips.
- `install-local.ps1` backed up the profile and previous program, then upgraded the local PC from 2.50.33 in the background. All 33 integrity, retention and installed-file checks passed, including a repeat of `python verify_upgrade.py verify` after restart. Read-only `python actual.py` compared the installed app's browser API to the stored conditions, opening choices and group order. The selected answer appeared in the summary after upgrade. The enabled Brave registration pointed to the verified extension directory and all 39 files matched. Headless Brave loaded the installed extension version 2.50.34 and passed `node browser-installed.cjs` in a disposable profile.
- In an isolated desktop with a separate profile, `python installed-native.py` ran the named Edit route on the installed modules, checked the condition shortcut, opened the other group, returned to the original and checked again after restarting. `python packaged.py --installed` passed all 76 tests. The user's live data was inspected read-only. No phone installation or GitHub publication was performed for this change.

## Local Windows and extension 2.50.33 with Android 0.7.50 (65)

The existing daily prerequisite remains the default. A budget can now require fresh progress from each break start or on each use of a selected opening answer. The first use of the budget day also needs progress. A break must finish even when the new work finishes first. Only accepting the selected answer consumes progress. The current visit continues. Earlier rounds remain in history and do not provide credit for later visits.

Local checks used private Windows desktops, disposable profiles, headless Brave and a disposable Android test budget. Unless otherwise specified the scripts and logs below live under `test-reports/renew-2533/`.

- `python -m unittest test_budget_unlock test_session_choices_ui.ChoiceInterfaceTests.test_each_casual_visit_requires_a_new_round_even_with_recall` passed 10 tests (`new.log`). These cover both orders of break and work completion, repeated and early breaks, a 04:00 renewal, clipping crossing sessions, restart, draft cancellation, duplicate answers, recall, shared reset propagation and stale progress. An early test used a synthetic timestamp too close to the epoch for Windows local time conversion. It now uses a valid local wall clock. `python visual.py` checked Hungarian at 1000 × 700 and English at 1250 × 830. `python native-chooser.py` checked both languages at 650 × 500. The work answer preserved earned progress. Selecting the casual answer consumed it once and disabled only that answer on the next visit. `python old-question-repeat.py` sampled the three saved opening questions read-only. In a separate profile it checked their answer labels and IDs, selected a repeat condition, saved and reopened each rule, then removed the question and cancelled the edit. The original options and selected condition were retained.
- `node --test tests/browser_continuity.test.cjs` passed 26 tests. `node tests/browser_panel_smoke.cjs` saved and reopened the answer target. `node loop.cjs` exercised two overlapping questions, work access and two single-use cycles with a live local application and simulated focus completions. It also checked the in-page draft and scroll position. `node reload.cjs --dashboard` verified automatic 2.50.32 to 2.50.33 reload, preserving the pairing and open tab.
- `packaging/build.ps1 -LocalOnly` produced `dist/renew-2533/GameTimeMonitor-2.50.33-Setup.exe` (48,193,536 bytes, SHA-256 `b1ba153569dad132210d9ea5d8999d100e67681791637a27c7cd3f87653bb219`). `package-qa.ps1` verified 170 bundled source and asset comparisons, 107 installer checks and 22 RTSS checks. `python packaged.py` passed 55 tests loading the changed modules from the frozen package. `python upgrade-trial.py` exercised the public 2.50.30 update notice, local candidate download, actual installer, retention of credentials, settings, history, exclusions, drafts, remaining visits and a one-minute break. The older reader accepted the Android exports including the new repeat fields.
- A new interoperation test used an unavailable Java file writer. The first regression run was stopped during desktop checks to correct that test and restart from the beginning. `android/build.ps1` passed tests, lint, interoperation and signing verification on the final source (`build3.log`). `python android/verify_interop.py` also checked that the PC imported and returned an Android reset timestamp without recounting old progress. `dist/KeepImproving-Android-0.7.50.apk` is 303,082 bytes, SHA-256 `7ee044452888812e849affe488893beb6b22fdd039b28d6223f6c729d288f64e`.
- `python emu-widget.py replace` upgraded the emulator from 0.7.49, verified the installed bytes, retained launcher widget ID, bounds, titles and status and checked task completion, reopening and links. The first UI dump had no root and the automatic retry succeeded. `emu-probe.py` and the Clock trial exercised the signed APK with real one-minute Pomodoros. Work remained available at 0/1, the first round enabled casual access and the next visit required another round. After switching the trial to a two-minute usage interval and one-minute break, expiry alone still left Clock covered. Completing a new round unlocked it. Both completions remained in history. Inspected English at 1080 × 2400 and Hungarian at 720 × 1520. Removed the test budget and restored emulator settings.
- `./check.ps1 -ReportDir test-reports/regressions/renew-2533` passed 120 stages and 1,765 tests (1,401 desktop, 123 browser, 241 Android), no skips. The interoperation stage passed and the final source fingerprint matched.
- `install-local.ps1` backed up the existing PC profile, upgraded 2.50.32 in place and restarted the app in the background. All 33 checks passed at installation and after restart (`verify_upgrade.py verify`). `python packaged.py --installed` passed 55 tests against the installed modules. `actual.py` verified the local API before and after the upgrade, including the three existing opening questions in 12 budgets. Brave's registered extension was enabled and all 39 files matched. `node browser-installed.cjs` loaded the installed 2.50.33 worker in a disposable profile and passed the editor and panel checks.
- On the OPPO, `widget_final_probe.py before` recorded the original widget and `verify_phone_upgrade.py before` saved an encrypted snapshot and the previous APK. `install-phone.ps1` checked the signing identity and upgraded 0.7.49 in place with `adb install -r`. The installed APK matched the signed emulator-tested bytes. All 13 profile checks passed, including pairing, usage, completed rounds, shared rules and task history.
- The first `widget-after.ps1` run stopped before editing tasks. The OPPO launcher showed a widget loading error both initially and on retry (`launcher-after-initial.log`, `launcher-retry-initial.log`). After opening Tasks and returning Home, `launcher-status.py` found rows and no error before any task edits (`launcher-reopen.log`). A delayed automatic refresh could also have run during this interval. This was an observed recovery. The widget and launcher data were retained. On rerun `widget-after.ps1` checked, reopened and deleted one disposable task. All 15 checks passed including widget ID, placement, background, original rows, scrolling, heading, title and background links to Tasks, and leaving and reopening the app.
- `python oppo-repeat.py` verified the daily, break and both answer choices in a new draft on the OPPO, selected the casual answer and discarded only that draft. No personal budget was modified. On return Home the original widget showed rows without a loading error (`launcher-confirmed.log`). Timed enforcement was tested on the emulator. No GitHub publication.

## Local Windows and extension 2.50.32 with Android 0.7.49 (64)

A new opening question defaults to unlimited openings for both answers. Only the casual answer consumes time. Each answer can independently limit openings or count time. The existing session marker stays in the serialized question for older clients. It has no session threshold in the editor or engine. Clock, independent session, focus, prerequisite and zero-minute restrictions still apply.

Local checks under `test-reports/choice-2532/` used private Windows test desktops, headless Brave with disposable profiles and an Android emulator. All paths below refer to that report directory unless a repository path is given.

- The original code failed both new desktop cases in `before.log`. There was no independent add button and the native cover prevented choosing work after a usage cap. The focused run passed 39 tests. `python visual.py` verified Hungarian at 1000 × 700 and English at 1250 × 830. `python old-questions.py` read the two existing question steps without modifying the live profile and checked their fields, save, reopen and cancellation in a temporary profile.
- `node tests/browser_panel_smoke.cjs` covered the direct action, optional counts, independent metering, timing changes, allocation fields, saving and reloading. The separate `--member-layout` run exercised three sizes and both languages. A first pass logged a connection closing during teardown. Another run timed out in CDP. The final rerun passed cleanly (`web3.log`). `node mixed.cjs` saved and reopened a combined website and Android budget with a web-only question and distinct 3- and 8-minute breaks. `node tests/browser_continuity_smoke.cjs` passed separately with `--usage-choice` and `--live-expiry`, including navigation, refresh and independent focus blocking. `node reload.cjs --dashboard` verified automatic reload from 2.50.31, retaining pairing and the open tab.
- `packaging/build.ps1 -LocalOnly` produced `dist/choice-2532/GameTimeMonitor-2.50.32-Setup.exe` (48,181,248 bytes, SHA-256 `e20a1e9f83cc1d98282b23c2b77d205e45627c6361d7637dec7c743979239006`). `package-qa.ps1` verified the extracted payload with 169 source and asset comparisons, 107 installer checks and 22 RTSS checks. `python packaged.py` ran 45 tests using the frozen changed modules. `python upgrade-trial.py` exercised the public 2.50.30 client's update notice, matching download through a local fixture, installation, history, exclusions, credentials, drafts, one remaining opening out of two, a one-minute break and the older snapshot reader with four Android exports.
- `android/build.ps1` initially exposed three Brave fixtures that relied on the previous answer defaults. They now explicitly configure that policy and retain the original assertions. The repeat build passed tests, lint, interoperation and signature checks. `dist/KeepImproving-Android-0.7.49.apk` is 299,582 bytes, SHA-256 `9f59cf1e1e4caa494a6c3693826c548893614105797af98939b45c0481c66c0e`.
- On the emulator the initial UI dump had no root before installation. Sleeping and waking the emulator recovered System UI. `python emu-widget.py replace` then upgraded 0.7.48 in place, verified the installed bytes and checked the existing widget, checkboxes and links. `emu-probe.py` and `emu-choices.py` exercised a one-minute Clock budget with no session cap. Work was unmetered, two casual openings consumed the budget, then only the timed answer locked. The phone rounds elapsed fractions up to seconds and displayed 1:01 against 1:00. Another 12 seconds of work left that reading unchanged. The temporary rule was removed and the emulator settings restored.

- `./check.ps1 -ReportDir test-reports/regressions/choice-2532` passed 120 stages with 1,756 tests (1,396 desktop, 122 browser, 238 Android), no skips, stable source fingerprint and passing interoperation. This included the budget timing, active break, update, task and synchronization suites.
- `install-local.ps1` upgraded the local 2.50.31 profile in the background. All 33 profile and package checks passed before and after restart (`verify_upgrade.py verify`). `python packaged.py --installed` passed 45 tests. `actual.py` checked the read-only local API before and after the upgrade, including the two saved opening questions across 12 budgets. Brave's enabled entry points at the installed directory, all 39 extension files match and `node browser-installed.cjs` loaded the actual 2.50.32 worker and passed the panel tests in a separate profile.
- On the OPPO, `verify_phone_upgrade.py before` saved an encrypted snapshot and previous APK. `install-phone.ps1` verified identity and signing key before upgrading 0.7.48 with `adb install -r`. All 13 profile checks passed. `widget-after.ps1` verified installed bytes, tested a disposable task through completion, reopening and deletion, then passed all 15 launcher checks, including original widget ID, placement, background, scrolling and opening Tasks via heading, title and background. `python oppo-choices.py` opened a new budget on the phone and checked both blank allowance fields and the two time switches. Both dialogs were dismissed without saving and the phone returned to its home screen. Timed expiry was exercised on the emulator. No personal budget was edited for testing.

This update is local only.

## Local Windows and extension 2.50.31 reminder countdowns and away activities

The previous desktop sent the computer closing time to the browser but omitted an earlier continuous-use reminder. The new countdown projects the existing scheduler state, including acknowledged repeats, delayed displays, inactivity and daily reset. The Windows sidebar, tray menu, notification list, extension popup and browser notification list share that state. The sidebar jumps to the reminder. In the first narrow-window check the target was below the visible list. Scrolling after layout fixed that and the regression now verifies the row is in view.

A reminder can list foreground apps, games and websites that indicate the user is away. Matching activity drops that timer and its pending alert even during playback. Switching away begins a fresh interval. Each reminder has an independent session identity. The previous checkpoint format remains readable. No additional device permissions, browser polling in hidden pages or new game overlays are required.

Verification under `test-reports/next-2531/` used disposable profiles, a private desktop for Windows GUI tests and headless Brave.

- `python -B -m unittest -v test_active_reminders test_timer_views.TimerInterfaceTests.test_active_reminder_precedes_later_bedtime_on_desktop_and_browser` and the two targeted `test_notification_list` cases passed 14 checks. Before the fix the timer fixture returned only `clock_limit` when a 15-minute reminder preceded an hour-long bedtime timer. The tests now check both orders, legacy receipts, independent rules, cleanup of queued alerts and the editor's save, cancel, reopen and removal paths.
- `visual.py` checked the sidebar shortcut, notification row, editor and activity picker at 1000 × 700 in Hungarian and 1250 × 830 in English. `browser-qa.cjs` added a website by URL, checked the saved host after reopening, removed it and checked the countdown in the extension and the live panel at narrow and wide sizes. The test popup showed the shorter reminder before Sleep Mode.
- `packaging/build.ps1 -LocalOnly` built the 48,177,152-byte Windows installer with SHA-256 `c14d7232ca4d35b893cf0989a45aa02d1452bb7d4f3aee33dd4d14ddf1c4b360`. `private_shell.py package-qa.ps1` verified the exact extracted payload, 169 source comparisons, 107 installer checks and 22 RTSS checks. Defender reported no detections. The private Python loader initially lacked the module path for Qt icon lookup. After supplying the packaged paths, `packaged.py` passed all 14 checks against the shipped modules.
- `session-flow.py` exercised the hidden controller, browser bridge, notification UI and timers for 260 simulated seconds of continuous playback. Both the selected player and the selected website cleared a pending interval four seconds before delivery. The browser reported the full duration on each return and alerts appeared only at seconds 123 and 250. A selected site in the background had no effect and the hidden controller did not reload the library.
- `upgrade-trial.py` exercised the previous public 2.50.30 update notice and installer flow with a local manifest and the exact candidate bytes. It retained language, a pending edit, credentials, history and exclusions, and verified the older reader against four Android exports. `restore-check.py` loaded the newly installed modules against a 2.50.30 checkpoint with 45 seconds left and a prior alert receipt. The first alert stayed acknowledged, the next appeared once at 45 seconds and the timer returned to 3600 seconds.
- `node reload.cjs <Brave> --dashboard` tested automatic extension reload in a disposable browser with a dashboard and a covered tab open. It used a copy of the user's installed 2.50.30 extension files and then the candidate 2.50.31 directory. The new worker loaded automatically, kept the pairing and tab position, restored the original URL after the restriction ended and opened no update tab.
- `./check.ps1 -ReportDir test-reports/regressions/next-2531` passed all 120 stages with 1,752 tests and zero skips. The source fingerprint matched before installation. `install-local.ps1` backed up the prior installation and profile, installed the verified installer locally and resumed the program in the background. All 33 integrity, installed-file and preservation checks passed at installation and after reopening. `packaged.py --installed` passed 14 checks on the installed modules.
- All 39 installed extension files matched the source and the enabled Brave registration pointed to that folder. `node browser-installed.cjs` ran the installed 2.50.31 worker in a disposable headless profile. The notification list counted down from 48:59 to 48:57 and the popup returned 48:56 before the one-hour closing time.
- `live-check.py` read the running 2.50.31 bridge while Windows had been idle for more than 30 minutes. Only Sleep Mode was expected for these two timers. The saved hourly repeat and the user's timeout were preserved. `return.py --installed` copied only the reminder and idle settings to an isolated profile. Simulated input started a 60-minute countdown, five minutes of inactivity cleared it and playback restarted it. No user input was generated. The user's own browser popup during an active interval was not observed. This update is local only.

## GitHub delivery of Windows and extension 2.50.30 with Android 0.7.48

This release uses the locally installed builds described below. The source fingerprint matched the full 120-stage `./check.ps1 -ReportDir test-reports/regressions/active-2530` run. Rechecked 169 packaged modules and assets with `python test-reports/active-2530/verify_frozen.py`. The installed Windows executable and all 39 extension files match the verified build. The enabled Brave entry points to that directory. `node browser-installed.cjs` loaded its actual 2.50.30 worker in a disposable headless Brave profile, paired it to a disposable Windows profile, then saved, reopened and changed the continuous-use reminder.

`apksigner verify --print-certs` confirmed the same signing identity as public version 0.7.47. `aapt dump badging` reported 0.7.48 (63). Rechecked the installed OPPO APK with `adb shell sha256sum`. It matches the signed build, the emulator-tested APK and the existing in-place phone upgrade with all 13 profile and 15 launcher checks documented below. No reinstall was necessary.

Release fixtures and reports are under `test-reports/publication-2530-0748/`. On a private desktop `python old_update.py` installed the public 2.50.29 package, verified its checksum and compared its installed update and snapshot modules to revision `b5b9f7a`. The older client displayed the update notice, downloaded the exact proposed bytes through a local response fixture and ran the upgrade. History, protected sync credentials, settings, exclusions, overrides and a work-in-progress budget draft survived. `python -B -m unittest -v test_updates test_update_install` passed 29 tests on each revision.

`python android/verify_interop.py --build-dir <android-build>/app` passed. `reader.py` checked seven Android exports using the previous Windows reader. The Gradle probes `UnlockInteropProbe`, `PickInterop`, `BudgetUnlockTest` and `BudgetMembersTest` passed all 15 tests. `read-previous.py`, `validate-return.py` and `check-mixed.py` verified encrypted exchanges and backward reading in both directions. The desktop-only trigger stayed local. Four mixed members, the selected device scope, 15-minute budget and phone-edited unlock conditions survived without double counting. The full suite also covered inventories, ordered warnings, breaks, restrictions, phone enforcement, active breaks, repeat intervals and save allowances.

`python packaging/release_manifest.py` generated the update record. Before publication, `python packaging/verify_delivery.py` and `python test-reports/publication-2530-0748/download_links.py` verified the two Windows installers, signed APK, all three checksums and four README introductions.

After pushing `80650a8` to public `main`, `python packaging/verify_delivery.py --online` verified the live update record, README links and both 48,164,864-byte Windows downloads against SHA-256 `c06cd43e231d801c3dbd50c6b898549273af713f748d1b7b0f1e93b6298afd4f`. `python test-reports/publication-2530-0748/download_links.py --online` independently verified the four published README introductions, the two Windows downloads, the 299,070-byte APK (SHA-256 `45b8bdb861f5395b912ea2531a5a0d0868af2077feea02dc081cc57d16ea6a11`) and all three checksum files. The extension manifest on the default branch reports 2.50.30.

## Local Windows 2.50.30 continuous PC use reminders

The Notifications editor and the bundled extension can schedule a local reminder after a configurable interval of continuous PC activity. Each reminder follows its selected weekdays and the configured day boundary. A user can choose one alert per day or repeat while active. The existing input and audible media policy supplies the activity signal. Lock, suspend and a qualifying idle break start a new interval. The timer never uses a sum of overlapping app or budget totals. A checkpoint in the local profile and delivery receipts protect against duplicate alerts across restarts. The PC-only rule stays out of the legacy phone editor.

Local checks in `test-reports/active-2530/` used disposable profiles, a private Windows desktop and a headless Brave instance.

- The initial five cases in `test_active_reminders` failed with the old implementation. The final seven passed, including 50 minutes of use, a ten-minute idle gap and the next full hour on return. Also exercised media, lock, suspend, day reset at 01:00, retries, suppression of missed repeats, disabled days, independent timers, restart and phone snapshot compatibility.
- `visual.py` checked Hungarian and English editor layouts at 1000 and 1050 px. `browser-qa.cjs` checked the new form in Brave at 390 and 1040 px, saved 49 minutes, reopened it and switched to once daily. The Qt round-trip test covers cancelling a draft. The desktop save operation kept the device scope local.
- `packaging/build.ps1 -LocalOnly` produced `dist/active-2530/GameTimeMonitor-2.50.30-Setup.exe` with SHA-256 `C06CD43E231D801C3DBD50C6B898549273AF713F748D1B7B0F1E93B6298AFD4F`. `private_shell.py package-qa.ps1` compared the extracted setup and payload with the build, checked 169 packaged modules and assets against source and ran the native installer on a temporary profile. All 107 bundled install checks and 22 RTSS bridge checks passed. The package scan reported zero detections.
- `packaged.py` passed eight tests using modules loaded from the packaged executable. With a one-minute interval, `live.py` showed two actual Qt popups after 60.14 and 120.36 seconds without stealing focus. `controller.py` ran 1,323 synthetic clock samples through the hidden application with game, editor and media activity. It delivered at seconds 360 and 1321 with a ten-minute break between sessions and no catalog reloads.
- `configure.py dry-run` applied the Hungarian editor defaults through the regular notification draft and Store APIs to a disposable in-memory database copy. A second application added no duplicate. Compared all other profile settings, including credentials and draft entries.
- `./check.ps1 -ReportDir test-reports/regressions/active-2530` passed all 120 stages with 1,746 counted tests, zero skips and an unchanged source fingerprint. This covered desktop, browser, Android and cross-language compatibility.
- `install-local.ps1` backed up the prior installation and profile, then upgraded Windows from 2.50.29. `verify_upgrade.py verify` passed 33 checks at installation and after reopening. `packaged.py --installed` passed all eight checks with the installed executable. The first enable attempt stopped before writing because the prior process was still exiting. The local helper waited for the process to finish and then `enable.ps1` saved exactly one enabled 60-minute daily repeating rule. After the background restart, `configure.py status` confirmed the saved rule and a live timer advancing from zero past 30 seconds. The one-hour intervals were tested with simulated time, and the shorter visual trial ran in real time. Local Windows delivery only.

## Local Android 0.7.48 budget member picker

On the disposable Android device with the signed 0.7.47 APK, the phone budget editor offered only local packages and returned no results for `search console`. In the first targeted Gradle run both new checks failed, including saving a website by itself. PC group editing also stopped listing matches after 101 entries. The new picker uses the existing Android, PC, game and website identities for budgets and timed prerequisites. Only the normalized host is kept when pasting a web address. Shared rules keep portable game keys and direct PC commands use native game IDs. An explicit empty non-phone selection differs from a pre-upgrade draft that must retain the previous members.

- The first complete run exposed an asynchronous test that read the scope before the Android dialog callback ran. The test now waits for the main looper to deliver the click. `./check.ps1 -Platform android -ReportDir test-reports/regressions/mobile-picker-0748-final` passed the unchanged-source check, all 237 Android tests, lint and interoperation. Seven picker regressions cover domain validation, inventory identity, search across categories, draft restoration, cancellation, phone/PC scope, the shared record and explicit removals. The PC application and the shared wire format are unchanged.
- Under `test-reports/mobile-picker-0748/`, the separate Gradle `PickInterop` fixture and `python check-mixed.py` sent an encrypted phone-created group through the Windows reader. All four members (Android app, PC executable, game and Search Console), a 15-minute limit and linked device scope survived import and re-export without duplication. On the private Windows desktop `python -B -m unittest -v test_device_sharing test_budget_unlock` passed 19 tests.
- `./android/build.ps1` verified the existing signing identity, lint and interoperation. Version 0.7.48 (63) is 299,070 bytes with SHA-256 `45b8bdb861f5395b912ea2531a5a0d0868af2077feea02dc081cc57d16ea6a11`. `emu-widget.py replace` upgraded 0.7.47 in place on the headless emulator, verified the existing widget and tested checking, reopening and navigation. `emu-members.py en` selected Search Console without a history entry, saved a website-only budget and recovered the selection after a process restart. `emu-members.py hu` checked the smaller Hungarian layout and cancelled an unsaved selection. Reviewed both the 1080 × 2400 English and 720 × 1520 Hungarian picker with the software keyboard open and dismissed.
- `verify_phone_upgrade.py before` saved an encrypted profile snapshot and the original APK. `install-phone.ps1` verified the certificate and installed the emulator-tested APK over 0.7.47 on the OPPO. All 13 profile checks passed, including the pairing, usage, shared rules, focus rounds and task history. The installed bytes matched the verified package.
- On the OPPO launcher, `widget_disposable.py` checked and reopened a disposable task, then deleted it. `restore-scroll.py` restored the original visible rows. All 15 checks in `widget_final_probe.py after` passed, including identity, placement, background, tasks, scrolling, links and return from the app. In the actual phone editor `phone-picker.py` found and checked Google Search Console using `search console`. The UI probe initially stopped at the system spinner because its window title is PopupWindow. After confirming the owner and popup entries, the probe resumed from that list, toggled a synced PC game and cancelled without saving any personal rule changes. Local phone delivery only.

## GitHub delivery of Windows 2.50.29 and Android 0.7.47

The release uses the two locally installed builds verified below. The source fingerprint matched the full 119-stage run of `./check.ps1 -ReportDir test-reports/regressions/all-games-2529`. Rechecked the packaged Windows modules with `python test-reports/all-games-2529/verify_frozen.py` (168 checks). `apksigner verify --print-certs` confirmed the same signing identity as the public 0.7.46 APK. `aapt dump badging` reported 0.7.47, version code 62.

Release probes and logs are under `test-reports/publication-2529-0747/`. On the private Windows desktop, `python old_update.py` installed the checksum-verified public 2.50.26 setup and checked its frozen update, notification and snapshot code against revision `f3a2025`. The client displayed the new version and downloaded the proposed installer through a local response fixture using its actual manifest and bytes. The native upgrade preserved history, exclusions, overrides, protected sync credentials, language and an unfinished budget draft. `python -B -m unittest -v test_updates test_update_install` passed 29 tests on each revision.

`python android/verify_interop.py --build-dir <android-build>/app` passed. `python reader.py` checked seven Android exports with the previous Windows reader. Repeated the encrypted prerequisite exchange with the Gradle `UnlockInteropProbe`, `BudgetUnlockTest`, `validate-return.py` and `read-previous.py`. The previous reader accepted both directions. The desktop received the changed any-condition rule and the phone contribution exactly once. The full suite also covered inventories, membership, device scope, shared usage, ordered actions, phone enforcement, one-minute breaks, active breaks, repeat intervals and retained save allowances.

`python packaging/release_manifest.py` generated the update record. Before publication, `python packaging/verify_delivery.py` and `python test-reports/publication-2529-0747/download_links.py` verified both Windows filenames, the Android APK, all three checksums and the four README introductions.

After pushing `8d7d54b` to public `main`, `python packaging/verify_delivery.py --online` verified the live updater record, both README links and both 48,156,672-byte Windows downloads against SHA-256 `cac59f79e45f5cc8379c4ccc5fd7c3ef18d123543d7b083aa248062cee6a273e`. `python test-reports/publication-2529-0747/download_links.py --online` independently verified the four public README introductions, both Windows downloads, the 290,510-byte APK (SHA-256 `f77a49a04c901ba501a3375479da576af0c07cc9185b4bc4b84e369022bdfabd`) and all three checksum files.

## Local Windows 2.50.29 game selection

Selecting All games collapses individual game rows in the available list and selection summary. Clearing that choice restores the individual checks and respects the current search. Accepting the selection saves the category once and retains unrelated members. This applies to both the budget and its time-based unlock condition. Existing settings are left unchanged on upgrade.

- On the private Windows desktop `python -B -m unittest test_all_games_picker -v` reproduced the original issue in all three cases before the fix. All three passed after the change, including toggling from either column, search, reopening and cancelling, single-game selection and computer-period exclusivity.
- `test-reports/all-games-2529/visual.py` checked Hungarian and English at 820 and 740 pixels with the category selected and cleared. It also checked copying an existing group containing both the category and a game. The isolated `browser-qa.cjs` and `browser-unlock.cjs` runs in headless Brave verified game availability, restoring draft choices, saving and reloading both types of selection.
- `packaging/build.ps1 -LocalOnly` produced a 48,156,672-byte installer with SHA-256 `cac59f79e45f5cc8379c4ccc5fd7c3ef18d123543d7b083aa248062cee6a273e`. Defender and both audits passed. `package-qa.ps1` verified the exact payload, 168 bundled source checks, a clean native PowerShell installation, 107 installer checks and 22 native bridge checks. `packaged-picker.py` loaded the chooser modules from the packaged executable and passed four tests with disposable profiles, including saving, restarting and cancelling changes to a mixed group.
- `./check.ps1 -ReportDir test-reports/regressions/all-games-2529` passed all 119 stages with a stable source fingerprint, including 1,379 Python tests, 122 browser cases, 230 Android tests and the cross-language check. `install-local.ps1` backed up the actual profile, updated 2.50.28 in place and restarted the application in the background. All 33 verification checks passed. `packaged-picker.py --installed` passed the same four tests with the installed executable's modules on the private test desktop. Verified the installed extension files without reloading the personal browser session. Local Windows delivery only.

## Local Windows 2.50.28 game titles

Epic's launcher index stored the internal AppName as the visible name when an item manifest was missing. The picker also used the identifier as the tooltip and treated retired entries as installed games. New scans prefer display names and fall back to the installation folder. Existing Epic rows whose stored names match their hexadecimal identifiers are repaired without changing the game keys. Budget selectors, the selected list, focus members and pending conditions can use the retained title after removal.

- On the private Windows desktop, `python -B -m unittest test_game_titles -v` reproduced three failures before the fix and passed afterward. The tests cover missing and partial manifests, retained official names, restart, game time and exclusions, search, selection, saving an unlock condition and the cover text. `node --test tests/browser_continuity.test.cjs` passed 25 tests including the offline cover.
- `test-reports/epic-titles-2528/visual.py` checked Hungarian and English pickers at 820 and 740 pixels. The isolated `browser-qa.cjs` script verified the three names, tooltips and selection in headless Brave at 390 and 1000 pixels.
- `packaging/build.ps1 -LocalOnly` produced a 48,156,672-byte installer with SHA-256 `dc1a50a7b7d4dfab3e57f4c228564ce371a0f6fecd21624fec21d4416d448651`. Defender and the source and installer audits passed. `package-qa.ps1` checked the embedded setup and payload, 168 bundled source comparisons, a clean native PowerShell installation, 107 installer checks and 22 native bridge checks. In a separate temporary profile `check-package.py` reproduced all three opaque names with the 2.50.27 executable. Two starts of the matching 2.50.28 executable restored readable titles and retained the original IDs, install state, metadata, history and preferences.
- `./check.ps1 -ReportDir test-reports/regressions/epic-titles-2528` passed all 118 stages with unchanged source, including 1,376 Python tests, 122 browser cases, 230 Android tests and the cross-language check. `install-local.ps1` backed up the Windows profile and installed 2.50.28 over 2.50.27 in the background. All 30 checks passed. The running installation had three repaired names, no remaining 32-digit hexadecimal game titles and the original usage records. The installed browser files matched the verified package. The personal browser session was left open. This local update did not require a phone upgrade or a GitHub publication.

## Local budget prerequisites in Windows 2.50.27 and Android 0.7.47

The budget editor now accepts up to eight conditions with an all/any choice. A copied group is a snapshot of its members. Only completed focus intervals count. Foreground intervals from different members on the same device are combined without counting overlap twice. The budget's renewal time determines the day. An unmet prerequisite masks the target before its opening question, and meeting it leaves ordinary limits and actions in place. Existing budgets receive no conditions by default.

- `test_budget_unlock`, `BudgetUnlockTest` and `tests/browser_continuity.test.cjs` cover rule validation, partial rounds, overlapping app and site time, overnight renewal, device contributions, removal, drafts, offline restrictions and the version 11 Android schema upgrade. The first Android run exposed five previous schema version expectations. They now require version 12 and a separate migration fixture checks retained data.
- `python test-reports/unlock/runtime.py` exercised a game and website in one private Windows profile. The blocked sample accrued no time. Two 30-second app intervals and a finished work interval unlocked both targets. A partial interval did not. Restart retained access and the next budget day blocked both again. `visual.py` checked Hungarian and English at 1020 and 1340 pixels. `node test-reports/unlock/browser-qa.cjs` checked the headless Brave editor at narrow and wide sizes, including reload with two alternatives and a 15-minute threshold.
- `read-previous.py`, the isolated `UnlockInteropProbe` Gradle fixture and `validate-return.py` exercised encrypted transfers in both directions. Android received one round and 120 seconds. Windows received a changed any-condition rule, one round and 75 seconds. Neither client exported the peer's contributions as local time. The 2.50.26 reader accepted both snapshots.
- `packaging/build.ps1 -LocalOnly` and `test-reports/unlock/package-qa.ps1` verified the 48,152,576-byte Windows installer with SHA-256 `19b37b131c877d89d3436548c419779df0070a262a52715527480e0317be3a8c`. Checked the outer installer against the generated payload and setup files, matched 168 bundled source checks, ran a clean native PowerShell install in a disposable profile and passed 107 installer checks and 22 native bridge checks.
- On the headless Android emulator the original wide Remove button left the numeric field with no width. A 264 dp regression checks both languages, both amounts and the action bounds. The revised dialog uses a labelled trash icon. The overlay resolves app names without enumerating the entire application catalog. In the actual app a one-minute focus interval released the opening question in any mode. With all conditions required the remaining time condition still blocked it. Clock and Files were individually below one minute and together released the question, including time collected before the in-place update. Also checked Hungarian and English layouts and removal of both conditions.
- `./check.ps1 -ReportDir test-reports/regressions/unlock-2527-0747-complete` passed all 117 stages with a stable source fingerprint, including 1,373 Python tests, 121 browser cases, Android and interoperability. Windows ran on the private test desktop. The final phone-only editor layout and overlay label changes were verified separately.
- `test-reports/unlock/install-local.ps1` backed up the actual Windows profile and program, installed over 2.50.26 and restarted the application in the background. `verify_upgrade.py verify` passed all 28 checks both on startup and after reconnection. Verified the new process, installed extension files, new tables and zero automatic prerequisites. The active browser was left undisturbed.
- `./check.ps1 -Platform android -ReportDir test-reports/regressions/unlock-0747-layout` passed the final diff, all 230 Android tests and the cross-language check. `./android/build.ps1` verified lint, interoperation and the existing signing identity. The 290,510-byte APK has SHA-256 `f77a49a04c901ba501a3375479da576af0c07cc9185b4bc4b84e369022bdfabd`. The same bytes passed `emulator-upgrade.ps1` and `emu-widget.py replace`, including retained tasks, typing after an opening choice with and without the Brave service, the notification counter, reentry and the existing launcher widget.
- `test-reports/unlock/install-phone.ps1` verified the certificate against the original APK and upgraded the connected OPPO from 0.7.46 in place. The installed bytes matched the emulator-tested APK. The encrypted before/after profile comparison passed all 13 checks. `widget-after.ps1` passed all 15 launcher checks on the existing widget without recovery or recreation. The original host, ID, bounds, background, tasks and scroll position were retained. Checked, reopened and removed only a disposable task. Taps on the heading, task text and background opened Tasks with the keyboard hidden. `read-oppo.py` opened the new budget's condition picker, verified all three choices, exited without changing the profile and returned to Home. Enforcement used the disposable emulator and synthetic paired profiles to keep the user's rules unchanged. No GitHub publication.

## GitHub delivery of Windows 2.50.26 and Android 0.7.46

The public candidates are the same binaries tested and installed locally below. The full run `./check.ps1 -ReportDir test-reports/regressions/repair-2526-0745-final` passed 116 stages including 120 browser tests and the 29 tests in `test_updates` and `test_update_install`. The subsequent Android-only run `./check.ps1 -Platform android -ReportDir test-reports/regressions/launcher-return-0746-phone-final` passed all 224 Android tests, lint and interoperation. Its final source fingerprint matched the release checkout.

Release probes and logs are under `test-reports/publication-2526-0746/`. On an isolated Windows desktop, `python old_update.py` installed the previous public 2.50.22 installer after verifying its checksum. Its frozen update, notification and snapshot modules matched the source from `a4817e7`. The previous client displayed the 2.50.26 notice. Its downloader used a local response fixture containing the proposed manifest and exact installer. The prepared upgrade retained history, exclusions, game overrides, protected sync credentials, language and an unfinished budget draft. The previous client's `test_updates` and `test_update_install` also passed all 29 cases.

`python reader.py` checked all seven encrypted Android exports with the 2.50.22 reader. `python android/verify_interop.py --build-dir <android-build>/app` passed the two-way snapshot, shared rules and action plan checks. The regression suites covered app inventories, group and device scope, phone enforcement, usage without double counting, warning order, one-minute breaks, active breaks and repeat intervals across edits and restarts, and existing save allowances.

`python packaging/release_manifest.py` generated the update record from the verified installer. `python packaging/verify_delivery.py` and `python test-reports/publication-2526-0746/download_links.py` verified both Windows filenames, the signed APK, all three filename-specific checksums and the four English and Hungarian README introductions before publication.

On 2026-12-15, after publishing `4dee885`, `python packaging/verify_delivery.py --online` verified the live update manifest, both README introductions and both Windows downloads. Both returned 48,128,000 bytes with SHA-256 `488d69d33d53ed9540b9df9b4654844cd0ce0525e36d431380ab7a08793f7ad5`. `python test-reports/publication-2526-0746/download_links.py --online` independently followed the public links in all four READMEs and verified the three checksum files. The 282,566-byte Android download matched the tested APK with SHA-256 `1709e7723163f3d0b38a01ab305407d16bb4cd48abfed137c3cebba40e78bfd8`.

## Android launcher recovery, 0.7.46

The late launcher error was reproduced in a widget-host test after the timed refreshes had run. A pending upgrade now triggers one extra publication on returning to Home or leaving the app. It requires no task change. Tests cover a return without opening the app, a return from Tasks, preservation of the widget ID and task revision, and no repeated publication on later exits.

The launcher-only change followed the full 2.50.26 and 0.7.45 run below. `./check.ps1 -Platform android -ReportDir test-reports/regressions/launcher-return-0746-phone-final` and `android/build.ps1` passed 224 tests, lint, interoperation and signing verification. The staged and final archives had 27 identical internal files but different package hashes. The emulator checks were repeated with the final signed APK, SHA-256 `1709e7723163f3d0b38a01ab305407d16bb4cd48abfed137c3cebba40e78bfd8`. Typing, shade dismissal and reentry passed with and without the Brave observer. Replacing the same APK on the emulator preserved the pinned launcher ID, bounds, titles and status before any task edits. Checking, reopening and both links also passed.

The physical OPPO was upgraded in place from 0.7.45. Its pulled APK matched the final tested bytes and all 13 profile checks passed. The first launcher observation showed task rows and no loading error before the disposable task was created. That task was checked, reopened and deleted.

All 15 checks passed on the actual launcher, including the original widget ID, bounds, background, scrolling, restored rows, and opening Tasks via the heading, task title and background. After a foreground transition stopped the first Instagram probe, a read-only check confirmed its unanswered cover was still open. The repeated probe waited for a known window before returning Home. Instagram and Facebook both showed the question with both choices and no active budget notification. No answer was selected. Both accessibility services remained bound and Android reported no crashed services. The phone was returned to Home.

## Local installation and opening questions, Windows 2.50.26 and Android 0.7.45

On 2026-12-15 both public README links returned the 48,103,424-byte Windows 2.50.22 installer. The public manifest and both files had SHA-256 `b110ee954d8723b2eceb22176580c8c4f4d3368b722f653cb0cc9eab93374811`. The online `published(fetch_release())` check in `packaging/verify_delivery.py` verified both READMEs and both downloads. Negative tests reject a damaged branded copy, a mismatched checksum filename and a broken primary link.

On the private desktop, Windows PowerShell ran the actual downloaded setup with a disposable profile and a file occupying the Desktop path. Shortcut creation failed and the next invocation refused its own unmarked program directory. Recovery checks every relative filename and digest in the published tree before accepting an unmarked installation. New installs record ownership before copying files. A separate clean profile with accented characters and a minimal PATH opened the public Hub twice. Exiting during shortcut inventory produced an erroneous failure in the log. The laptop's exact `main` exception was unavailable and could not be established from these tests.

On the OPPO, Android listed both services under enabled and crashed services. Reopening 0.7.44 did not rebind them. The crash buffer showed two uncaught `SQLiteDatabaseLockedException` failures on December 12 and 13, both during an opening answer in `PhoneUsage.collect`. The December 15 exit history also contained low-memory terminations of cached processes. These records do not identify which exit left the services disconnected. The database contention regression failed with separate connection pools. It now exercises a concurrent write, a single metered answer, service disconnect and rebind, and the next visit's balance. Another test checks a dismissible warning when an enabled service is disconnected and its removal after recovery.

The first candidate also briefly took focus from an answered editor after closing the notification shade. The emulator and a regression reproduced this. The regression checks focus immediately before the worker finishes, including the opposite case where an unanswered visit must still be covered.

The final 2.50.26 installer from `packaging/build.ps1 -LocalOnly` has SHA-256 `488d69d33d53ed9540b9df9b4654844cd0ce0525e36d431380ab7a08793f7ad5`. The extracted payload matched the build, including 165 frozen-source and extension checks. The native helper passed 22 checks. `tests/bundled_install_smoke.ps1` passed all 107 checks on the private desktop. Separate Windows PowerShell runs recovered the unmarked public failure and a pending first install. The new Hub opened twice with a minimal PATH, using the custom profile with and without explicit arguments, and stopped without the old inventory exception.

`./check.ps1 -ReportDir test-reports/regressions/repair-2526-0745-final` passed all 116 stages with the same source fingerprint at start and finish. The local 2.50.25 installation and profile were backed up, then upgraded with the tested installer. All 28 profile and payload checks passed. Both shortcuts and the Run entry use the existing profile. The 2.50.26 resident restarted in the background and completed its inventory with no shortcut changes. No files were published.

`android/build.ps1` and `./check.ps1 -Platform android -ReportDir test-reports/regressions/repair-2526-0745-phone-final` passed 222 tests, lint and interoperation. Android 0.7.45 SHA-256 `c553c1bc0bdeaabd24c65109b774edb135b25e914268ba6d7815173f5e1e753d` matched both installed APKs. The headless emulator retained the fixture through upgrade, typed in two fields, closed and reopened Gboard and the notification shade, and got a new question after Home with and without the Brave observer. The OPPO upgraded in place from 0.7.44 with its existing signing certificate. All 13 profile checks passed. Both services rebound. Instagram and Facebook displayed their opening choices without a running budget card. The probe returned Home without answering.

The OPPO launcher initially displayed a widget loading error after installing 0.7.45. Adding a disposable task republished the original widget. The test completed, reopened and removed only that task. All 15 subsequent checks passed, including the original ID, placement, background, restored rows, scrolling and opening Tasks via the heading, title and background. This was a recovery during the test.

## Android opening questions and the soft keyboard, 0.7.44

The installed 0.7.43 failed in a disposable Android profile with Gboard and an all-app opening question. After answering, tapping an ordinary text field brought the cover back, closed Gboard and removed the active budget notification. The OPPO uses the same keyboard. A regression also reproduced an unanswered cover disappearing when a keyboard window event arrived.

The protection service now distinguishes an enabled keyboard's input surface from its own settings activity. Its list follows Android's input-method settings. The optional Brave observer resolves the underlying application when the keyboard owns the active accessibility window. The regressions exercise the pending question, an answered visit with a limited opening choice, the remaining balance, the active counter, entering the keyboard's settings, returning to the app, and switching between Brave and Home underneath a keyboard window.

`./check.ps1 -Platform android -ReportDir test-reports/regressions/opening-keyboard-0744` passed 220 Android tests, lint and the PC/Android interoperability checks. The signed 0.7.44 APK upgraded the disposable 0.7.43 installation. With the shield alone and again with both accessibility services enabled, two editor fields accepted soft-keyboard taps and test text. Closing and reopening Gboard and inspecting the notification shade preserved the answer and active counter. Home removed the counter and returning to the editor required a fresh answer.

The OPPO upgraded in place with all 13 profile checks passing. In the installed Instagram app, the unlimited opening option released the search field. Gboard opened, the test query stayed visible through closing and reopening the keyboard, and the cover stayed away. The query was cleared without submitting it. The original widget already showed its task rows at the first launcher inspection. The APK SHA-256 is `0749633c50e64f3491b19d7c2e9639d5a3d49e1f125395223612917233ab034b`. Logs are in `test-reports/opening-keyboard-0744/`.

In a second Instagram visit an on-screen Gboard letter tap appended the expected character to the query. The phone's test shell did not support the cleanup script's select-all command. The probe then used individual backspaces and verified that the search field was empty before returning Home. All 15 launcher checks passed, including checking and reopening a disposable task, scrolling, opening Tasks from the existing widget and restoring the original rows. The disposable task was deleted.

## Android 0.7.43 active budget notification

Two regressions failed before the fix. After a gap in address observations, the first fresh observation of the same website could leave its notification missing when the package observer was disconnected. An ongoing card removed by Android could also stay missing when the shade opened because the cached contents still matched. The tests now exercise recovery, the paused card in the shade, returning to the site, and leaving for Home. The missed observation interval adds zero usage. Existing runtime refreshes check for a missing active card without scheduling an idle poll.

`./check.ps1 -Platform android -ReportDir test-reports/regressions/brave-budget-card-0743-shade` passed 218 Android tests, lint and PC/Android interoperability. Coverage includes upgrading the budget notification channel from the old low-importance default, preserving an explicit quiet setting, and keeping sound, vibration and icon badges off by default. The usage notification also supplies a remaining-minute estimate for layouts that omit the live chronometer.

The locally signed APK (SHA-256 `49fe666fd87889b9478febbaa976bce07914cfc0d2b84d687c5236713c9c8725`) upgraded the disposable emulator from 0.7.42. The budget notification was visible in the shade after answering an opening question. Home removed it, and immediate reentry asked again. The installed package also reopened the retained task and assigned the expected usage to three overlapping website budgets.

On the OPPO, scrolling SoundCloud and opening the shade on 0.7.42 did not reproduce the intermittent disappearance. A UI hierarchy dump missed the card, but a passive screenshot confirmed its title and paused status. After the in-place upgrade to 0.7.43, the screenshot again showed the SoundCloud budget title and paused state in the shade. Android reported a numeric remaining duration there, resumed its live chronometer on returning to Brave, and removed the card on Home. The phone retained its pairing, history, shared rules and tasks across all 13 profile checks. Local evidence is under `test-reports/brave-budget-card-0743/`.

ColorOS initially displayed a loading error on the existing launcher widget after the upgrade. Adding a disposable task republished it. Its checkbox completed and reopened the task, which was then deleted. All 15 launcher checks passed after restoring the original scroll position, including widget identity, placement, background, original rows, scrolling and opening Tasks from the heading, task text and background. This required recovery on the actual launcher.

## Tasks keyboard on Android 0.7.42

With the original launcher widget on the OPPO (0.7.40) and its open-list intent on an emulator (0.7.41), tapping the task field, dismissing the keyboard and reopening the list brought the keyboard back. Version 0.7.41 also reopened it after saving a new task. The updated list restores the editing cursor during refresh and reserves explicit keyboard requests for an intentional edit. Saving a task or a subtask ends text entry.

`./check.ps1 -Platform android -ReportDir test-reports/regressions/todo-keyboard-0742` passed all 214 Android tests, lint and the PC/Android interoperability checks. The new tests cover preserving a draft and cursor, leaving and reopening the list, checking a task, saving a subtask, and navigating away while a rename is being saved.

The signed 0.7.42 APK upgraded a disposable emulator with a retained 0.7.41 task. Android's input-method service confirmed the keyboard stayed hidden after widget reentry, saving, filtering, checking and navigation. Tapping the task editor or requesting a subtask still opened the keyboard. Package and device evidence is under `test-reports/todo-keyboard/`.

The physical OPPO upgraded in place from 0.7.40. Its installed APK matched the emulator-tested bytes, and all 13 profile checks passed. The ColorOS launcher initially displayed a widget loading error. Adding a disposable task republished the existing widget. Its checkbox completed and reopened that task, and the task was deleted. After restoring the original scroll position, the launcher checks verified the same widget ID, bounds, background, and original rows. Its heading, task text, and background opened Tasks with the keyboard hidden. On the same phone, hiding the keyboard and reopening Tasks from the widget changed from an unwanted keyboard on 0.7.40 to a closed keyboard on 0.7.42.

## Adding a time to an existing notification (Windows and extension 2.50.25, Android 0.7.41)

The installed 2.50.24 editor hid Add time after a reminder was saved. The same private-desktop regression passed against the packaged 2.50.25 code. It reopened a saved 22:50 reminder, cancelled an added time, reopened it again and saved 23:00 separately. The original kept its ID. A retry preserved an independently edited reminder, and a later edit could add its old time again. Tests also covered timed presets, stale remote edits and retention of an existing Windows application button.

The headless Brave panel saved an extra time on an existing row and verified all three independent times in the list. The Qt form was checked in English and Hungarian at widths of 960 and 1250 pixels. Both timed notifications from the existing local profile were reopened in disposable profiles for a non-destructive add and cancel test. The 2.50.22 snapshot reader accepted both saved times and the accompanying profile.

The signed Android package was tested on a disposable emulator. Version 0.7.40 saved one reminder, then 0.7.41 added a second time to that reminder after an in-place upgrade. Both entries survived a restart and could be edited separately. Physical phone installation was excluded at the user's request.

The Windows installer passed 105 package checks. The frozen modules and extension matched the source in 165 checks. Package, browser, emulator and editor evidence is in `test-reports/existing-reminder-times/`.

The full `./check.ps1 -ReportDir test-reports/regressions/existing-reminder-times-final` run passed 114 of 115 stages. Its Windows enforcement test started seconds before midnight and expected an exhausted daily allowance to stay exhausted across renewal. Running the previous test with a 23:59:54 start reproduced the failure, while a noon start passed. The fixture now anchors the ten-second delay at noon and checks renewal in a separate test. The complete affected module passed all nine tests on the private desktop. The recorded source fingerprints confirm that only this test file changed after the full run. See `test-reports/existing-reminder-times/rollover-rerun.json`.

The verified installer upgraded the existing PC from 2.50.24 to 2.50.25. All 28 installation and profile checks passed, including retention of the scheduled reminders, overrides and pending notification edits. The running bridge previewed an extra time for each of the two personal timed reminders. The personal Brave worker recorded its reload to 2.50.25.

## Separate website budgets for parent domains and subdomains (Windows and extension 2.50.24, Android 0.7.40)

The saved PC and phone profiles contain three different memberships. The ordinary YouTube budget lists only `youtube.com`, the statistics budget lists Studio, and Sleep mode lists both. Replaying a Studio visit against the previous Windows matcher selected all three. The new matcher selects the two budgets that list Studio. Both versions assign the main site and its unlisted mobile subdomain to the ordinary YouTube budget and Sleep mode. On December 10, replaying the PC's current local renewal period dropped 637 seconds from the ordinary YouTube budget. The other two totals stayed the same.

The desktop regression in `test_wellbeing` records four intervals, changes membership, reloads the settings and ledger and checks time, session counts and outgoing shared totals. The Qt timer test switches from regular YouTube to Studio and back. Additional packaged tests on a private Windows desktop used the editor to remove Studio, cancel, save and reopen the same rules. The isolated browser-worker tests covered offline recording, worker restart, opening questions and nested site restrictions. A headless Brave profile loaded the packaged extension and ran Chromium's navigation rule matcher on the main domain, standard aliases, Studio, a descendant of Studio and a lookalike. Explicitly adding the Studio restriction covered it again.

The Android platform suite (`./check.ps1 -Platform android -ReportDir test-reports/regressions/youtube-scope-android`) passed all 211 tests and desktop interoperability. A disposable Android profile upgraded from 0.7.39 to the signed 0.7.40 APK with its task intact. The first attempt to seed the task hit a System UI interruption on the emulator, which truncated the test name. The successful run verified the complete name before saving it. The same probe against both installed APKs reproduced the old parent match and verified the correction with a temporary SQLite ledger. Three seconds of regular YouTube and seven seconds of Studio produced three, seven and ten seconds in the parent, Studio and combined budgets after reopening the database.

The physical OPPO upgraded in place with the original signing certificate and the exact emulator-tested APK. The application UID, pairing, tasks, history and shared rules passed all 14 preservation checks. The budget screen and authenticated local export confirmed all three website memberships. Android's launcher initially showed a widget loading error after package replacement. Creating a disposable task republished the original widget. It accepted the check and reopen actions, and the task was then deleted. This recovered the existing launcher instance on this device.

The subsequent physical widget check passed all 15 assertions, including the original ID, bounds, visible task rows, background, scrolling and all three links to Tasks. For cut-off rows Android reports only their intersection with the scroll viewport. The probe checked complete visible rows for full touch-target height and verified accessible labels and width on every row.

The final `./check.ps1 -ReportDir test-reports/regressions/youtube-scope-verified` passed 115 stages with an unchanged fingerprint, covering 1,359 Windows/Python tests, 120 browser tests, 211 Android tests and interoperability. Windows packaging matched 165 bundled source and asset checks, passed the 105 installer checks and the Defender scan, then upgraded the running installation from 2.50.23 with all 24 profile and installation checks passing. The installed bridge returned the expected three memberships. The personal Brave worker recorded its reload to 2.50.24. At installation, running both executables against the exact same profile backup showed ordinary YouTube usage falling from 2,230.9 to 1,050.4 local seconds. Two encrypted USB exchanges then completed. The installed Windows app and the physical OPPO showed 1,050.4 and 1,051 seconds respectively, consistent with the phone's upward rounding.

Package evidence and the exact-package, editor, live-profile and launcher probes are under `test-reports/youtube-scope/`.

## Creating independent notifications together (Windows 2.50.23, Android 0.7.39)

The previous editor offered a single time. In the new notification form, a second time shares the initial title, message, weekdays, device scope and action. One save creates separate rule IDs and ordinary single-time records. The existing scheduler and synchronization format handle each record independently.

The targeted Windows run covered creation, draft recovery, cancel, save, reopening, editing one notification and queuing both 22:50 and 23:00 through a locked screen. Restarting did not repeat either delivered alert. A fresh copy of the 2.50.22 reader accepted a snapshot containing both notifications. The real Brave panel smoke test saved two notifications in a disposable profile and renamed the later one independently. Hungarian and English controls fit at 400 and 1000 pixels.

Local regression sources are in `test_notification_management`, `test_scheduled_notifications`, `test_device_sharing`, `browser_panel_smoke.cjs` and Android `ReminderTimesTest`. Package and device evidence is under `test-reports/reminder-times/`.

`android/build.ps1` produced a signed APK. Upgrading a disposable 0.7.38 emulator profile preserved its existing task. The new form created two separate 12:00 and 12:10 entries. Editing one after a process restart preserved the other. The Android regression run passed 210 tests plus interoperability checks, including independent notification delivery at 22:50 and 23:00 and rollback if either local storage or a queued PC command fails.

The connected OPPO upgraded in place from 0.7.38 to 0.7.39. The live form opened the add-time picker. The package UID, signing certificate, device identity, linked rules, activity history and tasks survived. The existing launcher widget retained its ID, bounds, background and rows. Its heading, task text and background opened Tasks. The first verification looked only for the offscreen task composer. The page heading, list options and completed-task filter confirmed the destination on the long list. Scrolling, checking and reopening a disposable task then passed. The test removed the disposable task and restored the original launcher view.

`./check.ps1 -ReportDir test-reports/regressions/independent-notifications-final` passed all 115 stages against unchanged source, with 1,357 Windows/Python tests, 117 browser tests, 210 Android tests and the cross-language checks. The extracted Windows package matched all 165 checked module and extension sources, passed the Defender scan and passed all 105 disposable installation checks. The frozen editor saved both records and delivered both occurrences on the test clock. English and Hungarian Qt controls were checked at 960 and 1250 pixels. After the background upgrade from 2.50.22 to 2.50.23, all 24 live desktop profile and installation checks passed. The running bridge accepted the two-time preview with the original pairing. The installed Brave extension files and OPPO APK matched the verified packages.

## Local Android 0.7.38 notification and background-work checks

On the installed 0.7.37 phone, `adb shell cmd notification list` showed budget card 101 while the launcher was in the foreground. An undismissed reminder was present as well. Two regressions failed on that source: a daily card survived switching to an unrelated app, and the focus notification had the ongoing flag.

The candidate retains one budget card for the foreground target, including its paused reading while the notification shade is open. The counter clears on Home, a nonmember, loss of a live foreground observation, or excluded/unmetered use. Focus and reminder alerts can be dismissed. The focus phase's dismissal is saved separately from its timer state. New channels disable launcher badging and migrate the prior channel preferences. Previously delivered unread alerts stay available on their former channels until dismissed.

The idle regression exercises 30 refreshes after initial notification reconciliation and checks for zero additional cancel or channel-registration calls. Visible UI clock callbacks are checked for a running and paused timer, navigation, task-day rollover scheduling, and leaving the app. Battery lifetime was not benchmarked.

The first signed candidate passed 206 automated Android tests but its exact-package emulator check caught a gap after a metered opening answer. The worker ran while the cover was still visible and the foreground application's card did not appear when the cover closed. A service-level regression reproduced the missing card. Dismissing the cover now triggers one reconciliation even if Android sends no further foreground event.

`./check.ps1 -Platform android -ReportDir test-reports/regressions/notifications-0738-after-answer` passed 207 tests with zero skips, lint and interop. The signed 0.7.38 APK has SHA-256 `8fb6b8a7ee29cb8739eb2b07d90c0219f48774831074d44f8da80ace6bad42db`. On the headless emulator, an in-place upgrade of a disposable 0.7.37 profile retained the test task. Swiping the running focus timer away kept it dismissed through an app restart while the timer continued. A new run showed its card. A metered answer showed the tracked application's card, Home removed it, and immediate return asked again. Three task and budget navigation round trips retained the fixture without SQLite lock errors.

The existing OPPO installation was updated with `adb install -r` and the installed APK matched that digest. All 14 profile checks passed. The counter that had been present on Home before the upgrade cleared. It also stayed absent behind the unanswered Facebook question and after returning Home. All five opening-count records retained their values.

ColorOS tried to load the removed APK path in its widget host, and the original widget showed a loading error after upgrade. The automatic refreshes and reopening Tasks did not recover it during observation. Creating a disposable task republished the view and restored the existing widget without resetting the launcher. The task was checked, reopened and deleted. All 15 checks then passed on the launcher, including the original widget ID, bounds, background, rows, scrolling, and navigation from the heading, task text and background. This was a recovery of the installed widget. Automatic recovery on this upgrade failed.

## Local Android 0.7.37 verification

Four new regressions failed against 0.7.35. A single Brave content event just after an observation was lost. Addresses containing a second URL in the query could lose the configured host. Replaying a parent checkbox after a child was reopened completed the child again. A cached checkbox from yesterday could undo today's recurring task completion.

On the candidate source, `./check.ps1 -Platform android -ReportDir test-reports/regressions/audit-0736-final` passed 198 Android tests, lint, and desktop/Android interoperability. The task tests include replay, the configured task day, completion history, ordinary tasks, and daily children. The address tests include a hidden scheme, spaces in a displayed path, and a long query. The full browser Node suite passed 117 tests. Headless Brave against the locally installed 2.50.22 desktop modules checked site search, the empty state, adding a new domain and field spacing at 360, 660 and 1000 pixels. Budget cards were checked at 360, 600, 800 and 1000 pixels. Both runs covered Hungarian and English with disposable profiles.

The intermediate 0.7.36 APK reproduced the upgrade error on the existing ColorOS widget. The launcher's resource manager logged an attempt to open the removed APK path followed by a layout inflation failure. Adding a disposable task in the app republished the widget and restored its rows on the same launcher instance. The task was deleted. A fifth regression reproduced the missing republication on 0.7.36. Version 0.7.37 republishes after package replacement, with one non-waking fallback in case the provider process exits or the launcher takes longer to refresh.

The first 0.7.37 package failed the emulator's budget-editor check. Switching to Budgets while collection was starting showed a data loading error. The process logged `SQLITE_BUSY` while opening another connection and compiling `PRAGMA journal_mode`. A native SQLite regression timed out reading the last committed settings during an open write transaction. A shared-helper implementation failed two existing upgrade/reopen tests and was discarded. Each helper now enables write-ahead logging before opening the database. The new tests also cover rollback, closing a caller twice, and reopening the database.

The final source passed `./check.ps1 -Platform android -ReportDir test-reports/regressions/audit-0737-wal-final` with 201 Android tests, zero skips or failures, lint and desktop interop. `android/build.ps1` produced version code 52 with the existing signing certificate and SHA-256 `73a8a41a167755a7c193783ad0e4da2a7d17152101fc92402ebefcf270e62a99`. The headless emulator upgraded a disposable 0.7.17 profile with the exact APK, retained its task, opened the budget editor during collection, answered an opening question, and asked again on rapid return. Three additional round trips between Tasks and Budgets retained the task and produced no SQLite opening or locking errors.

The connected ColorOS phone upgraded in place from 0.7.36 to the same signed APK. Its installed APK digest matched. The initial resource lookup again tried the old APK, then the original widget was visible on the first launcher inspection, without editing a task or restarting the launcher. All 14 profile-preservation checks passed. Three Facebook openings displayed the question within 297–406 ms of launching in the device probe. Rapid return kept the question visible without an answer.

All 15 home-screen widget checks passed, including original rows, background and placement, scrolling, and opening Tasks via the heading, row and background. A disposable task was checked, reopened and deleted. The unanswered Facebook question preserved the opening counts. The first two physical Brave handoffs stopped at the ColorOS app-lock activity before a Brave window was available to the observer.

## Release checks · Windows and extension 2.50.22, Android 0.7.35

The candidate uses the same installer and signed APK that were upgraded
locally. The current Windows source and extension assets matched the frozen
bundle in all 164 checks. Both Windows download names have the same digest
as the update manifest. The Android download matches the APK tested on the
emulator and installed on the phone. The 0.7.34 candidate was superseded
during preflight after a reported native-app to Brave foreground handoff issue.

The 2.50.10 public installer was verified against its committed SHA-256 and
installed with a disposable profile. The old update, download and notification
modules matched the installed executable. On a private Windows desktop the
old UI showed the 2.50.22 notice. The previous updater downloaded the exact
candidate from a local response fixture and prepared its installer. Setup
preserved usage history, an app exclusion, the game's override, the protected
test sync code, language and an unfinished budget draft. The 2.50.10 reader
accepted four Android exports, including opening counts and session data.
The first attempt to install 2.50.10 inherited the PowerShell 7 Archive
module in a Windows PowerShell 5 process. The retry used Windows PowerShell's
native modules for the old installer. The candidate then upgraded that profile
with the original environment. The commands and logs are under
`test-reports/publication-2522-0734/`.

All 29 previous-client `test_updates` and `test_update_install` checks passed
on the private desktop. On a headless Android emulator the previous public
0.7.17 APK created a task through its UI. After an in-place upgrade directly
to the initial 0.7.34 candidate, the task was present and the opening question
appeared again after an answer followed by Home and a rapid return. An
emulator System UI timeout interrupted the first fixture setup. The successful
run completed on the original disposable emulator after its UI recovered.
The installed Brave worker reported 2.50.22 and matched its manifest.
`packaging/verify_delivery.py` and the additional bilingual download check
passed locally for both Windows filenames, the APK and all three checksums.

After publishing release commit `5d12a0d`, `python packaging/verify_delivery.py
--online` verified the live update manifest, both README links and the Windows
compatibility installer. The additional download check followed the links in
both languages and verified the branded Windows installer, Android APK and
all three published checksums against the tested files.

## Home to Brave on Android · 0.7.35

On the physical phone with 0.7.34, WindowManager reported the shield as
focused while ActivityManager reported the launcher as resumed. The mismatch
persisted across repeated observations. A separate native app → Home → Brave
trial showed the site's hard cover correctly, and the calculator accumulated
no additional time after Home on that trial. The symptom was intermittent.

The opt-in Brave observer now distinguishes the focusable shield from the
underlying application window, including a launcher resume with no matching
window-state event. Only Brave's committed address bar provides site identity.
Confirmed foreground changes correct usage slices without creating additional
opening-count events. When the separate Brave observer is unavailable, an
attached native shield checks for a newer activity resume using the existing
usage grant. The additional regressions exercise the native cover, missed
Home transition, exhausted site rule and late native pause.

The full `./check.ps1` run for the unchanged desktop and browser passed all
115 stages (1,353 Windows/Python tests and 117 browser tests). After the
Android-only handoff change, `./check.ps1 -Platform android -ReportDir
test-reports/regressions/foreground-0735-final` passed all 193 Android tests
without skips, lint and Python/Android interchange. The previous Windows
release also accepted four fresh 0.7.35 exports. `android/build.ps1` produced
signed version code 50 with SHA-256
`f5e7d802d2607e9fc215afe21a7d25466f2da0f662aa59a4c6d2a852782968c0`.
The 0.7.17 → 0.7.35 emulator upgrade retained the task and passed the
opening-question, navigation and settings checks. The digest of the installed
APK on the physical phone matched the release copy after `adb install -r`.

On that phone, the protected app → Home → Brave sequence released the home
screen and displayed the website's own exhausted-budget cover. A separately
timed calculator visit added 5.254 seconds while foreground and 0 seconds
after returning Home and using Brave. Encrypted opening receipts stayed
unchanged. Across three unanswered native launches, the first observed
shield arrived 297–375 ms after the launch command. No foreground sample
showed the native app before the shield in these trials. This measurement
cannot establish what happens on every frame.

The ColorOS launcher kept the original widget binding after installation
but displayed a widget loading error. Starting Tasks, restarting only the
launcher process and returning Home restored the original instance. All
15 launcher checks then passed, including position, visible rows, background,
scrolling and opening Tasks from the heading, a row or the background.
This recovery was needed on the physical phone. The update did not directly
restore the launcher view. The logs are in `test-reports/foreground-0735/`.
Checking and reopening a disposable task on that widget succeeded. The task
was then deleted through the application. All 14 physical profile checks
passed, and the opening receipt export matched the pre-test export.

## Delayed Android opening question · 0.7.34

On the OPPO phone running 0.7.33, three unanswered Facebook launches showed
the application window before the shield. Sampling the focused window with
`adb shell dumpsys window` detected gaps of 487, 436 and 442 ms. These are
sampled window transitions, not frame-accurate timings. The reproduction
used Home between launches and left the Facebook answers untouched.

The Android service now covers known targets on the foreground event. The
opening question replaces the contents of that same touchable window. Each
actual app switch invalidates an old visit even when the rules worker only
observes the return. The stored per-question recall interval still applies.
Coverage boundaries are available to accounting while their database writes
are queued.

`./check.ps1 -Platform android -ReportDir test-reports/regressions/phone-gate-0734-final`
passed all 191 Android tests, lint and Python/Android interchange against the
unchanged final source. Two new regressions exercise a busy worker, rapid
return, an unanswered cover, the handoff in the same window and recall expiry.

`android/build.ps1` produced the signed build 49 with SHA-256
`0ceb8ac47d34392dd388c80bee32f9d31d706f48a754367784ce3963bedc6423`.
A headless emulator upgraded from 0.7.33 with its existing task. The first
emulator boot had an Android System UI timeout before fixture setup and was
retried. On the successful run a fresh budget was saved through the editor.
Selecting the first answer released the target app. Home and an immediate
return displayed the question again and it stayed on screen without an answer.
The same APK was installed using `adb install -r` on the OPPO. Its installed
hash and signing identity matched, and both accessibility services reconnected.

## Shared opening reasons on the installed phone · Android 0.7.33

The real Android 0.7.32 upgrade exposed a gap in the native test fixture.
The fixture's plan carried an inline `count_time: false`. For compatibility
the desktop actually sends the unmetered option IDs separately in
`choice_time`. The old phone ignored this field, treated work as metered,
and showed the ordinary restriction screen when the ten-minute action was
due. Its opening history still contained one spent visit out of four.

Android now reads and writes the desktop's compatible representation.
An upgrade reopens the existing encrypted peer snapshots and fills in
missing exemptions only for the matching rule revision and writer. A
newer explicit edit can make an option metered again. Earlier clients
can still read the budget and history. The regression failed against the
previous implementation. It covers the cached-profile upgrade, a new copy
of the same revision, an older peer edit, explicit re-enabling, and rejection
of an unknown option ID. The Android-generated snapshot made the round trip
through the current desktop and was also accepted by the 2.50.10 reader.

All 189 staged Android tests, lint, assembly and Python/Android interchange
passed. The exact signed APK upgraded 0.7.32 on a disposable emulator with
its task intact, then on the existing phone. All fourteen physical profile
checks passed, including retention of the work exemption. The installed phone
showed the same remaining openings as the desktop and offered the work option.
The ten-minute configuration was separately exercised in disposable profiles.
Evidence is under `test-reports/choice-time-0733/`.

The intermediate 0.7.32 upgrade left the existing ColorOS widget showing
a loading error. Restarting the launcher process restored it. This was host
recovery. The final in-place upgrade to 0.7.33 passed all fifteen physical
widget checks directly. The same widget retained its placement, background
and visible rows. Its heading, task titles and background opened Tasks,
and its list scrolled. A disposable task was checked and reopened on the
launcher and deleted in the app. Two encrypted USB exchanges then succeeded.

The first Windows regression run exposed a timing assumption in the browser
icon test. A 400 ms native icon lookup reproduced the failure with a valid
favicon queued on the Qt event loop. The check now waits for both requested
icons to resolve, with a deadline. The delayed native lookup passed and the
same check still failed when a favicon reply was deliberately withheld.

The final `./check.ps1 -ReportDir test-reports/regressions/choice-time-0733-final`
passed all 115 stages on unchanged source, with 1,353 Windows/Python tests,
117 browser tests and 189 Android tests. The verified 2.50.22 installer
upgraded the real 2.50.20 installation with Defender real-time protection
enabled. All 24 desktop preservation and package checks passed. The resident
desktop bridge reported one spent, three remaining and unmetered work. The
installed Brave worker was enabled, running and registered at 2.50.22.

## Remaining visits during a time limit · Windows 2.50.22 and Android 0.7.32

Usage from the two devices exceeded a shared time limit while openings
remained available. The previous chooser replaced the remaining opening
balance with the time-limit message. A disposable profile reproduced this
combination with a 600-second limit.

The Windows app, both browser choice surfaces and the Android shield show
the remaining visits alongside the reason for disabling a metered answer.
One browser tab's status request previously replaced another tab's saved
purpose for time accounting. The regression exercises an active unmetered
work visit, a status request from a different host and a separate visit to
the same host. The Android regression exercises a native Facebook opening
after the usage limit, including taking the unmetered work option.

Two headless Brave runs used the frozen Windows package and a temporary
profile. The already-expired budget showed 3/4, and the same-document
expiry showed 2/4 after one more test opening. Waiting on the question and
selecting work left the time unchanged. A hard Focus restriction still
applied. A separate phone-to-browser run showed 3/4 before answering and
2/4 after answering and reloading. The packaged installer passed the 105
profile checks and the 164 frozen-source checks. A quiet native Windows
PowerShell installation exercised the two-argument ZIP extraction used by
the installer. Evidence is under `test-reports/opening-status-2522/`.

## Phone navigation and opening questions · Android 0.7.31 (local)

The overview shows today's phone use and remaining budgets. Statistics opens
from the overview or navigation menu and retains the chart, filters and device
breakdown. Settings opens one category at a time. Direct links from budgets
and sync still open the relevant category. A budget's switch sits beside its
name, including for a PC-managed budget with a queued change.

The opening question uses the PC chooser's dark card and mint answer buttons.
Each answer has its own opening count or reason for being unavailable. The
phone uses the budget's stored limit as the denominator. The Android UI
regressions exercise English and Hungarian layouts, the answer colors and
touch target, disabled answers, navigation, scroll restoration, queued PC
edits and cancelling deletion.

On a disposable API 36 emulator, a signed 0.7.30 installation created a task
before an in-place upgrade to 0.7.31. The installed app retained that task,
opened Statistics from the overview, returned via Android Back, and opened
measurement settings independently of sync. The two-language renders and
device checks are recorded in `test-reports/phone-clarity-0731/`.

## Shared Facebook opening allowance · Windows 2.50.21 and Android 0.7.30

With per-activity allocation, a native Facebook opening receipt reached
Windows, but the 2.50.20 browser bridge still returned the full allowance
for facebook.com. The app and website had different activity keys.

Both clients now combine the original per-origin counts when the shared budget
explicitly includes both the native Facebook app and facebook.com, or both the
Instagram app and instagram.com. Configured subdomains, other services and
the Facebook App Manager retain separate balances. Existing receipts and
snapshots retain their original identities and format.

The new desktop regression failed with four remaining before the fix. The
phone-to-PC check then decrypted the actual Android snapshot into a disposable
copy of the desktop profile and found one spent and three remaining. In a
headless Brave profile, the packaged chooser rendered 3/4, accepted a test
opening and retained 2/4 after another visit and refresh. Android tests cover
both native and browser spending, replay and rejection of a stale last choice.
The physical phone also displayed three remaining after an in-place upgrade
with its original signing key. Evidence is in `test-reports/activity-pair-2521/`.

## Restriction-first budget creation (Windows 2.50.13 and Android 0.7.19, local)

New ordinary budgets start with their optional daily cap unchecked. Existing
budget settings are not migrated. The Windows and Chromium editors prioritize
Restriction; it can work after accumulated use without an expiry limit. The
Windows application restriction starts with reversible covering, and close
still requires consent. The Android native editor shows actions before the
optional cap; the limited remote PC editor is unchanged.

Reproduced the previously checked default in an isolated Qt fixture. The new
save/reopen test verified no action at 599 seconds and website covering at 600
seconds with an unlimited daily allowance. Subsequent isolated runs passed 72
editor/policy/usability tests and seven countdown tests. The Brave smoke used
both languages at 360, 660 and 1000 pixels and verified that adding Restriction
keeps the cap off and begins in usage timing. The 28 browser
continuity/observation tests passed. Android passed 164 unit tests, lint and
desktop interop; the APK kept its original signing identity. No physical
Android upgrade was performed.

The Windows package passed the 105 disposable install/upgrade/uninstall checks.
The broad regression run overlapped fixture and source updates, so it is not an
unchanged-source full release gate. Nothing from this task was published.

## Per-answer time budgets · Windows and Chromium 2.50.8 local upgrade

The native and extension editors save time accounting for each opening reason.
Existing answers count time by default. In the real headless Brave test a metered
visit entered a one-minute break while a form held an unsaved edit. The original
page showed its purpose chooser, disabled only the metered answer, displayed the
break end time and accepted Work. The URL, scroll and form contents survived.
Four subsequent seconds used zero seconds from that budget and four from the
overlapping budget. Daily visit allowances and explicit independent restrictions
were exercised separately. The packaged editor retained both checkbox states
after saving and reloading. Native checks covered an active break, renewal,
game history, counted time after restart, shared rules and older phone edits.
The public snapshot reader and the frozen 2.50.7 reader both accepted a snapshot
with a selective choice and a break.

`./check.ps1 -ReportDir test-reports/regressions/2508-verified-source` passed
all 115 stages against unchanged source. It ran 1,337 desktop, 111 JavaScript and
140 Android tests with zero skips, plus Android lint and cross-language interop.
The additional offline replay check credited six work seconds and four metered
seconds as ten seconds of site history, four seconds in the selective budget
and ten seconds in an overlapping budget, including a repeated journal upload.

Evidence is in `test-reports/choices-2508/`. The frozen modules and extension
matched all 163 source comparisons. The executable SHA-256 recorded by the
build is `09da494da84402185f6a3bc995c0133af8665965af5879b721f7c9187384984c`.
Source and package audits passed. Defender's on-demand scans of the bundle,
installer and extraction completed without detections.

**Installation blocked on 18 November 2026.** The disposable Windows install
reached 32 passing checks before Defender prevented launching its background
process. Events 1116 recorded `Behavior:Win32/Persistence.A!ml` at 13:43 UTC
with intelligence 1.463.355.0. The package had registered a login entry for the
disposable executable. The detection's exact cause remains unconfirmed.
The real profile continues to use 2.50.7. No public release or product upgrade
was performed. The event evidence and a local draft for vendor review are in
`defender-events.json` and `defender-review.txt` in the same report directory.
The built-in intelligence updater installed 1.463.357.0. Defender reports
successful remediation of the test detections. A read of the build executable
for its checksum also triggered protection. Event 1117 confirms quarantine of
the build and test executable. The recorded audit supplied the checksum above.
The subsequent status check
did not launch or restore the candidate. Its new intelligence version alone
does not clear the failed runtime gate.

On 19 November, with real-time protection enabled and intelligence 1.463.368.0,
`Assert-DefenderReleaseScan` completed two on-demand scans. The original
2.50.8 installer and the existing PyInstaller build executable both matched
their recorded SHA-256 values and produced zero detections. The reports are
`defender-installer-20261119-151329.json` and
`defender-application-20261119-151353.json` under
`test-reports/choices-2508/`. Background startup remains unverified following
the quarantine. No isolated Windows guest was available for a runtime retest.
The user's running Windows application reported version 2.50.7.

Later on 19 November, `tests/bundled_install_smoke.ps1` exercised the same
verified package on the private test desktop with a disposable profile and
real-time protection enabled. All 105 checks passed, including background
startup, opening the Hub through the running process, upgrade and shutdown.
The current source fingerprint matched the full 115-stage regression run.
After backing up the existing program and profile, the local 2.50.8 installer
completed its normal quiet upgrade. All 24 installed-file and profile checks
passed, including history, tasks, exclusions, credentials and the editor draft.
Brave reported an enabled, running 2.50.8 extension from the installed path.
A read-only query of an existing website rule returned both opening choices
and preserved its recorded answers. Defender recorded zero related detection
or remediation events across the test and local upgrade. Evidence is under
`test-reports/choices-2508/retry-20261119-152157/`.

## Local opening choices and daily tasks · 2026-11-18

Windows and Chromium 2.50.7 and Android 0.7.8 (23) use the existing local
profiles. Evidence is under `test-reports/choices-2507/`. The browser fixture
uses two overlapping budgets with independent option IDs. The real Brave test
checks one prompt, a shared click, immediate accounting suspension and resumption,
unchanged page state, exhausted options, and equal margins in both languages.
The original 1000 px layout had 120 px and 105 px side margins. Desktop tests
also cover independent caps, partial transaction failure, membership edits,
refresh and worker restart, and preservation of accepted visits.

Daily tasks project their checkmark from a dated completion at the configured
day boundary. The normal task registers remain readable by older peers. The
optional `todo_recurrence` snapshot field holds the independent repeat setting.
PC and Android tests cover repeat settings, checked items staying visible,
delete/cancel, retained history, and cross-language import after a rollover.

`tests/browser_panel_smoke.cjs --member-layout` (browser, Python and report
paths before the flag) reproduced the unfiltered site list after entering a
full URL. It checks the unified search/add field, new and known domain
suggestions, the empty state, draft selection and manual executable controls
in Hungarian and English at 360, 660 and 1000 px. The existing full panel test
also exercises saving and reopening the edited budget.

The counter regression holds the opening screen for six seconds, then measures
three seconds of actual website use. The website, browser application and shared
budget each record three seconds. The real Brave reconnect test also checks the
active page, background tabs and an unsaved form across bridge interruptions.
The full panel test measures the gaps around the pairing field and the main
popup action. The budget-card layout check covers four widths in both languages.

The Windows package was built locally with `packaging/build.ps1 -LocalOnly`.
The extracted installer matched the build payload (SHA-256
`9d4cae79c9b08039884fcb4a69ebd609ae567fb6d4821170144b4bb5ac157e55`
for the installer). `tests/bundled_install_smoke.ps1` passed 105 installer checks
and 22 native checks. The frozen Python modules and browser extension passed
163 source comparisons. The 2.49.1 public reader accepted the candidate
desktop snapshot and the upgraded phone's encrypted snapshot.

`android/build.ps1` verified the signed APK and interchange with Python.
The connected RMX2002 upgraded in place with `adb install -r`. The signing
certificate matched the installed APK and all 13 profile comparisons passed.
Immediately after installation, the existing ColorOS launcher widget displayed
a loading error. Restarting the launcher process restored the same widget.
All 15 launcher checks then passed, including placement, rows, scrolling and
opening Tasks from the title or background. The phone task editor and delete
confirmation were opened and cancelled on the personal profile.

Windows GUI regression processes now start on a private Win32 desktop with the
native Qt backend. Each nested Python interpreter joins the same test desktop.
`test_regression_runner` verifies the desktop identity, denied physical cursor
access, refusal to execute on an invalid desktop, and failure reporting after a
timeout. The scrollbar drag, task row buttons and real Tk tray message loop also
ran successfully there. Standalone Python GUI probes can use the same isolation
by prepending `scripts/test_session` to `PYTHONPATH` and setting
`KI_TEST_DESKTOP` to `KeepImprovingTests-` followed by a fresh GUID in hex.

The actual Windows profile was backed up, upgraded from 2.50.6 and restarted
in the notification area. All 24 comparisons passed, including session history,
tasks, exclusions, pairing, drafts and installed payload hashes. Brave's
existing profile recorded a started, enabled 2.50.7 service worker at the
installed extension path. Headless Brave exercised the installed member
search at three widths and the grouped-question overlay. The installed-task
checks exercised three cases with 97 application modules loaded from the
installed executable and a temporary database.

The read-only live bridge check initially expected two matching questions based
on historical receipts. The current membership includes the tested site in just
one of those two budgets. The bridge offered exactly one question and the
receipt count was unchanged. The two-budget check used a disposable profile.
Its browser fixture supplies a foreground browser sample during that check:
reporting a locked workstation correctly invalidated the extension's foreground
observation. After two encrypted USB exchanges, all nine common budgets and
action plans matched and all 94 phone apps were selectable on Windows. The
installed phone APK also matched the verified build byte for byte.

## Local repair verification · 2026-11-18

Windows and the Chromium extension are 2.50.6. Android is 0.7.7 (22).
The following checks use disposable data unless an installed device is identified.
Logs, screenshots and package provenance are under `test-reports/repairs-2506/`.

- Budget cards expose the saved enabled state on all three surfaces. Coverage
  includes pausing, resuming, reopening the editor, retaining the configured
  weekdays and action plan, and exchanging a paused rule with a linked device.
  Isolated Qt renders cover Hungarian and English at 1000 and 1280 px.
  The Qt regression checks column alignment and the visible tick inside the box.
  Quoting both Qt stylesheet icon paths restores the check and dropdown arrow on
  paths with non-ASCII characters. The Brave panel layout check
  (`tests/browser_panel_smoke.cjs --budget-layout`, with browser, Python and
  report paths before the flag) checks card controls at 360, 600, 800 and 1000 px
  in both languages. It failed on the original 360 px Hungarian card.
- A real Brave panel using a disposable profile saves a break together with an
  opening question and toggles the saved budget across a reload. Previously a
  newly created break contained an unsupported cover action and saving failed.
  Browser regressions also cover return to the most recent same-site address,
  retry after unsuccessful question injection, and stale background audio data.
  Android shared-rule tests retain independent device sound/duration overrides.
  Windows and Android task tests exercise supplementary Unicode characters in
  titles, editing and shared completion records.
- `android/build.ps1` runs 138 Android tests, lint, Python/Android interchange and
  APK verification. The signed 0.7.7 APK was installed with `adb install -r` on
  the existing RMX2002. Thirteen comparisons with the pre-upgrade backup covered
  installation identity, pairing, activity, shared rules and task history.
  On the existing launcher widget, fifteen checks covered its ID, placement,
  sampled background, original rows, scrolling and return position, the
  checkbox targets, and opening Tasks from the header, title and background.
  Checking and reopening ran on disposable tasks. The personal task list was
  opened on the phone without toggling a personal task.
- The 2.49.1 snapshot reader from commit `aa8ccbc` accepted both a new desktop
  snapshot containing a paused shared budget and the upgraded phone's snapshot.
  The Android widget's background picker is available in the Tasks list options.
  Windows installer extraction, disposable upgrade/uninstall and payload checks
  use `packaging/build.ps1 -LocalOnly`, `tests/bundled_install_smoke.ps1` and
  the SHA-256 values in `installer-provenance.json`.
- The exact installer passed 105 disposable installation checks and 22 native
  RTSS checks. The frozen executable and extension matched 163 source/payload
  comparisons. UI Automation operated the actual packaged Windows application
  in a disposable profile, switched a budget off, restarted the application,
  read back its off state, then re-enabled it. A second real-browser check
  exercised repeated disconnect/reconnect with the tab URL, scroll position
  and unsaved form content intact.
- `./check.ps1 -ReportDir test-reports/regressions/repairs-2506-widget-verified`
  completed all 115 stages on a stable source fingerprint. It passed 1,321
  Windows/Python tests, 108 browser tests, 138 Android tests, Android lint and
  the interchange checks. No tests were skipped.
- The personal Windows installation upgraded in place from 2.50.5 to 2.50.6
  after a full backup. All 24 checks passed after reopening it, including
  session coverage, exclusions, pending budget drafts, pairing and installed
  payload hashes. The first raw configuration comparison identified a new
  empty switch map. After startup, a previously implicit daily-limit flag was
  written as its original effective default `true`. The final comparison
  verifies those defaults and every existing setting against the backup.
  UI Automation read the switches on 10 visible native budget cards and 7
  visible cards in the installed Brave panel. The linked profiles agreed on
  all nine shared budgets and their plans, and all 94 phone inventory entries
  were selectable on the PC.

## Regression workflow after every functional change

- `check.ps1` / `scripts/check_regressions.py` run the complete desktop test
  modules, browser tests, Android unit tests/lint and Python/Android interchange.
  Desktop modules run sequentially in fresh processes at reduced priority to
  bound memory and separate native Qt/COM state. `-Core` is a shorter intermediate
  cross-feature suite; `-Platform` limits checks only for isolated platform work.
  The GitHub Windows build now uses the same desktop/browser entry point and
  retains reports even when a stage fails. Nothing has been published.
- Every run records commands, logs, exit codes, test counts, source fingerprint
  and whether it actually completed. Failed or missing tools and changed source
  cannot produce a passing automated report. Actual installed application,
  launcher widget, package and profile-preservation checks remain separate gates;
  the automated report explicitly says they are not covered by it.
- Four runner regressions verify failed child processes, missing executables,
  stale source, discovery of later-added tests and preservation of failure status
  while collecting other stage results.
- The first full run exposed a test-order problem: initializing Qt before the
  read-only Core Audio test caused `RPC_E_CHANGED_MODE`. Reproduced independently;
  production `AudioSampler` already uses a dedicated COM thread. The native test
  now creates/uses/closes its reader on that same kind of worker thread and also
  passes after Qt initialization. No application code was changed for this issue.
  The initial run was stopped and retains `complete: false` rather than a pass.
- The core run finished successfully at 23:57 Budapest time on 2026-11-17:
  286 desktop tests, 105 browser tests and 135 Android tests passed with no
  skipped tests; Android lint, Python/Android interchange and `git diff --check`
  passed too. The source fingerprint stayed unchanged. Commands and individual
  logs are under `test-reports/regressions/core-20261117/summary.json`.
  This is the core suite, not certification of the complete desktop test set.
  The user requested stopping by midnight; remaining full-suite verification is
  deferred. No new application build or live profile modification is needed for
  these workflow/test/documentation changes.

## Android 0.7.5 — recovery of the existing launcher widget

- Reproduced the actual home-screen error “Hiba történt a widget betöltése
  során” on the connected Android 11 / API 30 phone, ColorOS launcher 11.1.04,
  existing widget ID 13. The earlier row-level Robolectric renders did not catch
  this launcher-host failure. Both the widget and row layouts, and the existing
  system-stored RemoteViews including their actions, inflated successfully in a
  read-only probe on the phone's own framework. The launcher did not expose the
  original exception in logcat, so the underlying cache failure is not proven.
- Restarting only the launcher process restored the existing widget with its
  original placement, background and real task list. No launcher data was cleared,
  no widget was removed, and no application reinstall or runtime code change was
  needed. This is recovery of a stale host state, not a new APK or a claimed fix
  for all future launcher failures.
- Verified Open/All filtering in both directions, opening and cancelling the add
  dialog, and opening/leaving the task actions/sorting dialog on the real widget.
  No task was created, renamed, checked, reordered or deleted; the original filter
  was restored. Final home-screen inspection confirms the heading and task rows
  are visible and the loading error is absent. Added the real launcher-host
  verification to the mandatory publication/upgrade gates in AGENTS.md.
- Evidence: `test-reports/widget-076/` contains the native inflation probe,
  before/after UI hierarchies and one-shot phone screenshots, plus `recovery.json`.
  Removed the temporary probe and UI dump from the phone. No continuous screen
  capture or Windows desktop capture session was started. Public files unchanged.

## 2.50.5 / Android 0.7.5 — common phone budgets (local preview)

- Confirmed the actual phone already had usage access and its covering service
  enabled, and received nine common budgets, but no Android members or action
  plans. Desktop selection discarded Android package identities; shared budget
  transport also omitted complete restriction plans.
- Desktop membership now includes connection-scoped phone app inventories and
  existing phone activity/game history. Unused installed apps are included after
  sync. New phone memberships default to all linked devices unless an explicit
  scope was selected. Mixed app/site/Android budgets retain separate controls;
  Android uses covering, without authorizing Windows closing actions.
- Optional canonical action plans now round-trip through the encrypted shared
  registers. Legacy records are upgraded once; tombstones remain deleted and
  explicit Android member removals remain authoritative. Native phone edits
  preserve other platform options, hidden Windows-only actions, exact second
  values, dormant enforcement settings and the phone's covering save allowance.
  Synced break edits retain the active end and completed repeat baseline.
- Full plans travel in `scoped_rules_v2`; the original `scoped_rules` remains
  readable by strict older clients. The frozen public 2.49.1 snapshot reader
  accepts the new envelope, while new clients retain its full plans. Another
  38 sync/transport checks passed after this compatibility adjustment.
- 98 budget/editor/update tests and 98 sync/companion/restriction tests passed.
  Four delivery-gate regression tests passed. HU/EN Qt test-window renders at
  1000x760 and 1280x900 show the new mixed Android/site controls; no desktop
  capture session was started. Frozen Python/extension sources match in 163
  checks. Logs and renders: `test-reports/phone-budgets-2505/`.
  Seven additional countdown/phone UI checks cover mixed member selection and
  keep Windows countdown controls away from Android-only targets.
- `AGENTS.md` now records the required publication gates. Run
  `python packaging/verify_delivery.py` after preparing a public version, and
  again with `--online` after publishing. A local preview deliberately fails
  the source/public version match. The live client fetch, both remote README
  links and the downloaded public 2.49.1 installer were checked together:
  47,984,640 bytes, matching SHA-256. The user reports manually updating the
  laptop; its earlier missing automatic notification was not reproduced there.
- Local delivery only: the public downloads, manifests and READMEs are unchanged.
- Final Android package: 135 unit/Robolectric tests, lint, Python interoperability
  and stable signing-certificate verification passed; the v2-specific native
  edit/export test was also rerun. Final Windows installer: 105 disposable-profile
  installation/upgrade/uninstall checks and 22 native RTSS checks passed, plus
  source/payload secret audits and Defender scans. Its extracted files match
  the build, and the installed binary/payload match that verified package.
- Upgraded and opened the actual Windows 2.50.5 and Android 0.7.5 installations.
  Complete desktop profile/program backup and encrypted phone snapshot/original
  APK are under `%LOCALAPPDATA%/KeepImprovingDev/backups/phone-budgets-2505-*`.
  All 24 desktop and 13 phone preservation checks passed after startup/sync;
  original Android UID, install time, usage permission and bound covering service
  remain intact. Two authenticated encrypted USB cycles preserved cloud guards.
- Read-only paired-profile verification confirms 93 phone apps are selectable
  on Windows and all nine common budget values/plans match on both devices.
  Existing membership is preserved: one category budget includes Android by
  category; no individual Android packages were added on the user's behalf.
  Windows executables/websites and Android packages remain separately selected
  members of the same common budget. Actual phone overlay timing was exercised
  with isolated native tests; no temporary restrictions were inserted into the
  user's live budgets. Evidence: `shared-live.json`, `upgrade.json`,
  `phone-upgrade.json`, `installer-provenance.json` and `usb-sync.log` in the
  report directory above.

## 2.50.4 — stable budget saves and action order (local preview)

- Reproduced an edited break restarting from the day's original usage instead
  of its last completed interval. Existing breaks now retain that interval,
  their ongoing end time and the completed daily-clock marker. Interval edits
  use the same baseline; adding target-specific options carries the old state.
  An unrelated action edit also preserves a granted save countdown, while
  removing its restriction still cancels a pending close.
- Reproduced a modified hidden session-count field replacing a selected
  one-minute usage interval during Save. Draft restoration/save now considers
  only the active timing field, and inactive control callbacks cannot switch
  modes. Reopening a session action no longer seeds its minute field with the
  old 172800-second sorting sentinel (which was clamped to 1440 minutes).
- Action cards remain in saved/addition order through edits, language changes,
  save and reopening. Existing legacy actions remain first. Time edits no
  longer schedule widget reordering or mutate the saved step list.
- Fourteen new runtime/editor regressions cover these failures, exact unchanged
  settings, unrelated budgets and valid due actions. A disposable copy of the
  current settings also passed unchanged saves of all ten budgets without a
  configuration difference; synchronization credentials were removed from that
  fixture. HU/EN Qt renders at 1000×760 and 1280×900 confirm the stable layout.
  Evidence is in `test-reports/budget-edit-2504/`. No desktop capture was started.
- All 169 targeted runtime/UI checks pass (168 in the final combined run and
  one additional inactive-field test). The installer passes secret/Defender
  scans, all 105 isolated installer checks and 22 native RTSS checks. All 162
  bundled Python/extension source comparisons match. The actual installation
  and profile were backed up, upgraded to 2.50.4 and reopened; all 24 preservation
  checks pass before and after restart, including history, credentials, saved
  settings, unfinished drafts and per-game exclusions. Public README/download
  files are unchanged, and nothing was published.

## 2.50.3 — isolate stale browser observations (local preview)

- Read-only examination of the original 34 Facebook intervals found four gaps
  labeled browser/other within continuous Brave foreground intervals, two gaps
  exactly covered by Snipping Tool, one Facebook link-host transition and three
  gaps without a recorded foreground identity. The remaining 24 include the
  first interval and 23 evidenced activity switches. These are evidence groups,
  not declarations that the historical visits are false. The old ledger has no
  tab/observation provenance sufficient to classify individual false visits.
  No interval was deleted, merged or rewritten. The private ignored audit and
  Hungarian CSV are in `test-reports/session-audit-20261115/`.
- An isolated reproduction demonstrated one real Facebook visit becoming two:
  a cached Facebook observation was reused after returning to a different site
  before its extension report arrived. Native foreground contradiction times,
  source timestamps, out-of-order rejection and extension event generations now
  prevent this path. A genuine subsecond return still counts separately. No
  one-minute merge, short-visit filter or usage-time adjustment was introduced.
- Nine targeted desktop tests and 47 extension tests pass. They cover delayed
  stale requests, newer observations, expiry, private/locked state, missing
  native identities, timestamp validation and tab/window changes during async
  work. A disposable headless Brave/desktop integration also passes: worker
  restart, offline usage/budgets/focus controls, reconnect and replay without
  duplicate time. Evidence: `test-reports/session-2503/`. No desktop capture
  session was started.
- The 54-test browser suite and nine session-history tests pass. The broader
  68-test focus run exposed one stale pre-task-navigation expectation and two
  offscreen-only native UI failures. The navigation expectation now includes
  Tasks; all three checks pass using the Windows Qt platform. The other 65 focus
  checks passed in the initial run. The final targeted observation suite has
  nine tests, including a later-added unavailable-foreground guard.
- The final installer passes Defender/secret scans, 105 isolated installer and
  22 native RTSS checks, and all 162 frozen-source comparisons. A first installer
  audit ran out of disk space; only duplicate generated payload.zip files were
  removed, retaining source, installers and profile backups, and the complete
  package checks were rerun successfully. The actual installation was backed
  up, upgraded to 2.50.3 and reopened. All 24 preservation checks pass before and
  after restart; the live local bridge responds successfully. The 34 audited
  historical intervals remain unchanged. Public downloads/README versions and
  server configuration are unchanged; nothing was published.

## 2.50.2 / Android 0.7.4 — compact widgets and reliable opening (local preview)

- Windows widget opening now restores minimized and closed-minimized windows,
  brings off-screen windows back to an available monitor and uses the native
  restore path already used by the main window. The minimized reopening failure
  was reproduced before the fix. All eight task UI tests pass, including the
  actual header button and recovery cases; HU/EN Qt renders cover the main list,
  statistics and compact widget. Evidence: `test-reports/widget-2502/`.
- The matching Windows installer passes Defender/secret scans, all 105 isolated
  package checks and 22 native RTSS checks. All 162 bundled Python/extension
  comparisons match. A first package check caught an extension-version mismatch;
  the corrected final package passes every check. The user's actual installation
  was backed up, upgraded to 2.50.2 and restarted, with all 24 profile/payload
  preservation checks passing both before and after restart.
  Live accessibility-only inspection could not confirm the installed widget:
  the helper reported a minimized window and intervening user input. The widget
  opening/reopening checks therefore refer to the isolated Qt tests; no desktop
  screen capture was started to work around the interaction conflict.
- Android 0.7.3–0.7.4 reduces normal rows to 40 dp, puts the grip on the left and
  offers per-widget backgrounds through the heading: plain, forest, mountains,
  night, sunset or an imported photo. Imports have bounded size/resolution,
  orientation handling, private metadata-free copies and cancel-safe drafts.
  Rounded corners and a dark scrim are rendered into cached backgrounds because
  the physical Oppo launcher does not honor image outline clipping.
- The left grip opens a small floating ordering window with real native dragging,
  an insertion line, edge scrolling, sibling boundaries and automatic saves.
  Selected-row actions remain available there without launching MainActivity.
  Pending writes survive rotation; stale connection/concurrent sibling changes
  fail safely. Icons retain square proportions and drag shadows stay aligned
  with the left handle.
- All 128 Android tests, lint, encrypted interoperability and APK signing checks
  pass. Native HU/EN renders and RMX2002 checks cover compact rows, appearance
  save/cancel, system image chooser cancellation and a native drag/drop onto the
  same row without changing real task order. Full reorder cases use isolated
  fixtures. The verified 0.7.4/code 19 APK is 221822 bytes, SHA-256
  `5c67a4ba4fa15ad5583fde6b72b16721596af638ac80e7f4e71929e5994091d0`.
- The original phone APK and encrypted snapshot were backed up. The actual phone
  was upgraded in place; all 13 profile preservation checks and both encrypted
  USB exchange rounds pass. Evidence: `test-reports/widget-073/` and
  `test-reports/widget-074/`. No sample tasks were added to the real profile.
- No desktop capture session was started. These changes remain local; public
  README/download versions, server configuration and synchronization schema are
  unchanged, and nothing was published.

## Android 0.7.2 — task management from the launcher widget (local preview)

- The existing home-screen widget now supports main/subtask creation, title
  editing, independent completion and parent cascades, today's commitment,
  sibling ordering, completed-task visibility/reopening and cancellable deletion.
  Overflow actions expand inside the selected row. Text entry uses a styled,
  floating Activity over the launcher, with a separate non-recents task affinity;
  no widget operation starts MainActivity. Saving shows progress, keeps failed
  drafts and retains a pending save through activity recreation without duplicate
  additions. Hidden completed siblings keep their positions during reordering.
- The widget uses the existing shared PhoneTodos transactions and encrypted sync.
  Every completion retains its dated receipt, regardless of priority. Widget
  presentation state is scoped by widget ID and connection; stale connections
  cannot write to a new list. Updates remain event-driven with a daily alarm.
- All 117 Android tests pass, including nine new widget/editor tests. Lint,
  desktop interoperability and the APK/signing-certificate checks pass. Native
  HU/EN renders cover 220/260 dp widget widths and 280/320 dp floating editors.
  Evidence: `test-reports/widget-072/`; the verified APK is
  `dist/KeepImproving-Android-0.7.2.apk` (202486 bytes, SHA-256
  `68cf1178f51f00e494a9e95b1e7cd9d2e4622c9b335fd8cfaddc36fcd1ddd2ea`).
- Backed up the RMX2002's original APK and encrypted snapshot, then upgraded in
  place to 0.7.2/code 17. All 13 preservation checks pass and both encrypted USB
  exchange rounds succeeded. The existing Oppo launcher widget initially showed
  a load error after replacement; an options/resize-triggered provider refresh
  recovered it and the original dimensions were restored. Physical taps verified
  add, rename and subtask dialogs over the launcher, cancellation returning to
  the launcher, inline actions, delete confirmation/cancellation and both filters.
  A final encrypted export confirmed all actual task registers were unchanged
  by this UI check. The widget remains available on the home screen.
- No sample tasks were added to the real profile; no desktop capture session was
  started. Windows remains at the locally installed 2.50.1. No server schema,
  public downloads or README version changed; nothing was published.

## 2.50.1 / Android 0.7.1 — direct task-list editing (local preview)

- Removed the separate task-entry/action bars. The list ends in an inline add
  row; each main task has an inline subtask plus. Titles edit in place (Windows
  double-click/F2, Android tap), while dotted handles reorder siblings and the
  row star toggles today's commitment. Deletion remains cancellable in the local
  menu. The independent desktop widget uses the same list. Android's launcher
  widget add action now focuses the list's inline entry instead of a dialog.
- Native editor drafts survive synchronization refreshes; Windows Enter/Escape
  commits/cancels and a failed rename retains its unsaved text. Android preserves
  the caret and activity-state drafts, prevents duplicate pending additions and
  saves an edited title before switching to another row. Drag ordering keeps
  hidden completed siblings in their slots and cannot change a task's parent.
- All 30 affected desktop model/UI/translation tests pass, including real Qt
  editor key events, parent cascades, inline subtask creation, failure recovery,
  hidden-view query suppression and history. HU/EN test-window renders cover
  1000×700, 1280×900 and the 490×480 desktop widget. Android renders cover 393/320 dp.
  No desktop screen-capture session was started. Evidence: `test-reports/todos-2501/`.
- All 108 Android tests, lint, interoperability and APK signature checks pass.
  The Windows installer passes Defender/secret checks, all 105 isolated package
  checks and 22 RTSS checks; 162 bundled-source comparisons match. The user's
  actual Windows installation was backed up, upgraded to 2.50.1 and reopened.
  All 24 preservation checks pass, including task history and pairing. After
  USB reconnection/authorization, the RMX2002 was backed up and upgraded in place
  to Android 0.7.1. All 13 phone preservation checks pass, including the existing
  task registers/history. Both encrypted USB exchange rounds succeeded. The
  actual phone's updated task list was opened and visually checked; no sample
  tasks were added to the user's profile.
- The encrypted task records, statistics semantics and service configuration are
  unchanged. This is a local preview; public downloads/README versions remain
  untouched until publication is explicitly requested.

## 2.50.0 / Android 0.7.0 — tasks, commitments and quiet browser recovery (local preview)

- Added shared tasks with independently checked subtasks, parent completion
  cascades, sibling ordering, renaming and cancellable deletion. Every completed
  task/subtask has dated history, including ordinary tasks. Daily commitments
  have an amber background, accent border/stripe and bold label; completed
  commitments turn green. Earlier receipts retain their titles after rename,
  deletion and later reopening. Missed days need no midnight process.
- Field registers and tombstones use the existing encrypted statistics/USB
  envelope. Tests cover offline merge convergence, tie-breaking, connection-code
  isolation, malformed imports, same-day undo, late completion, non-duplication,
  reset boundaries and Python/Android interoperability. No server schema,
  hosting plan, grants or credentials change.
- Windows has a task page, statistics history and independent desktop widget.
  Android has the same flows and a resizable native launcher widget. Widget
  completion uses the same transaction as the full app. Visible desktop views
  cache their revision/day; hidden views perform no task queries. Android
  widget refreshes follow edits, sync and day boundaries without network polling.
- Browser opening-choice connection failures now uncover the current and parked
  pages. Recovery cannot introduce another question in the current visit.
  Subsequent visits retain configured opening questions; unrelated intentional
  restrictions keep their policy. Retired extension surfaces can be cleared
  without reloading. All 101 JavaScript tests pass. A disposable real Brave
  profile verifies repeated activity/control/continuity interruptions, preserved
  page identity, background tabs, scroll and unsaved inputs, and later choices.
- All 194 Python tests across 15 affected modules pass. Final task-model/UI
  reruns also pass. Integration tests caught and fixed reentrant Qt item deletion
  during checkbox signals. Android migration tests retain history/rules and the
  legacy page-6 settings link; Tasks uses the new page-7 route.
- All 106 Android tests, lint, APK signature verification and the Android-to-
  Python payload interoperability checks pass. The authorized RMX2002
  was upgraded in place to 0.7.0; its UID, original install time, pairing, device
  identity and prior counters remain intact. Live newer shared-rule revisions
  were checked against the paired desktop. Its native widget was pinned and
  the widget's add action opened the task dialog without creating sample data.
- Final installed-device testing exposed an existing session-export hotspot:
  catalog lookup repeated for every visit in every day window, exceeding the
  bridge's eight-second deadline. Per-export executable resolution caching
  reduced a copied-profile snapshot from 7.708 s to 0.725 s with identical
  session counts. Thirty session/sharing/synchronization regression tests pass;
  the new 1,600-interval case also verifies exclusion changes on the next export.
- Qt-only renders cover HU/EN at 1000×700 and 1280×900, plus a 490×480 widget.
  Android test-window renders cover both languages at 393 and 320 dp. No desktop
  screen-capture session was started. Evidence: `test-reports/todos-2500/`.
- The final Windows installer passed Defender/secret checks and all 105 isolated
  install/upgrade/uninstall checks plus 22 native RTSS checks. Its extracted
  payload matches the build; 161 bundled Python/extension source checks pass.
  The actual local installation was upgraded to 2.50.0 and reopened after a
  complete profile/program backup. All 23 desktop and 12 phone preservation
  checks pass after startup. Both encrypted USB exchange rounds succeeded with
  the final installed binaries; cloud quotas/cooldowns were preserved.
- This is a local preview. Public README downloads and the published update
  manifest remain on the previously published version until publication is
  explicitly requested.

## 2.49.5 — broader correctness and performance pass (local preview)

- Reproduced five missing regression cases: the shared-countdown shortcut crashed
  after returning to the budget list or edited the previously selected budget;
  saving an unchanged focus configuration interrupted foreground accounting;
  non-executable foreground identities could reach countdown validation and
  abort a measurement tick; Settings/Focus refreshed the hidden game library
  every second; draft warnings compared every pair of budgets even with the
  editor closed. These cases now have focused regression coverage.
- The shared-countdown shortcut explicitly targets that budget, including its
  preview duration, and preserves other drafts. Unchanged focus settings skip
  reconfiguration; an actual tracking change still applies and persists.
  Executable validation is shared with budget targets and needs no filesystem
  query. Existing history is retained.
- Only the visible game library refreshes its cards. Statistics keeps its
  refresh interval, while tracking, tray updates and Hub work continue. The
  library now prepares restriction state once and reads launch paths once per
  refresh instead of repeating both for every card twice. Actual launches still
  run a fresh policy check. Warning scans only compare the edited budget with
  others, and skip the closed editor.
- `tests/quality_performance_smoke.py` reproduces a synthetic profile with 200
  additional games and 40 budgets. Median Settings tick work fell from 685.448 ms
  to 0.282 ms; a library render fell from 705.482 ms to 76.423 ms (89%). Library
  SELECTs fell from 409 to 4 per render. These measurements describe this local
  fixture, not a guaranteed speedup on every computer.
- `tests/test_quality_regressions.py` exercises the affected flows and fresh
  launch checks. All 1,256 Python tests across 101 modules and all 98 browser
  tests passed without skips. The first broad run exposed a card-tooltip update
  ordering regression in the optimization; it was fixed before packaging, and
  the complete affected module passed again. Fifteen affected modules were
  rechecked against the final source after the broad run.
- Qt-only renders cover HU/EN library windows at 1000×700 and 1280×900 and the
  shared-countdown editor at 780×700. No desktop capture was started.
- The frozen runtime matches all 120 application source modules. All 105
  installer checks and 22 native RTSS self-checks passed on disposable profiles.
  The actual local installation and full profile were backed up, upgraded to
  2.49.5 and opened. All 23 profile/payload checks passed again after startup,
  and the running application's window responds. Full-suite, benchmark and
  local delivery evidence is recorded under `test-reports/quality-pass-2495/`.

## 2.49.4 — overlapping budgets keep the activity's countdown position (local preview)

- A second cause of movement was reproduced with a YouTube budget and a broader
  clock-based closing budget. The editor's saved preview appeared at (137, 219),
  but the live countdown jumped to the closing budget's (1666, 588) when that
  event became nearer. The 2.49.3 fixed-layout change did not address this case.
- Countdown appearance now comes from the most specific eligible budget for
  the activity, independently of which event is next. Direct activity matches,
  longer website matches and narrower groups take precedence; equal matches use
  a stable budget ID. Explicit activity styles retain priority. Hidden counters
  remain excluded. The activity editor uses the same fallback order.
- Both desktop and RTSS paths keep this appearance across event changes.
  Event ordering, deadlines, restrictions, accounting and the saved positions
  of other budgets are unchanged. `tests/test_countdown_scope.py` covers the
  complete preview/edit/save/live flow, the upcoming clock restriction, custom
  activity overrides, hidden countdowns, RTSS and deterministic precedence.
- All 141 tests in 12 related modules passed. Qt-only live renders in HU/EN at
  1000×700 and 1280×900 confirm the saved preview position through both events;
  no desktop capture was started. Read-only checks also confirm the actual
  profile's YouTube/Studio positions resolve to its saved YouTube budget.
- The frozen runtime matches 120 source modules. All 105 installer checks and
  22 native RTSS self-checks passed. The real local installation was backed up,
  upgraded and opened; all 23 profile/payload checks passed after startup.
  Evidence: `test-reports/countdown-scope-2494/`. Publication is not requested.

## 2.49.3 — stable countdown placement (local preview)

- Reproduced movement without editing: changing the next-event label or hiding
  the optional daily total resized the overlay and moved the centered digits.
  The desktop overlay and position preview now reserve the same translated
  three-row layout for every event. Empty rows stay transparent. Font metrics
  are cached across event changes; saved coordinates and monitor selection are
  unchanged.
- Detailed RTSS countdowns use the same reserved layout and a transparent
  bounding sprite so right/bottom anchoring stays stable when a row disappears.
  The existing compact RTSS option and digit-atlas cache remain available.
- `tests/test_countdown_position.py` checks all event labels with/without totals
  in HU/EN, edge/interior anchors, hide/show, fresh windows, saved settings,
  1280×720 / 1920×1080 geometry and 8–72 pt text. RTSS checks cover fixed sprite
  bounds, primary digit coordinates, transparent padding and cache reuse.
  The initial desktop regression reproduced 136 position/geometry failures.
- All 124 tests across 10 related modules passed. Qt-only HU/EN renders at
  1000×700 and 1280×700 confirm matching desktop/RTSS sprite layouts without
  desktop capture. The frozen application matches 120 source modules; all 105
  installer checks and 22 native RTSS self-checks passed. The actual local
  installation was backed up, upgraded and opened, with all 23 profile/payload
  preservation checks passing again after startup. Verification evidence:
  `test-reports/countdown-position-2493/`. Publication is not requested.

## 2.49.2 — faster native budget editing and saving (local preview)

- Profiling identified unnecessary reconstruction of the action editor during
  save and return to the budget list. List-only refreshes now skip that form;
  reopening loads the saved values. Failed saves retain the current form and
  input. Cancellation, deletion and draft discard also avoid hidden forms.
- Action cards, target controls and opening-choice fields are parented before
  construction. Draft wiring inspects each widget only once and rejects unrelated
  GUI events before walking the widget hierarchy. The duplicate schedule refresh
  during budget saves is removed; tracking and restriction timers are unchanged.
- A reproducible synthetic benchmark uses seven budgets, 6,400 session rows and
  nine repeated edit/save cycles. Against commit `aa8ccbc`, median save time fell
  from 225.05 ms to 38.58 ms (83%); opening the editor fell from 203.76 ms to
  138.29 ms (32%). These are local fixture measurements, not guarantees for all
  profiles or hardware. Run `tests/editor_performance_smoke.py` with an output
  directory and optionally `--baseline-ref aa8ccbc` to repeat the comparison.
- 205 tests across 15 modules pass, including a targeted rerun after
  correcting an existing test clock that assumed system uptime below 100,000
  seconds. The same failure was reproduced against the published source.
  Regression checks cover multiple drafts, incomplete inputs, save failure and
  retry, cancellation, newly added controls and reopening saved choice values.
  Qt-only renders check HU/EN question and warning editors at 1000×700 and
  1280×900 without starting desktop capture. Build and local upgrade evidence:
  `test-reports/editor-performance-2492/`. All 105 installer checks passed. The
  actual local installation was backed up, updated and opened; all 23
  profile/payload checks passed again after startup. Publication is not requested.

## 2.49.1 — media activity and opening-question repeat delay

- The local idle policy can optionally treat audible media as activity, using
  the existing cached Windows audio sampler. Paused and muted audio remains
  inactive; stopping playback starts the configured idle timeout. Sleep expires
  that timeout, and resuming never fills an idle gap. Per-activity background
  measurement opt-ins and foreground lock checks remain independent.
- Native and browser Settings expose the switch; browser fallback honors
  audible unmuted tabs and retains its last media observation across worker
  restarts. The option defaults off and stays local to the computer.
- Opening questions have a 0–1440 minute repeat delay, defaulting to zero.
  Accepted answers allow returns to the same configured activity during that
  window without another charge or extending the deadline. Other activities,
  daily renewals, overlapping restrictions and depleted-answer checks remain
  independent. Existing accepted-answer history supplies the window after a
  restart; an uninterrupted accepted visit is not interrupted at expiry.
- 243 Python tests across 19 isolated modules and 98 JavaScript tests passed.
  Native window renders and a real headless extension verify HU/EN at 1000 and
  1280 pixels, save/reload, disabled controls, repeat-delay persistence and
  independent questions for another site. The real website-cover regression
  also passes, preserving the parked dialog, scroll and unsaved form data.
- The extracted installer passed 105 checks, including fresh installation and
  upgrade preservation of both preferences. The actual local 2.49.1 installation
  was backed up, updated and opened; all 23 profile/payload checks also passed
  after startup. Local build, installer and preservation evidence:
  `test-reports/media-choice-2491/`. No desktop capture was used for these visual
  checks. The verified installer, stable checksum and generated update manifest
  are delivered together with the matching source and README versions.

## 2.49.0 — global input-idle tracking preference (local preview)

- Settings → General has a local pause-on-idle switch and a 1–1440 minute
  timeout. Existing profiles keep continuous measurement by default; the
  inactive timeout starts at five minutes. Native and browser forms share
  validation, cancellation, durable saves and in-place Help in HU/EN.
- Windows samples the current session's last input without hooks or another
  timer. The policy applies to game, application, website and opted-in media
  usage; returning input never backfills idle time. Restrictions keep their
  targets, while focus timers and scheduled actions continue normally.
- Browser fallback snapshots carry the same timeout. Native coverage includes
  skipped intervals so replay cannot count them again. Idle settings remain
  local to the computer and do not change account credentials or shared rules.
- Eight idle-specific Python tests and 97 browser unit tests passed. Disposable
  native and real browser fixtures cover saving, retry/cancel, reload, disabling
  while retaining the timeout, and HU/EN layouts at 1280 and 1000 pixels wide.
  Related regressions run in separate processes to isolate Windows COM state.
- Build, installer and profile-preservation evidence:
  `test-reports/idle-tracking-2490/`. Publication has not been requested.

## 2.48.2 — persistent opening-choice covers (local preview)

- Unanswered website dialogs remain over their own page when another tab,
  extension window or application takes focus. Accepting a choice releases only
  that tab; removed rules and closed tabs clean up their saved cover state.
  Foreground visits still end normally, without spending an allowance on blur.
- Covered pages are excluded from background-media observations, including
  after a worker restart. An accepted audible tab on the same domain can still
  count. The change adds no polling or background-page redraws.
- 96 browser unit tests and 19 session-choice Python tests passed. The real
  extension smoke test uses disposable profiles and a separate extension window,
  verifies that the same open dialog remains attached, preserves unsaved text
  and scroll position, and captures HU/EN at 1000 and 390 pixels wide.
- Build, installer and local profile-preservation evidence is kept under
  `test-reports/choice-cover-2482/`. Public downloads remain on 2.48.1 until
  publication is requested.

## 2.48.1 — public delivery with direct extension break control

- Popup break actions use saved eligible rules, independently of foreground
  activity and visible timer events. They appear before Focus, with one-click
  start, immediate busy feedback, failure/retry and a live remaining-time label.
  Repeated clicks do not submit multiple starts; polling preserves the controls.
- `test_early_break` and `test_early_break_ui`: 12 checks passed, including an
  empty timer list and an exhausted budget. `popup_breaks_smoke.cjs` exercises
  the real extension and local bridge in a disposable profile with no active
  timer and overlay disabled, at 340/380 px in HU/EN. `early_break_smoke.cjs`
  retains the complete break, website cover and fresh usage-interval checks.
- Verified installer: 102 checks, clean source/payload audits and Defender scans.
  Actual Windows and Brave installation upgraded to 2.48.1; all 23 profile
  checks passed. The published package uses the same verified installer bytes,
  with matching source, README download labels, checksum and update manifest.
  Read-only inspection confirmed the saved YouTube quick action
  with its existing running break; the Hub was reopened.
- Evidence: `test-reports/popup-breaks-2481/`. No user rules are rewritten.

## 2.48.0 — optional audible background playback (local preview)

- Local per-application and per-website opt-in, off by default. Read-only Core
  Audio sampling checks stream state, signal, session volume/mute and output
  device volume/mute. Browser observations require an opted-in, audible,
  unmuted public tab and an audible Windows browser session.
- Parallel time preserves foreground sessions and counts a shared budget once.
  Tests cover focus switches, simultaneous websites, pause, exclusions, lock,
  sleep, day boundaries, independent renewal, restart, rule edits, redirects,
  game identity migration, shared budgets and encrypted statistics snapshots.
- 15 media tests, 3 UI/bridge tests and 150 existing targeted Python regressions;
  90 browser unit tests. Real native audio fixture verifies signal detection,
  muting and stopping without changing system volume or other audio sessions.
- Native and real headless extension controls checked in HU/EN at 1000 and
  1280 pixels wide, using disposable profiles. Long explanations are collapsed
  in Help. Evidence: `test-reports/background-media-2480/`.
- Verified installer: 102 checks passed; source/payload audits and Defender
  scans passed. Actual Windows and Brave installation upgraded to 2.48.0;
  21 profile-preservation checks passed and the Hub was reopened.
- Background measurement requires the desktop app to be running. Settings are
  local to this computer; Android behavior and the public download are unchanged.

## 2.47.1 — consistent budget weekdays (local preview)

- Native and browser budget lists use “Every day” for both implicit and explicit
  seven-day schedules. Partial schedules list their days; empty schedules show
  “No active days”. Rendering does not rewrite saved schedules.
- 17 budget-list and fixed-day regression tests passed. Disposable native and
  headless-browser views cover implicit, explicit, partial and empty schedules
  in HU/EN at 1000×700. Reports: `test-reports/budget-days-2471/`.

## 2.47.0 — save feedback and contextual help (local preview)

- `test_usability` covers acknowledgement before work, duplicate protection,
  retry with preserved inputs, translated button restoration, Ctrl+S routing,
  direct action creation and optional in-place help. Budget-only saves avoid
  discovery/artwork refresh; location and Hub changes still reconfigure them.
- 157 targeted Python tests and 86 browser unit tests passed. Native regression
  coverage includes budget drafts/lists, notifications, focus,
  statistics, restriction steps, early breaks and browser control. Browser unit
  tests run with `node --test tests/*.test.cjs`.
- `tests/usability_smoke.cjs` runs the actual extension against a disposable
  desktop profile in headless Brave. It delays and fails saves to verify visible
  feedback, one request per save, recovery without lost edits and Ctrl+S.
- HU/EN widgets are inspected at 1280×900 and 1000×700, including expanded Help,
  direct action buttons and the reserved saving indicator. Native captures use
  the test window only; no desktop capture or personal profile is used.
- Local build, installer, visual and profile-preservation reports are kept in
  `test-reports/usability-2470/`. The public download was 2.46.1 during that
  local test stage; those validated changes are included in 2.48.1.

## 2.46.1 — opening-choice reconnect regression

- Reproduced a short desktop-connection failure in disposable Brave: the old
  fallback navigated both foreground and background choice-budget tabs to a
  cover page. Reconnecting then reloaded their original URLs.
- Offline choices now wait in the existing document. Choice-status and content
  injection failures remain local to that tab. Independent limits, focus rules
  and daily allowances retain their normal enforcement.
- 91 targeted Python tests and 77 browser unit tests passed. The real-browser
  reconnect fixture repeatedly interrupts activity, control and continuity
  requests and checks document identity, unsaved input, viewport, scroll,
  background tabs and the accepted visit token. It also exhausts the limited
  choice while retaining the unlimited choice. HU/EN waiting screens were
  inspected at wide and narrow sizes. Local-site coverage includes reconnecting
  without navigation and independent restrictions for local ports.
- The local installer passed all 102 installation/upgrade checks. The actual
  desktop and running Brave worker were upgraded to 2.46.1; history, credentials,
  settings and choice counts were preserved, and the temporarily paused rule
  was restored. Reports stay in `test-reports/session-reload/`.
- Publication uses the same tested application and extension, with updated
  bundled guides. Public installer verification and delivery evidence stay in
  `test-reports/publication-2461/`.

## Public delivery preparation — Windows 2.46.0 / Android 0.6.0

- Rewrote the main and Android READMEs as current usage guides in HU/EN.
  Sixteen current Qt captures use an offline demonstration profile with synthetic
  usage/session data. Only public game artwork metadata was reused.
- Release checks found an unnecessary snapshot revision change for idle/paused
  focus timers. Stable inactive timestamps now preserve cached ciphertext; running
  timers still carry their wall-clock anchor. A paused/resumed snapshot regression
  and the existing HTTP reuse checks pass. Focus coverage now compares timestamps
  so mixed local/aware wall-clock inputs do not fail at a completion boundary.
- Android: all 96 tests, lint, encrypted interoperability and signature checks
  passed. Upgraded the user's RMX2002 in place to 0.6.0, preserving UID and first
  installation time. Before/after encrypted USB exchange verified imported usage,
  sessions and the earlier corrected habit count; usage/protection permissions
  remain enabled. The app was opened after installation.
- Publication reports: `test-reports/publication-2460/` (kept local).
- All 1,195 distinct Python checks passed after the fixes; large Qt groups were
  run in isolated module processes. All 82 browser regressions and the ten-check
  real Brave local-website integration passed. GitHub-rendered README previews
  loaded all seven linked images without horizontal overflow at 1280/420 pixels.
- Final Windows installer: 47,874,048 bytes, SHA-256
  `52bfd423b2509ef8542ae63b4d3717271ad89ff87d6eb1b260bfa680933d17fb`.
  Source/payload audits, Defender scans, SFX extraction comparisons and 102
  isolated installer checks passed. The actual local installation was updated
  from that package after a complete profile/program backup; all 20
  preservation/version/payload checks passed after startup.

## Explicit local websites — Windows 2.46.0 local work

- Added port-specific loopback website identities, aliases, opt-in observation,
  exact local DNR rules, local tab grants and offline history. The control bridge
  stays excluded. Old extension workers receive public-only rules until reload.
- 64 distinct Python checks and 73 browser regressions passed. Coverage includes
  address normalization, private URL removal, separate ports, explicit tracking,
  continuity, compatibility and existing public-site behavior.
- Real headless Brave with disposable servers/profiles passed ten integration
  checks: native-saved local member, in-page opening choice, exhausted time limit,
  localhost/IPv6 aliases, actual DNR rules, other-port isolation, unconfigured-port
  exclusion, bridge exclusion and restoration of the original URL.
- Native picker renders at 720/820 pixels in HU/EN and the browser choice overlay
  were inspected. Alias deduplication, separate ports and native save passed.
  Reports: `test-reports/local-websites/`. Local delivery only.
- Installer: 47,824,896 bytes, SHA-256
  `35930ef2b025af15c1d7e30fc08056172be06447bdfdcd24f96332447aaed8ca`.
  Source/payload audits, Defender scans, extraction hashes and all 102 isolated
  installer checks passed, including local-port preservation. Installed locally
  after a complete profile/program backup; all 20 preservation/version/payload
  checks passed and the updated Hub opened at 1396×959. Public downloads unchanged.

## Break action placement — Windows 2.45.1 local work

- Removed the floating HUD companion window. The action is in native and
  extension budget rows; the extension popup and tray action remain available.
  The saved opt-in is preserved and no longer mentions the countdown.
- 61 Python checks and 69 browser regressions passed. Native integration covers
  starting after leaving the target application, disabling during the break,
  retaining row widgets and avoiding refreshes while hidden. The HUD creates no
  extra top-level window. Existing full-break/renewal behavior remains covered.
- Real headless Brave checked both popup and budget-list actions, full break,
  renewed usage interval, preserved daily allowance and the editor checkbox.
  Native HU/EN renders at 1000/1280 pixels and browser row layout were inspected.
- Reports: `test-reports/break-placement/`. Local delivery only.
- Installer: 47,820,800 bytes, SHA-256
  `8d37a9d4d80fee27ebc2e65412f8eb45af17e3eb3e6e45850977dc53324f44da`.
  Source/payload audits, Defender scans, extraction hashes and all 101 isolated
  installer checks passed. Installed locally after a full profile/program backup;
  all 20 preservation/version/payload checks passed and the updated Hub was opened.
  Public download hashes remained unchanged.

## Early breaks — Windows 2.45.0 local work

- Optional usage-time break setting, countdown companion button, browser popup
  action and tray action. Full configured breaks renew their own usage interval;
  daily allowance and recorded usage are preserved. Restart and day renewal,
  disabled/stale actions, existing restrictions and mixed targets are covered.
- 153 distinct targeted Python checks and 69 browser regressions passed. The
  real headless Brave integration uses disposable profiles and verifies the
  authenticated popup action, full five-minute break, website restriction policy,
  fresh fifteen-minute interval, preserved daily allowance and editor opt-in.
- Native HU/EN layouts at 1000/1280 pixels and the 380-pixel browser popup were
  inspected using own-widget renders and headless screenshots. The HUD remains
  click-through; only its companion button accepts input without activation.
- Local reports: `test-reports/early-break/`. No public download changes.
- Verified installer: 47,820,800 bytes, SHA-256
  `d108e22d84115cf56603fbf37afbdb48548d21ba7e04a17e7321d5d2bc8f9ebd`.
  Source/payload audits, Defender scans, SFX extraction/hash checks and all 101
  isolated installation checks passed, including early-break opt-in preservation.
  Installed locally on 2026-11-11 after a complete profile/program backup. All 20
  data/settings/version/payload checks passed both before and after restart;
  the updated installed Hub was observed open. Public installer/manifest hashes
  remained unchanged.

## Member selection and website choices — Windows 2.44.1 local work

- 124 targeted Python checks passed, including the detached-window regression,
  preserving maximized targets, browser choice idempotency and shared ledger,
  allowance exhaustion, native/website routing and existing budget actions.
- Live selected members were checked in HU at 720×650 and EN at 820×650,
  including filtering, removing a hidden match, adding a custom site and applying.
- The headless real-Brave integration uses a local synthetic website and a
  disposable desktop/browser profile. It verifies unchanged viewport, scroll,
  URL and unsaved input after acceptance; two allowed visits, disabled depleted
  choice and continued unlimited access. HU/EN captures were inspected.
- Reports are in `test-reports/member-selection/`. Public downloads are unchanged.
- 55 bridge/focus/continuity checks and 48 browser regressions passed. Browser
  worker recovery retains the active visit and removes stale overlays; same-domain
  tabs share a visit, and private tabs and stale/subframe choices are rejected.
- Final installer: 47,812,608 bytes, SHA-256
  `cbc415d6990702b9c97304e5d1adc708151896aca771662b5327d50e9bdbbe87`.
  Source/payload audits, Defender scans, SFX extraction/hash checks and all 100
  isolated installer checks passed. Installed locally on 2026-11-11 after a full
  profile/program backup; all 20 preservation/version/payload checks passed.
  Config matched exactly immediately after setup; after startup the only additions
  were explicit all-days/global-renewal metadata, preserving the prior behavior.
  The updated installed Hub was observed open. No publication or security exclusion.

## Opening choices — Windows 2.44.0 local work

- 172 targeted Python checks passed, including choice validation, two-use
  exhaustion, unlimited answers, idempotency, restart, renewal, renaming,
  identity remapping, normal-limit priority, native scope and editor roundtrip.
- 54 browser model/background/blocked-page checks passed. An offline choice
  step requests the desktop rather than consuming aggregate session counts.
- Native interaction used a disposable profile and `FixtureRestriction.exe`:
  two accepted limited visits were recorded; the exhausted answer is disabled
  while the unlimited answer still restores the target. Test artifacts are in
  `test-reports/session-choices/`. Public download files remain unchanged.
- After the focus-recovery and rendering fixes, 28 affected checks and the final
  12 choice checks passed. The real Brave extension integration passed, including
  editing/saving the opening question and per-answer allowance. HU/EN native
  forms and enabled/exhausted choices were visually checked.
- The subsequent shared/per-member option passed all 16 dedicated choice
  checks, including two website allowances, mixed member aggregation, switching
  modes without resetting history, subdomain identity and schema migration. The
  real browser integration was rerun with the separate allowance selected.
- Final scoped installer: 47,800,320 bytes, SHA-256
  `c98a5b440a8d61fc513ed443b3e3ec1bd035e190e26096a02dcdfe0c36746aa7`.
  Source/payload secret audits, Defender scans, actual SFX extraction and all
  100 isolated installer checks passed. Version 2.44.0 was installed locally
  on 2026-11-11 after a full profile/program backup. All 18 preservation,
  version and complete installed-payload checks passed again after startup;
  the updated Hub was observed open. No Defender exceptions or public upload.

## Daily session limits — Windows 2.43.0 / Android 0.6.0 local work

- Budgets replaces Time budgets / Keretek replaces Időkeretek. Action timing
  accepts daily session counts (1–10000); five sessions are allowed and the sixth
  triggers warning, restriction or break. Repeating breaks rearm after the same
  number of new measured visits, and counters follow each budget's renewal.
- Local measured ledgers include pending samples and deduplicate overlapping
  app/game/site representations. Origin-owned shared counts are synchronized
  without re-exporting remote counts. Browser fallback retains session counts
  and the current visit across handoff, restart and renewal.
- 100 targeted Python checks, 17 browser-model checks, real browser save/navigation
  flows and 96 Android tests passed. Android lint, ciphertext interoperability
  and APK signer checks passed. HU/EN Windows and phone forms were inspected.
- On 2026-11-11 the corrected matching-source Windows installer passed source
  secret auditing, frozen-payload and installer Defender scans, verified SFX
  extraction and all 100 isolated installation/upgrade/uninstall checks. Defender
  intelligence was 1.463.236.0, with protection enabled and no new exclusions.
  The user's actual installation was upgraded to 2.43.0 after a consistent profile
  backup and a separate copy of the old program. All 17 preservation/version/hash
  checks passed; the updated native Hub opened and its resident process remained
  running. The earlier Microsoft submissions do not constitute clearance.
- Android 0.6.0 APK is verified but not installed: the user requested a computer-only
  upgrade and deferred the phone. Public downloads and GitHub are unchanged.

Follow-up on 2026-11-10: the user confirmed five allowed visits / action on the
sixth and requested a computer-only upgrade. Defender security intelligence was
updated from 1.463.222.0 to 1.463.223.0. The unchanged installer then passed fresh
installation, diagnostic execution, GUI launch and shutdown, but the later
legacy-upgrade fixture was blocked by the same behavior detection. The test also
found an extension-version mismatch; manifest 2.43.0 and the remaining old budget
wording were corrected in source. Repacking stopped at the Defender gate because
the frozen executable was now blocked on read. The previous installer remains an
analysis sample, not a verified delivery. The user explicitly approved Microsoft
review; the exact tested installer and the prepared description (shortened to the
portal's 1900-character limit) were submitted on 2026-11-10. Microsoft confirmed
submission `ec09a622-099d-4e1a-9244-5fd7a084650c`; its final determination is Pending,
with no analyst comments yet. Details are at
https://www.microsoft.com/en-us/wdsi/submission/ec09a622-099d-4e1a-9244-5fd7a084650c
and in `test-reports/session-limits/microsoft-review.json`.
No user installation was changed, and the phone upgrade is deferred at
the user's request. Removing the failed fixture's own startup registrations and
shortcuts was rejected by automatic policy review; that command did not execute.
A subsequent read-only inspection confirmed that the test autorun, legacy Startup
shortcut and uninstall registration were already absent after Defender remediation.

Further check on 2026-11-10: refreshing the Microsoft submission revealed a
Completed case. The analyst found no positive scan or telemetry indicators and
requested current security intelligence plus Defender diagnostic data if local
detection continued; this did not resolve the runtime issue. The unchanged
installer was retested with intelligence 1.463.226.0, then 1.463.227.0 obtained
directly from MMPC. Both isolated tests reached diagnostics but GUI launch was
blocked as `Trojan:Script/Conteban.A!ml`. See
`installer-after-microsoft-review.json`, `installer-after-mmpc-227.json`, and the
matching Defender event reports. Protection stayed enabled and the actual
2.42.3 installation kept running. No arbitrary rebuild or quarantined-file
restore was attempted. The user authorized elevated local collection of the
Microsoft-requested support diagnostics. The user then gave separate informed
consent to upload the 21,539,067-byte archive and the supplementary description
to Microsoft. The follow-up references the original submission and requests
removal on 2026-12-11. After the user completed the CAPTCHA and clicked Submit,
Microsoft confirmed receipt as `1dab8fac-83d8-4b98-affb-de4399611f57` at the displayed
time Nov 10, 2026 16:44:27. Case status is Submitted; final determination is Pending.
The private archive and confirmation screenshot remain outside the repository.
At that point the runtime block was unresolved, so the actual upgrade was withheld.

Local delivery on 2026-11-11: the user explicitly authorized an application-specific
Defender workaround. Before applying any exception, a fresh build incorporated the
pending extension/version corrections and passed the full installer checks with
the current Defender intelligence. No security settings were changed, no file was
restored from quarantine, and no exception was needed. This observation does not
isolate whether the changed artifact or the newer intelligence resolved the block.
The original submitted installer remains intact for provenance. The verified local
installer is `dist/session-limits-local-20261111/GameTimeMonitor-2.43.0-Setup.exe`;
its size is 47,771,648 bytes and SHA-256 is
`feeb3c23f214b9313cdf4b4041e085e77b0960ff0d53150eefb736c939f730de`.
See `installer-20261111.json`, `installer-provenance-20261111.json` and `upgrade.json`
under `test-reports/session-limits/`. The installer test accepts an optional fresh
fixture directory within TEMP, making the tested executable path explicit while
retaining the existing scan and cleanup checks. No publication was performed.

Evidence and artifact hashes: `test-reports/session-limits/upgrade.json`,
`installer.json`, and `defender-runtime-block.json`.

## Plain measured counts — local Windows 2.42.3 / Android 0.5.3

All session totals, tables, charts, legends and tooltips show the recorded count
as a plain number, including older history. Zero recorded sessions display as 0
and sort numerically. Coverage metadata and the counting/synchronization logic
remain unchanged. Existing desktop, browser-model and Android fixtures exercise
the revised formatting with partial history and HU/EN layouts. The Windows
installer is verified with a temporary profile before the local profile upgrade.

Android also retains the scroll container during refresh and anchors overview
positions to stable section identities. A reproduced regression moved the chart
635 pixels when a synced focus card appeared above it; appearance and removal
now preserve its screen position. Regression checks cover scrolling momentum,
chart filters, live totals, navigation and activity recreation. Refresh startup
keeps an already loaded overview usable instead of rebuilding it for a temporary
loading indicator.

## Selectable chart measure — local Windows 2.42.2 / Android 0.5.2

The existing Show activity list selects both category and time/session measure.
Column and segment heights, scales and labels follow the chosen measure; the
choice survives restart. Hover details retain original time and session counts.
Older empty days do not mark later fully tracked activities as partial. Actual
usage on the first tracking day or earlier, and legacy devices without counts,
retain the conservative ≥/— notation. No historical counts are inferred from
accumulated time. Tests verify geometric ratios, switching and persistence,
category/device filters, complete/partial counts and HU/EN screenshots in
desktop, real browser and Android. Delivery uses temporary installer profiles,
profile backups and verified in-place local upgrades.

## Session boundaries and charts — local Windows 2.42.1 / Android 0.5.1

Android activity pause/resume callbacks inside one package no longer split an
application session when the OS records an immediate internal transition. A
different foreground package, screen lock/off, reboot, covered interval or an
unexplained gap still separates sessions. The ordinary foreground-session rule
is unchanged. On first collection, retained OS events from the last three days
repair matching old boundaries; the original session rows remain in a local
backup table. Usage time, budgets and history are never replayed by this repair.

The desktop, browser and phone charts show daily session counts. Desktop blocks
also expose activity/device counts on hover, with compact labels where space
permits. Phone blocks and legends include counts. Missing/partial historical
counts keep the existing —/≥ notation and sessions belong to their starting day.

Regression fixtures reproduce 62 internal screens, real app switches, collection
boundaries/restarts, lock/shutdown and covered intervals. An upgrade fixture
checks historical correction without recrediting usage. Chart checks cover
separate activities/devices/dates, partial counts and HU/EN layouts. All fixtures
use temporary profiles; installers and real profile upgrades are verified before
local delivery. No public downloads or GitHub publication are changed.

## Activity sessions — local Windows 2.42.0 / Android 0.5.0

Statistics show per-activity and total session counts, with ascending/descending
sorting by count or time. A session is connected measured foreground use;
switching away and returning starts another. Counts belong to the starting day.
Daily rollover, periodic flushes and browser recovery do not duplicate sessions.
Legacy history is unknown (—); a selection crossing the first measured day or an
older device shows a lower bound (≥). Daily counts use the existing encrypted
snapshot; interval timestamps remain local. No backend/schema/plan change.

- 191 focused Python tests passed (8 session-ledger, 25 statistics UI, 18 sync,
  18 focus, 21 browser control, 13 statistics/i18n, 19 renewal, 53 core and 16
  browser continuity), plus 4 JavaScript statistics-model tests.
- 82 Android tests, lint, APK signature and encrypted interoperability passed.
  Migration tests preserve versions 1/2/5 profiles; new session tests cover
  midnight, replay, covered intervals, old counts, categories and numeric sorting.
- Real Brave with a disposable browser/profile passed statistics/device/category
  filtering and numeric session sorting. Synthetic data is isolated from actual
  foreground sampling. Native desktop, browser and phone HU/EN screenshots at
  representative sizes were inspected (`test-reports/sessions/` and Android's
  local build UI reports).
- Windows source, frozen payload and installer audits/static Defender scans
  passed; the extracted installer passed all 100 runtime checks. No Defender
  1116/1117 events appeared during this verification or the real local upgrade.
- Windows 2.42.0 was installed over the actual 2.41.1 installation and reopened.
  A consistent SQLite backup and installer's own backup were retained. Integrity,
  game/app history, focus completions, settings, tracking rules, game exclusions
  and synchronization credential presence were checked after upgrading.
- Android 0.5.0 (code 10) was installed in place on RMX2002 and started. Its UID
  and original installation timestamp remained unchanged; no crash was logged.
  The phone was locked, so visual checks used isolated representative UI fixtures.
- No GitHub push or public download replacement. Local installer SHA-256:
  `401dace454500d820bd1874c3140f5be63ab46159a7ed392fbd33d8f470e3824`.
  Local APK SHA-256:
  `141d40d5895ec4ffdccfdd6f4921bb5c12f651dab2ca1588d152e5e0bd430ee9`.

## Statistics colors — local Windows 2.41.2 / Android 0.4.5

Applications use a canonical executable basename for color assignment, so versioned
installation directories keep the same color. Website www aliases share a color.
Windows stores assignments locally across restarts; the browser statistics use the
same desktop allocator. Android migrates existing colors without deleting their
preferences and combines matching app versions in its chart/ranking, preserving
all recorded time. Devices and different activity types retain separate identities.

- 24 Windows statistics usability tests passed, including two dates/different app
  paths, unchanged totals, alias colors and persisted assignments.
- 78 Android tests, lint, encrypted protocol interoperability and APK signature
  checks passed. HU/EN screenshots at representative desktop/phone sizes were
  inspected. Android 0.4.5 was installed in place on RMX2002; the original install
  timestamp and profile were retained.
- Windows 2.41.2 source/payload/static Defender checks passed, but the actual
  isolated installer runtime was blocked by `Behavior:Win32/Persistence.A!ml` at
  16:12–16:13 on 2026-11-05. Unlike the previous corrected builds, this test did
  not pass. The working real 2.41.1 installation was not updated. No exclusions,
  quarantine restoration or Defender setting changes were made. Investigation
  evidence and installer SHA-256 are under `test-reports/stable-colors/`.

No public download or GitHub publication was changed.

## Local 2.41.1 / Android 0.4.4 — responsive companion and navigation

- Python checks: Qt UI 50, responsive sync/exclusions/focus/paired startup 4, activity library 12,
  focus 18, companion 11, statistics transport 12, statistics sync 18 and browser
  control 21 passed. Node blocked-page/restriction checks: 35 passed.
- Android: 75 tests, lint, ciphertext interoperability and APK signer verification
  passed. Installed 0.4.4 over the real 0.4.3/0.4.2 profile on the USB-connected
  RMX2002; first-install timestamp, pairing and history remained intact.
- Real phone: Settings Back returns to Overview; compact menu and aligned header;
  Settings/Notifications buttons absent from Overview. USB exchange delivered
  today's existing PC completion (displayed as 1) and cached remote website icons.
  Cloud sync also succeeded against the existing Game Monitor project.
- HU/EN screenshots checked for excluded-app restore controls and the blocked
  website screen without any saving allowance. No misleading allowance/footer
  text remains. Remote focus tests cover elapsed, paused, finished and stop states.
- The quota SQL fixture passed in rollback transactions before the applied policy
  migrations. Owner accounting and server-only RPC grants were preserved; the
  existing account accepted requests beyond the retired 20/day allowance.

The first Windows installer passed static Defender/source/payload scans, but its
isolated runtime installation triggered `Behavior:Win32/Persistence.A!ml` at
12:15 on 2026-11-05. Defender quarantined only the temporary fixture executable
and its startup registrations. The real Windows installation remained 2.40.4.
This runtime result invalidates that installer test; a clean static scan alone
is not sufficient. No exclusions or protection changes were made. Setup now
uses one Run entry and retires its own redundant Startup-folder shortcut, with a
backup and ownership checks. The rebuilt 2.41.0 installer passed all 100 isolated install/upgrade checks and had
no new Defender detection. The real profile then exposed an initialization-order
error with an existing browser pairing. Version 2.41.1 initializes shutdown state
before enabling that bridge; both unit and bundled upgrade fixtures now cover a
paired browser. All real profile integrity/settings/history checks passed.
The final 2.41.1 installer passed all 100 bundled install/upgrade checks,
including the pre-existing pairing fixture. It was installed over the real profile
and restarted successfully. Integrity, existing settings, focus settings, pairing,
per-game preferences/exclusions and usage/focus history all passed the before/after
comparison. The server confirmed two recently synchronized devices. Defender
real-time and behavior protection remained enabled, with no new detection during
the two corrected installer tests or real upgrades. This does not retroactively
certify the first behavioral alert as a false positive.

Local evidence is under `test-reports/companion-241/`; no public files were updated.

## Android 0.4.2 — unified rules and settings navigation

The phone and PC budgets/notifications now share their respective feature pages.
Device labels and filters preserve rule ownership; shared IDs collapse multiple
copies without merging independent rules that happen to have the same name or
native ID. Tombstones suppress stale remote copies. Lists render at most 40 rules
at once, with Show more. PC editor saves still queue a command for the exact PC.

Synchronization, connection management and device groups are in Settings.
General/focus PC settings and delivery status remain under Linked devices there.
The hamburger menu has six entries; legacy links to Computers open Settings.
Temporary-profile tests cover these paths, shared-rule deduplication, targeted
editing, unchanged local rules, saved filters and retained scroll positions.
HU/EN native captures use 393 × 851 and 320 × 640 logical pixels.

Main pages use concise labels; optional measurement, privacy and synchronization
details open separately. Accessibility consent remains before permission setup.
Nested PC settings open one level at a time, with 40-item pagination instead of
a flattened text dump. A temporary-profile test opens the 45th entry, checks its
value, and returns to the preserved list.

Local verification: 68 Android tests pass, lint passes, encrypted Android/Python
interchange passes, and the APK verifies with the existing signing certificate.
The signed 0.4.2 (code 6) was installed with `adb install -r` on the connected
Realme RMX2002. The original first-install timestamp, connection and measurement
setting remain; the updated Hungarian Settings screen was checked on-device.
No public download was replaced.

## 2.40.4 / Android 0.4.1 — scroll position and visible local usage

Android checks cover chart selection, consecutive redraws before layout, page
navigation, activity recreation and fresh local usage appearing without moving
the page. Hidden activities do not run the visible refresh. The full Android
suite, lint, APK signature and encrypted Python/Android interchange are checked
by `android/build.ps1`.

Desktop regression cases retain the budget/notification list position after
edits and toggles, activity list selection after refresh, and the chart position
when choosing a day. `tests/browser_panel_smoke.cjs --scroll` uses isolated Brave
and desktop profiles to check selections, asynchronous refresh and returning to
a page at 1000- and 600-pixel widths. Add `--language` for HU/EN visual checks.
Usage refreshes every 15 seconds only while the relevant Android page is visible;
it does not request cloud sync or scan the installed app catalog.

Local delivery passed 57 desktop regressions, 64 Android tests and 98 extracted
installer checks. The Realme RMX2002 kept the chart at the same position after
changing its coloring; a 65-second calculator trial changed today's measured
usage from 22 to 23 minutes without moving the page on return. Android 0.4.1
was installed with the original signing key and `adb install -r`. Windows
2.40.4 was installed into the real local installation and verified running in
the background, with profile settings, credentials, history and usage preserved.
Two encrypted USB exchanges succeeded. HU/EN native screenshots and isolated
Brave checks are under ignored `test-reports/scroll-*`; this is local delivery.

## 2.40.3 — upgrades restart in the background

Upgrades restart the existing installation with `--background`, retaining startup
notifications without opening a Hub behind them. Fresh installations still open
the Hub. Temporary-profile notification checks cover editing durations, starting
focus, closing and Escape with a hidden/minimized Hub. The installer smoke check
also verifies the restarted resident's background launch and graceful shutdown.

## 2.40.2 / Android 0.4.0 — local shared rules and managed updates

Shared-rule checks cover device/group selection, origin-only counters, repeated
imports, edits and deletion, stale drafts, custom daily renewal, covered time,
and Python/Android encrypted interchange. Preferences keep unchanged snapshots
free of database writes. Desktop selectors are rendered in Hungarian at
1000 × 700 and English at 1280 × 850 with disposable profiles.

Android tests exercise the single ongoing budget notification in both running
and paused states; its countdown uses the system chronometer. The APK build
runs the Java/Robolectric suite, lint and persistent signing-key verification.
Shared totals use the last successful exchange while offline; they are not an
online reservation service and simultaneous disconnected use can exceed a cap.

Updater checks cover truncated/oversized/invalid downloads, checksum mismatch,
cancellation, HTTPS redirect restrictions, verified cache reuse, unsaved drafts,
and failed installer startup without closing the app. The bundled installer
smoke test upgrades a running resident in an isolated installation, retains its
custom profile without a repeated DataDir argument, and verifies history and
runtime file preservation. Public download files remain unchanged.

## 2.40.0 browser continuity without duplicate accounting — local verification

The paired extension keeps browser usage, Pomodoro and web budget enforcement
working while the desktop is stopped. Durable ordered records and native
coverage intervals reconcile missing time once; mixed browser/site groups also
count once. Timer generations reject stale controls. Receipt and counter writes
commit together, including completion and warning/break state. A failed local
storage write rolls back controls and one-time allowances.

The 67 focused Python checks, 107 additional regressions and 60 JavaScript checks pass. Coverage includes
lost replies, repeated batches, multiple streams, large catch-up, transaction
rollback, native overlap, midnight, lock/private exclusions, timer completion,
stale commands, chunk persistence and storage failures. Additional restriction,
control and budget tests are recorded under `test-reports/browser-continuity-2400/`.

A real Brave test uses isolated browser and desktop profiles: stop the desktop,
finish a Pomodoro and enforce a website limit, restart the extension worker,
use offline start/pause, restart the desktop, then replay the imported batch.
Totals and completed rounds stay unchanged on replay. HU/EN offline panels are
visually checked at 1000 × 700 and 1280 × 850. The full existing panel/popup smoke
also passes navigation, drafts, timers, hidden-idle and reconnect checks.
Public download artifacts remain unchanged pending a publication request.

## 2.39.36 dismiss a notification after starting Pomodoro — local verification

Successful Pomodoro actions close their source notification immediately and release the popup slot while the timer continues with the selected timing and existing blacklist. An already-running timer, invalid duration or save failure leaves the notification and its error visible for correction. Application-launch actions retain their current behavior.

All 43 notification-rule, scheduled-notification, single-session and focus tests pass. Temporary-profile mouse-click checks also cover error recovery, a following notification and Hungarian/English captures at 1000 × 700 and 1280 × 850. Evidence is under ignored `test-reports/pomodoro-dismiss-23936/`. Public download artifacts remain unchanged.

## 2.39.35 browser language menu and stable switching — local verification

The language menu uses bundled HU/EN flag images in both the trigger and options, with keyboard selection, selected-state semantics, Escape/outside-click dismissal and viewport-aware opening direction. Selecting the active language does not write settings; failed saves restore the saved selection. Language changes preserve scrolling, keep drafts, and serialize against live polling/stale state responses.

Statistics reuse a bounded, pairing-scoped cache while refreshing, and period changes keep the old result until its replacement arrives. Game artwork also reuses bounded thumbnails across language/tab changes. Temporary-profile Brave checks delay responses and sample every animation frame to verify statistics/artwork do not disappear during switches; late responses cannot overwrite another page. Both languages and 760/1000/1280-pixel widths are captured under ignored `test-reports/language-picker-23935/`. Public Windows/Android downloads are unchanged.

## Android 0.1.0 — local preview, 2026-11-03

The independently versioned Android app builds as a locally signed, non-debuggable APK (minimum API 26, target/compile API 36). All 18 Java/Robolectric tests pass: foreground switches, late pauses, screen lock/off, unexpected restart, midnight/DST, checkpoint deduplication, permission revocation, paused/locked collection, SQLite reopen, bounded/authenticated cross-runtime encryption, validation, browser/site deduplication and a phone plus two independent desktop devices. HU/EN native graphics were inspected at 393 × 851 and 320 × 640 dp. Android lint reports zero errors; three notices concern newer available build/test dependencies.

Python decrypts the Java export and imports an actual Android PhoneStore snapshot into a disposable desktop database. Repeated imports do not add time, and imported time never enters a local upload. Tests use synthetic connection codes and do not call the live statistics endpoint or read the user's profile. The existing backend and Windows installation are unchanged.

APK v2 signing verifies with the persistent private local RSA-3072 key. The copied `dist/KeepImproving-Android-0.1.0.apk` is 50,610 bytes, SHA-256 `a840ed50590ac33ccc3ed28b946658aa70566f3187f993bd281b08bd5965a532`; its adjacent checksum matches. Packaging confirms the expected application ID, version, launch activity, permissions, disabled cleartext and backup, with no debuggable flag. Evidence and UI renders are under ignored `test-reports/android-010/`.

No physical phone was attached. Hardware emulator acceleration is unavailable and software emulation failed; runtime UI/API/storage checks use Robolectric, not a booted emulator. Actual-phone installation, Android Keystore behavior, live phone-to-service exchange and manufacturer background scheduling remain device acceptance checks. No public APK/GitHub delivery was performed.

## 2.39.34 browser activity icons and budget save visibility — local verification

Application and website images use the existing desktop icon provider and favicon cache in the browser's activity lists, focus lists, budget members and selectors. Custom notification images are projected from saved notification definitions. Requests accept known identities only, resolve executable paths from local inventory, and return bounded thumbnails. Visible browser views have separate five-second loading leases, so a hidden Hub does not stop an open browser view; hidden/closed browser views release pending work. Icon requests and in-memory caches are bounded, and reads do not launch applications or change user settings.

The native budget overview shows Save changes only for an unapplied draft. Editors retain their save action, and deletions/enabling remain explicit draft changes. Isolated tests cover hidden-Hub loading, cached images, unknown identities, separate browser leases, cancellation, draft visibility and shared-budget values matching the desktop configuration. Real Brave checks cover decoded app/site icons, focus and budget rows, selectors, both languages, hidden-view idling and the existing dashboard flows. Installer and profile-preservation evidence is under ignored `test-reports/activity-icons-23934/`.

## 2.39.33 popup focus shortcut — local verification

The current-website card omits “Block during focus” when the desktop focus list already covers the domain, a parent domain, a selected website group or all websites. Adding a site hides the action after the save succeeds; removing its coverage makes it available again on the normal revision refresh. Read-only effective rules come from the existing desktop focus model. The website and budget shortcut remain visible. Temporary-profile browser captures and installer/profile-preservation evidence are under ignored `test-reports/popup-focus-23933/`.

## 2.39.32 browser statistics and library — local verification

Browser statistics default to all linked computers and preserve each computer's daily segments, names, aliases and desktop colors. The detail list includes computer/type columns, independent computer filtering and optional matching-name grouping. Website-only queries use the desktop category; imported-history revisions invalidate cached reports. Tiny activities retain proportional height without a minimum pixel per entry.

The library uses current discovery metadata and the desktop's installed-or-used-today visibility rule. Retired records remain available to history, while separate installed copies show their source. Artwork batches accept known historical games so one retired entry cannot reject all visible images. Image retries remain bounded and stop when hidden.

Temporary-profile checks compare all four statistics categories and both computer scopes against the native report, exercise mixed current/retired image batches, and run real Brave with two computers, forty tiny activities, a retired duplicate and decoded images. HU/EN captures at 1000/1280 pixels and installer/profile-preservation evidence are under ignored `test-reports/statistics-library-23932/`. No publication is part of this local delivery.

## 2.39.31 centralized settings and browser pairing — local verification

General activity measurement, fullscreen display, RTSS detail and game-folder settings live in Settings. The other pages omit repeated settings shortcuts; computer linking remains on the Statistics main page. Measurement edits support save/cancel and retain history. Display permissions retain their explicit confirmation and immediate revocation. Browser permission changes keep a settings draft's revision guard and do not discard other unsaved fields. The browser linking page returns to Statistics and retains input during background refresh.

The real Brave test starts with an unpaired disposable profile and follows the README flow from the popup, pasting the temporary desktop pairing code into the connection form. It verifies persisted pairing, bidirectional controls, settings navigation, linking return and drafts, display-permission cancellation and revocation, and live timers. Native settings, navigation, display, notification, statistics, activity and browser-control checks use temporary profiles. HU/EN visual and installer/upgrade evidence is under ignored `test-reports/settings-navigation-23931/`.

## 2.39.30 simpler popup — local verification

Removed the explanatory ordering caption above the live popup timers in both languages. The existing disposable-profile browser checks and HU/EN captures cover countdown behavior and layout. Installer and profile-preserving local upgrade evidence is stored under ignored `test-reports/popup-caption-23930/`.

## 2.39.29 live popup timers — local verification

The extension popup shows all relevant non-focus timers, earliest event first, with restriction precedence for equal deadlines. Focus retains its separate controls. The popup refreshes names, event labels, remaining time and secondary budget text from the lightweight live API while open. Unchanged controls and timer cards are reused; hidden popups stop polling, and disconnected popups clear stale timers and reconnect automatically. Live projections use the current wall clock even when the last foreground sample is older.

Temporary-profile browser-control tests cover fresh timestamps and translated timer payloads. The real Brave dashboard/popup test checks multiple timers, ticking without DOM replacement or full-state reads, reordered events, running breaks, save allowances, zero-time restrictions, inactive usage budgets, timer removal, hidden polling suspension and reconnect. Hungarian and English popup captures cover 380- and 340-pixel widths, including a scrolling multi-timer layout. Installer and local profile-preserving upgrade evidence is stored under ignored `test-reports/popup-timers-23929/`.

## 2.39.28 desktop and browser visual consistency — local verification

The browser dashboard follows the desktop navigation, typography, colors, activity cards, statistics, budget rows, notification rows, compact focus controls and four settings sections. The Settings item and language selector sit at the bottom of the sidebar. The one-click popup remains available; the worker clears legacy toolbar badge text even while offline or unpaired. Game artwork is requested only for visible cards, restricted to catalog IDs and bounded batches, cached at thumbnail resolution, and cancelled on navigation or hidden tabs. Visible activity counts refresh without rebuilding cards.

All 35 focused Python checks and 34 JavaScript checks passed. They cover notification controls and actions, local browser authentication and edits, game-quota summaries, bounded catalog-only artwork, restriction recovery and automatic upgrades. Real Brave tests use disposable desktop and browser profiles and verify populated statistics, navigation, creation and saving, zero-break focus, drafts and language switching. Automatic dashboard and covered-page restoration passed in a disposable browser.

Native pages and browser pages were visually compared in Hungarian and English at 1280 × 850 and 1000 × 700. The native notification icon picker now has equal-width, full-row choices and a compact custom-image button; the browser picker uses the same arrangement. Installer and local-upgrade verification are recorded under ignored `test-reports/extension-parity-23928/`. Public download files and README release headers remain on the published version until publication is requested.

The verified 2.39.28 installer passed all 92 temporary-profile install/upgrade checks and the 22-check RTSS self-test. Extraction verified all 310 packaged files. The local upgrade preserved all 21 database tables and settings, verified the installed payload, and reopened the Hub. Brave registered and started the updated 2.39.28 worker automatically. Installer SHA-256: `4857e50ed397c40249524c7ac6ffd04c773837357ce594dcd8e38796896e8e90`.

## 2.39.27 browser dashboard — 2026-11-02

Sixteen temporary-profile control tests cover the authenticated loopback API, extension-origin and host checks, body limits, GUI-thread dispatch, conflict detection, idempotent commands, atomic validation, full-path activity exclusions, budget and notification CRUD, zero-break focus sessions, local icon uploads and explicit application/removal actions. Account sessions remain redacted, reads and previews do not launch applications, native unsaved settings survive, and existing desktop forms reload after browser saves.

The real Brave dashboard test uses a disposable browser and desktop profile. It verifies HU/EN navigation and layouts at 1280 × 850 and 1000 × 700, populated seven-day/today statistics, budget creation and domain normalization, notification triggers/buttons/manual closing, draft recovery, global day-start changes and focus save/start/stop. Run `node tests/browser_panel_smoke.cjs <browser.exe> <python.exe>` with the build Python environment; output goes under ignored `test-reports/browser-panel`.

The 33 JavaScript tests cover restriction recovery and local upgrades, including same-tab dashboard restoration and draft preservation. `node tests/browser_auto_update_smoke.cjs <browser.exe> --dashboard` independently verifies an actual automatic Brave reload alongside a covered website. The dashboard refreshes only while visible and pauses countdown painting when hidden. No live account sign-in, code revocation, application launch or uninstall is executed by these tests.

The installer passed all 92 temporary-profile install/upgrade checks and the 22-check native RTSS self-test. Extraction verified all 306 payload files. The real local upgrade preserved all 21 database tables and configuration, verified the installed files and reopened the 2.39.27 application. Brave's installed worker automatically reached 2.39.27. Visual checks used disposable profiles; automatic inspection of the real Brave window was unavailable.

Broader regression testing also caught a countdown-editor issue: language refresh emitted an unchanged position and marked an untouched game's inherited appearance as edited. Unchanged effective values now leave its saved profile intact. All 41 consent, customization and budget-countdown tests pass with this fix, which is included in the final verified installer. Legacy tests now verify separate weekday budgets and explicit draft discard; the test that manually replaces the whole UI retires its old draft event filter first.

All 1,078 discovered Python tests passed across module runs and targeted reruns, with no skips or uncovered tests. Remaining modules ran in fresh processes to bound Qt test memory use. The public installer, stable checksum, release manifest and both README version headers were checked for agreement.

## 2.39.26 focus group members and countdown clarity — 2026-11-02

Temporary-profile tests verify live focus-group membership, mixed game/application/website groups, deduplication with direct entries and multiple source groups, group edits and removals, inherited-entry removal guards, excluded games, cached activity inventory and newly observed members. Unchanged visible refreshes do not rebuild lists or query the catalog/database. Projection leaves saved rules, history and enforcement unchanged.

Countdown tests cover equal displayed seconds, different fractions that round to the same second, zero/negative values, longer durations and unequal event/budget values in both languages. The RTSS integration retains the main caption and suppresses only the duplicate secondary budget line. The notification editor's Enabled control is aligned at the top right of its first card. Hungarian and English layouts were inspected at 1000 × 700 and 1280 × 850. All 84 targeted tests passed.

The verified installer passed all 89 temporary-profile install/upgrade checks and the 22-check native RTSS self-test. Local delivery preserved all 21 profile tables and settings, verified 292 installed files, and reopened the installed 2.39.26 Hub. The paired Brave worker automatically reached 2.39.26. Public download artifacts remain unchanged.

## 2.39.25 single focus sessions and application selection — 2026-11-02

Temporary-profile tests exercise different work lengths, every zero/positive short-break, long-break and round combination, pause/resume, restart, completed-state persistence and restriction release. Disabled breaks wait for the next explicit start; zero rounds ends a single session without any break. Daily completion accounting remains unchanged. Focus settings and notification editor/popup tests verify zeros, visible validation without silently replacing input, draft recovery and synchronized timer preferences.

Application-picker tests cover detected/registered local executables, deduplication, missing and remote paths, searching, cancellation and explicit selection without launching. Discovery runs only when the picker opens. Installer upgrade checks retain zero values and a completed 00:00 timer alongside the existing profile-preservation checks.

## 2.39.24 configurable notification triggers and buttons — 2026-11-02

Temporary-profile tests cover time/startup/daily completed-Pomodoro triggers, persistent daily receipts, the global day boundary, deferred display, deletion and edits of pending rules. Startup rules fire once per process, never merely on save or day change. Cached completed-round totals avoid repeated history queries. The unified editor retains drafts and all rule fields across navigation and restart, including editable legacy presets.

Popup tests cover explicit/manual closing, survival through day changes and bedtime, preset icons, application launch only after an explicit click with literal executable arguments, missing files, editable Pomodoro timing, blacklist preservation and protection of running focus timers. Notification actions/paths stay local. Hungarian and English editors were inspected at 1000 × 700 and 1280 × 850, along with the interactive popup. Qt test teardown now disposes retired main windows before subsequent suites reapply the stylesheet.

Installer verification checks embedded payload hashes and temporary-profile upgrades, including notification trigger/icon/action/duration fields, legacy preset overrides, drafts, history and credentials, before updating the real local installation. Public download artifacts are unchanged during local delivery.

## 2.39.23 automatic local extension upgrades — 2026-11-02

The authenticated activity response announces the installed application version. The worker reuses its existing synchronization cycle to reload matching local extension files, after persisting covered-page recovery data. Covered tabs briefly use a static loopback handoff page because Chromium closes extension-owned pages on reload; opaque recovery tokens stay in fragments and never reach the server. Tests cover no-click upgrades, restart recovery, pairing preservation, normal idle operation without manifest reads, incomplete file replacement, storage/reload failures, bounded retries and loop prevention. A real Brave instance with a disposable profile verifies automatic upgrades and the legacy one-time bootstrap, retaining tab IDs, positions, pairing and original URLs, then restoring released websites. Legacy action-protocol compatibility remains covered. Temporary-profile installer checks precede the real local upgrade.

## 2.39.22 notifications, focus groups and browser recovery — 2026-11-02

Temporary-profile tests cover creating, editing, deleting and restoring built-in and scheduled notifications, unapplied drafts across restart, cancellation, failed validation and suppression of removed reminders. Focus tests cover application/site/game groups, changing budget membership, exclusions, pauses, breaks and the persistent total of completed rounds. The Activities game summary retains the daily game allowance independently of bedtime.

One global day-start control lives in Settings. Migration retains existing usage, warning receipts and one-time save grants while unifying legacy budget renewals. Regression checks cover overnight clock actions, computer periods, draft navigation and HU/EN layouts at 1000 × 700 and 1280 × 850.

The actual browser scripts run against mocked Chromium APIs: persistent original URLs, restored covers with changed tab IDs, automatic return after renewal or monitor disconnection, reused tab IDs, incognito exclusion and migration before extension reload. Installer smoke uses temporary fresh and upgrade profiles and checks notification drafts, focus groups and unified renewals alongside history, credentials and per-game preferences.

## 2.39.21 local budget drafts and fixed weekday selections — 2026-11-01

Temporary-profile tests exercise durable, unapplied budget drafts across back navigation, failed validation and application restart. General settings remain outside draft storage. Budget actions, active weekdays, renewals and member countdown appearance survive; successful Save clears the draft and explicit Discard remains cancellable. Idle flushes do not rewrite unchanged data. Budget members are shown in full, including unvisited websites beyond the fourth entry.

Each budget has one settings set and its own active-day selector. Independent computer periods retain their own names, timing, renewal, warning ledgers and weekday coverage. Legacy weekday schedules are presented as separate fixed budgets without changing applied settings until Save. Tests compare old and migrated overnight behavior and daily game limits, and verify nonblocking overlap warnings. Existing timing, restriction, zero-budget, preference, activity and countdown tests cover compatibility.

The optional detailed RTSS setting persists and uses the same selected next event in compact mode. Desktop and tray detail stays available. HU/EN interface captures and the native fullscreen fixture verify presentation. All 285 targeted tests and 86 bundled installer checks passed. Both native fullscreen RTSS modes passed five checks each. The verified installer upgraded the actual local installation before publication was requested; 26 profile-preservation checks passed and the updated application opened successfully.

## 2.39.20 next-event countdowns and persistent tray timers — 2026-11-01

The desktop and RTSS counter project the next configured warning, break or restriction, with the full daily allowance on a smaller second line. Tests cover repeating breaks, equal-time restriction precedence, clock deadlines, save allowances, disabled targets, redirected browser tabs, independent member appearances and foreground changes. Running breaks remain in the tray tooltip and named timer menu after leaving the activity. The native tooltip stays within its UTF-16 limit and hidden-window work reuses the existing accounting sample.

Restriction-only custom budgets no longer emit an implicit expiry notification. Explicit shared/game action plans suppress the old expiry/session popups, while their configured warning steps and the visible legacy early-warning card remain independent. Regression tests also retain website blocking, one-time save dialogs and explicit sound/popup delivery.

HU/EN captures verify the desktop counter and position picker. A real fullscreen Direct3D fixture verifies the RTSS counter, including Hungarian accents and visibly different text sizes. Its bounded sprite cache writes labels and digits only when appearance changes; countdown ticks only update ASCII image tags. The same fixture confirms connection without a startup delay. Temporary-profile installer and upgrade checks precede the local installation update.

## 2.39.19 daily clock actions and active budget days — 2026-11-01

Temporary-profile tests cover clock-only website, individual-game and shared budgets, independent renewal times, overnight selected days, disabling the minute cap even when its stored value is zero, no selected days, warning/closure boundaries, once-daily clock breaks, renewal and persistent save grants. Usage-based breaks and zero-budget blocking retain their behavior. UI tests verify save/reopen/cancel, computer-period day selection, finite countdowns and optional caps. Existing restriction, weekly schedule, wellbeing, focus, preference, navigation and budget-editor suites pass; HU/EN captures verify both window sizes and scrolled action controls.

The authenticated browser bridge negotiates the action protocol. A cached old worker gets temporary blocking compatibility without activating dormant focus lists or changing modern grants. Packaged extension pages compare the local manifest and reload an outdated worker at most once per version pair, preserving pairing; Node tests exercise the actual script. Installer smoke includes selected weekdays, the disabled usage cap and a clock action in its preserved upgrade profile.

## 2.39.18 browser compatibility for zero budgets — 2026-11-01

Zero-minute website budgets also populate the original browser blocking protocol, including its lease, so a still-loaded 2.31.1 worker blocks an already-open website without adding an action or reloading the extension. An active focus list retains its rules; an inactive list is not accidentally activated. Saving publishes the updated budget state immediately. Tests use the authenticated loopback bridge and the archived worker from `6522494`, plus the current browser worker. Action-target checkboxes now name their warning, break or restriction behavior, with HU/EN visual checks.

## 2.39.17 zero-minute daily budgets — 2026-11-01

`test_zero_budgets.py` verifies zero-minute shared, individual, weekday and mixed budgets: validation and persistence, implicit immediate blocking, native cover/mute and site-only isolation, browser policy, renewal/restart, save-grant cancellation, restoring a positive limit, exclusions, and preference synchronization. All profiles are temporary. Installer smoke also retains an enabled zero-minute website budget without a saved action plan.

## 2.39.16 actions for selected member types — 2026-11-01

Each card shows only the native application/game and website types present in its budget. Mixed cards have separate warning flags, break modes and lengths, restriction actions and save allowances, with a shared use threshold. Existing unedited plans keep their behavior and durable identifiers. Target projections isolate warning delivery, break deadlines, action priority and redirects. Temporary-profile checks cover independent settings, disabled types, membership changes, save/cancel, strict validation and runtime warning routing. Hungarian and English captures cover single-type and mixed cards at 700 and 1100 pixels. Installer upgrade checks preserve the nested target configuration. This delivery also includes the closure save-time work described below.

## 2.39.15 save time for every application closure — 2026-11-01

The existing per-budget one-time save allowance is editable on explicit close cards and closing breaks as well as restrictions. Native closure offers the configured allowance before closing; zero remains immediate, and browser-tab closure is unchanged. Isolated checks cover persistence, exact process identity, one-time use, expired breaks, renewal, cancellation and automatic closure after the granted interval. A requested save-and-close interval survives a shorter break and still closes its original process at the promised deadline. Non-closing breaks remain ineligible for save time. Hungarian and English captures verify the additional controls.

## 2.39.14 explicit restriction descriptions — 2026-11-01

Restriction cards separately explain application/game closure and website overlays, including the one-time save allowance and zero-minute behavior. Existing legacy actions retain accurate descriptions and unchanged execution. Hungarian and English screenshots cover site and mixed budgets at 700 and 1100 pixels wide with zero and positive allowances; the existing action-editor suite checks saving and compatibility.

## 2.39.13 redirect breaks in mixed budgets — 2026-11-01

Redirect breaks cover and mute native application/game members while retaining website redirects and the empty-address new-tab behavior. Temporary-profile checks cover both target types in the same budget, browser-process isolation for website members, timed release, recurrence, restart/day rollover, overlapping break priorities and uninterrupted restriction save time. Hungarian and English action cards are visually checked at 700 and 1100 pixels wide.

## 2.39.12 plain numeric and time inputs — 2026-11-01

Number and time inputs consistently omit step buttons. A local geometry workaround preserves the styled Qt 6.12 text editor without invisible clickable button areas. Temporary-profile checks cover keyboard decimal and time-section editing, saving, resizing, text visibility and clicks at the former button position; Hungarian and English screenshots verify the padded input appearance.

## 2.39.11 restore spacious action cards — 2026-11-01

Restores the earlier action-card field arrangement at the user's request while retaining individual group countdown settings. Hungarian and English captures and the existing action-editor checks verify the reverted presentation.

## 2.39.10 compact action fields and individual group countdowns — 2026-11-01

Hungarian and English action cards were inspected at 700 and 1100 pixels wide. Temporary-profile tests cover scoped group target lists, mixed members, separate styles and RTSS settings, switching targets without losing drafts, persistence, and cancellation without losing another budget's edits. The installer checks individual activity appearance preservation too.

## 2.39.9 unified website restriction and budget countdowns — 2026-11-01

Temporary-profile tests cover the single website restriction choice, numeric zero in both languages, immediate app closure with zero allowance, reopening after a consumed allowance, cancellable budget appearance drafts, shared and individual RTSS settings, renderer selection, and preservation of activity-specific overrides. Budget countdown changes are checked independently from unfinished restriction edits. Hungarian and English editor captures use disposable profiles.

## 2.39.4 simpler budget details and browser connection — 2026-11-01

Temporary-profile Qt tests cover direct budget usage and the actual custom day-start time, the browser connection dialog from the website activity list (including an empty list), language changes, cancellation and existing restrictions. Browser policy tests pass. Budget and website pages were inspected in Hungarian and English at 1000 × 700 and at a larger window size.

## 2.39.3 persistent Overview view — 2026-11-01

Temporary-profile Qt tests cover immediate and debounced view persistence across app restarts, name grouping, activity, relative and custom periods, both computer filters, selected day and search, invalid input, save failure, unavailable computers, unchanged settings drafts, language changes and no view-preference writes during refresh. The installer upgrade fixture checks the separate view record. Hungarian and English screens were inspected at 1000 × 700.

## 2.39.2 existing restrictions in the action list — 2026-11-01

Temporary-profile tests cover removing existing activity and individual-game restrictions from the action list, cancelling edits, preserving the game limit and its alert, adding new actions, language changes and legacy behavior. The editor was inspected in Hungarian and English at 1000 × 700.

## 2.39.1 breaks within the daily budget — 2026-11-01

Temporary-profile tests check that repeating breaks start only before budget expiry, do not start at or after the limit even after restart, that an exhausted bedtime cap prevents a new break, and that a break already underway finishes normally.

## 2.39.0 usage-based actions — 2026-11-01

Temporary-profile tests cover a single action button, absolute active-use thresholds before and after the budget, repeated breaks and release across restart/day changes, legacy timing preservation and explicit conversion, save allowance before expiry, closing consent, chronological order, cancellation and the scheduled-period action chooser. Hungarian and English action cards were inspected at 1000 × 700.

## 2.38.0 rebuildable budgets — 2026-11-01

Temporary-profile tests cover deleting and rebuilding the shared game budget and computer-use period, independently removing and adding computer-period warning/minimization blocks, old profile defaults, and compatible synchronization of per-day warning settings. The creation dialog and computer-period editor were inspected in Hungarian and English at 1000 × 700.

## 2.35.0 staged restrictions and current screenshots — 2026-10-30

- 832 Python tests across 62 modules pass. Modules run in isolated processes to
  avoid accumulating native Qt objects between suites. Existing preview,
  notification and wheel fixtures now exercise the current dialogs and the
  non-injecting notification behavior; asynchronous capture uses a bounded wait.
- 15 Node tests pass, including the real browser background script with mocked
  Chrome APIs: scoped return grants, denied grants, navigations racing a block,
  background tabs, block-page recovery and later tab close.
- 11 Defender-gate regression checks pass, including single-file enumeration
  under PowerShell strict mode. Missing scan receipts, altered files, disabled
  protection and matching detections all stop delivery.
- A Defender-scanned disposable WinForms process verifies exact-target muting,
  EOF/crash audio restoration, rejected process identity reuse and forced close.
  The packaged windowed audio helper passes the same pipe/mute/restore probe.
- A separate native screen probe shows the opaque cover, requests its one-time
  allowance, checks that the countdown leaves focus with the target, and confirms
  closure after the deadline. No real user application is closed by the probes.
- The four README screenshots use the current English interface and the
  maintainer's authorized, actually recorded game history. A separate profile
  copy disables synchronization; no usage values are invented, and no account
  session, pairing code or private browsing list appears in the images.

Reports remain in ignored `test-reports/` and `build/restrictions-235/` folders.
Platform checks do not establish compatibility with every game, exclusive audio
mode or anti-cheat implementation. Exclusive fullscreen uses the documented
minimize fallback for interactive restrictions.

## Defender release preflight

Run `tests/defender_scan_checks.ps1` for the release gate. It covers completed
clean scans, detected and remediated threats, removed/changed files, absent or
unrelated completion records, interrupted scans and disabled protection.
The gate also receives a real Defender scan of a benign fixture. Do not create
or execute a malicious fixture: a previously blocked release may be inspected
as data, but must not be launched to test the gate. Build and bundled-install
preflight failures preserve the user's existing installation and profile.

## 2.31.2 activity, synchronization and statistics

Temporary profiles cover application and website measurement, exclusions,
focus restrictions, settings synchronization and encrypted per-computer
activity snapshots. Qt tests cover daily stacked computer sections, all
activities, computer color legends even when only one computer has data,
custom calendar ranges, nested scrolling and draggable scrollbars. The
source-install smoke test checks reinstall, startup and profile preservation;
local delivery verifies the bundled installer and preserves the real profile.

## 2.28.2 uniform game-card grid — 2026-10-24

All visible cards share the height required by the most detailed visible card.
The grid stays compact without time details and expands uniformly for daily
usage or per-game allowances, including when a cap is added or removed. The
existing render pass computes the shared height; unchanged values do not alter
widget geometry. Temporary-profile captures check mixed capped/uncapped games,
both metadata rows and shrinking after filters or settings changes. Local
delivery verifies the installer, matching frozen source and profile preservation.

## 2.28.1 compact game cards — 2026-10-24

The artwork launch highlight has a straight lower edge; its top corners retain
the card outline. Cards reserve a compact 56-pixel title area and add space only
for visible time details. Mixed-height grid rows align at the top. Temporary
profiles exercise the Qt library, game limits and background resource behavior.
Nine visual renders cover narrow/wide cards, wrapped titles, hover, selection
and both time-detail rows. Local delivery verifies the installer, frozen UI
source and profile preservation before reopening the installed application.

## 2.28.0 per-game limits — 2026-10-24

Isolated-profile cases cover shared and per-game consumption, smaller overlay
allowances versus the shared Hub counter, both desktop and RTSS rendering,
preexisting usage, custom reset times, bedtime caps, restarts, strict validation,
excluded games, game-scoped alert deduplication, discovery merges and local-only
preferences. Qt cases exercise save, cancellation, storage failures, language
changes, multiple game drafts, empty inventories and unrelated unsaved settings.
Restriction fixtures retain the foreground grace, recheck changed settings and
focus before delayed minimization, and preserve protected-game consent gates.
Temporary-profile Hub/editor captures check Hungarian/English layout and the
remaining-time line at the minimum card width. Installer delivery checks the
extracted payload hashes, matching frozen modules, fresh install, upgrade and
uninstall, including preservation of game limits and existing profile data.

## 2.26.2 rapid foreground and preview transitions — 2026-10-23

Temporary-profile Qt sequences count actual Show/Hide events through repeated
Alt–Tab, game A/B switches, preview on/off, preview cancellation, late receipts
and rapid compositor-guard callbacks. Same-renderer preview changes retain the
same HWND and never clear/restart RTSS. Worker barriers reproduce A/B/A and
hide/resume with identical states, old healthy replies/errors and resumption
during removal. A negative control running the new cases against the preserved
2.26.1 frozen modules reproduces six failures without harness errors.
The private native mapping self-test verifies unchanged probes preserve the
entire visible OSD slot while a separate heartbeat requests fresh receipts.
These tests neither run real games nor modify the user's RTSS process.

## 2.26.1 countdown renderer handoff — 2026-10-23

Isolated Qt and worker tests cover hiding the desktop before publication,
pending/stale RTSS receipts, cancellation during IPC, delayed/failed removal,
preview and mode changes, and stable desktop fallback without repeated RTSS
publication. Pending handoffs cannot suppress warning popups. The native bridge
self-test uses a private named mapping and verifies frame-consumed removal,
helper restart recovery and duplicate owned-slot cleanup while preserving
foreign slots and the primary OSD. No real game or user RTSS process is used by
these tests. Local delivery also verifies the frozen source, installer payload,
temporary-profile install/upgrade/uninstall and preservation of the real profile.

## 2.26.0 public update notices and Windows version properties — 2026-10-23

The **200-test targeted regression run** passed in **249.061 seconds**, covering
Qt, tracking, schedules, bedtime caps, resource use, quiet background recovery,
custom messages and protected-game notification behavior. The final **31-test
updater/resource run** passed in **14.486 seconds**, including all **23 updater
cases**. Synthetic release responses cover numeric version ordering, no
downgrades, fixed URLs, schema/hash/size checks, response bounds, deadlines,
redirect rejection, missing manifests, unavailable services, lazy workers,
closed-result discard, restart-persistent cadence, manual retry limits,
preference/draft preservation, dismissal, browser failure and tray navigation.
Update results are asserted not to download, execute, focus or show a popup.
Temporary-profile Hub/settings captures were inspected. Direct App fixtures
disable external checks; the production entry point explicitly enables them.

A copied IExpress installer remained byte-identical after extraction following
the addition of Windows version resources. The bundled suite checks runtime
file properties, fresh automatic-check defaults and preservation of an opt-out
through upgrade. It disables checks before automated GUI startup to keep tests
off the public endpoint. A separate read-only live check confirmed that the
first public manifest has not yet been published; it is generated locally and
must accompany the next explicitly authorized GitHub publication.

## 2.25.0 optional bedtime budget cap — 2026-10-23

The **236-test targeted regression run** passed in **179.521 seconds**, covering
tracking, weekly plans, custom messages, bedtime boundaries, desktop/RTSS HUDs,
resource use, the full Qt interface and protected-game notification safeguards.
The final **25 bedtime-budget tests** passed in **3.973 seconds**. Fixtures cover
23:00 → midnight with an unused two-hour quota, quota-first expiry, paused play,
midnight/resume boundaries, after-midnight and overlapping per-day plans,
native local UTC-offset changes, opt-out/old profiles, strict validation, saved
and failed edits, custom remaining tokens, palette selection and identical HUD,
Hub and tray values. Hidden opted-in windows do not query/rebuild the catalog.
Measured history keeps its calendar-day split; exclusions and local sync
isolation remain intact. Hungarian Hub and settings captures were inspected
using a temporary profile. The bundled installation suite additionally checks
that fresh installations opt out and that upgrades preserve an explicit opt-in.

## 2.24.2 quiet background recovery — 2026-10-23

The **129-test targeted regression run** passed in **59.951 seconds**, covering
discovery, tracking, installation availability, Windows directory watchers,
Hub updates, translation and hidden-window resource scheduling. Deterministic
failure fixtures cover partial metadata, failed scans, dead/denied directory
and registry watchers, shortcut failures, bounded backoff, overlapping issues,
recovery, and successful background work preserving user-action feedback.
Persistent notices require repeated failures spanning at least 60 seconds;
tests advance a fake clock rather than waiting or modifying real installations.
Paths and exception details are asserted to remain absent from the Qt status.
The final **72-test source run** passed in **51.678 seconds**, including the full
Qt interface and resource suites and the added full-scan recovery case for a
previously failing individual group. All 16 background-status regression cases
pass with temporary profiles and no real game/account operations.

Use isolated temporary profiles and synthetic game installations. Never uninstall a real user game to test removal; mock the execution boundary.

## 2.24.1 installed-game selectors — 2026-10-23

All **129 targeted regression tests** passed in **61.325 seconds**, covering
availability, discovery/tracking, stored preferences, customization, previews,
consent/protected games and resource scheduling. The final **58-test core and
availability run** passed in **3.399 seconds** after adding explicit removed-game
selection and retired-rule replay protection.

Fixtures reproduce a removed manual game's retained catalog entry with saves
and history. It is absent from countdown settings; its history, EXE rule and
saved palette/size remain intact. Open editors update after manual EXE deletion,
reinstallation and launcher discovery while the Hub is hidden. Drafts survive
removal/reinstallation; an empty inventory hides edit/save/preview controls.
Opening a removed game's settings cannot silently select another game. No real
game is uninstalled, and no new polling loop or directory scan is introduced.

## 2.24.0 competitive-game notifications and consent — 2026-10-23

All **229 targeted regression tests** passed in **288.343 seconds**, covering
competitive-game notifications, both consent namespaces, hard anti-cheat gates,
Qt/Tk notification delivery, restrictions/bedtime, customization, image previews,
RTSS, the Qt UI and weekly schedules. The focused safety run also passed all
**76 tests** in **45.582 seconds**.
The editor tests check that mode, color, monitor, position, size, image, preview,
reset and save controls are hidden before consent and after revocation, and
reappear after acceptance. Switching games or language preserves permission
visibility and unsaved drafts; viewing a blocked game leaves its stored
preferences intact. Hungarian snapshots of blocked, accepted and revoked states
were rendered using an isolated test profile and visually reviewed.

All **31 native smoke checks** passed using a synthetic Form and temporary
profile. The protected fixture keeps its native foreground focus beside a real
nonactivating popup; the fullscreen branch requests sound without creating a
window. The same fixture cannot be forcibly minimized until the independent
minimization consent is set. Capture, preview activation/revocation, click-through
and casual-game minimization checks remain passing. No real protected game,
online account or actual game-input injection is used.

Failure checks retain queued alerts after popup/audio errors, throttle audio
retries, defer muted fullscreen reminders, prevent duplicate windows and preserve
normal casual-game behavior. Protected Escape stays blocked after either kind
of consent. Uncheckable known-game installations and anti-cheat helpers remain
blocked, including lower-level/native entry points. Hungarian minimization
consent was visually reviewed with an unchecked checkbox and disabled enable
button. Fresh installer diagnostics require both consent namespaces to be empty.

## 2.23.0 explicit overlay risk consent — 2026-10-23

All **110 targeted regression tests** passed in **80.660 seconds**, covering
consent storage/UI, anti-cheat defaults, both image editors, overlay routing,
customization and RTSS. A final **36-test consent/RTSS run** passed in **8.597
seconds** after adding queued-preparation revocation protection and the final
notice copy. It includes revocation of opaque executable names and shutdown
draining, so stale queued configuration cannot silently re-enable a revoked hook.

Consent is denied by default. Tests verify an unchecked acknowledgement and
disabled enable button, rejection on Enter/cancel, explicit checkbox plus button,
database failure, current notice version, game/root binding, restart persistence,
local-only storage, and independence from unsaved countdown drafts. The runtime
tests cover desktop/image permission, stale window revocation, continued Escape
blocking, exact RTSS paths and same-name protected games including exclusions.

All **25 native overlay smoke checks** passed against a synthetic Form and
temporary profile. Its protected classification first blocks capture/preview;
explicit test-profile consent allows a native game-window snapshot; revoking
permission blocks the same window descriptor again. No real protected game or
online account is used. Visual review of the Hungarian confirmation checks
readable notice text and visible, initially disabled acceptance controls.

The installer suite checks that fresh risk-consent records are empty. The real
local upgrade preserves all profile tables and does not grant any consent for
the user. Publisher protections are not disabled or bypassed, and the notice
is not presented as a legal or anti-cheat compatibility guarantee.

## 2.22.0 automatic anti-cheat protection — 2026-10-23

The full suite executed **469 tests** in **444.770 seconds**. Three customization
fixtures still assumed the previous default-on RTSS setting. They now explicitly
enable RTSS for those scenarios. The final **99-test targeted run passed** in
**61.232 seconds**, covering those failures, the complete new safety suite,
countdown customization, both image editors, native guards and RTSS routing.

The safety tests cover renamed protected games, installation markers, unreadable
and network roots, bounded/cached inspection, anti-cheat helper exclusions,
both globally/per-game enabled countdowns, capture/activation/Escape rejection,
continued tracking/popups, cached-profile and basename bypasses, prior RTSS
profile revocation and revocation failure. Fixtures preserve global/FPS settings
and verify that denied RTSS actions never launch a server or bridge.

All **23 native overlay smoke checks** passed. An ordinary synthetic Form still
supports the allowed screenshot/preview flow. Reclassifying only that Form as a
protected catalog entry blocks capture and preview activation/presentation.
No real protected game or online account is used to test injection or input.

The installer suite additionally checks that fresh profiles default RTSS off.
Saved RTSS choices, history, exclusions and synchronization credentials remain
subject to the existing isolated-profile upgrade checks. The local delivery also
backs up actual RTSS profiles before the updated app revokes known protected
hooking/OSD profiles. See [the review](docs/ANTICHEAT.hu.md) for official sources
and the limits of automated recognition; these checks are not publisher approval.

## 2.21.3 game-image monitor identity — 2026-10-23

All **44 game-preview and overlay regression tests** passed. They cover actual
painted pixels in both global and per-game position editors, explicit refresh,
capture caching across language changes, identity/focus guards and bounded capture
workers. Native HMONITOR mapping is tested with identical friendly monitor names,
a negative display origin, mixed DPI and a disconnected display.

All **21 native overlay smoke checks** passed with a synthetic game and temporary
profile. The suite now checks rendered game pixels, not just a populated capture
field, and verifies that a native capture device resolves to the correct QScreen.

A read-only check against the user's already running Minecraft Java window
reproduced the mismatch: Qt reported `24G1WG4`, while Windows reported
`\\.\DISPLAY1`. Offscreen editors using the real capture then displayed game pixels
at all 49 sampled positions in both editor modes. The check did not modify the
real profile, activate/minimize the game or save its image. This validates that
running window's capture and editor rendering, not all renderers/fullscreen modes.

Installer verification uses the existing isolated-profile install/upgrade suite,
payload hashes and source/installer secret scans before updating the local app.
The real upgrade backs up and compares profile tables and reopens Gaming Hub.

## 2.21.2 Qt security update — 2026-10-23

All **450 regression tests** passed in **415.839 seconds** with Qt/PySide6/
Shiboken **6.12.0**, Python 3.13.16 and OpenSSL 3.5.9. The locked Windows wheel
hashes match official PyPI metadata, `pip check` succeeds, and a fresh advisory
query returned no entries for the twelve pinned runtime/build package versions.
The Qt upstream advisories were checked separately from the Python package index.

Visual inspection caught Qt 6.12 collapsing styled `NoButtons` editors to one
pixel despite their values remaining correct. The application now retains the
normal editor layout and hides only the step button controls. A regression test
checks text geometry and actual rendered glyphs for number/time fields at two
window widths, alongside existing editing, wheel and translation checks.

All **19 native overlay smoke checks** passed with a synthetic game and temporary
profile: game-window capture, placement background, color, passive focus/input
behavior, explicit game activation, cancellation on return, and minimized-game
restoration. The first background run correctly reported Windows denying focus;
the harness now establishes its own foreground Hub before simulating a Preview
click. The synthetic game's activation grants foreground permission to the test
parent. No input is injected into other applications.

The privacy notice now documents capture on opening the countdown editor or
refreshing its game image, memory-only preview use and no image saving/upload.
Qt component notices and source links match 6.12.0. Release verification compares
the packaged application code with the current source, its Qt files with the
pinned wheel installation, and the bundled privacy notice with the repository.
The installer smoke suite uses a separate profile before upgrading the real
installation; the latter upgrade backs up and compares all profile tables.

## 2.21.1 notification icon stability — 2026-10-23

All **449 regression tests** passed in **405.166 seconds**. After including
the executable location in the icon identity, all **37 focused tray, RTSS,
resource and process-inspection checks** passed in **8.220 seconds**.

New tray cases verify stable per-profile GUIDs across window recreation and
path casing, distinct profiles and moved binaries, 120 changing tooltips without icon replacement,
no duplicate writes for unchanged text, Explorer recovery with the same GUID,
and no resurrection after close. Native HWND callbacks, legacy clicks, menu
cancellation and the Tcl subprocess message-loop regression remain exercised;
UI fixtures mock only the Shell notification boundary to avoid moving the
user's real notification icons during repeated app creation/cleanup.

RTSS cases verify that an available SDK skips enumeration/startup, a running or
uninspectable process blocks duplicate startup while the mapping is absent,
a confirmed process exit permits a new start, and checks/failures are throttled.
Native process lookup verifies the current image, missing images, session
isolation, another installation, denied inspection and snapshot-handle cleanup.
The development PC's existing RTSS was also inspected read-only: its process
was recognized, and a simulated absent mapping did not invoke startup.

## 2.21.0 game-backed countdown preview — 2026-10-23

All **436 regression tests** passed in **421.507 seconds**. After the final
restore/activation guard, **69 focused tests** passed in **48.272 seconds**, and
the **12 preview cases** passed again in **5.030 seconds** after isolating their
renderer boundary. All **19 native smoke checks** passed, including restoration
from minimization and cancellation after the fixture yields foreground.

The new regression cases cover independent per-game color inheritance,
validation and durable saves, draft switching/cancel/reset/translation, outgoing
statistics isolation, RTSS preview text, expiry returning to real usage and saved
colors, single activation and Alt+Tab cancellation, identity/HWND reuse guards,
stale snapshots, no recapture during language changes/hidden ticks, and a blocked
capture worker with bounded shutdown and no replacement thread.

The native smoke uses an isolated profile and a separate synthetic Windows Form.
It checks client-only capture and monitor-relative placement, in-game preview
activation and colors, HUD input transparency, unchanged passive foreground,
return-to-Hub cancellation, restoration from minimization, and unchanged profile,
history and alert keys. The fixture grants only its test parent foreground
permission; no real game is launched or minimized and no input is injected.
Hungarian/English editor captures were inspected at normal and compact sizes.
GPU/protected/fullscreen screenshot support and actual RTSS injection still depend
on the particular game; mocked RTSS routing is covered by integration tests.

The isolated bundled upgrade fixture preserves nested per-game colors alongside
all existing schedule, sound, history, exclusion and credential settings. Local
installation is upgraded only after the matching installer passes verification.

## 2.20.0 weekly day selection and settings groups — 2026-10-23

All **427 regression tests** passed in **373.157 seconds**. After the final
shared-message grouping and explicit copy-button wording, **85 focused weekly,
customization, personal-message and Qt tests** passed in **46.066 seconds**.
The eleven weekly cases cover all seven weekdays, invalid plans, legacy weekend
fallback and conversion, independent/group edits, mixed numeric/checkbox/time
values, typing an already displayed value, explicit unification, empty selection,
translation without losing drafts, failed writes and localized day errors.
Daily warning keys, history/exclusions and overnight Sunday/Monday overlap are
verified, with no schedule settings included in outgoing statistics snapshots.

The editor updates drafts on interaction and writes only through the existing
Save action. Group edits preserve every untouched field and day; unrelated saves
do not materialize or replace schedules. Legacy weekend values are expanded into
the seven effective plans before their switch is retired on an edited save.
Existing tracker, restriction, desktop/RTSS and bedtime paths share the weekday
resolver and retain their existing timers and foreground-accounting rules.

Hungarian/English previews were inspected at 1000×700 and 1160×960 window sizes,
including identical/mixed/weekend selections, section day captions, separate
message settings and horizontal rules for countdown position, colors and preview.
The bundled fixture checks the empty daily-plan default and preserves a Tuesday
override alongside legacy weekend, sound, game, history and credential settings.
Real-profile comparison permits only the new empty daily-plan key, retaining all
previous values and tables; the installer is verified before the local upgrade.

## 2.19.0 sounds, weekend schedules and per-game countdowns — 2026-10-23

The full **415-test** regression run passed in **301.124 seconds**. After the
final overnight-overlap and layout refinements, **197 focused tests** passed in
**105.335 seconds**, including all **16 customization cases**. Coverage includes
weekday/weekend resolution without mutating the normal plan, Friday/Saturday
and Sunday/Monday bedtime boundaries, overlapping next-day reminders, retained
minimization grace across midnight, warning/limit keys, conserved daily time,
current budget agreement between the library, restrictions, desktop and RTSS,
legacy defaults, persistence and discovery ID migration.

Sound tests mock Windows playback and check silent popups, asynchronous aliases,
custom WAV flags and fallback on missing files. UI tests check unsaved drafts,
language changes, cancellation, failed writes, two-game edits, restoration of
global defaults, independent visibility, precise position/size previews and RTSS
preparation restricted to games with an enabled countdown. Personal settings and
sound paths stay outside statistics snapshots. These changes add no timers or
background playback process. RTSS routing remains mocked; no new real-game
fullscreen compatibility claim is made.

Hungarian/English sound panels, weekend dialogs, game countdown editors, reminder
popups and countdown controls were rendered with isolated profiles and inspected.
The bundled fixture verifies compatible fresh defaults and preservation of sound,
saved WAV path, weekend plan and game overrides alongside existing profile data.
Real-profile upgrade checks allow only default values for the new keys and compare
all existing settings and tables against a stopped-profile database backup.

## 2.18.1 editable defaults and reminder layout — 2026-10-23

All **168 focused personal-reminder, bedtime, core, RTSS, Qt interface and
overlay tests** passed in **48.498 seconds**. Editable defaults retain live time
tokens in both languages, including non-integer daily limits. Untouched defaults
and restored defaults remain automatic after Save; editing one message stores
only that message. Language changes translate untouched defaults while retaining
personal drafts and their selections. Existing long-message scrolling, save
failure, cancellation, timing, history and alert-delivery checks remain green.

Isolated Hungarian/English captures of all four reminder kinds, the message
editor and 25/48 pt countdown controls were rendered and inspected. Popups use
an icon header and a bordered message panel without the redundant caption;
the preview state selector shares the preview button row below opacity.
The installer fixture continues to use temporary profiles before upgrading
the real installation with a database backup and per-table preservation checks.

## 2.18.0 personal messages and countdown colors — 2026-10-23

The full **398-test** regression run passed in **242.247 seconds**. After the
final remaining-minute token corrections, **89 focused core, bedtime, personal
reminder and RTSS tests** passed in 6.250 seconds. Earlier focused overlay and
Qt runs also passed all 30 and 47 cases. Nine new cases cover legacy defaults,
invalid/oversized input, store reopen, unknown/literal braces and HTML-like text,
actual warning/limit/session thresholds and keys, zero remaining time after the
limit, current local game minutes in bedtime text, drafts, cancellation, failed
writes, defaults, translation, long multiline messages and acknowledgement access.

UI previews preserve budgets and alert ledgers and never send Escape or minimize
a window. Draft text stays literal across language changes; message Save retains
other unsaved controls. Pixel checks verify actual desktop colors in both states;
RTSS assertions verify matching ARGB/FNT output. Palette cancellation/reset/save,
unchanged swatch icons on translation, history/exclusion preservation and absence
of personalization in outgoing statistics snapshots are covered. Hungarian/English
message editors, personalized warning/bedtime popups and countdown controls were
rendered with isolated profiles and inspected. RTSS routing/profile tests remain
mocked, so this adds no real-game fullscreen evidence.

The installer fixture checks the original white/red colors and empty messages
on a fresh profile, then preserves custom normal/warning colors and two custom
messages through upgrade alongside existing size, position, history and secrets.
Real-profile comparison permits only the new default keys; all existing settings
and every other table remain subject to the previous preservation/hash checks.

## 2.17.1 static countdown help — 2026-10-23

All **30 overlay** and **47 Qt interface tests** passed. This presentation-only
change removes hover help from the position miniature and coordinate fields;
one wrapped, permanently visible label explains dragging, the display origin,
1 px/Shift-10 px movement and preview/save behavior. Isolated Hungarian/English
renders were inspected at 25/48 pt. The preview fixture also checks that the
miniature and fields have empty tooltips after each language change and that
the translated static explanation remains visible. Existing drag, exact position,
size, persistence, focus and wheel-scrolling regressions remain green.

## 2.17.0 precise countdown and text size — 2026-10-23

All **389 automated tests** passed in **200.511 seconds**, including 30 overlay,
14 RTSS and 47 Qt interface cases. Pixel editors match the actual desktop HUD
position, dragging updates the fields, arrow keys move 1 px and Shift + arrow
moves 10 px. Tests cover negative-origin and portrait monitors, changed display
sizes, clamping, untouched-axis precision, size-dependent bounds and literal
keyboard entry. Interior pixel positions and edge anchors survive resizing.
The new 8–72 pt setting rejects invalid values, defaults to the old 25 pt size
for legacy profiles, survives store reopen and leaves budgets/history intact.

Preview updates position/size without taking focus, crediting play time,
acknowledging alerts or publishing to RTSS. Unsaved edits survive translation;
wheel scrolling leaves coordinates and text size unchanged. Hungarian/English
controls at 25/48 pt and standalone text at 8/25/72 pt were rendered with isolated
profiles and inspected. The miniature uses the same font metrics and placement
as the desktop HUD; font metrics stay cached until size or DPI changes.

RTSS tests verify matching FNT height, scaled interior placement, unchanged edge
anchors, legacy four-field positions and profile-write caching. RTSS routing and
profile I/O use mocks; these changes do not add a real-game fullscreen trial.
The bundled upgrade fixture saves a non-default 48 pt size and verifies it after
upgrade, alongside existing coordinates and profile preferences. Real-profile
comparison allows only the new default 25 pt key, preserving every existing
setting value, credential, history/exclusion row and connection preference.

## 2.16.0 stable language changes and cached UI — 2026-10-23

All **382 automated tests** passed in **228.763 seconds**, including 47 Qt
interface cases and 19 artwork/client cases. New regressions check repeated
language changes without rebuilding the central widget, querying the catalog,
reading shell icons or requesting artwork. Existing pixmap identities, focused
cards, pending artwork tokens, flag icons, filters, date ranges, error states,
unsaved limits/paths/overlay controls and open rename-dialog input survive.
A simulated language-save failure restores both the selection and saved language.
Filtering back to a game uses its cached pixmap before the event loop runs;
source-name searches stay valid across languages. Unchanged launcher results
reuse cards/icons; a moved client updates only its own card and launch target.

Statistics refreshes retain date/legend/table items and selected rows while
updating actual time changes. Language changes format cached percentages and
computer/source labels without querying history, even with an invalid date edit.
Isolated Hungarian/English library, statistics, settings and rename-dialog
renders were inspected. Translated combo boxes resize for longer text; user
names and paths remain literal. These fixtures never launch real games.

The local delivery workflow verifies extracted installer hashes, runs the
bundled install/upgrade/uninstall checks with a temporary profile, then backs
up the real profile and compares every table and installed-file hash before
reopening the updated application.

## 2.15.1 rename any computer — 2026-10-23

All **42 Qt interface tests**, **13 statistics sync tests** and **13 history and
translation tests** passed. The rename dialog lists every known computer and
preselects the current filter. Linked-computer names are local preferences keyed
by hashed connection label and device ID. Tests retain them after incoming name
changes and database reopen, isolate different connections, preserve duplicate
computer identities and colors, and reject unknown targets, failed writes and
saves after the connection changes. Aliases never enter outgoing snapshots or
change remote revision counters, source metadata, local settings or budgets.

The isolated installer upgrade fixture verifies both the own computer name and
a linked computer's local alias. Hungarian/English previews cover the new selector.

## 2.15.0 computer renaming — 2026-10-23

All **41 Qt interface tests**, **11 statistics sync tests** and **13 history and
translation tests** passed. New isolated UI tests cover offline renaming,
whitespace/cancel handling, the 80-character limit, accented/HTML-like names,
failed writes, persistence after database reopen, unchanged settings/device
identity/history/local budgets, retained filters/selection/colors, and name
updates in the chart, dropdown and table. Enabled sync queues the name through
the existing guarded event without signing in or bypassing the ten-minute wait.

Hungarian/English page and rename-dialog previews use an offline fixture.
The installer upgrade fixture also checks that a saved computer name survives.
The language selector's local flag SVGs are rendered in both
languages and included by the existing icons-directory packaging rule; the
final Qt run includes their language-switching state-preservation check.

## 2.14.1 tooltip typography — 2026-10-23

Game and computer rows in daily chart tooltips use regular weight, including
the segment under the pointer. The date and daily total retain their heading.
The existing statistics Qt tests and an isolated rendered tooltip check verify
that colors, durations, shares and day selection remain intact.

## 2.14.0 color-coded statistics — 2026-10-23

All **371 application tests passed in 197.821 seconds** on CPython 3.13.16 /
OpenSSL 3.5.9, including the remembered-launcher changes. After the final legend
layout adjustment, the 39 Qt interface tests and the visual previews were rerun.

Isolated Qt regressions aggregate the same game across computers without
double counting, switch stacked bars between games and computers without a
database read, and verify matching legend/table colors through filtering and
language changes. Actual mouse clicks select a day's breakdown. Tooltip checks
cover daily shares, escaped game/computer names, empty dates and a dense 366-day
period with fractional recorded time. Period totals and local daily budgets
remain unchanged. Hungarian and English previews use synthetic offline history;
the minimum window size is also inspected.

## 2.13.1 remembered launcher clients — 2026-10-23

Launcher regressions cover persistence across database reopen, an empty saved
list, malformed cache fallback, lazy first-page loading, repeated navigation,
language changes and absence of timed rescans. Manual refresh replaces and saves
the list; failed refresh preserves the last successful result. Cached paths are
validated without filesystem or registry discovery and revalidated when opened.
The isolated bundled upgrade check also preserves the remembered launcher list.

## 2.13.0 additional game clients — 2026-10-22

Publisher fixtures cover EA app/Origin, Battle.net, GOG Galaxy/offline installs,
Xbox, Rockstar Games Launcher and Amazon Games without installing those
clients or executing their programs. The **22 publisher integration tests**
cover registry views, custom locations, deduplication, move/uninstall behavior,
read-only SQLite and bounded protobuf indexes, partial writes, protected Store
containers, visible package application selection, launcher/helper exclusions,
structured launch arguments, offline GOG play tasks, launch-only URI rebuilding
and preservation of history, assignments, hidden state and exclusions.

The current machine also provides an installed Xbox application and Solitaire
package for a read-only native discovery check. Missing publisher clients do
not create cards. Windows Shell's native shortcut test allows its existing
30-second bridge timeout plus event debounce; fresh synthetic EXEs can take
longer to resolve than a warm installation. Automated fixture tests precede
the verified local upgrade; GitHub publication waits for the user's request.

## 2.12.1 interface corrections — 2026-10-22

All **343 application tests passed in 179.397 seconds** on CPython 3.13.16 /
OpenSSL 3.5.9. The settings regression sends actual Qt wheel events over numeric,
time, monitor and opacity controls, both focused and unfocused: the page scrolls
while values stay unchanged. Open combo popups, keyboard editing and slider
dragging remain usable. Sync tests cover guarded connection saves, truthful
waiting/busy labels and the timestamp of the last successful exchange. Menu
tests exercise the explicit tracking actions on the selected game; statistics
tests check the displayed start of the actual averaging period.

Position-picker regressions reject drags started outside the drawn monitor and
keep the full timer rectangle inside landscape, portrait, ultrawide and tall
previews, including corner drags and keyboard movement. Hungarian and English
screens were inspected at the minimum window size; the three README screenshots
were regenerated with an isolated offline profile and demonstration usage.

The bundled install/upgrade regression now also seeds and verifies a per-game
tracking exclusion. Its existing checks cover history, hidden games, connection
codes, cached statistics, language, overlay/bedtime preferences, startup entries
and an unchanged runtime DLL held open during upgrade. Installer verification
compares actual self-extractor output with the packaged inputs and checks every
payload-manifest hash before running that isolated regression.

## 2.12.0 event-driven statistics sync — 2026-10-22

All **338 application tests passed in 158.719 seconds** on CPython 3.13.16 /
OpenSSL 3.5.9. All **24 Node endpoint tests passed**. New regressions cover
startup-only idle behavior, foreground gameplay transitions, one-shot event
coalescing, the shared ten-minute guard, restart/code-change persistence and
persisted Retry-After without automatic error retries. Transport tests retain
v1 ciphertext compatibility while sending the v2 event policy and test the
upgrade-required response. Existing linked-code, history, local budget and
exclusion tests remain passing.

All **nine PostgreSQL probes passed** against the hosted Free project's actual
engine, rolling back fixture users, ciphertext and quota writes. The new probe
checks durable device cooldowns, no tuple updates on rejected requests, separate
computer access, daily/monthly group AND owner caps, rotation-safe owner ledgers,
UTC-day reset, missing-copy repair and server-only grants. The other eight
security/account/Auth/storage probes were rerun successfully. Node tests reject
legacy requests before body/SQL work and ensure a device cooldown cannot block
another computer in the same linked group. No request flood was sent.

## Public distribution preparation — 2026-10-21

The 2.11.0 runtime is unchanged from the combined release below. Publication adds
MIT licensing, privacy and development documentation, an English backend guide,
English-named source-install entry points and three English UI screenshots.
Screenshots use an isolated offline profile, real local game artwork and synthetic
history. Native tracking, launch, overlay, sound and minimization actions were
disabled in that screenshot fixture.

Gitleaks 8.30.1 scanned all 36 existing commits and the staged publication changes.
Its only historical match was an intentionally invalid JWT/refresh-token test
fixture; the reviewed exact fingerprint is recorded in `.gitleaksignore`.
No real credential was found. An additional review covered 630 historical text
blobs for private keys, provider secrets and personal path/identity patterns.
Upstream attribution email addresses remain intact. No historical Actions runs,
artifacts or issue content existed at preparation time. This is a targeted
publication audit, not a guarantee that unknown vulnerabilities do not exist.

All 20 isolated source install/upgrade/uninstall checks passed after renaming the
entry points. The documentation-only installer repack preserves every previously
recorded runtime/dependency file hash. Actual self-extractor output is compared
with the packaged inputs, the integrity manifest is verified, and all 41 bundled
install/upgrade/uninstall checks pass, including the ten-check RTSS helper
self-test. The installer contains the matching MIT/privacy notices and screenshots.
Local documentation links and the stable installer checksum are checked before
publication. No application or backend behavior changed, so the full runtime
suite recorded below was not repeated for this documentation delivery.

## 2.11.0 combined release: sync security and capacity

All **335 application tests passed in 160.093 seconds** on CPython 3.13.16 /
OpenSSL 3.5.9, including the integrated bedtime feature and the manual-sync
cooldown, visible/background cadence and server-retry regressions. All 22 Node
endpoint tests passed, including varied-credential/IP throttling, early cooldowns
and verified-owner management limits. SQL tests use bounded fixtures and roll
back all writes; no traffic flood was sent to the public endpoints.

The eight PostgreSQL probes cover account/identity isolation, persistent quotas,
retention, signup and token gates, fair capacity, saturated-counter tuple
stability, the total code registry, metadata and combined OAuth state bounds,
global/fair upload churn budgets and rotation-safe upload counters.
The bundled upgrade regression holds an unchanged runtime DLL open against writes,
reproducing a resident RTSS helper. Setup hashes and retains identical files;
replacement targets reject leaf reparse points as well as parent junctions.
Live GitHub PKCE login, Auth-hook invoker permissions, metadata-free JWT claims,
refresh, unchanged ownership and logout passed using a temporary session; the
installed app's saved primary session was untouched. Source and installed-app
history, codes and exclusions are verified separately during delivery.

The new controls are application/storage safeguards. They do not establish
distributed DDoS resistance, unlimited Free capacity or absence of unknown bugs.
The capacity examples in SECURITY.md are request arithmetic, not load-test
results. Custom Auth-table triggers require revalidation after provider upgrades.

## 2.11.0 integrated bedtime reminder

All 13 bedtime tests passed: default opt-in, input/order validation, custom and
cross-midnight schedules, morning release, once-per-cycle durable reminders,
cached reads, missed-minute/lock/sleep/clock changes, ten-awake-second cadence,
independent browser minimization without keyboard injection, preserved history
and exclusions, scoped one-time task handover, translated Qt controls and popup.
The Hungarian settings card and popup were rendered and visually inspected.
A real self-closing Windows fixture was acquired in the foreground and minimized
through the new native path; its actual iconic state was verified.

The 20 isolated source install/upgrade/uninstall checks passed with the new
modules and migration script. Source checks ran with `PYTHONUTF8=1` so native
PowerShell output retained the accented checkout path.

```powershell
python -B -m unittest discover -s tests -p test_bedtime.py -v
```

## 2.10.0 verified account admission

All **320 application tests passed in 153.871 seconds** on CPython 3.13.16 /
OpenSSL 3.5.9. Native PKCE tests
use isolated loopback Auth fixtures and verify S256 exchange, random callback
paths, Host/Origin rejection, cancellation, sanitized provider/network failures,
redirect refusal, token whitelisting and DPAPI session/pending-code recovery.
Qt tests cover login-required creation, code-only linking, masked codes, declined
rotation, refreshed-token persistence after a deleted dialog and retention of
settings changed during a background request.

All 18 Node endpoint tests passed. The real PostgreSQL `service_role` passed
`account.sql` and `hardening.sql` transaction/rollback probes: verified provider
and live session ownership, closed/capacity/day gates, rotation/revocation,
owner quotas, bans, grants and exact storage counters. `signup.sql` checks hook
logic/column grants transactionally. Managed postgres cannot SET ROLE
supabase_auth_admin; a separate real Auth signup returned the configured hook's
403, created no Auth user and consumed no slot.

Live GitHub PKCE login succeeded with only profile/email scope, the unchanged
existing group was claimed by its verified owner, refresh and DPAPI persistence
passed, and a second temporary session was logged out then denied management.
The saved app session remained valid. The old 2.9.0 client continued encrypted
exchange with both original devices. No synthetic Auth user remains. Registration
is enabled within the ten-group/five-signup-daily/fifty-signup-total ceiling.
Email/password and anonymous providers are disabled; GitHub requires email.

Security advisors report four informational RLS-without-policy findings for
intentionally service-only tables and a password-leak-protection warning. The
latter is a paid feature on an unused/disabled email-password login path, not
GitHub password handling. See [provider guidance](https://supabase.com/docs/guides/auth/password-security#password-strength-and-leaked-password-protection).
The service is still Free and private distribution is unchanged. Tests do not
establish DDoS resistance, code signing, operator MFA or absence of unknown bugs.

The 20 source-install/upgrade/uninstall checks passed with the account modules.
The signed-in Hungarian dialog was inspected with an isolated profile. The
actual self-extracting 2.10.0 installer passed all 37 bundled install/upgrade/
uninstall checks and the RTSS helper's 10 native shared-memory checks. The
frozen archive includes Auth/account/DPAPI modules. A final documentation-only
repack is checked against the tested runtime hashes and extracted payload.


## 2.9.0 security hardening

The full **311-test** application suite passed in **143.766 seconds** on the
final CPython **3.13.16 / OpenSSL 3.5.9** runtime. Credential, cloud, snapshot and
Qt regressions cover snapshot-only legacy migration, mixed cache revisions and
unadmitted codes. Tests use temporary databases and HTTP
fixtures: DPAPI roundtrip/tamper rejection, unchanged encrypted saves, another
Windows user's credential failure, active database/WAL plaintext removal,
lossless cache/history/revision migration, `Retry-After`, backoff and recovery.

All 12 Node handler tests passed: strict schema/ciphertext, size/deadline limits,
cancelled rejected uploads, admission before allocation, credential/group
isolation, trusted-last proxy hashing, bounded cache/concurrency/retry hints and
generic errors. `sync_backend/tests/hardening.sql` passed against the actual
PostgreSQL project, rolling back admission/isolation/replay/quota/kill-switch/
pagination/retention/accounting fixtures. The hourly retention job is active.

Live HTTPS checks passed for two synthetic encrypted profiles, existing user
connectivity, unknown group rejection, no-store responses, malformed credential,
schema, ciphertext and content type. Oversized HTTP probes stalled at the
provider ingress and hit the probe's network timeout; an HTTP 413 response was
not established live. Oversize rejection/cancellation is verified locally and
no probe allocated unexpected database rows. All synthetic groups/devices were
removed; the original group, two devices, 872 ciphertext bytes and exact storage
counters remained. No load/flood test was performed against the Free project.

Supabase security advisors reported no errors/warnings; four informational
RLS-without-policy notices describe intentionally service-only tables. The new
retention index has an informational unused-index notice on this tiny database.
See [the advisor explanation](https://supabase.com/docs/guides/database/database-linter?lint=0008_rls_enabled_no_policy).
The pinned Python dependency audit found no known vulnerabilities; SHA-256
locked Windows wheels were downloaded and verified before building. This does
not establish absence of unknown vulnerabilities, publisher signing, operator
MFA, public onboarding or DDoS resistance. See [launch status](SECURITY.md).

The Python distribution archive was checked against the official release
manifest SHA-256 before extraction. The build rejects an older Python/OpenSSL
baseline. Source installation has 20 passing checks on the new runtime. The
standalone smoke has 37 checks, including legacy credential/cache migration in
the actual frozen GUI, with synchronization disabled on its isolated fixture.

```powershell
python -B -m unittest discover -s tests -v
powershell -NoProfile -ExecutionPolicy Bypass -File tests\install_smoke.ps1 -ReportPath test-reports\source-install.json
python -B -m unittest discover -s tests -p test_qt_ui.py -v
python -B tests/overlay_smoke.py test-reports/overlay
```

Tests cover metadata/multiple libraries, watcher races, foreground/background time, sleep/lock/clock changes, midnight, persistence, ID migration, shared budgets, alerts, native tray behavior and Hub foreign-file preservation. Windows tests use actual temporary directory notifications, process queries and mutexes.

Version 1.6 adds integrated Play preparation for Steam/Epic/Ubisoft/Riot/Minecraft and standalone games, original shortcut arguments, canonical launch-only URIs, changed-link rejection, explicit EXE persistence and transactional ID migration, stale-choice cleanup and background-worker shutdown. Real UI smoke covers search/source filters, duplicate-click suppression, queued launch execution, uninterrupted tracker identity/time, language switching and returning from Statistics to the Hub inside the same window. Game execution is mocked. A real mutex/subprocess check verifies `--hub` requests the Hub page in the existing profile instead of starting another monitor.

Version 1.4 adds hidden-row persistence/migration and independent history/tracking checks, per-game exclusions in fresh/legacy profiles, validated Steam IDs, launcher fallback, exact-root MSI selection, registry command rejection, portable-file preservation and mocked interactive uninstall execution.

Version 1.5 adds English/Hungarian language persistence and placeholder parity, translated reminders/removal guidance, strict inclusive statistics date ranges, per-game/day totals, hidden/removed/orphan history and flush/reopen accounting. Average tests cover installation-day migration/persistence, idle days since installation, custom ranges and exclusion of pre-installation/future days. GUI checks cover immediate language switching, the daily breakdown, the installation-based average, translated date errors and preservation of the selected period across language changes. The bundled upgrade checks language/installation-date preservation and retention of the Gaming Hub icon after monitor removal.

The retained legacy GUI smoke creates real Tk windows with synthetic fixtures. Inspect dark widgets, settings, hidden/minimized-root notifications, hide → Show hidden → restore, and removal guide Cancel/Close behavior. The legacy source smoke checks install/upgrade/history/startup/background-single-instance/uninstall behavior.

`tests/bundled_install_smoke.ps1` tests the standalone payload using isolated paths and uniquely named startup/Installed apps registrations, checking fresh install, upgrade, runtime diagnosis, uninstall and preservation of history/foreign files. Check real Setup extraction/launch before release, too.

The 1.6 bundled test redirects desktop shortcut creation into its own temporary Desktop fixture, exercises the old separate monitor/Hub-folder shortcut migration and checks one shared app icon and owned-shortcut removal during uninstall. It does not create test shortcuts on the user's actual desktop.

## 2.8.0 automatic RTSS for tracked games

The full 301-test suite passed in 147.148 seconds. After the final startup throttle/status refinements, all 42 RTSS, automatic-routing and overlay regressions passed in 10.086 seconds. Seven new Qt cases exercise automatic routing for Steam, Epic, Ubisoft, Minecraft, Riot, manual and custom-root games without a selected EXE, reuse of existing artwork candidates, tracking/exclusion/foreground/lock guards, missing/unhealthy renderer fallback, preview isolation and saved global mode selection. Worker tests cover cached idle preparation, helper/client rejection, no idle bridge process, one server start per throttle interval including failures, unchanged profile bytes/mtime, SDK handle cleanup, child-only inherited privileges and current renderer receipts. The bundled upgrade fixture now also preserves an explicitly disabled automatic mode and the legacy EXE list.

The installed RTSS executable's elevation manifest was inspected. Its existing SDK mapping became available after a hidden launch using the monitor's current user privileges. No game was launched or injected into for that check. Tests use temporary profiles and mocked RTSS discovery/renderers; after correcting an initially escaped synthetic `fixture.exe` profile, that file was removed and a before/after comparison confirmed the real RTSS profile directory and global settings stayed unchanged throughout the complete corrected test run. This validates routing and component startup; actual rendering in every game, API, elevated process or anti-cheat environment is not established. Incompatible renderers keep desktop/popup fallback.

## 2.7.5 sidebar cleanup

All 35 existing Qt interface and resource regressions passed in 18.088 seconds. The redundant sidebar Hide to tray button was removed. Native integration checks still exercise the main-window close action hiding the Hub, reopening from the tray, continued hidden time accounting and explicit shutdown signaling. Both user guides describe the top-right X as the way to hide the window; the production close handler is unchanged.

## 2.7.4 lower idle resource usage

The full 291-test suite passed in 123.388 seconds. After the final transient tray-update retry guard, all 13 resource/tray regressions passed in 5.423 seconds. Coverage includes foreground accounting while hidden, deferred library queries, fresh totals/statistics on show and restore, adaptive result polling with hidden synchronization, launcher refresh visibility, countdown timer activation/idle shutdown, explicit shutdown signaling and retrying failed native tooltip updates. The RTSS worker regression verifies one clear on hide, no repeated idle IPC, fresh receipts after resume and prompt shutdown. Existing alert, restriction, artwork, cloud and legacy-controller regressions also passed. Game execution/input uses isolated fixtures and mocks.

An eight-second controlled idle trial used the same three-game temporary profile, synthetic foreground samples and native Qt event loop on each version, with synchronization disabled. Routine artwork queue polls fell from 73 to 8, overlay update calls from 47 to 8, library renders from 8 to 0 and SQLite SELECTs from 24 to 8. The remaining overlay calls come from the unchanged one-second tracker; its separate fast timer is stopped. This short scheduling check establishes reduced background work in that scenario; runtime CPU and memory depend on the catalog, renderer, display and activity.

## 2.7.3 uniform large artwork and image launching

All 54 focused tests passed: 27 Qt integration tests in 11.929 seconds, 14 artwork/client tests in 3.976 seconds and 13 restriction tests in 5.830 seconds. Regressions exercise the full image as a launch button, selection-only footer clicks, double-click suppression, disabled launch targets, footer menu targeting and unchanged busy/restriction guards. Pixel checks verify equal visible size for 32- and 256-pixel icons, large square cover crops without stretching, and readable native icons after asynchronous delivery. The bounded Minecraft fixture reads both the real square pack icon and title logo without extracting any archive entry; small image decoding retains the source resolution.

Hungarian and English native library captures were inspected at 1380×920 and 1000×700 with a temporary profile containing the existing local catalog and artwork. Discovery/Hub workers were inert, tracker/overlay timers were stopped and cloud synchronization was disabled in the fixture. No real game or launcher was started, no connection code was copied into the preview and the original profile was not changed.

## 2.7.2 computer origins and stable game cards

All 58 focused tests passed: 25 Qt integration tests in 10.620 seconds and 33 statistics/cloud/translation tests in 7.506 seconds. New regressions feed actual background discovery result queues repeatedly and check that card instances, artwork, selection, keyboard focus, scroll position and grid layout remain stable. Changed metadata updates the existing card, old artwork remains visible during replacement work, new artwork is delivered to that same card, and hiding/sorting still works.

Statistics regressions retain each computer's identity and name for matching games, check period/day totals, local and remote filters, name changes, duplicate computer-name disambiguation and group isolation, and verify local budgets remain unchanged. Hungarian and English native statistics captures at 1000×700 were inspected with synthetic profiles, both for a whole period and a selected day. No real game was started and no live cloud data was changed by these tests. Synchronization payloads, encryption and the backend are unchanged.

## 2.7.1 connection-code privacy

All 54 focused tests passed: 22 Qt integration tests in 9.260 seconds and 32 statistics/cloud/translation tests in 7.230 seconds. New regressions check that existing codes open masked, copying does not reveal the code, showing and hiding are explicit, reopening starts masked, leaving or hiding the window remasks a revealed code, and generating a replacement keeps it hidden. Cancel/reopen does not change the saved connection code.

Hungarian and English native Qt captures were inspected with a synthetic code in hidden and revealed states. The code field and all three buttons fit in the linking dialog. No real connection secret or clipboard contents were used in these tests. On 2026-10-20, the user separately confirmed that linking their two computers succeeded; the privacy update preserves that existing connection.

## 2.7 code-only internet statistics

The 2.7.0 self-extracting Setup was extracted without installing, and its three contained package files matched the built payload hashes. All 35 bundled fresh-install/upgrade/uninstall smoke checks passed, including the real frozen Qt window, single-instance reopening, history/hidden-state preservation, user preferences, backups, owned-file cleanup and foreign-file retention. The separate RTSS native self-test passed ten checks. The installer includes cryptography and its pinned dependencies and upstream license texts.

Hungarian and English linking dialogs and the statistics page were rendered with native Qt fonts and inspected at the minimum supported main-window size. A transactionally rolled-back PostgreSQL probe also verified 64-bit revision precision, known-version download suppression, the 20-computer cap, the global storage cap and request-rate enforcement without retaining test writes.

275 automated tests passed in 106.945 seconds. Five additional Node tests cover the deployed Edge Function request boundary, derived group isolation, exact 64-bit revisions, malformed/oversized requests, configuration/rate/quota errors and redaction of provider failures. Native Qt regressions verify the code-only dialog, connect/disconnect, rejection of short legacy codes, opt-in upgrade migration and unchanged local budgets.

On 2026-10-20, the actual Free-plan Supabase project `jtvdbqwmejrckjejjrdl` was migrated and `statistics-sync` deployed. A live HTTPS probe with three synthetic profiles verified same-code convergence, separate-code isolation, no re-export/double-counting, stale-revision rejection, cache persistence, and rejection of weak credentials. Real Postgres role queries verified RLS on all three tables and no client table/RPC grants; both a direct table request and RPC call with the project's publishable key returned HTTP 401. Performance advisors found no findings. The security advisor reports three informational [RLS enabled without policies](https://supabase.com/docs/guides/database/database-linter?lint=0008_rls_enabled_no_policy) entries: this is the intended deny-by-default server-only design, with the RPC executable only by `service_role`.

These are separate profiles on one physical Windows computer using the real internet backend. A second physical computer still needs the same code entered by its user. Free quotas and provider inactivity pausing remain real service limits. Live synthetic records are scoped by random group hashes and removed after verification; actual user records are not used by the probes.

### Earlier 2.6 evidence

263 automated tests passed in 99.898 seconds. After the native UI review, two further regressions were added for cancelling a background sync group and closing an already-hidden linking dialog; all 29 targeted statistics/Qt tests passed in 8.607 seconds. Isolated profiles verify two-way convergence, repeated/out-of-order snapshots, separate users sharing a parent folder, per-computer filters, unchanged local budgets, title-based manual-game matching without paths, discovery ID migration, malformed-file cache retention, offline retries, settings validation and language switching. Hungarian/English statistics at 1000×700 and the linking dialog were rendered with native Qt fonts and inspected.

No real cloud folder was selected and no game execution was used for these tests. Actual provider delivery between two physical computers remains to be checked after selecting the same private shared folder and connection code on both machines. SQLite databases remain local; only explicit opt-in statistics snapshots are exchanged.

## Fullscreen evidence

On 2026-10-18, Minecraft Java fullscreen on Windows 11 was tested with a hidden main window and isolated 20/30-second warning/limit. Alerts appeared at 20.228 and 30.392 seconds, visible/topmost and foreground after guarded Escape. The user confirmed both appeared over Minecraft. Production thresholds/history were separate.

This verifies that setup, not every exclusive fullscreen engine, display layout, privilege level or anti-cheat environment. Borderless mode may help. Do not claim universal overlays or enforced game termination.

## Before sharing

- Run relevant tests; record actual results rather than reusing an old count.
- Check fresh installation and upgrade with history, hidden rows and per-game exclusions.
- Check the frozen runtime without Python on PATH, including Qt platform/image plugins, icon and PowerShell bridge resources.
- Check startup entries, data location, uninstall and foreign-file preservation.
- Check real fullscreen gameplay using a temporary short limit; restore settings afterwards.
- Verify intended repository visibility and absence of data/logs/installed manifests from archives.

The second physical PC, ARM64 and other games' fullscreen modes still require user testing. Preview installers are unsigned.

## 2.1 countdown validation

212 automated tests passed in 73.942 seconds. The 18 overlay tests cover opt-in legacy defaults, independent warning/expiry policies, actual tracker threshold crossing without Escape/popup/sound, retained delayed expiry popups, renderer-error fallback, shared-budget display interpolation without duplicate usage writes, hiding on process changes/other apps/exclusion/lock, hidden games/Hub, native no-focus/input flags, preview isolation, persisted placement/opacity/monitor choices, keyboard/drag placement and disconnected/negative-coordinate/small-screen fallback.

The separate `overlay_smoke.py` opt-in test passed seven checks with a real synthetic WinForms process: the visible translucent renderer retained the existing foreground, and native WindowFromPoint hit-testing through its center returned the other process's window. Normal/red timer and Hungarian settings captures were inspected. It does not force user focus or inject input. This verifies native window behavior, not real gameplay or exclusive fullscreen. The new overlay still needs a real Minecraft fullscreen/borderless trial and second-PC testing. The installer upgrade fixture also checks all overlay preferences survive.

## 2.2 voluntary play restriction

223 automated tests passed in 80.974 seconds. Eleven restriction regressions cover opt-in defaults/numeric validation, actual tracker threshold crossing, the 200 ms delay, retry throttling without repeated Escape, cancellation after focus/identity/lock/exclusion/setting changes, midnight reset, hidden games/new process identities, failed Escape/minimization, both launch boundaries, independent saved thresholds, the accessible banner/buttons and reminder conflict suppression. Native guards verify exact executable path, process creation identity and unchanged interactive foreground before requesting minimization. No real game execution or input is used by those tests.

The native smoke now passes nine checks, including actual ShowWindowAsync minimization of its separate synthetic WinForms process while that process remains alive. A fixture foreground handle is explicitly supplied for that minimization test, avoiding forced user focus; actual foreground rejection is covered separately. Hungarian settings/banner captures were inspected. This does not establish fullscreen, elevated-game, online-pause or anti-cheat compatibility. The bundled upgrade fixture checks the restriction remains disabled by default and that enabled/custom overlay and restriction settings survive upgrades. Use synthetic windows and mocked input for short-limit tests; never enable a short restriction in a fixture that discovers the user's real games.

## 2.3 launcher clients and local artwork

236 automated tests passed in 86.734 seconds. Thirteen new regressions cover client deduplication, rejection of game-specific shortcut arguments, executable-only opening and missing-client handling, background client discovery/fallback, a translated launcher page available under play restriction, artwork ranking, exact-product hashed Steam caches and standalone app IDs, bootstrapper rejection, corrupt/oversized image fallback, bounded depth/drive/reparse handling, one fixed Minecraft image entry without extraction, refresh/retired-result handling and work off the GUI thread. All client/game launch boundaries use mocks in tests.

A copied-profile preview discovered Steam, Epic, Riot, Ubisoft and Minecraft Launcher without opening any client. Its local artwork pass found an image or game icon for each of the 19 installed catalog entries. This includes the hidden redistributable/catalog entries, so it is not a claim of 19 visible game covers. Hungarian library/client and English client captures were inspected. The copy's tracker and overlay timers were stopped before processing events, and it used inert discovery/Hub fixtures; no test action affected real gameplay or shortcuts. Actual client sign-in/update behavior remains controlled by the publishers. Artwork may be unavailable in proprietary/encrypted packs and is not downloaded or fabricated.

## 2.3.1 asynchronous icon sizing correction

The user-reported tiny VALORANT icon came from the asynchronous shell-icon fallback replacing a normalized icon with an uncropped native bitmap. The actual shell bitmap was 256×256 at DPR 256/96, with the visible mark occupying only 43×43 pixels. The shared normalizer now crops transparent bounds and resets DPR for initial icons, asynchronous results and launcher cards. A regression exercises the actual result-queue path with that bitmap geometry, checks the cropped size/DPR and measures a readable card mark instead of the former tiny dot. A fresh copied-profile VALORANT card capture was inspected; no real game was started.

## 2.5 optional RTSS renderer

All 249 automated tests passed in 92.656 seconds. Ten added regressions cover per-executable opt-in, white/red ARGB text, native signed edge anchors, preservation of global/performance settings and saved position, current/stale/changed-identity receipts, absent RTSS, desktop fullscreen fallback, preview isolation and Alt-Tab cleanup. The helper's isolated native shared-memory self-test checks ten conditions: missing hook, foreign-slot preservation, reserved slot zero, renderer acknowledgement, actual render-resolution reporting, own-slot release, busy-lock skipping, foreign-lock preservation, malformed array bounds with lock release, and a dead mapping. A fresh random mapping keeps these tests independent of real games. The clock-jump restriction fixture starts at noon so running at 23:xx does not cross into the next day.

RTSS 7.3.7 was installed separately on the development PC from the official Guru3D mirror specified by Microsoft's WinGet manifest. The archive SHA-256 matched the manifest and the installer Authenticode signature was valid. SDK queries confirmed Global detection 0 and Stardew Valley detection 1. The bridge opened the real server mapping, published into its own slot and released it. The game's OpenGL hook then acknowledged OSD frames at 1920 × 1080 while Windows reported exclusive fullscreen.

The user confirmed the timer was visible in Stardew Valley exclusive fullscreen. Its initial text-coordinate placement was offset. The final renderer uses RTSS native per-game position properties, signed edge anchors and full-framebuffer coordinates instead of absolute hypertext layers. The user then confirmed the saved top-right position was correct. The title/menu screen was tested; gameplay beyond the title screen, other games and the second physical PC still need verification. No game display mode was changed. Window captures did not reliably include the RTSS text, so screenshots alone are not treated as visibility evidence. The repository was private during that validation.

Hungarian/English RTSS settings captures used a copied SQLite profile, inert discovery/Hub fixtures and stopped tracker/overlay timers. Source-install and bundled-install fixtures include the compiled helper's native self-test and preservation of selected RTSS executables across upgrades. The source installer passed 20 checks and the bundled installer passed 35 checks. Each release reruns its bundled fixture against the final payload before deployment.

The bridge is built automatically from its C# source using the Windows .NET Framework 4 compiler. Run `gametime/rtss_bridge.exe --self-test` for the native fixture. Setup includes the compiled helper, with no RTSS product/SDK binaries. Source archives compile the helper during installation. No universal anti-cheat/elevated-game compatibility is claimed.

## 2.4.1 save/quit grace

All 239 automated tests passed in 88.617 seconds, including 13 restriction regressions. The threshold-crossing case verifies no Escape or minimization at 9.999 seconds, first action at ten seconds, the retained 200 ms Escape/minimize separation, and a fresh ten-second grace before a retry without repeated Escape. Other cases cover returning after focus/identity/lock changes, a stalled monitor, sleep, clock jumps, disabling the restriction, failed minimization, hidden games, new process identities and launch blocking. Time is advanced through synthetic samples; all game-input and execution boundaries remain mocked. No real game was started, minimized or closed by these tests.

## 2.4 minimal interface and text-only countdown

All 58 focused Qt, local-artwork/client, overlay and restriction tests passed in 27.900 seconds after the final card alignment and text-opacity changes. Existing persistence checks now include 100% text opacity; invalid values above 100% remain rejected. The overlay still changes color at the configured shared-budget warning threshold, preserves independent expiry popups, and uses the same input/focus guards.

The native overlay smoke passed all nine checks with its separate synthetic WinForms process. An isolated renderer check measured maximum text alpha 255 at 100% and 64 at 25%, with transparent corners and no panel pixels; white and red states were captured and inspected. Hungarian library/statistics/settings and English client/library captures were inspected, including the settled 1000×700 layout and Play aligned beside each game name. The profile preview used a database copy with inert discovery/Hub fixtures and stopped tracker/overlay timers. No real game or launcher was started, and these checks do not add real-game fullscreen evidence.

## 1.4.0 validation on 2026-10-18

150 automated tests passed in 58.746 seconds; 9 GUI checks, 18 legacy source-installer checks, and 14 bundled-runtime install/upgrade/uninstall checks passed. The Hub suite was rerun after its final directory-inventory change: 25 tests passed. All game-removal executions were mocked; no real games were uninstalled.

The standalone installer also preserves unrelated Windows startup values across fresh install, upgrade and uninstall. Final bootstrap was checked with paths containing spaces; the actual icon-branded Setup was installed on the development PC with its existing data.

## 1.5.0 validation on 2026-10-18

163 automated tests passed in 62.232 seconds after the installation-based average change. All 15 GUI smoke checks, 18 legacy source-installer checks and 18 bundled-runtime install/upgrade/uninstall checks passed. The bundled checks verify that the retained Hub icon matches the application icon byte for byte, and that Hungarian selection and the original installation day survive an upgrade. GUI screenshots were inspected in Hungarian and English. All game-removal execution tests used mocks.

The first bundled upgrade attempt was interrupted by an Explorer-launched test instance. The fixture was stopped and uninstalled, and the complete check passed with desktop shortcut creation disabled for that isolated test. Normal installation still creates the requested desktop shortcuts.

## 1.6.0 validation on 2026-10-18

179 automated tests passed in 61.245 seconds. All 24 GUI checks and 23 bundled install/upgrade/uninstall checks passed. Hungarian and English Hub screenshots were inspected. The packaged archive includes the new launch module. Read-only launch planning also resolved all 19 installed catalog entries on the development PC, without starting those games. Actual game execution in launch tests was mocked; launcher sign-in, updates and each game's own startup behavior remain publisher-controlled.

The desktop migration test used a temporary desktop directory. It checked a fresh shared app icon, conversion of the old Hub-folder link, removal of the old owned duplicate monitor icon, preservation of an unrelated file and removal of the integrated app shortcut during uninstall. History, hidden rows, language, installation day, unrelated startup entries and companion icon data survived the upgrade/uninstall checks.

## 2.0 Qt interface validation

The shared-controller refactor passed the existing 179 regression tests. Fourteen Qt integration tests cover card search/source/sort/keyboard selection, hide/restore versus exclusion, language/state preservation, settings validation, installation-based averages/day drilldown, real posted native tray activation, close-to-tray/Exit, existing-window Hub requests, queued launch preparation with mocked execution, removal-guide cancellation, independent topmost alerts with hidden/minimized main windows, guarded Escape/delayed delivery/presentation retry responsive 1000×700 layouts, corrupt optional-artwork recovery and pixel-level aspect-ratio checks for wide/portrait artwork. Synthetic tests never launch or uninstall real games.

Hungarian/English library, statistics and settings widget captures were inspected, including a copied local catalog and existing local artwork. The original profile was not used as a UI fixture. Real Minecraft fullscreen validation above belongs to the earlier Tk version; the Qt preview still needs a repeat gameplay trial and second-PC testing.

The final Qt suite passed all 14 cases (5.476 seconds); the existing 179-case regression suite passed after the controller refactor, and the combined 191-case run before the added image geometry case passed in 67.085 seconds. All 18 source-installation checks passed. The original 23 bundled install/upgrade/uninstall checks covered the CLI/runtime and were extended after testing the actual Qt window. The frozen archive includes Qt/controller modules and does not contain the legacy Tk UI or tkinter.

The first full Qt package exposed two issues that CLI-only installation checks could not detect: an unrelated ICU DLL collected from the build host PATH, and Windows STARTUPINFO hiding the first Qt window. Builds now isolate PATH and reject an app-local ICU runtime; Qt uses Windows 11’s system ICU. Opening the Hub explicitly restores its native window, including hidden startup launches. The standalone GUI was verified to open visibly from a background resident and reuse that process.

Bundled integration now opens the actual frozen Qt interface after a hidden/background launch, requests the existing Hub and checks graceful shutdown. Upgrade cases retire and back up only unchanged obsolete owned files, preserve edited files and reject obsolete paths escaping the application directory. This prevents old runtime DLLs from shadowing a new runtime after an upgrade.

Final packaging validation passed all 30 bundled checks, including the visible native Qt window from a hidden/background launch, single-instance Hub request, graceful stop, obsolete owned-file retirement, edited-file preservation and rejection of an escaping obsolete path. A fresh standalone GUI probe also confirmed that no app-local ICU is present. The final source-installer run passed all 18 checks.

## 2.0.1 icon scaling

All 15 Qt integration cases passed in 5.560 seconds. The added case reproduces a native Windows shell pixmap with DPR 256/96 and verifies that the icon still occupies the intended 80 logical pixels. Shell-image DPR is normalized before scaling, preserving proportions and preventing tiny icons on scaled Windows displays. The 2.0.0 packaging/startup and 30-case installer validation above remain applicable; this patch changes icon sizing only.
# Secret exposure regression checks

`packaging/build.ps1` now audits current source and the final Windows installer
before reporting a successful package. It downloads the pinned Gitleaks ZIP
once into the ignored build directory, verifies its SHA-256 before extraction,
and re-extracts the executable from those verified bytes on every use.
`-FreezeOnly` audits the frozen directory too. Archive or scanner errors fail
the build; the audit never runs an installer or bundled application.

```powershell
& build/venv-security/Scripts/python.exe -B -m unittest discover -s tests -p test_payload_security.py -v
```

The regression fixtures cover a secret introduced as a compiled constant in a
compressed PyInstaller PYZ module, binary/UTF-16 credentials, administrative JWTs,
nested `.env` and SQLite profiles, archive traversal, invalid frozen archives,
public publishable keys, and redacted findings. Use a build environment with
PyInstaller installed. Audits are detection evidence, not a proof that no future
secret or vulnerability can exist.

## Android 0.7.8 local notification fix (2026-12-03)

- Desktop-only rules no longer produce synthetic daily expiry notices on Android. Queued expiry is discarded if the relevant daily limit was removed, no longer applies to this phone, or belongs to a previous rule day. Explicit usage reminders and a real zero-duration Android cap still work.
- `./check.ps1 -Platform android` passed: 143 tests, Android lint, and Windows/Android interoperability. The local APK built with `android/build.ps1` passed signature and published-certificate matching checks. The previous local APK was backed up.
- Real-phone upgrade and live notification behavior have not been verified. ADB initially listed no authorized device. Brave Android domain accounting is not part of this fix.

## Android 0.7.9 local Brave website budgets (2026-12-03)

- Added a separate, optional Brave address-bar service and a local domain ledger for explicitly configured linked website budgets. Only aggregate usage for those budgets goes to connected peers; the local website breakdown and app covering's separate permissions remain distinct.
- ./check.ps1 -Platform android passed: 151 Android tests, Android lint, and Windows/Android interoperability. 11 focused Windows device-sharing and phone-budget tests passed. Regressions cover the v7 profile upgrade, disabled permission, unconfigured sites, covered time, clock and renewal boundaries, combined shared accounting, and duplicate prevention.
- android/build.ps1 built the local signed KeepImproving-Android-0.7.9.apk. APK signature, prior signer compatibility, and the distribution SHA-256 were verified. Not published.
- No unique authorized physical Android device was available; no on-device upgrade or Brave check.
- Follow-up: The Realme 6s authorized ADB. In-place APK upgrade succeeded, package version 0.7.9 was verified and MainActivity launched. Brave accessibility opt-in was off; live website measurement remains unverified.

## Android 0.7.10 zero-minute block notifications (2026-12-03)

- The linked Blocked Sites rule has a zero-second allowance. Android now keeps zero-minute restrictions but suppresses generated expiry notices and the countdown card for those rules. Pending zero-minute notices are discarded; positive daily expiry and explicitly configured actions are unchanged.
- android/build.ps1 passed all 152 Android tests, lint, and Windows/Android interoperability. Regression coverage includes zero-minute enforcement without an expiry notice across day renewal, and suppression of stale queued zero-minute notices alongside delivery for a positive cap.
- The local APK passed signature, existing certificate and distribution hash checks. In-place installation on the Realme 6s succeeded; version 0.7.10 and retained Brave opt-in were confirmed. Nothing was published.
- The phone remained behind its lock screen, so no live foreground website or shared-allowance timing trial was completed.

## Android 0.7.11 mobile Brave subdomains (2026-12-03)

- Physical Realme 6s reproduced the missed budget in 0.7.10: Brave showed m.soundcloud.com, while the shared rule lists soundcloud.com. The app now uses the same dot-delimited descendant matching as Windows and retains only the most specific applicable configured domain, not the observed subdomain or full URL.
- android/build.ps1 passed all 152 Android tests, lint and interop. Updated tests exercise mobile redirects, unrelated domains with superficially similar names, and storage of only the configured identity in the local ledger.
- The signed, SHA-256-checked 0.7.11 package was installed in place, preserving the app and Brave permission. On the real phone, foreground SoundCloud showed the active SoundCloud budget chronometer; the unrelated example.com control did not show a budget counter. The Windows-side import had not confirmed a SoundCloud increment as of this check, so live cross-device receipt remains unverified. Nothing was published.

## Android 0.7.13 notification shade budget card (2026-12-03)

- Reproduced on the Realme 6s with Android 0.7.11: opening the system notification shade removed the SoundCloud card. 0.7.12 preserved it but the live countdown did not resume on shade close. 0.7.13 retains the active budget card with a paused numeric value and recognizes the return to Brave despite a stale System UI foreground event. This retention applies to the card only and does not change allowance or enforcement settings.
- android/build.ps1 passed all 154 Android tests, lint, and Windows/Android interoperability. The added regressions verify paused numeric text, resume, removal outside the budget, and reconciliation of the system panel with the fresh Brave window. APK signature, prior signer and SHA-256 verified.
- Installed 0.7.13 in place on the Realme; existing Brave permission retained. The real Android notification manager reported the SoundCloud card running before the shade opened, the same card present with its chronometer stopped while the shade had focus, the card running again after returning to Brave, and no SoundCloud card on unrelated example.com. The numeric text is covered by the automated assertion; a separate visual inspection was not done because the phone locked. No public release.

## Android 0.7.14 easier daily navigation (2026-12-03)

- Added persistent Today, Budgets, Focus and Tasks tabs, a Today summary of applicable positive time budgets, budget shortcuts, name search, and clearer per-card time and on/off/block states. The notification selects the corresponding budget. Sync remains in Settings, with a shortcut and status on Today; Brave setup is easier to find. No measurement, limits, notification settings or syncing rules were changed.
- All 155 Android tests, lint, interop, APK signature and matching certificate checks passed. The UI regression exercises Hungarian and English, 320dp/393dp layouts, Today shortcuts and ordering, block/no-limit separation, accented search, the connection shortcut, the bottom navigation and the budget notification destination. Both fixture renders were inspected.
- The SHA-256-verified 0.7.14 APK was installed in place on the Realme 6s. The Brave accessibility opt-in remained enabled. Verified the Today heading, all four tabs, and opening the Budget search dialog from the real device. Returned to Today without saving or changing a budget. No public release.

## Android 0.7.15 optional Brave daily website totals (2026-12-03)

- Added a default-off switch in the Brave settings card, tied to the current connection group. Only the exact configured website identity and daily total enter the existing encrypted activity payload. Local per-site sessions, full addresses and visit timestamps stay out of the payload.
- Android tests, lint and interop passed. The cross-runtime fixture shows the opt-in total in the existing desktop Websites view, separately from application time, and verifies that the next opt-out snapshot replaces imported totals without deleting local history or echoing remote rows.
- The SHA-256 and signing-certificate verified APK was installed in place on the Realme. Brave permission remained enabled, but the phone was locked and the new sharing switch was not turned on. No new personal website statistics were sent during testing. The desktop database already contained December 3 app usage for the phone before this change. Nothing was published.

## Windows 2.50.9 Android time in Everything and task history placement (2026-12-03)

- Reproduced that incoming phone application rows existed in the desktop profile, but the live Statistics data model applied Windows executable validation to Android package identifiers and filtered them out. Game history uses a separate reader and was unaffected. The fix keeps valid Android identities in the existing application and Everything views; no extra filter or phone button.
- In Everything, Android Brave website totals replace part of the Brave application time, not add to it. Tested with phone application/browser/site fixtures and a read-only check of the actual profile (4,220 seconds in Everything, including 119 seconds attributed to configured sites). The chart also shows per-device totals directly.
- Moved completed tasks and commitments from Statistics to the Tasks page; the existing history and date controls are preserved.
- 93 focused Windows tests and 111 browser tests passed. The final package passed secret and Defender scans, hash verification and all 105 disposable-profile bundled installer checks. Installed Windows 2.50.9 on the development PC in place, verified the retained profile and that the resident restarted. No public release.

## Android 0.7.16 screen-off and keyguard usage accounting (2026-12-03)

- The previous UsageLedger failed both reproductions: a late activity resume while the screen was off, and a resume before keyguard was dismissed. Android's event log on the Realme independently showed that a resume can precede its keyguard-hidden event.
- Persist display and keyguard state with the app-usage checkpoint. Off-screen and locked time cannot accrue to the app, even across collections. If a visibility event is delayed, the live state suppresses the unverified open interval and an observed unlock permits future time only. Existing history is not rewritten.
- Test coverage checks both regressions, missing and delayed display events, checkpoint boundaries, session count, and export of only the verified unlocked interval after reopen.
- android/build.ps1 passed 161 Android tests (0 skipped), lint and Python/Android sync interoperability. The APK signature matched the existing signer, and its SHA-256 matched before an in-place install on Realme RMX2002. Verified version and retained initial install/usage access, and opened the app. Screen-off time itself was asserted by automated replay, not by reading or modifying the real user's history. No public release.

## Local bug audit: Windows and Chromium 2.50.10, Android 0.7.17 (2026-12-04)

- Browser clock rules now compare real local boundary instants during both daylight-saving transitions and construct the next day's wall-clock boundary without carrying a gap adjustment across dates. A tab that disappears during enforcement no longer reports a false disconnection, and other tabs still receive restrictions.
- Windows Everything and the Android statistics view retain independently measured phone Brave site rows if the OS app total is missing or smaller. A larger Brave app total contributes only the excess; app-only and website-only filters, desktop site reconciliation, sync consent and the on-wire format are unchanged.
- Red-to-green regressions cover the DST and tab-close cases, a phone site-only snapshot and partially reported Brave app time. The Windows regression also ran through the exact Statistics UI on a private desktop. The 34 focused desktop sync/media tests, 113 Node tests, and 162 Android tests passed. Android lint, cross-language interoperability, APK signature and SHA-256 verification passed. Evidence for the headless Brave continuity smoke is under test-reports/bug-audit-extension-continuity/.
- Windows installer audits, digest and all 105 disposable-profile installer checks passed. Installed 2.50.10 and verified the retained database, resident process and source-matched Brave extension at its existing load path. Android 0.7.17 is signed and staged locally; no ADB device was present at the first verification. No public release.
- The full regression run began under test-reports/regressions/audit-local-2510/; see summary.json for completion and any remaining failures.

### 0.7.17 physical upgrade follow-up (2026-12-04)

- The Realme reconnected. Installed the digest-verified APK in place, confirmed Android reported version 0.7.17 with the original first-install timestamp and usage permission, and opened the app. The existing TodoWidget remains bound to the launcher. That binding alone does not establish visible layout, scrolling, tap routing or a full widget interaction test.

### 2.50.10 / 0.7.17 public release preflight

- Both local installer builds passed secret and Defender scans and their 105 disposable-profile checks; the final public installer was also installed locally with the actual Windows profile retained and the Brave extension files verified in place. The Android APK was signed with the same certificate as 0.6.0 and upgraded the Realme in place.
- An authentic public 2.49.1 installer was hash-checked and installed in a separate temporary profile. The exact old updater parsed the candidate manifest and downloaded the precise 2.50.10 installer bytes via a disposable HTTP response fixture, then prepared the installer. Upgrading the fixture retained language, a dummy sync group and a profile sentinel. The test_updates and test_update_install modules passed 29 checks on both old and current sources, including visible update notice and pending edits. The old 2.49.1 snapshot reader accepted the Android shared budget, Brave totals and sessions fixtures.
- On the actual Realme home screen, five visible widget rows were present and scrolling changed them. The heading, task title and background each opened the Tasks screen. Disposable checkbox behavior is exercised by Android widget tests; no personal task was changed for the smoke test. Android 8 is still installable; historical screen and lock events are available starting with Android 9, so the public guide identifies the older-platform precision limit.

- Full unchanged-source regression runner passed all 115 stages (1340 desktop tests, 113 browser tests, Android unit tests and lint, and desktop/Android interoperability). The final release matches the prepared Windows installer and signed Android APK verified above.


## Android app budget counter (local 0.7.21, 2026-12-08)

- The notification used to omit restrictions when the daily minutes switch was off. On the Realme (RMX2002), Android 0.7.17 did not post the budget card while Facebook was foreground. On 0.7.20 it posted the existing shared Facebook budget, but a shade close left it paused on that device. Version 0.7.21 re-detects the interrupted Android package using non-content events or the package identity of the already-enabled Brave observer. No additional accessibility capabilities are requested.
- Ran `android/build.ps1` against 0.7.21: 170 Android unit tests, zero failures or skips, lint, Python-to-Android and Android-to-Python sync fixtures, APK signing and original signer continuity. Regression cases cover different native packages, exclusion of unmatched/disabled/out-of-scope rules, active/paused/restarted time, scheduled restrictions, usage breaks, repeats and openings. Existing Brave and daily allowance checks also pass.
- Verified exact signed package (code 36; SHA-256 `1b846c92481f684a9a0f99d5c2ea6717254c46055c9d4a7d4a068946797cb41c`) and installed with ADB in place. The original install timestamp and enabled accessibility services were unchanged. On the Realme, Facebook foreground showed the shared countdown; opening the shade kept the card and paused the displayed timer; closing the shade resumed it. No user budget edits or GitHub publication. Native recovery without the separate Brave observer has package-event coverage, not a second physical configuration test.


## Android opening questions (local 0.7.22, 2026-12-08)

- Android kept the PC plan but omitted opening choices from its runtime and editor. The Android projection now exposes these steps without treating them as ordinary session limits; database migration 8 to 9 reprojects already imported choices. App and configured Brave-site matching reuse the same question/options, including capped, unlimited, remembered and unmetered options. Opening-answer receipts are device-local, as on Windows; rule config and shared usage accounting remain distinct. Android per-device time accounting no longer adds remote usage against a per-device allowance.
- Final `android/build.ps1`: 175 tests, zero failures or skips, lint, interop fixtures, signed APK and continuity with original signer. `python -B -m unittest test_session_choices -q`: 14 desktop tests. Android tests cover shared versus per-item opening allowances across a synthetic app and Brave site, same-activity grace without a second receipt, unmetered local app/site usage, preservation of raw statistics, and previously stored rules on upgrade.
- Verified package code 37, APK SHA-256 `b0f2d5baaeed75e17f81bde9b36f3d86b1936ddf47337b5930da2cc2e232a2b1`. In-place upgrade on Realme 6s preserved original install time and accessibility services. Opened an existing configured web member in Brave and visually confirmed the configured question, its two options and the remaining opening balance. Did not choose a reply or edit the existing rules. The native app and behavioral choice paths were checked with synthetic tests, not by adding an app to the live rule. No GitHub publication.


## Android Brave cover exit and launcher widget upgrade (local 0.7.25, 2026-12-08)

- A site-only Brave cover (including an opening question) offers a fixed local about:blank action. The existing overlay stays until the opt-in observer verifies the committed Brave address beneath it; a new runtime evaluation enforces all remaining rules. Whole-package restrictions are not treated as site-only, and no exception, extension, rule edit, network target, or new permission is introduced. An intermediate on-device test exposed stale foreground identity when a running Brave task reopened the same site; the active Brave root now refreshes that identity.
- Realme API 30 widget ID 13 reproduced the launcher load error after upgrade. Restarting only the launcher recovered five rows at the same bounds; a subsequent upgrade reproduced the error. The fix alternates the equivalent root layout once per APK version and versions the collection adapter identity, without changing widget ID or preferences. The final in-place upgrade recovered the same widget without a launcher restart. Five visible rows, scrolling, heading-to-Tasks routing, and reopening were verified on-device. No personal task was toggled.
- Final `android/build.ps1`: 179 Android tests, zero failures or skips, lint, interop fixtures and original signer continuity. Signed APK code 40; SHA-256 `bec664a21b6e7f12430c78004ace0f90334a69724484c9a41e00fdd4ec3b1ba4`. On the Realme, the exact APK showed the active chess restriction, opened an actual blank Brave tab using the new button, reapplied the cover when chess.com was reopened, and escaped again. No allowance was consumed. Original install time and accessibility services preserved. No GitHub publication.

## Shared opening-answer allowances and editor labels (local Windows 2.50.14 / Android 0.7.26, 2026-12-08)

- The opening-question definition synchronized already, but Windows and Android each counted only their local receipts. The same shared question could consequently show different balances on the two devices. Shared device budgets now exchange bounded per-origin counts in the existing encrypted statistics snapshot. The keys are the common budget and step, renewal day/clock, answer, and (for per-activity limits) the configured activity's digest. Selected devices sum those counts; unrelated devices, connections, budgets, activities, days and unlimited answers do not spend the allowance. The currently displayed limit is checked again on selection.
- An updated sender reports only its own receipts, including existing receipts for the current period after upgrade; incoming snapshots replace that sender's counts by revision and cannot be echoed back. Android retains its local receipts on schema 9 to 10 and queues a cooldown-aware sync on first opening of a shared question and after a limited answer. Windows schedules a sync after accepting a shared answer. Old clients can still exchange the statistics and rules they understand, but do not participate in this counter. The grace period that remembers a choice stays device-local. Separate budgets keep separate balances. Cross-device balances converge after successful synchronization; offline or simultaneous decisions are not centrally reserved.
- The Windows opening-purpose editor used the website label for both the website and Android target. It now distinguishes Websites and Android apps in Hungarian and English, without changing either saved setting. Desktop and browser help explain the shared counter and local recall.
- Final focused Windows pass: 95 tests (opening-choice ledger/UI, device sharing, statistics sync, phone budgets and updates). All 113 browser tests passed. Android 0.7.26 (code 41): 181 tests, zero failures or skips, lint and encrypted cross-language fixtures. These include previous-receipt preservation on schema upgrade, 4 to 3 across origins, per-site and daily renewal isolation, third-device exclusion, stale-click rejection and no duplicate count or remote re-export.
- The 2.50.14 installer and bundle passed secret/Defender checks, verification of SHA-256 `cf2e317782957787ba8a07a1199404271b3a28d7b4f1c2546d8a2f7665abcff5` and all 105 disposable-profile setup checks. An IExpress quiet-launch attempt from the executor hit a Windows PowerShell archive overload error before touching the installed app; the exact installer was then extracted, all three components matched the smoke-tested package by SHA-256, and its setup run in the tested shell installed 2.50.14. Confirmed running executable, installed extension 2.50.14 and identical existing budget/rule/group settings.
- Android 0.7.26 APK SHA-256 `17e25955374c67f943e1ddba79402d269bc4debdf399b2f726dbf8c241d9086b`, original signer and install timestamp unchanged after in-place upgrade. Existing Realme widget ID 13 displayed five rows; scrolling changed the visible rows, and both the heading and a task title opened Tasks. No real task, opening answer, or rule setting was changed; neither build was published.
- After both upgrades, the actual phone showed the configured question and a remaining allowance consistent with the desktop ledger and the Android receipt export. The earlier UI Automator probes did not reliably expose the accessibility overlay; verified populated overlay via the actual screen and window manager, then returned Home without taking an answer. The temporary screen capture was deleted.

### Local editor simplification (Windows 2.50.15 / Android 0.7.27)

The budget still owns membership. A single enabled activity type does not need
a second on/off checkbox in the action editor; mixed types and previously
disabled targets still have visible controls. A single concrete member does
not need an allocation selector (categories can represent many activities).
Reopening or saving does not recalculate existing target values, allowance
allocation, or opening receipts. For a two-answer question remove controls
only appear after adding a third answer. Android break actions no longer show
the one-option overlay picker on Windows. The browser shows warning channels
once and only shows close consent for plans that require it. The native
opening dialog no longer incorrectly states that counts are always local.

Verification: `test_session_choices_ui` (18), `test_budget_edit_ui`,
`test_restriction_steps`, and `test_target_actions` (63 combined) passed on
a private Windows desktop. `tests/browser_panel_smoke.cjs` passed against
real headless Brave with disposable profiles, including the single-to-multiple
member editor transition and saving.

Final local checks: the two JavaScript suites passed (28 tests), the extracted
Windows package matched the exact self-extracting installer and passed all 105
disposable upgrade checks. The installer passed its separate Defender gate.
Windows 2.50.15 was installed and restarted; all 10 real rule plans and the
budget configuration matched the fresh pre-upgrade backup. Android's full
test suite, lint, encrypted interoperability and original APK signer passed.
Android installation and the physical launcher widget cannot be claimed
until the phone is available over USB. Nothing was published.

### Local Overview exclusion fix (Windows 2.50.16)

An app measured on Android or only on a linked computer had the same enabled
control as a local Windows executable. The Windows exclusion validator does
not accept an Android package ID, and recording a remote Windows path is not a
remote setting change. The Overview now explains that scope on those rows.
A local row grouped from several paths to the same executable identity uses
the same reversible tracking policy as Activities. A merged row containing
different apps asks the user to select one separately. Successful exclusion
refreshes the saved view and confirms the result; history remains in the
database and returns when measurement is restored. No sync protocol changed.

### Linked PC measurement controls from Android (Windows 2.50.17 / Android 0.7.28)

The selected Windows activity now exposes an exclude/restore setting on the
phone when the PC advertises that it knows the executable and supports the
setting. The target PC displays the new state after applying the regular
encrypted sync request; pending, applied and rejected commands are distinct.
The command uses the existing targeted, replay-safe companion edit type.
Only portable executable identities and state are added to the catalog.
Windows resolves the paths locally and checks the previous state. No new
executable can be registered or run this way. The command targets only the
selected PC; the existing Windows preference sync still governs how saved
exclusions propagate. Android measurement, recorded history and shared budget
rules are not edited by this command.

### Opening question after a website's positive usage cover (2.50.18 / 0.7.29)

The reported shape is one budget with both an opening question and a cover
after 600 seconds. A non-counting answer can continue that visit after the
cover threshold; counting answers remain locked. The extension shows the
question on its blocked page before loading the website. It keeps default
navigation enforcement and grants only the current tab and configured host
after a successful desktop decision. Leaving the visit removes that permit.
Offline navigation, zero-minute blocks, clock limits, Focus, and independent
budgets remain enforced. Android Brave evaluates the positive cover and
opening question separately; the non-counting answer is never a general
exception to the phone's restrictions.

A disposable real Brave fixture hit exactly 600 seconds, displayed the
question, kept 600 seconds before and after the unlimited work answer, and
still enforced unrelated Focus. No extension minutes were necessary and
the real Facebook budget was not used for testing.

### Expired usage cover and opening purpose (Windows/Brave 2.50.19)

Run `node tests/browser_continuity_smoke.cjs <Brave.exe> <python.exe> <report-dir> --usage-choice`
for a cold navigation with 600 seconds already used, and repeat with
`--live-expiry` for a website already open with a metered purpose. These are
disposable profiles with synthetic websites. Wait through multiple refreshes
before and after one Work click; the expiring metered answer cannot be clicked
and the 600-second balance and visit receipts must not change unexpectedly.
For the live page, verify the same document survives (no redirect/reload).
Same-host path navigation stays admitted; independent Focus still wins.
`tests/browser_observation.test.cjs` also forces overlapping policy writes and
verifies the second write replaces the actual first rule set, not a stale one.

### Brave cover navigation and contrast (Windows 2.50.20)

Run `node tests/browser_continuity_smoke.cjs <Brave.exe> <python.exe> <report-dir> --navigation`.
In the disposable two-site profile, open a direct link between exhausted budgets,
go back with one history step, open a link in a new tab, and follow a server
redirect. The destination's own question must appear and accepting Work returns
to the exact destination. The old source loses the destination before a direct
link's blocked document commits. Tests also cover an iframe not changing the
destination and stale cover tokens not matching a newer blocked document.
The extension observes only main-frame redirects for this purpose; recovery URLs
stay extension-local and are never included in desktop messages.
Check in-page and cold cover contrast in Hungarian and English, including
disabled explanatory text and keyboard focus at narrow and regular widths.
