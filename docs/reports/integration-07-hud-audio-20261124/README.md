# Candidate 07 evidence

The merge `89c3fc5e` combines base `1227c8e7`, HUD `5cee2930`, and audio `50cb9f1`. The linked archive is a private copy of the accepted 4c3aa21d archive with only `backend.cpp.o` replaced; member comparison and hashes are recorded separately. The accepted archive remains unchanged. `backend-command.txt` records the backend compile.

Build uses the 06 recipe (GFX=1, GFX_BACKEND=videocore, ME1_AUDIO=1, HEAP=1, NORING=1, ME1_FAST_HLE=1) with the private archive and 07 target. Merged host audio tests, check_nro and undefined symbol check pass.

The complete ELF disassembly found 0 MRS TPIDR_EL0 and 0 occurrences of axflag, xaflag, cntvct_el0, gcspr_el0 or tpidr2_el0, but 2 `smstop` instructions, as in the accepted 06 report. `__aarch64_have_sme` at 0xa8a3558 is zero in a read-only load segment (flags 4). `audit_lift_isa.py` classifies smstop as unsupported: the orchestrator explicitly accepted these two guarded instructions as inherited from 06, without changing the toolchain recipe. The verified NRO is copied to the shared dist; no FTP or integration branch update.
