. "$PSScriptRoot\Common.ps1"
Assert-Admin
Assert-Space
if (Test-Path -LiteralPath $DiskPath) { throw 'VHDX already exists; creation aborted' }
if (Test-Path -LiteralPath $StatePath) { throw 'State already exists; creation aborted' }
$before = Encode (Helper root @('snapshot'))
New-Item -ItemType Directory -Force -Path 'V:\wsl-build' | Out-Null
# DiskPart maximum in MiB: 143051 * 1048576 < 150000000000.
$commands = "create vdisk file=`"$DiskPath`" maximum=143051 type=expandable`r`nexit`r`n"
$commands | & diskpart.exe
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $DiskPath -PathType Leaf)) { throw 'DiskPart failed; inspect manually, never auto-retry' }
& wsl.exe --mount --vhd $DiskPath --bare
if ($LASTEXITCODE -ne 0) { throw 'Attach failed; preserve disk for review' }
$evidence = Helper root @('inspect', $before)
Write-Host "VHDX: $DiskPath ; virtual bytes: 149999845376"
Write-Host $evidence
$chosen = $evidence | ConvertFrom-Json
$phrase = "FORMAT $($chosen.device) $($chosen.bytes)"
$answer = Read-Host "Write exactly [$phrase] to authorize formatting this empty device"
if ($answer -cne $phrase) { throw 'Written confirmation mismatch; no formatting performed' }
# Confirmation is passed encoded: native PowerShell argument quoting cannot alter it.
$uuid = Helper root @('format', $before, (Encode $evidence), (Encode $answer))
if ($uuid -notmatch '^[0-9a-fA-F-]{36}$') { throw 'Invalid UUID; preserve disk and inspect manually' }
$state = @{path=$DiskPath; bytes=149999845376; uuid=$uuid; createdUtc=[DateTime]::UtcNow.ToString('o')} | ConvertTo-Json
$stream = [IO.File]::Open($StatePath,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
try { $data=[Text.Encoding]::UTF8.GetBytes($state); $stream.Write($data,0,$data.Length) } finally { $stream.Dispose() }
Helper root @('mount', $uuid)
