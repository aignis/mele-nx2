param(
 [Parameter(Mandatory=$true)][string]$Output,
 [string]$Decoder="C:/src/PS4Recomp",
 [string]$Game="V:/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1/LTCG-BioGame.elf"
)
$ErrorActionPreference="Stop"
if (Test-Path -LiteralPath $Output) { throw "Use a new output directory to preserve evidence" }
$revision=(& git -C $Decoder rev-parse HEAD).Trim()
if ($revision -ne "4516e7a6b476ab149c8143f47bee4289a14f9aed") { throw "Decoder revision changed" }
New-Item -ItemType Directory -Path $Output | Out-Null
# Export the committed decoder; leave the upstream working tree untouched.
& git -C $Decoder archive --format=tar -o "$Output/decoder.tar" HEAD pkg/disasm pkg/elfloader vendor go.mod go.sum
if ($LASTEXITCODE) { throw "Decoder export failed" }
New-Item -ItemType Directory -Path "$Output/decoder" | Out-Null
& tar -xf "$Output/decoder.tar" -C "$Output/decoder"
if ($LASTEXITCODE) { throw "Decoder extraction failed" }
$Decoder="$Output/decoder"

Copy-Item -LiteralPath "$PSScriptRoot/main.go","$PSScriptRoot/main_test.go" -Destination $Output
Copy-Item -LiteralPath "$Decoder/vendor/golang.org/x/arch" -Destination "$Output/arch" -Recurse
Set-Content -LiteralPath "$Output/arch/go.mod" -Value "module golang.org/x/arch`n`ngo 1.27.1"
$module="module t1087`n`ngo 1.27.1`n`nrequire ps4-recomp v0.0.0`n`nreplace ps4-recomp => $Decoder`nreplace golang.org/x/arch => ./arch"
Set-Content -LiteralPath "$Output/go.mod" -Value $module
$env:GOPROXY="off"; $env:GOTOOLCHAIN="local"
Push-Location $Output
try {
 $env:GOOS="windows"; $env:GOARCH="amd64"; $env:CGO_ENABLED="0"
 & go test -mod=mod -v . *> host-tests.log
 if ($LASTEXITCODE) { throw "go test failed" }
 & go vet -mod=mod . *> vet.log
 if ($LASTEXITCODE) { throw "go vet failed" }
 & go run -mod=mod . $Game cfg.json *> cfg.log
 if ($LASTEXITCODE) { throw "CFG extraction failed" }
 $env:GOOS="linux"; $env:GOARCH="arm64"
 & go test -mod=mod -c -o eligibility-test-arm64 .
 if ($LASTEXITCODE) { throw "ARM64 test build failed" }
 Get-ChildItem "$Decoder/pkg/disasm","$Decoder/pkg/elfloader","$Decoder/vendor/golang.org/x/arch/x86/x86asm" -File -Filter '*.go' | Get-FileHash -Algorithm SHA256 | Select-Object Path,Hash | ConvertTo-Json -Depth 3 | Set-Content decoder-sources.json
} finally { Pop-Location }
