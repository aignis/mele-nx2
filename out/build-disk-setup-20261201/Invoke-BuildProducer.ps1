param(
    [Parameter(Mandatory=$true)][ValidatePattern('^t[0-9]+(-[a-z0-9-]+)?$')][string]$Task,
    [Parameter(Mandatory=$true)][string[]]$Command
)
. "$PSScriptRoot\Common.ps1"
Assert-Space
$s = Read-State
Helper icasula (@('produce', $s.uuid, $Task) + $Command)
