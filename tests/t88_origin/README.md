# T88 follow-up: CPU metadata origin, original001 control

No QEMU execution, renderer change, Finish insertion or new snapshot. Original001 is the restored T77/T92 input; the extracted game ELF is external. Only diagnostic tools and numeric results are published.

## New distinction between the two color tables

The retained per-plane descriptor tuples at guest0x6bffa68,0x6bffa88,0x6bffaa8 contain metadata bases0x59fbf400,0x59fe31c0,0x59fec130. Their coefficient bases are respectively0x59ff50c0,0x5a984730,0x5abef060. T78 independently associates the latter two streams with U and V. This links separate CPU descriptor tables to those streams; it does not assume that the first component of the final interleaved texture is U (T80 verifies texture order V,U).

Initial303 Y: sixteen e000 words at0x59fc19e0. U-linked: four e000 at0x59fe3b38. V-linked: fffb,e000,e000,e000 at0x59fecaa8. Initial302 is all zero in all three tables at0x59fc19c0,0x59fe3b30,0x59fecaa0. V303 first word has low13=0x1ffb, signed13=-5; the remaining selected low13 fields are zero. This disproves extending the T87/T88 homogeneous selected UV-neighbor measurement to every V metadata entry. It does NOT establish which V word contributes to the center pixel or change the measured center output.

## Concrete routine and bounded source formula

Guest0x604f60 prepares metadata and coefficient-pointer entries. Its descriptor argument RDI is four qwords: metadata base,+8 coefficient base,+16 current coefficient cursor,+24 coefficient-pointer table. ESI is block index; ECX is entries per block. PCs0x604f71/0x604f8e compute metadata_base+2*block*count. PC0x604f9a writes the coefficient cursor offset in dwords into the pointer table.

The scalar route0x605060..0x605073 loads each low16 source from source_dwords[i], masks0x1fff, ORs the ninth argument flags and0x6000, and stores a U16. Vector store0x605045 implements the corresponding batch. Source pointer is the eighth x86 argument (entry RSP+16); flags are ninth (RSP+24). The source mask and both stores are checked against original executable bytes, with ELF file/VA mapping explicitly verified.

Call sites0x5f75dc/0x5f7acf/0x5f7b55 pass count16 and flags0x8000;0x5f794c/0x5f7c41/0x5f7ce0 pass count16 and flags0. The count4 wrappers call at0x604cef (flags8000) and0x604f1a (flags0). Thus e000 can be produced with source low13=0 and flags8000; fffb with source low13=1ffb and flags8000. Those are conditional preimages, not measured original source values. Other routes can also write metadata. No evidence yet identifies which of these calls executed for frame2 block303, its source pointer, source values before masking, or the earliest allocation/reset store. The retained stack tuples alone are not a call trace. Routine0x5ec000 establishes the GPU-context dimensions and installs the zigzag table pointer1d3da40, but is not nominated as the metadata writer.

## Prepared next reserved QEMU window

Run prepare_overlay.py on the exact candidate build's lifted code_125.s into an external replacement file; compile that replacement with that build's existing CI command. Five global diagnostic labels expose the routine entry and the before/after points of its scalar/vector stores. The script asserts unique original-PC comments. Source observe.gdb.py from GDB with the resulting ELF loaded and the reserved QEMU already attached. It creates no emulator or connection. T88_ORIGIN_LOG selects an external JSONL destination.

The hook records source dwords/flags/descriptor for blocks302/303 and executed stores overlapping all three complete block ranges, including unchanged stores, with thread, sequence, PC, width and old/new bytes. It uses the lifted ABI x28 arena, x26 guest RSP, x24 RDI, x23 RSI, x21 RCX and the actual scalar/vector destination registers. This is candidate-specific observation, NOT comprehensive coverage of other routines, HLE or GPU stores. Absolute watch ranges belong to original001; rebase them after locating the same instance in a new run. Associate entries with the instance/frame at caller checkpoints, capture allocation/reset and frame2 pre-submit checkpoints, and extend to other writers if candidate coverage is absent. Never infer a writer from zero logged records. No dynamic correctness or build/run pass is claimed for these unexecuted GDB hooks.

Static verification: analyze.py ELF CAP OUT rechecks machine bytes, frame2/instance link, three complete metadata rows and retained descriptors. prepare_overlay.py applied successfully to the retained lift; all Python files compile. Before using the hook, verify its register mapping against the reserved build and require a positive store record for302 or303. E2's QEMU reservation remains untouched. Missing result: actual frame2 producer invocation and original source dwords, followed by separate U/V center dependency mapping.
