param([string]$TaskRoot = "/home/icasula/e1-t1563-classify", [string]$OutputRoot = "V:/masseffect/me1-sw2/out/9060-site-classification")
$ErrorActionPreference = "Stop"
function Checked { param([scriptblock]$Action) & $Action; if ($LASTEXITCODE -ne 0) { throw "Analysis command failed: $LASTEXITCODE" } }
Checked { wsl -d Ubuntu -- python3 "$TaskRoot/scripts/t1563/first_counts.py" }
Checked { wsl -d Ubuntu -- python3 "$TaskRoot/scripts/t1563/extract.py" }
Checked { wsl -d Ubuntu -- cp "$TaskRoot/scripts/t1563/decoder/go.mod" "$TaskRoot/scripts/t1563/decoder/go.sum" "$TaskRoot/scripts/t1563/decoder/decode.go" /mnt/v/masseffect/me1-sw2/out/9060-site-classification/src/ }
Checked { go -C "$OutputRoot/src" build -o "$OutputRoot/decode.exe" . }
Checked { & "$OutputRoot/decode.exe" "V:/masseffect/me1-sw2/out/126-cpu-jumptable/guest_image.bin" "$OutputRoot/corpus-context.jsonl" "$OutputRoot/decoded.jsonl" }
Checked { wsl -d Ubuntu -- python3 "$TaskRoot/scripts/t1563/classify.py" }
Checked { wsl -d Ubuntu -- python3 "$TaskRoot/scripts/t1563/anchor_analysis.py" }
Checked { wsl -d Ubuntu -- python3 "$TaskRoot/scripts/t1563/verify.py" }
Checked { wsl -d Ubuntu -- python3 "$TaskRoot/scripts/t1563/package.py" }
