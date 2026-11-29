#!/bin/bash
# From scratch to the E2 package, on WSL/Linux with clang-19, devkitA64 (+libounce, kaihen) and git:
#   FEX_SRC=/path/to/src OUT=/path/to/out bash tools/fexcore_horizon/build_all.sh
# Steps: fetch.sh (clone base SHA + apply patch) -> build.sh (libfexcore_horizon.a) -> harness/build_harness.sh --nro
#        (fexcore-harness.elf/.nro, scratch only, never copied to dist/) -> harness/verify.sh -> package.sh
# The NRO is a harness for the pending physical test. It is NOT a deliverable for integration/me1.
set -euo pipefail
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bash "$D/fetch.sh"
bash "$D/build.sh"
bash "$D/harness/build_harness.sh" --nro
bash "$D/harness/verify.sh"
bash "$D/package.sh"
