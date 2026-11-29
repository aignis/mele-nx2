#!/bin/bash
# Static checks on the harness ELF/NRO (no console needed):
#  - no remaining TPIDR_EL0 thread-pointer reads (they must be the libounce TPIDRRO_EL0+504 form)
#  - no WFE/WFI outside the dispatcher-visible set (WFE is not relied on, see SpinWaitLock.h)
#  - undefined symbols: none (the link would have failed)
#  - scripts/check_nro.py (libounce platform 2, PIE/RELR, SVC set) when a copy is passed in CHECK_NRO
. "$(dirname "${BASH_SOURCE[0]}")/../common.sh"
ELF="$OUT/fexcore-harness.elf"
OBJDUMP="$A64/bin/aarch64-none-elf-objdump"
echo "elf: $(stat -c %s "$ELF") bytes sha256=$(sha256sum "$ELF" | cut -c1-16)"
"$OBJDUMP" -d "$ELF" > "$OUT/harness.dis" 2>/dev/null
echo "mrs TPIDR_EL0 (must be 0):      $(grep -cE 'mrs[[:space:]]+x[0-9]+, tpidr_el0' "$OUT/harness.dis")"
echo "mrs TPIDRRO_EL0 (thread ptr):   $(grep -cE 'mrs[[:space:]]+x[0-9]+, tpidrro_el0' "$OUT/harness.dis")"
echo "wfe instructions:               $(grep -cE '\swfe\b' "$OUT/harness.dis")"
echo "wfi instructions:               $(grep -cE '\swfi\b' "$OUT/harness.dis")"
echo "svc instructions:               $(grep -cE '\ssvc\s' "$OUT/harness.dis")"
if [ -n "${CHECK_NRO:-}" ] && [ -f "$OUT/probe-fexcore-mov-segments.nro" ]; then
  python3 -I "$CHECK_NRO" "$OUT/probe-fexcore-mov-segments.nro" || true
fi
