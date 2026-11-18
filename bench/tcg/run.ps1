# Native x86-64 vs QEMU-TCG AArch64 micro-benchmark (bench/tcg).
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File bench/tcg/run.ps1 [-Iters 300000000] [-Runs 3]
#
# Builds bench_core.h twice with the same clang -O2 -fno-builtin:
#   out\bench-tcg\native_x64.exe  (x86_64-pc-windows-msvc, QueryPerformanceCounter)
#   out\bench-tcg\bare_a64.elf    (aarch64-none-elf, -Ttext=0x40000000, CNTVCT_EL0)
# then runs each -Runs times and prints every result line. QEMU is started exactly like the
# runtime (-M virt -cpu max, semihosting, -kernel) and refuses to start if another QEMU is
# already running (one QEMU at a time on this machine).
param(
    [uint64]$Iters = 300000000,
    [int]$Runs = 3,
    [int]$QemuTimeout = 600
)
$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '..\..')
$out = Join-Path $root 'out\bench-tcg'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$clang = 'C:\Program Files\LLVM\bin\clang.exe'
$qemu = 'C:\Program Files\qemu\qemu-system-aarch64.exe'
$common = @('-O2', '-fno-builtin', "-DN_ITERS=${Iters}ull", '-I', $PSScriptRoot)

$nat = Join-Path $out 'native_x64.exe'
& $clang --target=x86_64-pc-windows-msvc @common -D_CRT_SECURE_NO_WARNINGS (Join-Path $PSScriptRoot 'native_x64.c') -o $nat
if ($LASTEXITCODE -ne 0) { throw 'native build failed' }
$elf = Join-Path $out 'bare_a64.elf'
& $clang --target=aarch64-none-elf -ffreestanding -nostdlib -fuse-ld=lld @common `
    '-Wl,-Ttext=0x40000000' '-Wl,-e,_start' (Join-Path $PSScriptRoot 'bare_a64.c') -o $elf
if ($LASTEXITCODE -ne 0) { throw 'bare build failed' }

for ($i = 1; $i -le $Runs; $i++) {
    Write-Host "--- native run $i"
    & $nat
}

if (Get-Process qemu* -ErrorAction SilentlyContinue) { throw 'another QEMU is running; not starting a second one' }
$qargs = @('-M', 'virt', '-cpu', 'max', '-m', '512', '-nographic',
    '-semihosting-config', 'enable=on,target=native', '-kernel', $elf)
for ($i = 1; $i -le $Runs; $i++) {
    Write-Host "--- qemu run $i"
    $log = Join-Path $out "qemu_run$i.txt"
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $p = Start-Process -FilePath $qemu -ArgumentList $qargs -RedirectStandardOutput $log `
        -RedirectStandardError (Join-Path $out "qemu_run$i.err.txt") -PassThru -NoNewWindow
    if (-not $p.WaitForExit($QemuTimeout * 1000)) { Stop-Process -Id $p.Id -Force; Write-Host 'TIMEOUT' }
    $sw.Stop()
    Get-Content $log
    # host-side check of the guest clock: the whole QEMU process (boot + fills + kernels)
    Write-Host ("wall_us={0} qemu_cpu_us={1}" -f [int64]($sw.Elapsed.TotalMilliseconds * 1000),
        [int64]($p.TotalProcessorTime.TotalMilliseconds * 1000))
    Get-Content (Join-Path $out "qemu_run$i.err.txt") -ErrorAction SilentlyContinue
}
