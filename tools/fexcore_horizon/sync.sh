#!/bin/bash
# Sync the (Windows-side) work tree into the native build tree used by the compile scripts.
set -euo pipefail
W="${FEX_WORK:-/mnt/c/Users/halco/AppData/Local/RelevoHost/data/fexwork}"
D="${FEX_SRC:-/home/icasula/e3-t1001/src}"
mkdir -p "$D"
rsync -a --delete "$W/" "$D/"
# rsync from DrvFs keeps mtimes, so make deterministic: nothing else to do.
echo "synced $W -> $D"
