. "$PSScriptRoot\Common.ps1"
Assert-Admin
Assert-Space
$s = Read-State
if (-not (Test-Path -LiteralPath $DiskPath -PathType Leaf)) { throw 'VHDX missing' }
& wsl.exe --mount --vhd $DiskPath --bare
if ($LASTEXITCODE -ne 0) { throw 'Attach failed or already attached: inspect manually; no ignored error or formatting' }
Helper root @('mount', $s.uuid)
