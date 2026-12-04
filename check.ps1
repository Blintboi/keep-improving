param(
    [string]$PythonPath='',
    [ValidateSet('all','desktop','android')][string]$Platform='all',
    [switch]$Core,
    [string]$ReportDir=''
)
$ErrorActionPreference='Stop'
if (-not $PythonPath) {
    foreach ($candidate in @('build\venv-security\Scripts\python.exe','.venv\Scripts\python.exe')) {
        $path=Join-Path $PSScriptRoot $candidate
        if (Test-Path -LiteralPath $path) { $PythonPath=$path; break }
    }
    if (-not $PythonPath) { $PythonPath='python.exe' }
}
$checkArgs=@('-X','utf8','-B',(Join-Path $PSScriptRoot 'scripts\check_regressions.py'),'--platform',$Platform)
if ($Core) { $checkArgs+='--core' }
if ($ReportDir) { $checkArgs+=@('--report-dir',$ReportDir) }
& $PythonPath @checkArgs
exit $LASTEXITCODE
