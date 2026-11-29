param(
    [string]$Adb = 'C:\Users\halco\AppData\Local\Android\Sdk\platform-tools\adb.exe',
    [string]$Serial = 'ff1a3e43',
    [string]$ElfPath = (Join-Path $PSScriptRoot 'lift-host-t969'),
    [string]$ManifestPath = (Join-Path $PSScriptRoot 'manifest.json')
)
$ErrorActionPreference = 'Stop'
$manifest = Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
if ($manifest.task -ne 'T969' -or $manifest.FAST_HLE -ne 1) { throw 'Unexpected manifest' }
$expected = $manifest.binary_sha256
$control = $manifest.control_binary_sha256
$localHash = (Get-FileHash -LiteralPath $ElfPath -Algorithm SHA256).Hash.ToLowerInvariant()
if ($localHash -ne $expected) { throw 'Local executable hash mismatch' }
$remote = '/data/local/tmp/me1-bank/lift-host-t935'
$staged = "$remote.t969-new"
$remoteLine = & $Adb -s $Serial shell "sha256sum $remote"
if ($LASTEXITCODE -ne 0) { throw 'Cannot verify installed executable' }
$installed = (($remoteLine -join "`n").Trim() -split '\s+')[0]
if ($installed -eq $expected) { Write-Output "Already installed: $expected"; exit 0 }
if ($installed -ne $control) { throw "Unexpected installed executable: $installed" }
& $Adb -s $Serial push $ElfPath $staged
if ($LASTEXITCODE -ne 0) { throw 'Executable push failed' }
$remoteLine = & $Adb -s $Serial shell "sha256sum $staged"
if ($LASTEXITCODE -ne 0) { throw 'Cannot verify staged executable' }
$stagedHash = (($remoteLine -join "`n").Trim() -split '\s+')[0]
if ($stagedHash -ne $expected) { throw 'Staged executable hash mismatch; original retained' }
& $Adb -s $Serial shell "chmod 755 $staged && mv $staged $remote && sha256sum $remote"
if ($LASTEXITCODE -ne 0) { throw 'Executable replacement failed' }
$remoteLine = & $Adb -s $Serial shell "sha256sum $remote"
if ($LASTEXITCODE -ne 0 -or (($remoteLine -join "`n").Trim() -split '\s+')[0] -ne $expected) { throw 'Final installed hash mismatch' }
Write-Output "Installed T969 executable only: $expected; game has not been launched."
