param([ValidateSet('Measure','Trim','Stop','Inspect','Compact','Start')][string]$Stage='Measure')
$ErrorActionPreference='Stop'
$Vhd='C:\Users\halco\AppData\Local\Packages\CanonicalGroupLimited.Ubuntu_79rhkp1fndgsc\LocalState\ext4.vhdx'
$Root=$PSScriptRoot
function Measure {
 [pscustomobject]@{Utc=[DateTime]::UtcNow.ToString('o');CFree=(Get-PSDrive C).Free;VhdLength=(Get-Item -LiteralPath $Vhd).Length;VFree=(Get-PSDrive V).Free} | ConvertTo-Json | Tee-Object -FilePath "$Root\measure-$Stage-$([DateTime]::UtcNow.ToString('yyyyMMddTHHmmss')).json"
}
function Identity {
 $regs=@(Get-ChildItem HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss | ForEach-Object {Get-ItemProperty $_.PSPath} | Where-Object {$_.DistributionName -eq 'Ubuntu'})
 if($regs.Count -ne 1){throw 'Ambiguous Ubuntu registration'}
 $path=Join-Path ([Environment]::ExpandEnvironmentVariables($regs[0].BasePath).Replace('\\?\','')) 'ext4.vhdx'
 if([IO.Path]::GetFullPath($path) -ne $Vhd){throw 'Ubuntu disk path mismatch'}
 $s=[IO.File]::Open($Vhd,'Open','Read','ReadWrite')
 try{$b=New-Object byte[] 8; if($s.Read($b,0,8) -ne 8 -or [Text.Encoding]::ASCII.GetString($b) -ne 'vhdxfile'){throw 'Not VHDX'}}finally{$s.Dispose()}
}
function Gate {
 Identity
 $g=Get-Content -LiteralPath "$Root\authorization.json" -Raw | ConvertFrom-Json
 foreach($k in 'Authorized','E4AuditPass','AllAgentsPaused','ThorStopped','FinalBackupVerified') {if($g.$k -ne $true){throw "Missing clearance: $k"}}
 if(-not $g.E4Evidence -or -not $g.AuthorizationEvidence){throw 'Missing evidence references'}
 if([DateTime]::UtcNow-[DateTime]::Parse($g.Utc).ToUniversalTime() -gt [TimeSpan]::FromHours(1)){throw 'Clearance expired'}
}
function Stopped {
 $running=(& wsl.exe --list --running --quiet | Out-String).Replace([string][char]0,'')
 if($LASTEXITCODE -ne 0 -or $running.Trim()){throw "WSL running: $running"}
}
function Admin {
 $p=New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
 if(-not $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'Explicitly authorized elevated shell required; no automatic elevation'}
}
function Ready {
 & wsl.exe -d Ubuntu -- python3 /home/icasula/e2-t965-nro83/tests/t973/ready.py
 if($LASTEXITCODE -ne 0){throw 'Guest jobs, source state or backups not ready'}
}
switch($Stage){
 Measure {Identity;Measure}
 Trim {Gate;Ready;Measure;& wsl.exe -d Ubuntu -u root -- fstrim -v /;if($LASTEXITCODE -ne 0){throw 'TRIM failed'}}
 Stop {Gate;Ready;& wsl.exe -d Ubuntu -- sync;if($LASTEXITCODE -ne 0){throw 'sync failed'};& wsl.exe --shutdown;if($LASTEXITCODE -ne 0){throw 'shutdown failed'};Stopped;Measure}
 Inspect {Gate;Admin;Stopped;& diskpart.exe /s "$Root\inspect.diskpart.txt" | Tee-Object "$Root\diskpart-inspect.log";if($LASTEXITCODE -ne 0){throw 'Inspect failed'}}
 Compact {
  Gate;Admin;Stopped
  $g=Get-Content "$Root\authorization.json" -Raw | ConvertFrom-Json
  if($g.DetailPath -ne $Vhd -or $g.DetailType -ne 'Dynamic' -or $g.DetailDetached -ne $true -or $g.DetailNoParent -ne $true){throw 'Review exact path, dynamic type, detached state and no parent first'}
  if((Get-FileHash "$Root\diskpart-inspect.log").Hash -ne $g.DetailLogSHA256){throw 'Detail review hash mismatch'}
  $f=[IO.File]::Open($Vhd,'Open','Read','None');$f.Dispose()
  Measure;& diskpart.exe /s "$Root\compact.diskpart.txt" | Tee-Object "$Root\diskpart-compact.log"
  if($LASTEXITCODE -ne 0){throw 'Compact failed; preserve logs and stop'};Measure
 }
 Start {Gate;Stopped;& wsl.exe -d Ubuntu -- sh -c 'findmnt -n -o SOURCE,FSTYPE,OPTIONS /; df -B1 /; test -r /home/icasula/e2-t965-nro83/out/t965/receipt.json';if($LASTEXITCODE -ne 0){throw 'Restart check failed'};Measure}
}
