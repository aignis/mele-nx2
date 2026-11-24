param([Parameter(Mandatory=$true)][string]$Source, [Parameter(Mandatory=$true)][string]$Output)
$ErrorActionPreference = 'Stop'
$src = [IO.Path]::GetFullPath($Source).TrimEnd('\','/')
$out = [IO.Path]::GetFullPath($Output).TrimEnd('\','/')
if ($src -eq $out -or $out.StartsWith($src + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Output must be outside the source tree' }
$fixed = Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'fixed-511-hashes.json') | ConvertFrom-Json
if ($fixed.Count -ne 511) { throw 'Reference manifest must contain 511 entries' }
foreach ($entry in $fixed) {
    $file = Join-Path $src $entry.relative
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing: $($entry.relative)" }
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $file).Hash -ne $entry.sha256) { throw "Mismatch: $($entry.relative)" }
}
$all = Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'input-hashes.json') | ConvertFrom-Json
foreach ($entry in $all.PSObject.Properties) {
    $file = Join-Path $src $entry.Name
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing: $($entry.Name)" }
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $file).Hash -ne $entry.Value) { throw "Mismatch: $($entry.Name)" }
}
$actualCount = @(Get-ChildItem -LiteralPath $src -File -Recurse -Force).Count
if ($actualCount -ne 574 -or @($all.PSObject.Properties).Count -ne 574) { throw "Expected exactly 574 source files; found $actualCount" }
Write-Output 'SOURCE_IDENTITIES_PASS fixed=511 all=574'
