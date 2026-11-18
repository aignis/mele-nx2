# Run the built runtime in QEMU and show the HLE trace.
#
#   powershell -File scripts/run-runtime.ps1 [-Seconds 20] [-Int] [-Exec] [-Gdb 1234]
#
#   -Int    dump CPU exceptions (ELR/FAR) to out/run-int.log
#   -Exec   sample the executed PCs to out/run-exec.log (large, short runs only)
#   -Gdb    expose a QEMU gdbstub on 127.0.0.1:<port> (tools/send_pad_input.py --port)
param(
    [int]$Seconds = 20,
    [switch]$Int,
    [switch]$Exec,
    [int]$Gdb = 0
)

$ErrorActionPreference = 'Continue'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$qemu = 'C:\Program Files\qemu\qemu-system-aarch64.exe'
$elf = Join-Path $root 'out\me1_arm64.elf'
if (-not (Test-Path $elf)) { throw "no existe $elf; ejecuta antes scripts/build-runtime.ps1" }
# A failed build leaves the previous ELF in place; running it silently tests stale code.
$newest = Get-ChildItem (Join-Path $root 'runtime\bare') -File | Sort-Object LastWriteTime | Select-Object -Last 1
if ($newest.LastWriteTime -gt (Get-Item $elf).LastWriteTime) {
    throw "out/me1_arm64.elf es más antiguo que runtime/bare/$($newest.Name): la última build falló o no se ejecutó"
}

$outLog = Join-Path $root 'out\run.txt'
Remove-Item $outLog -ErrorAction SilentlyContinue
$qargs = @('-M', 'virt', '-cpu', 'max', '-m', '4096', '-nographic', '-semihosting-config', 'enable=on,target=native', '-kernel', $elf)
if ($Gdb -gt 0) {
    $qargs += @('-gdb', "tcp:127.0.0.1:$Gdb")
    Write-Host "gdbstub: 127.0.0.1:$Gdb (tools/send_pad_input.py --port $Gdb)" -ForegroundColor Cyan
}
if ($Int) {
    $intLog = Join-Path $root 'out\run-int.log'
    Remove-Item $intLog -ErrorAction SilentlyContinue
    $qargs += @('-d', 'int', '-D', $intLog)
}
if ($Exec) {
    $execLog = Join-Path $root 'out\run-exec.log'
    Remove-Item $execLog -ErrorAction SilentlyContinue
    $qargs += @('-d', 'exec', '-D', $execLog)
}

# Run from the repository root: semihosting paths in the runtime (out/run.txt,
# out/gnm/*) are relative to QEMU's working directory.
$p = Start-Process -FilePath $qemu -ArgumentList $qargs -WorkingDirectory $root `
    -RedirectStandardOutput $outLog -RedirectStandardError (Join-Path $root 'out\run-err.txt') `
    -PassThru -NoNewWindow
if (-not $p.WaitForExit($Seconds * 1000)) { Stop-Process -Id $p.Id -Force }

Write-Host "--- salida ($Seconds s) ---" -ForegroundColor Cyan
Get-Content $outLog -ErrorAction SilentlyContinue
if ($Int) {
    Write-Host "--- excepciones (primeras 6 líneas) ---" -ForegroundColor Cyan
    Get-Content (Join-Path $root 'out\run-int.log') -TotalCount 6 -ErrorAction SilentlyContinue
}
