# GC R1 conservative closure: first new failure

Status: the direct-object ABI mismatch is fixed and proved in the final ELF, but the
functional R1 gate is still blocked before GC. No GC callback ran and no functional
claim is made.

## Build and reservations

The build waited for E2's QEMU gate (PIDs 100486/100494) to finish at the IME marker,
3196 flips. It then ran once in ext4, without ASan in the GPU executable, with the
existing initialization order and OOM recovery disabled. The isolated callback test
was built and run separately with ASan and no `Core::MemoryManager`; it exited zero.

The first output `e3-gc-r1-closure-20261124-1220` stopped during dependency inventory:
the recipe did not account for generated `scm_rev.cpp` outside `upstream/src`. This was
corrected before any closure object was compiled or linked. The only complete build is
`/home/icasula/e3-gc-r1-closure-20261124-1221`.

## Direct TU closure and ELF proof

The recipe scans dependencies with the effective overlay include order rather than a
hand-written directory list. It inspected 386 directly linked compile-database TUs and
rebuilt 184 TUs that resolved at least one overlay header or had a generated overlay
source. All 17 generated overlay sources were selected, including the three previously
omitted shader-recompiler sources:

- `shader_recompiler/frontend/fetch_shader.cpp`
- `shader_recompiler/ir/passes/flatten_extended_userdata_pass.cpp`
- `shader_recompiler/backend/spirv/spirv_emit_context.cpp`

Both old direct COMDAT providers of `Shader::Info::RefreshFlatBuf` were replaced.
`prelink-closure.json` records no unselected direct consumer and no unselected direct
provider. Its SHA-256 is `4c7fd15410ff6ca08207deb25bc1c42c20a82a452e63fb47adaaeca9232b6672`.

The linked executable is 102201760 bytes, SHA-256
`b99e6afe98385ad234d98018f15f5f675e4c39ac16084f2dcd433cb048b1963a`.
Its selected `RefreshFlatBuf` reads `flattened_bufsize_dw` from `Info+0xcb8`, constructs
`PersistentSrtInfo` at `Info+0xc90`, and calls `RefreshSrt`; it does not contain the old
`movl 0xca0(%rdi),%eax` body. Disassembly SHA-256:
`4f11a49fa3274cf0bf4ccd435384b4fbc7f3b13e56e237bcbafb633146e3a07e`.

The three rebuilt source-object hashes are respectively `91d2f68e...53bd0`,
`2f797ec7...d580`, and `e26b2e8b...faa5e` for fetch, flatten, and SPIR-V context.

## First new failure

The GPU run reaches `T8B_INIT`, registration, command processing, first compute shader
compilation and `SRT_PARITY calls=1 differences=0 depth=0`. It then aborts with
`free(): invalid pointer`, before `SubmitGfx` returns, before GC selection, and before
any `T8_GC_R1_CALLBACK` or byte comparison. Original `run.log` SHA-256:
`2d255277a00757b54002c76c4ddd8c49e0e3e3602cc97e723bf58ee409696450`.

A single diagnostic rerun of the same ELF under ptrace/libunwind, with no rebuild,
locates the aborting free at `Sirit::Module::~Module()+0x2a`. The trace is
`trace-abort.log`, SHA-256
`e01655d19afc3c7de2b6ce6977cf4f63253bdc5a50d4ca74facd8c9d57bc2442`.

The mechanical cause is another layout split hidden in an archive. Overlay
`include/sirit/sirit.h` replaces the two `Sirit::Module` members
`std::unordered_set` with `std::set` (overlay SHA `885bb473...06d2`; pristine SHA
`095501f2...a145`). Direct shader-recompiler TUs use the overlay layout, but the link
retains pristine `build/externals/sirit/src/libsirit.a:sirit.cpp.o` (member SHA
`1bf709c9...67c9`), which defines the non-inline destructor against the old layout.
The destructor reads the old vector-like field at `Module+0xd0` and passes an invalid
pointer to `free`.

Therefore the pre-link statement “no old layout consumer” was too narrow: it covered
direct `.o` arguments but not members pulled from linked `.a` archives. The next recipe
must extend the dependency closure to archive members and rebuild/replace
`sirit.cpp.o` coherently before another GPU run. This is new evidence that changes the
plan; no second project reconstruction was started. The published recipe now fails
closed before compiling the closure when it detects this changed Sirit header plus the
pristine `libsirit.a`; it does not silently reproduce the invalid link.
