T75 adjusts the T73 profile to the Eden 7db69b95 policy supplied in the task.

Build selection remains `ME1_NATIVE_2CORE=1 T73_SIX_CORE=1`. With process rights
0x3f, existing guest owners rotate preferred CPUs 0?3; CP and priority pending
operations prefer 4; audio, input and auxiliary workers prefer 5. Every thread
receives the complete authorized process mask, 0x3f. Migration within it is valid.
Readback must retain that mask and the requested preferred CPU. No guest threads
or guest instructions are added. Sparse grants select by permitted-bit ordinal.
Grants above the existing 32-bit native-owner limit are unavailable.

Fewer than six granted cores make this profile unavailable, with the existing
fffffffe marker persisted before abort. There is no automatic fallback. The small
profile remains `ME1_NATIVE_2CORE=1 T61_SERVICE_CORE_ORDINAL=1`: two guest preference
bits and strictly pinned service bindings. Build each configuration in a separate
directory; rebuild all consumers of the affinity header and close the final ABI.

09b telemetry is retained: role_ideal is the verified preferred CPU, role_chosen
is its one-bit representation, role_process is the requested full mask,
role_after is the applied mask, and role_core is the observed CPU. Existing native
owner records retain requested/applied/ideal/cpu plus slot and generation.

Run `python3 -B tests/t75_affinity/run.py --out /home/icasula/<new-test-directory>`.
The tests use real binding, native readback and serialization code with SVC mocks,
ASan/UBSan, and devkitA64 O2 objects. They do not establish Horizon scheduling or
menu performance. Composition and FTP remain gated by T65 passing T37, followed
by exact ELF/map/ABI and target execution checks.
