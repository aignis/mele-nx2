# Audio float and headroom verification

Base runtime: `99ac0e9`. Host suite: `host-tests.log`. Impulses on channels 4?7 exercise S16/FLOAT STD and non-STD with distinct input-channel volumes. The side/back permutation leaves the stereo result unchanged because both left surround channels share the same coefficient, as do both right channels; volumes are applied to each input before summation.

`devkitA64-audit.log` records the script exit and PASS. The script compiles `lift_hle_io.c` with ME1_AUDIO=0 and 1, and audio core/worker with devkitA64 GCC, then disassembles every object and rejects TPIDR_EL0 and forbidden ISA. Flags: `-O2 -Wall -Wextra -Werror -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -D__SWITCH__`; HLE also uses `-fshort-wchar`. Result: 0 MRS TPIDR_EL0 and 0 forbidden instructions in all four objects.
