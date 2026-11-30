"""T1408 (encadenamiento de abort): apply source/lift_log_paths.c to the selected
runtime; replace archive member exit_hooks.cpp.o with the supplied object.
Install lift_abnormal_exit.h beside both sources. Runtime owns the ONLY __wrap_abort.
Keep --wrap=abort,--wrap=_Z16assert_fail_implv,--wrap=_Z16unreachable_implv,--wrap=__assert_func.
The runtime has a STRONG undefined lift_abnormal_exit_capture reference: it pulls
exit_hooks.cpp.o from the video_core archive. Never make it weak.
Order: preserve ARM64 entry GPR/SP snapshot; runtime crash report; abort journal;
returning Blackbox capture hook; publish complete; __real_abort exactly once per
aborting invocation. Concurrent abort callers wait up to 10 s for the entire chain.
Same-thread reentry bypasses reporters and terminates, preserving prior behavior.
Rebuild lift_log_paths.o from final source (remove stale runtime build object),
then clean link in integration/me1 and run check_nro/review/ISA on the NRO.
Do not add a second wrapper, remove runtime GPR capture, or call abort from the hook.
Host/QEMU suite: python3 tests/t1408/suite/run.py NEW_OUTPUT_DIRECTORY.
"""
from pathlib import Path
import json,subprocess,hashlib,shutil
HERE=Path(__file__).resolve().parent
# Native commands are saved with the supplied objects; E2 uses its final runtime
# flags for lift_log_paths.c, retaining the original ARM64 wrapper assembly.
def apply_sources(runtime_source:Path, archive:Path, delta:Path):
 for name in ['lift_log_paths.c','lift_abnormal_exit.h']:
  shutil.copy2(HERE/'source'/name,runtime_source/name)
 subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','r',str(archive),str(delta/'exit_hooks.cpp.o')],check=True)
