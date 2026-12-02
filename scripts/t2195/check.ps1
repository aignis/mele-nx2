$ErrorActionPreference = 'Stop'
$generator = 'C:/src/PS4Recomp-e1-native-compose'
$output = 'V:/masseffect/me1-sw2/out/t2195-pf-liveness'
$recipe = 'V:/masseffect/me1-sw2/out/wt-e2-fixed/metadata/tasks/T2190/recipe.json'
New-Item -ItemType Directory -Force $output | Out-Null
Push-Location $generator
try {
    $commit = (git rev-parse HEAD).Trim()
    $status = @(git status --porcelain)
    if ($status.Count -ne 0) { throw 'Generator must be clean' }
    $checks = @()
    foreach ($check in @(
        @{Name='disasm'; Args=@('test','-count=1','-v','./pkg/disasm')},
        @{Name='lifter'; Args=@('test','-count=1','./pkg/lifter')},
        @{Name='vet'; Args=@('vet','./pkg/disasm')},
        @{Name='allocations'; Args=@('build','-gcflags=-m','./pkg/disasm')}
    )) {
        $log = Join-Path $output ($check.Name + '.log')
        $goArgs = $check.Args
        $ErrorActionPreference = 'Continue'
        & go @goArgs > $log 2>&1
        $code = $LASTEXITCODE
        $ErrorActionPreference = 'Stop'
        $checks += @{command=(@('go') + $goArgs); exit_code=$code; log=$log; sha256=(Get-FileHash $log -Algorithm SHA256).Hash.ToLowerInvariant()}
        if ($code -ne 0) { throw "Check failed: $($check.Name)" }
    }
    $sources = @()
    foreach ($name in @('pkg/disasm/carry_liveness.go','pkg/disasm/cfg.go','pkg/disasm/parity_liveness.go','pkg/disasm/parity_liveness_test.go','pkg/lifter/arm64_lifter_fp.go','pkg/lifter/arm64_lifter_alu.go','pkg/lifter/arm64_lifter_ext.go')) {
        $sources += @{path=$name; sha256=(Get-FileHash $name -Algorithm SHA256).Hash.ToLowerInvariant()}
    }
    if ((git rev-parse HEAD).Trim() -ne $commit -or @(git status --porcelain).Count -ne 0) { throw 'Generator changed during checks' }
    $receipt = @{
        task='T2195'; continues='T2186'; status='PARTIAL_ANALYSIS_TESTED_NO_CANDIDATE'; utc=[DateTime]::UtcNow.ToString('o')
        generator=@{repository='https://github.com/aignis/PS4Recomp'; commit=$commit; baseline='d1821bde3019f8d40ba2ac9315d518ff52771827'; clean=$true; sources=$sources}
        reference_recipe=@{path=$recipe; sha256=(Get-FileHash $recipe -Algorithm SHA256).Hash.ToLowerInvariant()}
        checks=$checks; directed_parity_cases=16
        changes=@('Adds ParityDead to the existing CF/OF fixed-point analysis; CF/OF behavior unchanged.', 'PF readers, calls, unknown continuations and exits remain live. Unknown/undefined PF is not used as a killer.', 'Emitter unchanged; no PF calculation has been removed.')
        unresolved=@('T2190 records 464 inherited corpus objects without accredited generator version.', 'Inspected T1783 generator explicitly does not model integer PF: arm64_lifter_alu.go LAHF and arm64_lifter_ext.go PUSHFQ; PF only represented in V after FP compares.', 'arm64_lifter_fp.go fpCompareFlags emits AXFLAG, incompatible with the accepted A78C policy. This is pre-existing and untouched.', 'Need to identify the effective generator/PF emission provider and its existing no-FlagM2 transformation before claiming PF-only regeneration/equivalence.')
        regenerated_objects=0; candidate_created=$false; thor_run=$false; ftp=$false
        limits=@('No corpus equivalence, ISA, QEMU or Thor verdict; analysis tests only.', 'F2/F2a inputs and artifacts untouched; no generator replacement authorized by this partial receipt.')
    }
    $receipt | ConvertTo-Json -Depth 12 | Set-Content -Encoding UTF8 (Join-Path $output 'receipt.json')
    Write-Output "PARTIAL_ANALYSIS_TESTED_NO_CANDIDATE $commit"
} finally {
    Pop-Location
}
