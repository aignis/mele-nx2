# PoC report — ME1 (CUSA19500) PS4 binary: layout and import surface

**Date:** 2026-11-17 · **Phase:** E2 (partial) · **Input:** `UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1/LTCG-BioGame.elf`
(47,985,713 bytes, SHA-256 `e6e610e7…a978b`) · **Tools:** `tools/ps4elf.py`, `tools/extract_self.py`

This report exists because the first assumption about the dump was wrong, and the correction
matters for the loader.

---

## 1. Correction: a PS4 SELF is not "an ELF with a header you can strip"

The v3/v4 plan said the extracted file was just the SELF with the first `0x160` bytes removed.
That produced a file that *looks* fine (program headers parse, code is text) but whose
`p_offset` values point at the **wrong bytes**: the container stores each segment in its own
block, and the ELF program headers keep the *nominal packed* layout.

Evidence:

| Program header | `p_offset` (nominal) | Real block location | Drift |
|---|---|---|---|
| `PT_LOAD` (34.6 MB) | `0x4000` | `0x11130` | `+0xD130` |
| `PT_SCE_RELRO` | `0x210C000` | `0x2117A80` | `+0xBA80` |
| `PT_LOAD` (0.28 MB) | `0x24AC000` | `0x24B3DF0` | `+0x73F0` |
| `PT_SCE_DYNLIBDATA` (9.2 MB) | `0x24F1560` | `0x24FD990` | `+0xC430` |

Because the drift differs per segment, the naive extract makes `PT_DYNAMIC` (`p_offset`
`0x2DB5708`) land inside unrelated data - the parser then reads garbage tags. **The loader must
use the SELF block table, not `p_offset`, to place segments.**

## 2. SELF container layout (measured)

```
0x00  self_header            32 bytes  magic 0x1D3D154F, mode 1, endian 1, category 1
                                      header_size 0x480, meta_size 0x470, declared_size 0x2DC2B58
0x20  block table            10 × 32   (flags, file_offset, file_size, memory_size)
0x160 embedded ELF header    ET_SCE_DYNEXEC (0xFE10), x86-64, entry 0x80, 11 program headers
```

Block table of this title:

| # | seg id | file offset | file size | memory size |
|---|---|---|---|---|
| 0 | 1 | `0x8F0` | `0x10840` | `0x10840` |
| 1 | 0 | `0x11130` | `0x2104C4C` | `0x2104C4C` |
| 2 | 3 | `0x2115D80` | `0x1D00` | `0x1D00` |
| 3 | 1 | `0x2117A80` | `0x39C130` | `0x39C130` |
| 4 | 5 | `0x24B3BB0` | `0x240` | `0x240` |
| 5 | 2 | `0x24B3DF0` | `0x45558` | `0x45558` |
| 6 | 7 | `0x24F9350` | `0x4640` | `0x4640` |
| 7 | 8 | `0x24FD990` | `0x8C5168` | `0x8C5168` |
| 8 | 9 | `0x2DC2B00` | `0x20` | `0x20` |
| 9 | 9 | `0x2DC2B20` | `0x38` | `0x38` |

Five blocks match a program header by exact size (`PT_LOAD` ×2, `PT_SCE_RELRO`,
`PT_SCE_DYNLIBDATA`, `PT_SCE_COMMENT`). The remaining five (`0x10840`, `0x1D00`, `0x240`,
`0x4640`, `0x20`) have no matching program header - **open question Q-A**: their meaning
(likely SCE auth / module-param data) has to be settled before the C++ loader lands.

The program headers with no block of their own (`PT_TLS` 0x20, `PT_SCE_PROCPARAM` 0x60,
`PT_SCE_LIBVERSION` 0x8D9, plus `PT_DYNAMIC`, `PT_INTERP` and `PT_GNU_EH_FRAME`) are all
*inside* a matched block, so the rebuild covers them.

## 3. Canonical ELF rebuild — verified

`tools/extract_self.py` writes a file where every matched block sits at its program header's
`p_offset`. Verification: the rebuilt file parses to **exactly** the same dynamic table and
imports as the SELF, and `PT_DYNAMIC` now holds the SCE table at `0x2DB5708` (252 entries).

```
SELF:  dyn @0x2DC1B38 (heuristic search)   108 modules, 57 libs, 704 syms, 702 NIDs
CANON: dyn @0x2DB5708 (= PT_DYNAMIC)      108 modules, 57 libs, 704 syms, 702 NIDs
```

## 4. Import surface of ME1 (`/app0` = ME1)

| Metric | Value |
|---|---|
| Needed modules (`DT_SCE_NEEDED_MODULE` + `DT_NEEDED`) | **108** |
| Import libraries (`DT_SCE_IMPORT_LIB`) | **57** |
| Symbol table entries | **704** (all `SHN_UNDEF`: this executable exports nothing) |
| Unique imported NIDs | **702** |
| `DT_SCE_RELASZ` → entries | ≈ 9.14 MB → **380,893** |
| `DT_SCE_PLTRELSZ` (JUMPREL) → entries | **697** |
| TLS (`PT_TLS`) | 0x20 bytes |
| Entry point | `0x80` |

