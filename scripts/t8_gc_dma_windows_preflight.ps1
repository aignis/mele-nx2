param(
    [Parameter(Mandatory=$true)][string]$Source,
    [string]$OutputDirectory = 'C:\Users\halco\e1-gc-dma-content-20261124',
    [string]$Compiler = 'C:\Program Files\LLVM\bin\clang++.exe',
    [string]$VulkanSdk = 'C:\VulkanSDK\1.4.363.0'
)
# Preflight only. Do not claim a Windows renderer/content run from this executable.
# Same clang++ / MSVC DLL runtime / SDK toolchain as the existing Windows f952 bank.
$ErrorActionPreference = 'Stop'
$out = [IO.Path]::GetFullPath($OutputDirectory)
if (Test-Path -LiteralPath $out) { throw "Preserve existing output: $out" }
foreach ($path in @($Source,$Compiler,(Join-Path $VulkanSdk 'Lib\vulkan-1.lib'))) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing file: $path" }
}
New-Item -ItemType Directory -Path $out | Out-Null
$localSource = Join-Path $out 't8_gc_dma_vk_query.cpp'
Copy-Item -LiteralPath $Source -Destination $localSource
$exe = Join-Path $out 'dma-vk-query.exe'
$compileArgs = @('-std=c++23','-O2','-fms-runtime-lib=dll','-I',
    (Join-Path $VulkanSdk 'Include'),$localSource,
    (Join-Path $VulkanSdk 'Lib\vulkan-1.lib'),'-o',$exe)
$compileArgs | ConvertTo-Json | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $out 'query-build-args.json')
$ErrorActionPreference = 'Continue'
& $Compiler @compileArgs 2>&1 | Out-File -Encoding UTF8 -LiteralPath (Join-Path $out 'query-build.log')
$buildExit = $LASTEXITCODE
if ($buildExit -ne 0) { throw "Query build failed: $buildExit" }
& $exe 2> (Join-Path $out 'query.stderr') | Out-File -Encoding UTF8 -LiteralPath (Join-Path $out 'rtx-preflight.json')
$queryExit = $LASTEXITCODE
@{build_exit=$buildExit;query_exit=$queryExit;compiler=$Compiler;
  scope='device preflight only; no linked renderer or Windows arena validation'} |
    ConvertTo-Json | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $out 'query-exits.json')
exit $queryExit
