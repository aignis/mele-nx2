Offline HOST_SAMPLE analysis for E1

Run from repository root (Python standard library and existing AArch64 GNU tools):
    python3 -m unittest discover -s tests/host_sample -v
    python3 tests/host_sample/example.py

The example deliberately rejects three unmodified historic records because they lack TID.
Its small test ELF is never used to resolve those historic PCs. Tests separately exercise
fixed and relocated AArch64 addresses, interior L_* labels, unknown PCs and other TIDs.
Synthetic records are protocol tests, not measured performance.

For a real attributed capture:
    python3 tools/analyze_host_sample.py --log RUN.log --elf EXACT.elf \
      --elf-sha256 SHA256_FROM_RUN_RECEIPT --main-tid ACCREDITED_TID \
      --load-bias 0xBIAS --bias-evidence 'RUN mapping or runtime/ELF anchor pair' \
      --hle-symbols exact-hle-symbols.txt > profile.json

Use runtime PC minus ELF virtual address for bias, derived from that run's mapping
or a known anchor, as in tests/t637/symbolize.py. It is not the guest arena base
nor necessarily the first mapped address. Supply the original unstripped AArch64
ELF and its receipt digest; the utility checks identity, architecture and symbols.
T84_ROLE role=guest slot=-1 must uniquely accredit the requested TID in this log.
HOST_SAMPLE must itself contain tid= in that same ID namespace. Slot-only historical
records cannot be attributed retrospectively without additional evidence; this
utility rejects them rather than fabricating a link. Concatenated runs are unsupported.

HLE classification uses an explicit file of exact symbol names from the build;
unlisted non-guest functions fall under host, unknown PCs under unknown.
Interior L_* labels never create separate functions. Coverage is resolved/accepted
main-thread samples; every rejection has a reason. Unknown includes unprovided DSOs.
The report preserves PCs and ELF offsets for auditing, with SHA256 for log and ELF.
Counts are wall samples, not CPU time, time spent waiting, or evidence of improvement.
No sampler/runtime change, live run, NRO, FTP or installation is needed.

Existing ELF/record resolution regression (optional, no execution of guest):
    python3 tests/host_sample/check_historical_elf.py --elf /home/icasula/e2-t80b-nro/out/t80b/qemu-build/lift-host-t344

This verifies the command.json SHA256 and three saved PC coordinates against that ELF.
It also checks synthetic bias arithmetic. No original runtime mapping is available in
this fixture, so this is a coordinate regression, not accepted runtime attribution.
The resolved names do not establish waiting, and all three remain rejected by the analyzer.
