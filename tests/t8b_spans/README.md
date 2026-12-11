# Indexed spans contract for E2 (six-symbol ABI unchanged)

Only backend.cpp and these tests change. ABI types/signatures are unchanged.
Upstream basis: f952 gnmdriver.cpp2207-2230 and2263-2300.

`lift_vc_submit_gfx(dcbs,nd,ccbs,nc)` consumes original-index arrays:
- dcbs is required when nd>0. nd=nc=0 permits null ABI arrays and succeeds
  without SubmitGfx calls on an active backend. Required GNM guest arrays are
  validated by the bridge before it emits this distinct empty-frame ABI call.
- For every i<nd, dcbs[i] is the DCB at original index i. A zero-length DCB is an
  error even when the corresponding CCB is nonempty. Never compact either array.
- Either nc=0 (CCB array absent for the whole batch) or nc=nd with ccbs non-null.
  In the latter case ccbs[i] corresponds to dcbs[i], INCLUDING empty CCB slots.
  For an empty CCB use dwords=0; words and guest_addr are unused, normally zero.
  A CCB with dwords>0 must have valid words/range. Never silently discard one.
- Example: D=[D0,D1,D2], C=[empty,C1,empty] produces SubmitGfx(D0,empty),drain,
  SubmitGfx(D1,C1),drain,SubmitGfx(D2,empty),drain, in exactly that order.
  C=[C0,empty,C2] also retains all three indices. Do not pass compact C=[C1],nc=1
  alongside nd=3. Across staged submit calls, append matching placeholders to both
  indexed lists, including batches with no CCB array, so association is retained.
- Nonempty spans require a 4-byte-aligned valid host words pointer (caller contract)
  and guest_addr within the existing arena backing model. guest_addr
  is an offset; words is already a host pointer. Size limit is0xfffff dwords, matching
  upstream's0x3ffffc-byte limit. No guest-to-host retranslating words.
- ALL indices are checked/deep-copied before the first SubmitGfx. An invalid later
  DCB/CCB rejects the entire batch before any submission. Error text identifies the
  DCB/CCB index; array/count errors identify the indexed-array requirement. invoke
  reports stderr/Common::Log and returns a nonzero result (-EIO). Callers must
  propagate/report errors, not treat them as successful flips.
- Source spans remain immutable/valid until return. Backend owns its copies across
  each SubmitGfx and synchronous drain. No copies or caller pointers are retained
  after return. A drain exception is visible and aborts remaining submissions;
  previously completed GPU work cannot be rolled back.

The backend cannot detect a caller that compacts both lists to the same count.
E2 must preserve original indices; equal lengths alone do not prove correct pairing.
This fixes index consumption, not command-boundary recovery after prior corruption.
No game integration, live-map/coherence change or new ABI symbol is part of this fix.

Run under WSL Ubuntu; all compiler/test outputs remain in ext4:
python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/tests/t8b_spans/run.py

The fixture compiles the ACTUAL lift_vc_submit_gfx body from backend.cpp, replacing
only GPU/context/log boundary facilities. Tests check both three-index hole patterns,
per-submit drain order, source mutation during the first SubmitGfx (later spans must
already be owned), invalid empty/nonempty DCB/CCB cases, null/count/range/size errors,
no submission on validation failure and abort on drain failure. ASan/UBSan enabled.
It is a CPU contract test, not shader/PM4/GPU correctness or a game/QEMU gate.
Evidence: ~/e3-t8b-spans-tests-20261123/{results.json,compile.log,test.log}.
Archive/bank rebuilt with existing scripts/t8b_build_library.py; provenance and
commands: ~/e3-t8b-library-20261123/{summary.json,commands.json}. Prior archive and
bank preserved in ~/e3-t8b-library-before-indexfix-20261123. Accepted standalone
NRO is checked by hash before/after packaging; neither NRO nor integration changed.

Rebuilt artifact after index fix:
V:\masseffect\me1-sw2\out\wt-e3-t8-videocore\dist\libshadps4_videocore_sw2.a
259,749,128 bytes; SHA256081981836dcaed34197a58c3105e2c18f19e83ba0d0ee6a92b0a014cff029b9c.
Bank ELF links successfully with all six ABI exports and nm -u empty. Archive
inventory32,965 defined names/316 SDK externals resolved by the bank. Packaging
reports the accepted standalone unchanged at SHA256eb31624024471fb87f42b947194be419326d8f20df44e51b241ba560948fbc0f.
This supersedes the earlier first-cut archive hash, not the accepted standalone.
