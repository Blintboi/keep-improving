param([Parameter(Mandatory=$true)][string]$PackageDir,
      [Parameter(Mandatory=$true)][string]$ReportPath,
      [string]$PythonPath='python.exe',
      [string]$FixtureRoot='')
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '..\packaging\defender_scan.ps1')
# Check the extracted package before setup can start its bundled executable.
Assert-DefenderReleaseScan ([IO.Path]::GetFullPath($PackageDir)) ([IO.Path]::GetFullPath($ReportPath)+'.defender.json')
# An explicit fresh fixture makes its executable path reviewable before testing.
# Keep both explicit and generated fixtures disposable and inside TEMP.
if ($FixtureRoot) {
    $taskRoot = [IO.Path]::GetFullPath($FixtureRoot).TrimEnd('\')
    $tempRoot = [IO.Path]::GetFullPath($env:TEMP).TrimEnd('\')
    if (-not $taskRoot.StartsWith($tempRoot + '\', [StringComparison]::OrdinalIgnoreCase) -or
        (Test-Path -LiteralPath $taskRoot)) {
        throw 'FixtureRoot must be a new directory inside TEMP.'
    }
} else {
    $taskRoot = Join-Path $env:TEMP ('GameTimeMonitor-bundle-test-' + [guid]::NewGuid().ToString('N'))
}
$app = Join-Path $taskRoot 'App with spaces'
$data = Join-Path $taskRoot 'Profile with spaces'
$games = Join-Path $taskRoot 'Games with spaces'
$desktop = Join-Path $taskRoot 'Desktop fixture'
$name = 'GameTimeMonitor-Test-' + [guid]::NewGuid().ToString('N')
$report = [ordered]@{}
$runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
$sentinelName = $name + '-Foreign'
$sentinelValue = '"C:\NonexistentFixture\NotExecuted.exe" --preserve'
$startupRegistry = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey('Software\Microsoft\Windows\CurrentVersion\Run')
$originalStartup = @{}
foreach ($originalName in $startupRegistry.GetValueNames()) {
    $originalStartup[$originalName] = @{Value=$startupRegistry.GetValue($originalName,$null,[Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames);Kind=$startupRegistry.GetValueKind($originalName)}
}
$startupRegistry.SetValue($sentinelName, $sentinelValue)
$startupRegistry.Dispose()
New-Item -ItemType Directory -Path $taskRoot -Force | Out-Null
try {
    $setup = Join-Path ([IO.Path]::GetFullPath($PackageDir)) 'setup.ps1'
    $foreignDirectory = Join-Path $taskRoot 'Unrelated folder'
    New-Item -ItemType Directory -Path $foreignDirectory | Out-Null
    'keep' | Set-Content -LiteralPath (Join-Path $foreignDirectory 'foreign.txt')
    & powershell.exe -NoProfile -File $setup -InstallDir $foreignDirectory -DataDir $data -DesktopDir $desktop -StartupName $name -Quiet -NoStart
    if ($LASTEXITCODE -eq 0 -or (Test-Path -LiteralPath (Join-Path $foreignDirectory 'bundle-install.json')) -or
        (Get-Content -LiteralPath (Join-Path $foreignDirectory 'foreign.txt')) -ne 'keep') { throw 'Foreign folder was claimed.' }
    $report.unowned_install_folder_preserved = $true
    # A missing/redirected desktop cannot prevent a usable installation. Then
    # retry with a working folder, retaining the original profile and receipt.
    'unrelated' | Set-Content -LiteralPath $desktop
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $setup -InstallDir $app -DataDir $data -GamesRoot $games -DesktopDir $desktop -StartupName $name -Quiet -NoStart
    if ($LASTEXITCODE -ne 0) { throw 'Fresh install failed.' }
    $receipt = Get-Content -LiteralPath (Join-Path $app 'bundle-install.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($receipt.Pending -or !$receipt.Version -or $receipt.DataDir -ne $data -or (Get-Content -LiteralPath $desktop) -ne 'unrelated') {
        throw 'Missing installation receipt or modified unrelated desktop path.'
    }
    $report.unwritable_desktop_preserves_installation = $true
    Remove-Item -LiteralPath $desktop
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $setup -InstallDir $app -GamesRoot $games -DesktopDir $desktop -StartupName $name -Quiet -NoStart
    if ($LASTEXITCODE -ne 0) { throw 'Retry after unavailable desktop failed.' }
    $exe = Join-Path $app 'GameTimeMonitor.exe'
    $report.bundled_runtime_installed = Test-Path -LiteralPath $exe
    & (Join-Path $app '_internal\gametime\rtss_bridge.exe') --self-test
    $report.rtss_bridge_verified = $LASTEXITCODE -eq 0
    $diag = Join-Path $taskRoot 'diagnose.json'
    $process = Start-Process -FilePath $exe -ArgumentList @('--diagnose','--data-dir',('"' + $data + '"'),'--report',('"' + $diag + '"')) -WindowStyle Hidden -Wait -PassThru
    $first = Get-Content -LiteralPath $diag -Raw -Encoding UTF8 | ConvertFrom-Json
    $installedVersion = (Get-Content -LiteralPath (Join-Path $app 'bundle-install.json') -Raw -Encoding UTF8 | ConvertFrom-Json).Version
    $report.runtime_version_matches_payload = $first.version -eq $installedVersion
    $report.runtime_file_version_matches_payload = (Get-Item -LiteralPath $exe).VersionInfo.ProductVersion -eq $installedVersion
    $report.visible_product_name_is_keep_improving = (Get-Item -LiteralPath $exe).VersionInfo.ProductName -eq 'Keep Improving'
    $extensionDir = Join-Path $app '_internal\gametime\browser_extension'
    $extensionManifest = Get-Content -LiteralPath (Join-Path $extensionDir 'manifest.json') -Raw | ConvertFrom-Json
    $report.extension_version_matches_payload = $extensionManifest.version -eq $installedVersion
    $report.extension_dashboard_and_popup_bundled = $extensionManifest.options_page -eq 'panel.html' -and $extensionManifest.action.default_popup -eq 'popup.html' -and (Test-Path -LiteralPath (Join-Path $extensionDir 'panel.js')) -and (Test-Path -LiteralPath (Join-Path $extensionDir 'popup.js'))
    $report.extension_icons_bundled = @($extensionManifest.icons.PSObject.Properties | Where-Object { -not (Test-Path -LiteralPath (Join-Path $extensionDir $_.Value)) }).Count -eq 0 -and @($extensionManifest.icons.PSObject.Properties).Count -eq 4
    $report.fresh_update_checks_enabled = $first.check_updates -eq $true
    $report.fresh_idle_tracking_continues = $first.pause_when_idle -eq $false -and $first.idle_timeout_seconds -eq 300 -and $first.media_prevents_idle -eq $false
    $report.runtime_and_profile_verified = $process.ExitCode -eq 0 -and $first.data -eq $data -and $first.games_root -eq $games -and $first.hub_enabled -and $first.language -eq 'en'
    $report.fresh_overlay_is_opt_in = -not $first.overlay_enabled -and $first.overlay_replace_warning -and $first.limit_popup_enabled
    $report.fresh_rtss_is_opt_in = $first.overlay_rtss_auto -eq $false
    $report.fresh_overlay_risk_consent_is_empty = $first.overlay_risk_consent_count -eq 0
    $report.fresh_protected_game_display_is_opt_in = $first.protected_game_display_enabled -eq $false
    $report.fresh_minimize_risk_consent_is_empty = $first.minimize_risk_consent_count -eq 0
    $report.fresh_countdown_size_is_compatible = $first.overlay_font_size -eq 25
    $report.fresh_personalization_defaults_are_compatible = $first.overlay_color_normal -eq '#ffffff' -and $first.overlay_color_warning -eq '#ff5c65' -and $first.custom_message_count -eq 0
    $report.fresh_sound_schedule_and_game_defaults_are_compatible = $first.notification_sound -eq 'default' -and -not $first.weekend_enabled -and $first.game_countdown_count -eq 0
    $report.fresh_weekly_schedule_defaults_are_compatible = $first.scheduled_day_count -eq 0
    $report.fresh_restriction_is_opt_in = -not $first.restriction_enabled -and $first.restriction_seconds -eq 7500
    $report.fresh_bedtime_is_opt_in = -not $first.bedtime_enabled -and -not $first.bedtime_minimize -and $first.bedtime_warning_minute -eq 1435 -and $first.bedtime_minute -eq 0 -and $first.bedtime_resume_minute -eq 360
    $report.fresh_bedtime_budget_is_opt_in = $first.bedtime_caps_budget -eq $false
    $report.fresh_budget_resets_at_midnight = $first.budget_reset_minute -eq 0
    $report.fresh_per_game_limits_are_empty = $first.game_limit_count -eq 0
    $freshBudget = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); print(json.dumps({k:c[k] for k in ("game_budget_enabled","budget_setup_completed","wellbeing_rules")}))' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    if ($LASTEXITCODE -ne 0) { throw 'Could not read first-use budget defaults.' }
    $freshBudget = $freshBudget | ConvertFrom-Json
    $report.fresh_game_budget_is_opt_in = $freshBudget.game_budget_enabled -eq $false
    $report.fresh_profile_offers_budget_setup = $freshBudget.budget_setup_completed -eq $false
    $report.fresh_activity_budgets_are_empty = @($freshBudget.wellbeing_rules).Count -eq 0
    $report.bedtime_handover_script_bundled = Test-Path -LiteralPath (Join-Path $app '_internal\gametime\bedtime_legacy.ps1')
    $hubIcon = Join-Path $data 'assets\keep-improving.ico'
    $report.hub_icon_installed = (Test-Path -LiteralPath $hubIcon) -and (Get-FileHash -LiteralPath $hubIcon).Hash -eq (Get-FileHash -LiteralPath (Join-Path $app '_internal\gametime\app.ico')).Hash
    $shell = New-Object -ComObject WScript.Shell
    $hubPath = Join-Path $desktop 'Keep Improving.lnk'
    $hubLink = $shell.CreateShortcut($hubPath)
    $report.desktop_hub_opens_integrated_app = $hubLink.TargetPath -eq $exe -and $hubLink.Arguments -eq ('--hub --data-dir "' + $data + '"') -and $hubLink.IconLocation -eq ($hubIcon + ',0')
    $report.single_shared_desktop_icon = @(Get-ChildItem -LiteralPath $desktop -Filter '*.lnk').Count -eq 1
    # Diagnostics alone never imports Qt. Exercise the actual frozen GUI too.
    # Automated profiles never contact the public update service.
    'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); c["check_updates"]=False; d.execute("UPDATE settings SET value=? WHERE key=?",(json.dumps(c),"config")); d.commit()' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    if ($LASTEXITCODE -ne 0) { throw 'Could not isolate updater network access.' }
    $gui = Start-Process -FilePath $exe -ArgumentList @('--background','--data-dir',('"' + $data + '"')) -WindowStyle Hidden -PassThru
    try {
        Start-Sleep -Seconds 2
        if ($gui.HasExited) { throw 'Frozen Qt resident did not start.' }
        $hubRequest = Start-Process -FilePath $exe -ArgumentList @('--hub','--data-dir',('"' + $data + '"')) -WindowStyle Hidden -PassThru
        if (-not $hubRequest.WaitForExit(10000)) { throw 'Hub request did not return.' }
        $guiDeadline = [DateTime]::UtcNow.AddSeconds(20)
        do {
            Start-Sleep -Milliseconds 200
            $gui.Refresh()
            if ($gui.HasExited) { throw 'Frozen Qt interface exited before opening.' }
            $guiVisible = $gui.MainWindowTitle -eq 'Keep Improving'
        } until ($guiVisible -or [DateTime]::UtcNow -ge $guiDeadline)
        if (-not $guiVisible) { throw 'Frozen Qt interface did not become visible; inspect its monitor.log.' }
        $report.qt_window_opens_from_background = $true
        $report.qt_hub_request_reuses_resident = $hubRequest.HasExited -and -not $gui.HasExited
        $stop = Start-Process -FilePath $exe -ArgumentList @('--stop-wait','20','--data-dir',('"' + $data + '"')) -WindowStyle Hidden -Wait -PassThru
        $report.qt_resident_stops_gracefully = $stop.ExitCode -eq 0 -and $gui.WaitForExit(10000)
    } finally {
        if (-not $gui.HasExited) { Stop-Process -Id $gui.Id -Force }
    }
    $process = Start-Process -FilePath $exe -ArgumentList @('--configure','--language','hu','--data-dir',('"' + $data + '"')) -WindowStyle Hidden -Wait -PassThru
    if ($process.ExitCode -ne 0) { throw 'Language selection failed.' }
    'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); c.update(bedtime_enabled=True,bedtime_minimize=True,bedtime_minute=30,restriction_enabled=True,restriction_seconds=7500,overlay_enabled=True,overlay_replace_warning=True,limit_popup_enabled=False,overlay_opacity=0.55,overlay_font_size=48,overlay_color_normal="#12ab34",overlay_color_warning="#bc56ef",notification_messages={"warning":"Fixture: {remaining} min left","bedtime":"Sleep well"},overlay_x=0.2,overlay_y=0.8,overlay_screen="missing-fixture-monitor",overlay_rtss_auto=False,overlay_rtss_paths=[r"C:\Fixture\game.exe"]); d.execute("UPDATE settings SET value=? WHERE key=?",(json.dumps(c),"config")); d.commit()' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    if ($LASTEXITCODE -ne 0) { throw 'Overlay fixture settings failed.' }
    @'
import json,sqlite3,sys
from datetime import date
from gametime.statistics_sync import local_group
from gametime.secrets import protect
d=sqlite3.connect(sys.argv[1]); code='1'*32; day='2026-01-01'
d.execute("INSERT OR REPLACE INTO settings VALUES ('browser_pairing',?)",(protect('b'*64),))
c=json.loads(d.execute("SELECT value FROM settings WHERE key='config'").fetchone()[0])
c.update(overlay_rtss_details=False,bedtime_caps_budget=True,notification_sound='silent',notification_sound_path=r'C:\Fixture\saved.wav',weekend_enabled=True,weekend_schedule={'limit_seconds':10800,'warning_seconds':9000,'bedtime_minute':60,'bedtime_resume_minute':480},game_overlays={'test:hidden':{'overlay_enabled':False,'overlay_font_size':36,'overlay_x':0.1,'overlay_y':0.9,'overlay_color_normal':'#aabbcc','overlay_color_warning':'#dd5566'}})
c.update(daily_schedules={'1':{'limit_seconds':13200,'warning_seconds':12000,'bedtime_minute':90}})
c.update(scheduled_notifications=[{'id':'a'*32,'title':'Fixture reminder','text':'A custom message','icon':'preset:water','minute':875,'enabled':True,'trigger':'pomodoros','count':4,'timeout':0,'action':{'kind':'pomodoro','work':50,'short_break':10,'long_break':30,'rounds':4}}])
from gametime.notification_rules import builtin
from gametime.model import Settings
notice=builtin(Settings(),'warning'); notice.update(trigger='startup',action={'kind':'app','path':r'C:\Fixture\launch.exe'},timeout=45)
c.update(notification_overrides={'warning':notice})
c.update(removed_notifications=['session'])
c.update(game_limits={'test:hidden':1800})
c.update(pause_when_idle=True,idle_timeout_seconds=420,media_prevents_idle=True)
c.update(computer_periods=[{'id':'computer-fixture','name':'Fixture period','values':{'bedtime_enabled':False,'bedtime_warning_enabled':True,'bedtime_warning_minute':1315,'bedtime_minute':1320,'bedtime_resume_minute':360,'bedtime_minimize':True,'bedtime_caps_budget':True}}])
c.update(budget_reset_overrides={'shared-games':420,'game:test:hidden':540})
c.update(budget_active_days={'website-fixture':[0,2,4],'game:test:hidden':[5,6]},budget_usage_limits={'website-fixture':False})
c.update(wellbeing_rules=[{'id':'website-fixture','name':'Fixture website','members':[{'kind':'site','value':'example.com'}],'seconds':1800,'enabled':True,'enforce':False,'overlay':False}],
         restriction_plans={'website-fixture':{'version':1,'extension_minutes':0,'close_confirmed':False,'steps':[{'id':'break-fixture','kind':'break','offset':600,'sound':False,'popup':False,'time_mode':'usage','break_mode':'redirect','break_minutes':5,'redirect_url':'https://example.org/break'},{'id':'new-tab-fixture','kind':'break','offset':1200,'sound':False,'popup':False,'time_mode':'usage','break_mode':'redirect','break_minutes':5,'redirect_url':''}]}})
c['restriction_plans']['website-fixture']['steps'][0]['allow_early_break']=True
c['restriction_plans']['unified-fixture']={'version':1,'extension_minutes':5,'close_confirmed':True,'steps':[{'id':'limit-fixture','kind':'restrict','offset':1800,'sound':False,'popup':False,'time_mode':'usage'}]}
c['restriction_plans']['unified-fixture']['steps'][0]['targets']={'app':{'mode':'restrict','extension_minutes':2},'site':{'mode':'redirect','redirect_url':'https://example.org/rest'}}
c['restriction_plans']['legacy-fixture']={'version':1,'extension_minutes':0,'close_confirmed':False,'steps':[{'id':'old-limit-fixture','kind':'minimize','offset':1800,'sound':False,'popup':False,'time_mode':'usage'}]}
c['restriction_plans']['website-fixture']['steps'].append({'id':'clock-fixture','kind':'cover','offset':0,'sound':False,'popup':False,'time_mode':'clock','clock_minute':1320})
c['restriction_plans']['website-fixture']['steps'].append({'id':'choice-fixture','kind':'notify','offset':2,'sound':False,'popup':True,'time_mode':'sessions','session_choice':{'question':'Why?','allocation':'shared','remember_minutes':15,'options':[{'id':'work','label':'For work','limit':None},{'id':'casual','label':'Just checking','limit':2}]}})
c['wellbeing_rules'].append({'id':'zero-fixture','name':'Blocked fixture','members':[{'kind':'site','value':'zero.example.com'}],'seconds':0,'enabled':True,'enforce':False,'overlay':False})
c['wellbeing_rules'].append({'id':'local-fixture','name':'Local website fixture','members':[{'kind':'site','value':'127.0.0.1:8766'}],'seconds':1800,'enabled':False,'enforce':False,'overlay':False})
c['game_overlays']['test:hidden']['overlay_rtss_auto']=True
c['counter_overlays']={'website-fixture':{'overlay_font_size':31,'overlay_rtss_auto':False}}
c['activity_overlays']={'site:example.com':{'overlay_enabled':True,'overlay_font_size':42,'overlay_x':0.3,'overlay_y':0.4}}
c.update(statistics_sync_group=code,statistics_sync_enabled=False,statistics_device_name='Fixture Desktop')
d.execute("UPDATE settings SET value=? WHERE key='config'",(json.dumps(c),))
d.execute('INSERT OR REPLACE INTO independent_budget_clock VALUES (?,?)',('quota:game:test:hidden',540))
d.execute('INSERT OR REPLACE INTO independent_budget_usage VALUES (?,?,?,?)',('quota:game:test:hidden',date.today().isoformat(),'test:hidden',123))
d.execute('INSERT OR IGNORE INTO activity_items VALUES (?,?,?)',('app',r'c:\windows\explorer.exe','explorer.exe'))
d.execute('INSERT OR REPLACE INTO activity_usage VALUES (?,?,?,?)',(day,'app',r'c:\windows\explorer.exe',900))
d.execute('INSERT INTO statistics_devices VALUES (?,?,?,?,?)',(code,'a'*32,'Other fixture PC',99,day))
d.execute('INSERT INTO statistics_remote VALUES (?,?,?,?,?,?,?)',(code,'a'*32,day,'steam:42','Example','Steam',120))
d.execute('INSERT INTO settings VALUES (?,?)',('statistics_snapshot:'+code,json.dumps({'revision':99,'digest':'fixture'})))
d.execute('INSERT INTO settings VALUES (?,?)',('launcher_clients',json.dumps({'version':1,'clients':[]})))
d.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',('overview_view',json.dumps({'combine':True,'category':'games','period':'custom','scope':'local','detail_scope':'local','custom_start':'2026-10-01','custom_end':'2026-10-06','selected_day':'2026-10-03','search':'fixture'})))
d.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',('focus_config',json.dumps({'work':37,'short_break':0,'long_break':0,'rounds':0,'block_groups':['games','budget:website-fixture']})))
d.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',('focus_timer',json.dumps({'phase':'focus','remaining':0,'round':1,'continuity_token':'c'*32,'continuity_running':False})))
d.execute('INSERT OR REPLACE INTO browser_journals VALUES (?,?,?,?)',('a'*32,'brave',300,1762250000.0))
d.execute('INSERT OR REPLACE INTO continuity_coverage VALUES (?,?,?)',('activity',1762249900.0,1762250000.0))
d.execute('INSERT OR REPLACE INTO focus_completions VALUES (?,?)',(day,1))
d.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',('notification_editor_draft_v1',json.dumps({'builtin:warning':None})))
d.execute('INSERT INTO settings VALUES (?,?)',('statistics_device_alias:'+local_group(code)+':'+'a'*32,'Fixture Laptop'))
d.commit(); d.close()
'@ | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    if ($LASTEXITCODE -ne 0) { throw 'Legacy credential fixture failed.' }
    $trackingStart = 'import sqlite3,sys; d=sqlite3.connect(sys.argv[1]); print(d.execute("SELECT value FROM settings WHERE key=?",("tracking_started_on",)).fetchone()[0])' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
    $report.startup_registered = (Get-ItemPropertyValue -LiteralPath $runKey -Name $name) -like ('"' + $exe + '" --background*')
    $report.no_duplicate_startup_shortcut = -not (Test-Path -LiteralPath (Join-Path ([Environment]::GetFolderPath('Startup')) ($name + '.lnk')))
    $report.foreign_startup_preserved_on_install = (Get-ItemProperty -LiteralPath $runKey).PSObject.Properties[$sentinelName].Value -eq $sentinelValue
    $report.installed_apps_registered = Test-Path -LiteralPath ('HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\' + $name)
    $programLinks = @((Get-Content -LiteralPath (Join-Path $app 'bundle-install.json') -Raw | ConvertFrom-Json).Links | Where-Object { (Split-Path -Parent $_) -eq [Environment]::GetFolderPath('Programs') })
    if ($programLinks.Count -ne 1) { throw 'Expected one owned Start Menu shortcut.' }
    $programLink = $programLinks[0]
    $report.start_menu_registered = (Test-Path -LiteralPath $programLink) -and (Split-Path -Leaf $programLink).StartsWith('Keep Improving')
    'unrelated file' | Set-Content -LiteralPath (Join-Path $app 'user-note.txt')
    'save data' | Set-Content -LiteralPath (Join-Path $data 'keep.txt')
    'import sqlite3,sys; from datetime import date; d=sqlite3.connect(sys.argv[1]); d.execute("INSERT INTO game_preferences VALUES (?,?)",("test:hidden",1)); d.execute("INSERT INTO overrides VALUES (?,?)",("test:hidden",0)); d.execute("INSERT INTO usage VALUES (?,?,?)",(date.today().isoformat(),"test:hidden",123)); d.commit()' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    if ($LASTEXITCODE -ne 0) { throw 'Fixture write failed.' }
    $obsoleteOwned = Join-Path $app 'obsolete-owned.bin'
    $obsoleteEdited = Join-Path $app 'obsolete-edited.txt'
    'old runtime' | Set-Content -LiteralPath $obsoleteOwned
    'original document' | Set-Content -LiteralPath $obsoleteEdited
    $oldPayload = Get-Content -LiteralPath (Join-Path $app 'bundle-install.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    foreach ($oldFile in @($obsoleteOwned,$obsoleteEdited)) {
        $oldPayload.Files += [PSCustomObject]@{Path=[IO.Path]::GetFileName($oldFile);SHA256=(Get-FileHash -LiteralPath $oldFile).Hash}
    }
    $oldPayload | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $app 'bundle-install.json') -Encoding UTF8
    'user modified document' | Set-Content -LiteralPath $obsoleteEdited
    # Reproduce the old separate monitor icon and old Hub-folder shortcut.
    $legacyDesktop = Join-Path $desktop ($name + '.lnk')
    $oldMonitor = $shell.CreateShortcut($legacyDesktop)
    $oldMonitor.TargetPath = $exe; $oldMonitor.Description = 'Game Time Monitor - GameTimeMonitor.bundle.v1'; $oldMonitor.Save()
    $legacyHubPath = Join-Path $desktop 'Gaming Hub.lnk'
    $oldHub = $shell.CreateShortcut($legacyHubPath)
    $oldHub.TargetPath = $games; $oldHub.Arguments = ''; $oldHub.Description = 'Game Time Monitor Gaming Hub'; $oldHub.Save()
    $legacyProgramPath = Join-Path ([Environment]::GetFolderPath('Programs')) ($name + '.lnk')
    $oldProgram = $shell.CreateShortcut($legacyProgramPath)
    $oldProgram.TargetPath = $exe; $oldProgram.Description = 'Game Time Monitor - GameTimeMonitor.bundle.v1'; $oldProgram.Save()
    $legacyStartupPath = Join-Path ([Environment]::GetFolderPath('Startup')) ($name + '.lnk')
    $legacyStartup = $shell.CreateShortcut($legacyStartupPath)
    $legacyStartup.TargetPath = $exe; $legacyStartup.Description = 'Game Time Monitor - GameTimeMonitor.bundle.v1'; $legacyStartup.Save()
    $foreign = Join-Path $desktop 'unrelated.txt'
    'preserve' | Set-Content -LiteralPath $foreign
    # Reproduce a resident helper still mapping an identical runtime DLL.
    $lockedRuntime = Join-Path $app '_internal\VCRUNTIME140_1.dll'
    $runtimeHash = (Get-FileHash -LiteralPath $lockedRuntime).Hash
    $runtimeLock = [IO.File]::Open($lockedRuntime,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
    $upgradeResident = Start-Process -FilePath $exe -ArgumentList @('--background','--data-dir',('"'+$data+'"')) -WindowStyle Hidden -PassThru
    try {
        Start-Sleep -Seconds 2
        if ($upgradeResident.HasExited) { throw 'Upgrade fixture resident did not start.' }
        # Omit DataDir exactly as a double-clicked installer does. The existing
        # marker must select this custom profile and stop its resident itself.
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $setup -InstallDir $app -GamesRoot $games -DesktopDir $desktop -StartupName $name -Quiet
        if ($LASTEXITCODE -ne 0) { throw 'Upgrade failed with an unchanged locked runtime DLL.' }
        $report.upgrade_stops_running_app_without_manual_exit = $upgradeResident.WaitForExit(10000)
        $report.upgrade_reuses_custom_profile_from_installation = (Get-Content -LiteralPath (Join-Path $app 'bundle-install.json') -Raw -Encoding UTF8 | ConvertFrom-Json).DataDir -eq $data
        $restartDeadline = [DateTime]::UtcNow.AddSeconds(15)
        do {
            $restarted = @(Get-CimInstance Win32_Process -Filter "Name = 'GameTimeMonitor.exe'" | Where-Object { $_.ExecutablePath -eq $exe -and $_.ProcessId -ne $upgradeResident.Id })
            if ($restarted.Count) { break }
            Start-Sleep -Milliseconds 200
        } while ([DateTime]::UtcNow -lt $restartDeadline)
        $report.upgrade_restarts_in_background = $restarted.Count -eq 1 -and $restarted[0].CommandLine.Contains('--background')
        Start-Sleep -Seconds 2
        $restartStop = Start-Process -FilePath $exe -ArgumentList @('--stop-wait','20','--data-dir',('"'+$data+'"')) -WindowStyle Hidden -Wait -PassThru
        $report.upgraded_background_resident_stops = $restartStop.ExitCode -eq 0
        $report.locked_unchanged_runtime_preserved = (Get-FileHash -LiteralPath $lockedRuntime).Hash -eq $runtimeHash
    } finally { $runtimeLock.Dispose() }
    $report.legacy_desktop_brand_migrated = -not (Test-Path -LiteralPath $legacyHubPath) -and (Test-Path -LiteralPath $hubPath)
    $report.legacy_start_menu_brand_migrated = -not (Test-Path -LiteralPath $legacyProgramPath)
    # Run the actual frozen startup migration, with cloud sync disabled.
    $securityGui=Start-Process -FilePath $exe -ArgumentList @('--background','--data-dir',('"'+$data+'"')) -WindowStyle Hidden -PassThru
    try {
        Start-Sleep -Seconds 2
        $stop=Start-Process -FilePath $exe -ArgumentList @('--stop-wait','20','--data-dir',('"'+$data+'"')) -WindowStyle Hidden -Wait -PassThru
        if ($stop.ExitCode -ne 0 -or -not $securityGui.WaitForExit(10000)) { throw 'Frozen credential migration did not stop safely.' }
    } finally { if (-not $securityGui.HasExited) { Stop-Process -Id $securityGui.Id -Force } }
    $credentialCheck=@'
import json,sqlite3,sys
from pathlib import Path
from gametime.secrets import PREFIX,unprotect
from gametime.statistics_sync import local_group
p=Path(sys.argv[1]); d=sqlite3.connect(p); code='1'*32
c=json.loads(d.execute("SELECT value FROM settings WHERE key='config'").fetchone()[0])
print(c['statistics_sync_group'].startswith(PREFIX) and unprotect(c['statistics_sync_group'])==code and not c['statistics_sync_enabled'])
print(d.execute('SELECT name,revision FROM statistics_devices WHERE group_id=?',(local_group(code),)).fetchone()==('Other fixture PC',99) and d.execute('SELECT seconds FROM statistics_remote WHERE group_id=?',(local_group(code),)).fetchone()==(120.0,))
d.close()
'@ | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.windows_credential_protected_on_upgrade=$credentialCheck[0] -eq 'True'
    $report.cached_statistics_migrated_on_upgrade=$credentialCheck[1] -eq 'True'
    $process = Start-Process -FilePath $exe -ArgumentList @('--diagnose','--data-dir',('"' + $data + '"'),'--report',('"' + $diag + '"')) -WindowStyle Hidden -Wait -PassThru
    $report.obsolete_owned_file_removed = -not (Test-Path -LiteralPath $obsoleteOwned)
    $report.modified_obsolete_file_preserved = (Get-Content -LiteralPath $obsoleteEdited) -eq 'user modified document'
    $report.language_preserved_on_upgrade = (Get-Content -LiteralPath $diag -Raw -Encoding UTF8 | ConvertFrom-Json).language -eq 'hu'
    $overlayConfig = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); print(c["restriction_enabled"] and c["restriction_seconds"]==7500 and c["overlay_enabled"] and c["overlay_replace_warning"] and not c["limit_popup_enabled"] and c["overlay_opacity"]==0.55 and c["overlay_font_size"]==48 and c["overlay_x"]==0.2 and c["overlay_y"]==0.8 and c["overlay_screen"]=="missing-fixture-monitor")' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.overlay_and_restriction_preferences_preserved_on_upgrade = $overlayConfig -eq 'True'
    $personalConfig = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); print(c["overlay_color_normal"]=="#12ab34" and c["overlay_color_warning"]=="#bc56ef" and c["notification_messages"]=={"warning":"Fixture: {remaining} min left","bedtime":"Sleep well"})' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.personal_messages_and_countdown_colors_preserved_on_upgrade = $personalConfig -eq 'True'
    $customConfig = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); print(c["notification_sound"]=="silent" and c["notification_sound_path"]==r"C:\Fixture\saved.wav" and c["weekend_enabled"] and c["weekend_schedule"]=={"limit_seconds":10800,"warning_seconds":9000,"bedtime_minute":60,"bedtime_resume_minute":480} and c["game_overlays"]=={"test:hidden":{"overlay_enabled":False,"overlay_font_size":36,"overlay_x":0.1,"overlay_y":0.9,"overlay_color_normal":"#aabbcc","overlay_color_warning":"#dd5566","overlay_rtss_auto":True}})' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.sound_weekend_and_game_preferences_preserved_on_upgrade = $customConfig -eq 'True'
    $dailyConfig = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); print(c["daily_schedules"]=={"1":{"limit_seconds":13200,"warning_seconds":12000,"bedtime_minute":90}})' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.weekly_day_preferences_preserved_on_upgrade = $dailyConfig -eq 'True'
    $gameCaps = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); print(c["game_limits"]=={"test:hidden":1800})' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.per_game_limits_preserved_on_upgrade = $gameCaps -eq 'True'
    $renewals = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); print(c["budget_reset_overrides"]=={k:c["budget_reset_minute"] for k in ("shared-games","game:test:hidden")} and d.execute("SELECT SUM(seconds) FROM independent_budget_usage WHERE budget=? AND item=?",("quota:game:test:hidden","test:hidden")).fetchone()==(123.0,))' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.global_renewal_migrates_without_losing_consumed_time = $renewals -eq 'True'
    $redirect = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); p=c["restriction_plans"]["website-fixture"]["steps"][0]; print(p["break_mode"]=="redirect" and p["redirect_url"]=="https://example.org/break")' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.break_redirect_address_preserved_on_upgrade = $redirect -eq 'True'
    $earlyBreak = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); print(c["restriction_plans"]["website-fixture"]["steps"][0].get("allow_early_break") is True)' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.early_break_opt_in_preserved_on_upgrade = $earlyBreak -eq 'True'
    $localWebsite = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); r=next(r for r in c["wellbeing_rules"] if r["id"]=="local-fixture"); print(r["members"]==[{"kind":"site","value":"127.0.0.1:8766"}] and r["seconds"]==1800 and not r["enabled"])' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.local_website_port_preserved_on_upgrade = $localWebsite -eq 'True'
    $newTab = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); p=c["restriction_plans"]["website-fixture"]["steps"][1]; print(p["break_mode"]=="redirect" and p["redirect_url"]=="")' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.break_redirect_new_tab_preserved_on_upgrade = $newTab -eq 'True'
    $unified = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); p=c["restriction_plans"]["unified-fixture"]; print(p["steps"][0]["kind"]=="restrict" and p["extension_minutes"]==5 and p["close_confirmed"])' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.unified_restriction_preserved_on_upgrade = $unified -eq 'True'
    $typed = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); print(c["restriction_plans"]["unified-fixture"]["steps"][0]["targets"]=={"app":{"mode":"restrict","extension_minutes":2},"site":{"mode":"redirect","redirect_url":"https://example.org/rest"}})' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.independent_target_actions_preserved_on_upgrade = $typed -eq 'True'
    $zeroBudget = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); r=next(r for r in c["wellbeing_rules"] if r["id"]=="zero-fixture"); print(r["seconds"]==0 and r["enabled"] and "zero-fixture" not in c["restriction_plans"])' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.zero_budget_preserved_on_upgrade = $zeroBudget -eq 'True'
    $clockBudget = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); s=c["restriction_plans"]["website-fixture"]["steps"][2]; print(c["budget_active_days"]=={"website-fixture":[0,2,4],"game:test:hidden":[5,6]} and c["budget_usage_limits"]=={"website-fixture":False} and s["time_mode"]=="clock" and s["clock_minute"]==1320)' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.clock_only_budget_and_active_days_preserved = $clockBudget -eq 'True'
    $legacyRestriction = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); p=c["restriction_plans"]["legacy-fixture"]; print(p["steps"][0]["kind"]=="minimize" and p["extension_minutes"]==0 and not p["close_confirmed"])' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.previous_restriction_preserved_on_upgrade = $legacyRestriction -eq 'True'
    $budgetCountdown = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); print(c["game_overlays"]["test:hidden"]["overlay_rtss_auto"] is True and c["counter_overlays"]=={"website-fixture":{"overlay_font_size":31,"overlay_rtss_auto":False}})' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.budget_countdown_rtss_preserved_on_upgrade = $budgetCountdown -eq 'True'
    $memberCountdown = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); print(c["activity_overlays"]=={"site:example.com":{"overlay_enabled":True,"overlay_font_size":42,"overlay_x":0.3,"overlay_y":0.4}})' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.individual_member_countdown_preserved_on_upgrade = $memberCountdown -eq 'True'
    $overview = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); v=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("overview_view",)).fetchone()[0]); print(v=={"combine":True,"category":"games","period":"custom","scope":"local","detail_scope":"local","custom_start":"2026-10-01","custom_end":"2026-10-06","selected_day":"2026-10-03","search":"fixture"})' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.overview_view_preserved_on_upgrade = $overview -eq 'True'
    $scheduledConfig = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); print(c["scheduled_notifications"]==[{"id":"a"*32,"title":"Fixture reminder","text":"A custom message","icon":"preset:water","minute":875,"enabled":True,"trigger":"pomodoros","count":4,"timeout":0,"action":{"kind":"pomodoro","work":50,"short_break":10,"long_break":30,"rounds":4}}])' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.scheduled_notifications_preserved_on_upgrade = $scheduledConfig -eq 'True'
    $overrides = 'import json,sqlite3,sys; from gametime.model import Settings; from gametime.notification_rules import builtin; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); n=builtin(Settings(),"warning"); n.update(trigger="startup",action={"kind":"app","path":r"C:\Fixture\launch.exe"},timeout=45); print(c["notification_overrides"]=={"warning":n})' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.notification_override_trigger_action_and_duration_preserved = $overrides -eq 'True'
    $notificationAndFocus = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); read=lambda k:json.loads(d.execute("SELECT value FROM settings WHERE key=?",(k,)).fetchone()[0]); print(read("config")["removed_notifications"]==["session"] and read("focus_config")["block_groups"]==["games","budget:website-fixture"] and read("notification_editor_draft_v1")=={"builtin:warning":None})' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.notification_drafts_removals_and_focus_groups_survive_upgrade = $notificationAndFocus -eq 'True'
    $singleSession = 'import sqlite3,sys; from pathlib import Path; from gametime.store import Store; from gametime.focus import Focus; s=Store(Path(sys.argv[1])); f=Focus(s); print((f.settings.work,f.settings.short_break,f.settings.long_break,f.settings.rounds)==(37,0,0,0) and f.finished and not f.running and f.remaining==0 and f.completed_rounds==1); s.close()' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.single_session_zero_breaks_and_completed_state_survive_upgrade = $singleSession -eq 'True'
    $continuity = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); f=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("focus_timer",)).fetchone()[0]); print(f["continuity_token"]=="c"*32 and not f["continuity_running"] and d.execute("SELECT browser,seq,end FROM browser_journals WHERE stream=?",("a"*32,)).fetchone()==("brave",300,1762250000.0) and d.execute("SELECT start,end FROM continuity_coverage WHERE kind=? AND start=?",("activity",1762249900.0)).fetchone()==(1762249900.0,1762250000.0))' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.browser_receipts_coverage_and_timer_identity_survive_upgrade = $continuity -eq 'True'
    $report.browser_offline_components_bundled = (Test-Path -LiteralPath (Join-Path $app '_internal\gametime\browser_extension\continuity.js')) -and (Test-Path -LiteralPath (Join-Path $app '_internal\gametime\browser_extension\offline-view.js'))
    $explorerHistory = 'import sqlite3,sys; d=sqlite3.connect(sys.argv[1]); print(d.execute("SELECT seconds FROM activity_usage WHERE day=? AND kind=? AND key=?",("2026-01-01","app",r"c:\windows\explorer.exe")).fetchone()==(900.0,))' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.legacy_explorer_history_preserved_on_upgrade = $explorerHistory -eq 'True'


    $report.bedtime_preferences_preserved_on_upgrade = (Get-Content -LiteralPath $diag -Raw -Encoding UTF8 | ConvertFrom-Json).bedtime_minute -eq 30 -and (Get-Content -LiteralPath $diag -Raw -Encoding UTF8 | ConvertFrom-Json).bedtime_minimize
    $report.bedtime_budget_preference_preserved_on_upgrade = (Get-Content -LiteralPath $diag -Raw -Encoding UTF8 | ConvertFrom-Json).bedtime_caps_budget -eq $true
    $report.update_check_preference_preserved_on_upgrade = (Get-Content -LiteralPath $diag -Raw -Encoding UTF8 | ConvertFrom-Json).check_updates -eq $false
    $idleDiag=Get-Content -LiteralPath $diag -Raw -Encoding UTF8 | ConvertFrom-Json
    $report.idle_tracking_preference_preserved_on_upgrade = $idleDiag.pause_when_idle -eq $true -and $idleDiag.idle_timeout_seconds -eq 420 -and $idleDiag.media_prevents_idle -eq $true
    $repeatDelay = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); print(c["restriction_plans"]["website-fixture"]["steps"][-1]["session_choice"]["remember_minutes"]==15)' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.opening_repeat_delay_preserved_on_upgrade = $repeatDelay -eq 'True'

    $rtssConfig = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); print(c["overlay_rtss_auto"] is False and c["overlay_rtss_paths"]==[r"C:\Fixture\game.exe"])' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.rtss_selection_preserved_on_upgrade = $rtssConfig -eq 'True'
    $rtssDetails = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); print(c["overlay_rtss_details"] is False)' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.rtss_detail_preference_preserved_on_upgrade = $rtssDetails -eq 'True'
    $periods = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); c=json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0]); p=c["computer_periods"][0]; print(p["id"]=="computer-fixture" and p["name"]=="Fixture period" and p["values"]["bedtime_minute"]==1320 and p["values"]["bedtime_caps_budget"] is True)' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.independent_computer_period_preserved_on_upgrade = $periods -eq 'True'
    $trackingStartAfter = 'import sqlite3,sys; d=sqlite3.connect(sys.argv[1]); print(d.execute("SELECT value FROM settings WHERE key=?",("tracking_started_on",)).fetchone()[0])' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.tracking_start_preserved_on_upgrade = $trackingStartAfter -eq $trackingStart
    $upgradedHub = $shell.CreateShortcut($hubPath)
    $report.old_desktop_entries_consolidated = -not (Test-Path -LiteralPath $legacyDesktop) -and $upgradedHub.TargetPath -eq $exe -and $upgradedHub.Arguments.StartsWith('--hub ')
    $report.duplicate_startup_removed_on_upgrade = -not (Test-Path -LiteralPath $legacyStartupPath)
    $report.foreign_desktop_file_preserved = (Get-Content -LiteralPath $foreign) -eq 'preserve'
    $value = 'import sqlite3,sys; d=sqlite3.connect(sys.argv[1]); print(d.execute("SELECT hidden FROM game_preferences WHERE game_id=?",("test:hidden",)).fetchone()[0]); print(d.execute("SELECT seconds FROM usage WHERE game_id=?",("test:hidden",)).fetchone()[0])' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.upgrade_preserves_hidden_and_history = $value[0] -eq '1' -and [double]$value[1] -eq 123
    $excluded = 'import sqlite3,sys; d=sqlite3.connect(sys.argv[1]); print(d.execute("SELECT enabled FROM overrides WHERE game_id=?",("test:hidden",)).fetchone()==(0,))' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.upgrade_preserves_per_game_exclusions = $LASTEXITCODE -eq 0 -and $excluded -eq 'True'
    $clients = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); print(json.loads(d.execute("SELECT value FROM settings WHERE key=?",("launcher_clients",)).fetchone()[0])=={"version":1,"clients":[]})' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.upgrade_preserves_remembered_launchers = $LASTEXITCODE -eq 0 -and $clients -eq 'True'
    $computerName = 'import json,sqlite3,sys; d=sqlite3.connect(sys.argv[1]); print(json.loads(d.execute("SELECT value FROM settings WHERE key=?",("config",)).fetchone()[0])["statistics_device_name"]=="Fixture Desktop")' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.upgrade_preserves_computer_name = $LASTEXITCODE -eq 0 -and $computerName -eq 'True'
    $deviceAlias = 'import sqlite3,sys; from gametime.statistics_sync import local_group; d=sqlite3.connect(sys.argv[1]); print(d.execute("SELECT value FROM settings WHERE key=?",("statistics_device_alias:"+local_group("1"*32)+":"+"a"*32,)).fetchone()==("Fixture Laptop",))' | & $PythonPath -B - (Join-Path $data 'usage.sqlite3')
    $report.upgrade_preserves_linked_computer_name = $LASTEXITCODE -eq 0 -and $deviceAlias -eq 'True'
    $report.backup_created = @(Get-ChildItem -LiteralPath (Join-Path $data 'backups') -Filter 'before-*' -Directory).Count -gt 0
    $report.foreign_startup_preserved_on_upgrade = (Get-ItemProperty -LiteralPath $runKey).PSObject.Properties[$sentinelName].Value -eq $sentinelValue
    $validManifestText = Get-Content -LiteralPath (Join-Path $app 'bundle-install.json') -Raw -Encoding UTF8
    $outsideFile = Join-Path $taskRoot 'escape-sentinel.txt'
    'outside sentinel' | Set-Content -LiteralPath $outsideFile
    $unsafeManifest = $validManifestText | ConvertFrom-Json
    $unsafeManifest.Files += [PSCustomObject]@{Path='..\escape-sentinel.txt';SHA256=(Get-FileHash -LiteralPath $outsideFile).Hash}
    $unsafeManifest | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $app 'bundle-install.json') -Encoding UTF8
    try {
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $setup -InstallDir $app -DataDir $data -GamesRoot $games -DesktopDir $desktop -StartupName $name -Quiet -NoStart
        $report.unsafe_obsolete_path_rejected = $LASTEXITCODE -ne 0
        $report.outside_file_preserved = (Get-Content -LiteralPath $outsideFile) -eq 'outside sentinel'
    } finally { $validManifestText | Set-Content -LiteralPath (Join-Path $app 'bundle-install.json') -Encoding UTF8 }
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $app 'uninstall-bundled.ps1') -Quiet
    if ($LASTEXITCODE -ne 0) { throw 'Uninstall failed.' }
    $report.program_removed = -not (Test-Path -LiteralPath $exe)
    $report.startup_removed = -not (Get-ItemProperty -LiteralPath $runKey).PSObject.Properties[$name]
    $report.foreign_startup_preserved_on_uninstall = (Get-ItemProperty -LiteralPath $runKey).PSObject.Properties[$sentinelName].Value -eq $sentinelValue
    $report.apps_and_shortcut_removed = -not (Test-Path -LiteralPath $programLink) -and -not (Test-Path -LiteralPath ('HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\' + $name))
    $report.data_and_foreign_files_preserved = (Test-Path -LiteralPath (Join-Path $data 'usage.sqlite3')) -and (Test-Path -LiteralPath (Join-Path $data 'keep.txt')) -and (Test-Path -LiteralPath (Join-Path $app 'user-note.txt'))
    $report.hub_icon_kept_after_monitor_uninstall = Test-Path -LiteralPath $hubIcon
    $report.integrated_app_shortcut_removed_on_uninstall = -not (Test-Path -LiteralPath $hubPath) -and (Test-Path -LiteralPath $foreign)
    if (@($report.Values | Where-Object { $_ -ne $true }).Count) { throw 'One or more bundle checks failed.' }
} catch {
    $report.error = $_ | Out-String
} finally {
    $startupRegistry = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Software\Microsoft\Windows\CurrentVersion\Run', $true)
    try {
        $startupRegistry.DeleteValue($sentinelName, $false)
        foreach ($originalName in $originalStartup.Keys) {
            # A failed regression test must still recover any erased real values.
            if ($null -eq $startupRegistry.GetValue($originalName,$null)) {
                $startupRegistry.SetValue($originalName,$originalStartup[$originalName].Value,$originalStartup[$originalName].Kind)
            }
        }
    } finally { $startupRegistry.Dispose() }
    $ReportPath = [IO.Path]::GetFullPath($ReportPath)
    New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($ReportPath)) -Force | Out-Null
    $report | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $ReportPath -Encoding UTF8
    # Keep an error's isolated files for diagnosis; no real games were touched.
    if (-not $report.error -and [IO.Path]::GetFullPath($taskRoot).StartsWith([IO.Path]::GetFullPath($env:TEMP) + '\', [StringComparison]::OrdinalIgnoreCase)) {
        Remove-Item -LiteralPath $taskRoot -Recurse -Force
    }
}
if ($report.error) { throw $report.error }
