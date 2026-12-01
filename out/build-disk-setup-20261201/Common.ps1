Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$DiskPath = 'V:\wsl-build\me1-build.vhdx'
$StatePath = Join-Path $PSScriptRoot 'build-disk-state.json'
function Assert-Admin {
    $p = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
    if (-not $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Administrator PowerShell required' }
}
function Assert-Space {
    foreach ($d in 'C','V') { if ((Get-PSDrive $d).Free -lt 40000000000) { throw "Less than 40 GB free on ${d}:" } }
}
function Helper([string]$UserName, [string[]]$Arguments) {
    $source = Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'disk.py')
    $result = $source | & wsl.exe -d Ubuntu -u $UserName -- python3 - @Arguments
    if ($LASTEXITCODE -ne 0) { throw "WSL helper failed: $LASTEXITCODE" }
    return ($result -join "`n").Trim()
}
function Encode([string]$Value) { return [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($Value)) }
function Read-State {
    $s = Get-Content -Raw -LiteralPath $StatePath | ConvertFrom-Json
    if ($s.path -cne $DiskPath -or $s.bytes -ne 149999845376 -or $s.uuid -notmatch '^[0-9a-fA-F-]{36}$') { throw 'Invalid UUID state' }
    return $s
}
