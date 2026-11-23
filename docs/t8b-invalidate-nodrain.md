# T8b invalidation without device drain (#448)

Isolated branch e3/t8b-invalidate-nodrain from 8b8deacf; old worktree dist untouched.
Only production change is backend.cpp: invalidate no longer drains. Submit retains
its unconditional synchronous drain (#440). Context::drain marks faulted before
throwing for every non-success waitIdle result or waitIdle exception, including
device lost; subsequent active() calls reject the backend. Device loss was not
injected on real hardware; this failure path was checked in source.

Reproduction scripts in this branch use separate ~/e3-t8b-nodrain-* ext4 roots
and export only to out/e3-t8b-nodrain-* or this worktree's dist.
Run native build.py, run_color.py 2268 and 1686, export_color.py, check_color.py;
run tests/t8b_spans/run.py; then scripts/t8b_build_library.py, t8b_inventory.py,
t8b_export.py, under WSL Ubuntu for build/run/export, Windows for check_color.

Same native binary e34416c03b71ea01ddf442220ad72d0c42db3193e401780155549c10c599c89a:
both captures exit 0, poison bit-exact, unrelated invalidate unchanged, target
invalidate uniform gray PASS. Six device-drain traces each (init, submit, three
presents, shutdown), zero between prior present return and either invalidate trace.
Direct GPU PNG vs T5: 2268 differs in154 pixels/max delta10;1686 is RGB identical.
This meets the preceding observed164/delta10 and21/delta1 equivalence bounds.
Diagnostic readback adds a transfer/wait; poison equality alone is not independent
proof of production drain. Six ABI functions unchanged. ASan/UBSan spans suite PASS.

Archive: dist/libshadps4_videocore_sw2.a,259785508 bytes.
SHA256 c1a5eb18d01b7c2f58b963b1a59083c9b2249d96e76b39b4addd2d84414b630e.
117 validated upstream objects reused, backend rebuilt. Whole-archive link bank
nm -u is empty; archive members retain316 normal external SDK references resolved
by that bank. Do not describe per-member nm -u as empty.
Evidence: out/e3-t8b-nodrain-library-20261123 and out/e3-t8b-nodrain-color-20261123.
Old library SHA20693095f1ebafa265c2b83dd8a79ad9a869e28f8a8d892e06dd4ee7c54e397e
and driver SHA478ee9489a347a4993b9f48ecda8d817887c9ebb697f74d2cfbdfcbf69d8d142
verified unchanged. No upstream video_core, integration/me1, NRO or FTP changes.
