param(
    [ValidateSet('checkpoint','extremes','time','film')][string] $Phase='film'
)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root
$blenderExe='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$projectPython=Join-Path $root '.venv/Scripts/python.exe'
$scene=Join-Path $root 'deliver/Mode Switch.blend'
$stateFile=Join-Path $root "board/queue-$Phase.json"
$lockFile=Join-Path $root 'renders/queue.lock'
$env:PYTHONIOENCODING='utf-8'
function Record([string]$status,[string]$task) {
    [IO.File]::WriteAllText($stateFile,(@{pid=$PID;phase=$Phase;status=$status;task=$task;time=(Get-Date -Format o)} | ConvertTo-Json))
}
function Run-Step([string]$label,[string]$exe,[string[]]$argv) {
    Record 'running' $label
    $log=Join-Path $root "board/queue-$Phase-$label.log"
    # Native stderr can contain Blender deprecation notices on successful runs.
    $savedPreference=$ErrorActionPreference
    $ErrorActionPreference='Continue'
    & $exe @argv *> $log
    $code=$LASTEXITCODE
    $ErrorActionPreference=$savedPreference
    if ($code -ne 0) { throw "$label exited with $code. See $log" }
}
function Render-Step([string]$label,[string[]]$opts) {
    Run-Step $label $blenderExe (@('-b',$scene,'--python-exit-code','1','--python','scripts/render.py','--')+$opts)
}
$lock=$null
try {
    Record 'waiting' 'project render queue'
    while ($null -eq $lock) {
        try {
            $lock=[IO.File]::Open($lockFile,[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
        } catch [IO.IOException] {
            Start-Sleep -Seconds 10
        }
    }
    # A manually launched render may predate this queue. Wait for its process to finish.
    Record 'waiting' 'existing render'
    do {
        $existing=@(Get-CimInstance Win32_Process -Filter "Name='blender.exe'" | Where-Object {
            $_.CommandLine -match 'scripts[/\\]render\.py'
        })
        if ($existing.Count -gt 0) { Start-Sleep -Seconds 12 }
    } while ($existing.Count -gt 0)
    if ($Phase -eq 'checkpoint') {
        Run-Step 'replay' $blenderExe @('-b','renders/cache/car.blend','--python-exit-code','1','--python','scripts/build_replay.py')
        Render-Step 'tracking' @('--track','--track2d')
        Render-Step 'updated-contact' @('--stage','contact','--force','--frames','24','30','36','42','102','108','114')
        Render-Step 'contact' @('--stage','contact')
        Run-Step 'boards' $projectPython @('scripts/boards.py','--lookdev','--contact')
    }
    if ($Phase -eq 'extremes') {
        Render-Step 'extremes' @('--stage','extremes')
        Run-Step 'boards' $projectPython @('scripts/boards.py','--extremes')
    }
    if ($Phase -eq 'time') {
        Render-Step 'full-size-checks' @('--stage','production','--frames','0','40','90','150','210','252','370','382','383','384')
    }
    if ($Phase -eq 'film') {
        Render-Step 'full-size-checks' @('--stage','production','--frames','0','40','90','150','210','252','370','382','383','384')
        Run-Step 'estimate-seam' $projectPython @('scripts/time_estimate.py')
        $estimate=Get-Content -LiteralPath 'board/hero-estimate.json' -Raw | ConvertFrom-Json
        if ($estimate.projected_render_hours -gt 8) { throw "Measured full-resolution projection exceeds eight hours. See board/hero-estimate.json." }
        Render-Step 'production' @('--stage','production')
        Render-Step 'stills' @('--stage','stills')
        Run-Step 'hud' $projectPython @('scripts/hud.py')
        Run-Step 'stills-cover' $projectPython @('scripts/finish_stills.py')
        Run-Step 'encode' $projectPython @('scripts/finish.py','--preset','medium','--threads','4')
        Run-Step 'qa' $projectPython @('scripts/film_qa.py')
        Run-Step 'report' $projectPython @('scripts/production_report.py')
    }
    Record 'complete' $Phase
} catch {
    Record 'error' $_.Exception.Message
    throw
} finally {
    if ($lock) { $lock.Dispose() }
}
