$ErrorActionPreference='Stop'
$root=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
foreach($line in (& cmd.exe /d /c (Join-Path $PSScriptRoot 'env.cmd'))){if($line -match '^([^=]+)=(.*)$'){[Environment]::SetEnvironmentVariable($matches[1],$matches[2],'Process')}}
$out=Join-Path $root 'out/t772';$b=Join-Path $out 'build';$result=@();$objectRoot=$root.Replace('\','/').Replace(':','_')
Push-Location $b
$ErrorActionPreference='Continue'
foreach($name in @('main','backend','readback')){
 $commands=& 'C:\Users\halco\miniconda3\Scripts\ninja.exe' -t commands "CMakeFiles/shadps4.dir/$objectRoot/out/t772/harness/$name.cpp.obj"
 & cmd.exe /d /c $commands[-1] *> "$out/$name-direct.log"
 $rc=$LASTEXITCODE;$result+=@{unit=$name;exit=$rc};Write-Output "$name rc=$rc"
 Select-String -Path "$out/$name-direct.log" -Pattern 'error:|fatal error' | ForEach-Object Line
}
Pop-Location
$result | ConvertTo-Json | Set-Content -LiteralPath "$out/harness-compile.json"
if(@($result | Where-Object exit -ne 0).Count){exit 1}
