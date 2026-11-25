T118/T119: standalone graphical candidate over the console-validated09.

Branch starts at integration/me1 history9e4b00f9, restores09 runtime/renderer,
then applies d994055f followed by1d411641. Overlay generation invokes the graphics
transform LAST. The four graphical translation units are compiled O2. Cache
identity is also consumed by cache_storage.cpp and backend.cpp, so these two
are rebuilt together to avoid mixed inline cache headers/identities. Exactly six
of185 archive members change; all others retain accepted09 payload hashes.

Reproduction in /home/icasula/e2-t118-graphics:
python3 -B tests/t118_graphics/build_library.py
python3 -B tests/t118_graphics/build_cache_consumers.py
The exact make argv is evidence/nro-command.json. Inputs under out/lift-gen,
out/pd3-gen and out/codex-imports/final were copied from the09 composition.
The response file out/t118/switch-corpus.rsp uses local copies of all466 sealed09
assembly inputs. Corpus hashes are checked against the accepted T24 registry
plus its synthetic-module receipt. No B1/multicore corpus is substituted.
The build uses ME1_AUDIO=1, -O2 and the09 cooperative runtime; HUD,1080p,
GetExtent and Plus+Minus remain in the selected09 source. No game NRO is replaced.

Proof: all53 comparable runtime object executable-section dictionaries match09
byte for byte, independent of DWARF paths and the fresh session build GUID.
Actual ELF symbols and selected map members identify the rebuilt graphics/LDS
pass and cache consumers. Artifact hashes tie check_nro, ISA and the runtime gate
to the final NRO/ELF manifest. Cache sources, identity inputs and full compiler
argv/dependencies are recorded. The25 inherited SME/SVE observations match09;
0 prohibited instructions, including MRS TPIDR_EL0. Inherited unwinder guard
limitations remain as recorded in the accepted09 ISA report.

QEMU: one exclusive reserved gate using the accepted09 CPU/runtime binary and466
assembly inputs with VC mock. Candidate runtime executable sections match09.
QEMU does not execute the changed Switch renderer, NVK or Horizon SVCs. The
native GPU component results are those supplied with E3's two source commits;
this delivery does not claim a fresh PC GPU replay or a console validation.
T110 and both historical FAIL verdicts remain separate and unchanged.

visual/ contains full before/after menu1686 and full Bink frame2/stateful2-4
PNGs. E3 reports1507089 changed menu pixels,max channel delta174, with city lights
and background detail now visible; text and planet remain. That numeric pixel
comparison is supplied by E3, not independently recomputed here. E3's stateful
RGB MAEs vs RAD for frames2,3,4 are0.96831260,0.96953366,0.96851611, green pixels0.
The reviewer must assess the menu background change as part of the same review.
Graphics review is intended to carry forward to a combined candidate only when
the multicore gate passes and the same graphical source/closure is preserved.
