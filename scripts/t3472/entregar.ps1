$ErrorActionPreference = 'Stop'
$root = 'V:\masseffect\me1-sw2'
$manifest = Join-Path $root 'out/t3472/batch.json'
$batch = Get-Content -Raw -LiteralPath $manifest | ConvertFrom-Json
if (-not $batch.test_template.delivery_authorized -or $batch.delivery_blocked) { throw 'Entrega no autorizada' }
if (@($batch.files | Where-Object { $_.remote -like '*.nro' }).Count -ne 3) { throw 'Lote incompleto' }
if ($batch.capture_profile) { throw 'No autorizado modificar configuracion' }
& python (Join-Path $root 'out/t3472/tools/sw2_ftp') --port 5000 put-batch $manifest --receipt (Join-Path $root 'out/t3531/ftp-receipt.json') --attempts 1
if ($LASTEXITCODE -ne 0) { throw 'FTP fallido: revisar recibo antes de reintentar' }
