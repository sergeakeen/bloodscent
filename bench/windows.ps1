# Tries bloodscent on a real Windows PC, in about three minutes, with its own index and made-up files
# in a folder under %TEMP%. Your own index and documents aren't touched. From the folder with both .exe files:
#   powershell -ExecutionPolicy Bypass -File windows.ps1
# Writes bloodscent-windows-test.txt next to the programs. A window opens and closes by itself 15 times.
param([string]$Bin = (Get-Location).Path, [int]$Files = 3000, [int]$Starts = 15)
$X = Join-Path $Bin 'bloodscent.exe'; $Win = Join-Path $Bin 'bloodscent-window.exe'; $Out = Join-Path $Bin 'bloodscent-windows-test.txt'
foreach ($p in $X, $Win) { if (-not (Test-Path $p)) { Write-Host "Not found: $p"; exit 2 } }
$Work = Join-Path $env:TEMP ('bloodscent-test-' + [guid]::NewGuid().ToString('N').Substring(0, 8)); $Small = "$Work\a"; $Large = "$Work\b"; $Db = "$Work\i.db"
New-Item -ItemType Directory $Small, $Large | Out-Null; $script:Bad = 0; $script:Lines = @()
function Say($s) { Write-Host $s; $script:Lines += $s }
function Check($name, $good, $info) { if ($good) { Say "ok    $name  $info" } else { $script:Bad++; Say "FAIL  $name  $info" } }
function Ask($q) { $o = & $X search $q --json --db $Db 2>&1 | Out-String; $c = $LASTEXITCODE; $n = -1; if ($o -match '"files_found":(\d+)') { $n = [int]$Matches[1] }; @{ Code = $c; Files = $n; Text = $o.Trim() } }
function Middle($v) { $s = @($v | Sort-Object); [math]::Round($s[[int][math]::Floor($s.Count / 2)]) }
try {
    $os = Get-CimInstance Win32_OperatingSystem; $cpu = (Get-CimInstance Win32_Processor | Select-Object -First 1).Name
    Say (& $X --version | Out-String).Trim(); Say "$($os.Caption) $($os.Version), $cpu"
    $words = 'contract invoice error data function return market river engine window paper silver garden letter number system report winter morning question'.Split(' '); $r = New-Object Random 7
    1..30 | ForEach-Object { [IO.File]::WriteAllText("$Small\$_.txt", "marmalade $_") }
    1..$Files | ForEach-Object { $w = for ($k = 0; $k -lt 300; $k++) { $words[$r.Next($words.Count)] }; [IO.File]::WriteAllText("$Large\$_.txt", ($w -join ' ') + " number$_") }
    & $X index $Small --db $Db | Out-Null; Check 'first folder' ((Ask 'marmalade').Files -eq 30) ''

    # Others search while one program indexes: none may hear that the index is in use.
    $t = [Diagnostics.Stopwatch]::StartNew(); $p = Start-Process $X -ArgumentList 'index', "`"$Large`"", '--db', "`"$Db`"" -PassThru -WindowStyle Hidden; $null = $p.Handle; $n = 0; $lost = @(); $slow = 0
    while (-not $p.HasExited -and $t.Elapsed.TotalSeconds -lt 120) { $s = [Diagnostics.Stopwatch]::StartNew(); $a = Ask 'marmalade'; $n++; $slow = [math]::Max($slow, $s.ElapsedMilliseconds); if ($a.Files -ne 30) { $lost += "$($a.Code) $($a.Text)" } }
    $p.WaitForExit(); Check "indexing $Files files" ($p.ExitCode -eq 0) "$([math]::Round($t.Elapsed.TotalSeconds, 1)) s"
    Check 'searches meanwhile' ($lost.Count -eq 0 -and $n -gt 0) "$n, $($lost.Count) failed, slowest $slow ms $($lost | Select-Object -First 2)"
    $a = Ask "number$Files"; Check 'last file found' ($a.Files -eq 1) $a.Text.Substring(0, [math]::Min(150, $a.Text.Length))

    $times = 1..15 | ForEach-Object { [IO.File]::WriteAllText("$Small\9.txt", "periwinkle$_ marmalade"); (Measure-Command { & $X index $Small --db $Db | Out-Null }).TotalMilliseconds; if ((Ask "periwinkle$_").Files -ne 1) { $lost += "periwinkle$_" } }
    Check 'changed files found' (-not ($lost -match 'periwinkle')) ''; Say "      one changed file, whole command: median $(Middle $times) ms, worst $([math]::Round(($times | Measure-Object -Maximum).Maximum)) ms"
    Say "      a search, whole command: median $(Middle (1..20 | ForEach-Object { (Measure-Command { Ask 'silver garden' }).TotalMilliseconds })) ms"
    [IO.File]::WriteAllText("$Small\locked.txt", 'zeppelin'); $f = [IO.File]::Open("$Small\locked.txt", 'Open', 'ReadWrite', 'None')
    & $X index $Small --db $Db | Out-Null; $c = $LASTEXITCODE; $f.Close(); Check 'a file another program holds' ((Ask 'marmalade').Files -eq 30) "exit $c"
    & $X index $Small --db $Db | Out-Null; Check 'found once it is free' ((Ask 'zeppelin').Files -eq 1) ''

    # The window over and over, with files changing and searches from outside.
    $env:BLOODSCENT_DB = $Db; $died = @(); $lost = @(); $peak = 0
    1..$Starts | ForEach-Object {
        $w = Start-Process $Win -PassThru; $null = $w.Handle; Start-Sleep -Milliseconds 1500; [IO.File]::WriteAllText("$Small\w$_.txt", "tangerine marmalade$_"); $a = Ask 'silver'; if ($a.Files -lt 1) { $lost += "$($a.Code) $($a.Text)" }; Start-Sleep -Milliseconds 1500
        if ($w.HasExited) { $died += "start ${_}: ended by itself with $($w.ExitCode)" } else { $w.Refresh(); $peak = [math]::Max($peak, $w.PeakWorkingSet64); $null = $w.CloseMainWindow(); if (-not $w.WaitForExit(10000)) { $died += "start ${_}: did not close"; $w.Kill() } elseif ($w.ExitCode -ne 0) { $died += "start ${_}: closed with $($w.ExitCode)" } }
    }
    Check "window started and closed $Starts times" ($died.Count -eq 0) "$($died -join '; ') most memory $([math]::Round($peak / 1MB)) MB"
    Check 'searches beside the window' ($lost.Count -eq 0) ($lost | Select-Object -First 2)
    & $X update --db $Db | Out-Null; Check 'files made meanwhile' ((Ask 'tangerine').Files -eq $Starts) ''
    & $X forget $Large --db $Db | Out-Null; $mb = [math]::Round((Get-ChildItem "$Db*" | Measure-Object Length -Sum).Sum / 1MB, 1); Check 'forget gives the space back' ((Ask 'silver').Files -lt 1 -and $mb -lt 5) "$mb MB left"
} catch { $script:Bad++; Say "FAIL  the test itself: $_" } finally {
    Say $(if ($script:Bad) { "$($script:Bad) FAILED" } else { 'all good' }); [IO.File]::WriteAllLines($Out, [string[]]$script:Lines); Remove-Item $Work -Recurse -Force -ErrorAction SilentlyContinue; Write-Host "Written to $Out"
}
exit [int]($script:Bad -gt 0)