Imported libraries (alphabetical): `libSceAjm`, `libSceAppContent`, `libSceAudio3d`,
`libSceAudioIn`, `libSceAudioOut`, `libSceAudiodec`, `libSceCommonDialog`, `libSceErrorDialog`,
`libSceFios2`, `libSceGameLiveStreaming`, `libSceGnm`, `libSceGnmDriver`, `libSceGnmx`,
`libSceGpuAddress`, `libSceHttp`, `libSceIme`, `libSceImeDialog`, `libSceInvitationDialog`,
`libSceJson2`, `libSceLoginDialog`, `libSceMsgDialog`, `libSceNet`, `libSceNetCtl`,
`libSceNgs2`, `libSceNp*` (Auth, Commerce, Common, Manager, Matching2, Party, ProfileDialog,
Score, Signaling, Tool​kit2, Trophy, Tus, Utility, WebApi, FriendListDialog),
`libScePad`, `libScePlayGo`, `libScePosix`, `libSceRandom`, `libSceRtc`, `libSceSaveData`,
`libSceSaveDataDialog`, `libSceShaderBinary`, `libSceSharePlay`, `libSceSigninDialog`,
`libSceSsl`, `libSceSysmodule`, `libSceSystemService`, `libSceUserService`, `libSceVideoOut`,
`libSceVideoRecording`, `libSceVoice`, `libSceVoiceQoS`, `libkernel`, `libc`.

**Build provenance** (`PT_SCE_COMMENT`): `PATH0 = C:/metr/sfx/Binaries/Orbis/LTCG-BioGame.elf`.
So ME1's tree is `sfx` (ME2 is `sfx2`, ME3 is `sfx3` in their own binaries).

**Audio constraint found in the binary's strings:** *"Orbis HW output only supports 48000, with
7.1 channel or stereo."* The `libSceAudioOut` HLE must present exactly that.

## 4.1 Relocations: what the loader actually has to do

`tools/reloc_image.py` builds the guest image (41.4 MB mapped) and classifies every entry:

| Kind | Count | Consequence |
|---|---|---|
| `R_X86_64_RELATIVE` | **377,933** | self-relative: `*(base+off) = addend`. Applied offline; **no symbols, no HLE** |
| `R_X86_64_64` (symbol-based) | **2,960** | need symbol resolution — and **2,951 of them point to one NID** |
| JUMPREL (PLT) | **697** | 697 import call sites to patch with HLE trampolines |

The single hot symbol is `zr094EQ39Ww` = **`__cxa_pure_virtual`** (the C++ pure-virtual handler:
every abstract class's vtable slot points at it). So the symbol-relocation work is one trivial
function plus 9 stragglers.

**Implication for the plan:** the loader is *not* a relocation monster. It has to place 41.4 MB,
apply 377,933 identical self-relative writes (bulk, cache-friendly) and patch 697 PLT slots plus
2,960 import pointers, of which 702 distinct functions are real. The HLE effort is 702 NIDs, not
380k relocations — which is why the 60 fps CPU budget is about the lifter and the command
processor, not about dynamic linking.

## 5. What this changes in the plan

| Was | Now |
|---|---|
| "Extraction is `strip 0x160`" | rebuild from the block table; the stripper is only good for string hunting |
| "~58 modules" (string scan) | **108 needed modules / 57 import libraries** (dynamic table) |
| "imports not enumerable without a loader" | 702 NIDs enumerated; per-library attribution still open (Q-B) |
| "relocations ~23k" (from `PT_GNU_EH_FRAME` misread) | **380,893 RELA + 697 JUMPREL** - relocation handling is a first-class loader task |

## 6. Open questions

- **Q-A**: what do the five unmatched SELF blocks (`0x10840`, `0x1D00`, `0x240`, `0x4640`,
  `0x20`) carry? They may be SCE auth/module-param data the loader can ignore, but that needs
  proving by comparing against a title whose loader is known to work.
- **Q-B**: per-library NID counts. Import symbol names carry a `#<x>#<y>` suffix (40 distinct
  suffixes for 57 libraries), so the mapping is not a straight index. Two paths: decode the
  suffix encoding, or map NIDs through `ps4libdoc` and group by function-name prefix.
- **Q-C**: `libkernel` is imported as a module but not as a library in this list - confirm the
  syscall path the game uses (direct `syscall` instructions vs `libkernel` stubs).
- **Q-D**: `PT_GNU_EH_FRAME` is 0x87E3C bytes; the lifter needs it for C++ unwinding, which the
  PS4 code may exercise heavily in UE3. Test in E2.

## 7. Next steps

1. **E0**: devkitPro + ounce-devkit, Vulkan triangle on the console (blocked on tooling install).
2. **E1**: build shadPS4 on Windows, load `out/ME1.canonical.elf`, record how far ME1 gets.
3. **E2 +**: port `tools/ps4elf.py` to C++ as `loader/` with a fixture test that asserts the
   numbers in this report (108 / 57 / 702 / 380,893 / 697).
