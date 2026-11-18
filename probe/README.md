# Switch 2 hardware probe (NRO)

One NRO that collects everything the port needs from the console in a single run
(kaiHEN, firmware 23.0.1, libounce/ounce-devkit 20261117.1). `probe.nro` runs 14 blocks and
appends to `sdmc:/probe.txt`; `scripts/probe-report.ps1` turns that into `PROBE_SUMMARY.md`.

## Build (WSL Ubuntu)

    export DEVKITPRO=/opt/devkitpro && source $DEVKITPRO/switch2vars.sh
    cd probe/nro && make          # -> probe.nro  (copy it to dist/probe.nro)

`probe/hello` is the minimal toolchain check (`consoleInit`, `-lnx`). The Makefiles use
`-specs=$(LIBNX)/switch.specs` (LIBNX = libounce: ounce-devkit does not ship libnx's specs).

Toolchain: `probe/toolchain/fetch_image.sh` extracts `/opt/devkitpro` from the
`devkitpro/devkita64` image layers without Docker (devkitpro.org's pacman server answers 403
from here) and `install_ounce.sh` adds libounce, ouncevk and libkaihen from
`pkg.ouncebrew.org` after verifying the repo signing key fingerprint, each package's
signature and its sha256. Needs `zstd`, `make`, `curl`, `gpg`.

## On the console

Copy `probe.nro` to `sd:/switch/` and launch it from the homebrew menu (kaiHEN).
Optional `sd:/probe.ini` (`#` comments):

    dump=sdmc:/me1                      # game dump (read only)
    bigfile=sdmc:/me1/BioGame/CookedOrbis/RefShaderCache-Orbis.xxx
    nxlink=192.168.1.50:28771
    seconds=3                           # seconds of flips measured in block 8

Output: `sd:/probe.txt` (append, one `[run N]` header per launch). L/R change the summary page,
`+` exits. Blocks 1-13 are isolated and watched (5 s / 20 s). Block 14 (huge allocations,
memcpy, JIT) runs last and writes `bloque=JIT estado=iniciando` before the JIT: a reboot there
means JIT is not allowed.

## Report

    powershell -NoProfile -ExecutionPolicy Bypass -File scripts/probe-report.ps1 -Probe D:\probe.txt -Out PROBE_SUMMARY.md [-Run N]
