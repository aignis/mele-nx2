"""Materialize the pinned coherent cut; replace only upstream x86 emission."""
from pathlib import Path
import subprocess, json, hashlib
ROOT=Path(__file__).resolve().parents[2]
O=Path('V:/masseffect/me1-sw2/out/t2112-portable-sharp-fetch')
if not O.exists() and str(ROOT).startswith('/'): O=Path('/mnt/v/masseffect/me1-sw2/out/t2112-portable-sharp-fetch')
OLD=O.parent/'t2107-sharp-fetch'
sha=lambda b:hashlib.sha256(b).hexdigest()
def materialize():
    O.mkdir(parents=True,exist_ok=True)
    U=OLD/'upstream/src'; C=O/'candidate'; rows=[]
    for p in U.rglob('*'):
        if p.is_file():
            d=C/p.relative_to(U); d.parent.mkdir(parents=True,exist_ok=True); d.write_bytes(p.read_bytes())
            rows.append(dict(path=str(p.relative_to(U)),sha256=sha(p.read_bytes())))
    path='shader_recompiler/ir/passes/flatten_extended_userdata_pass.cpp'
    up=(U/path).read_text(); portable=(ROOT/'third_party/shadps4_shader/src'/path).read_text()
    # Retain exactly upstream PassInfo, Get/SetFlatbufOffset and analysis after codegen.
    start=up.index('using namespace Shader;')
    pre='namespace {\n\n'+up[start:up.index('static bool ComputeOffset(Xbyak')]
    emitter=portable[portable.index('struct SrtEmitter'):portable.index('static bool IsReadConstSource')]
    a=emitter.index('    u16 ptr_slot = 0;'); b=emitter.index('    for (auto [src_off_dw, use]',a)
    emitter=emitter[:a]+emitter[b:]
    a=emitter.index('                if (ptr_slot == 0)'); b=emitter.index('                continue;',a)
    emitter=emitter[:a]+emitter[b:]
    # 0 is upstream's unknown marker, never allocate beyond the u16 field.
    emitter=emitter.replace('        if (src_off_dw.IsImmediate()) {','        if (pass_info.dst_off_dw == 0xffff) {\n            continue; // Leave offset unknown; no partial emission.\n        }\n        if (src_off_dw.IsImmediate()) {')
    emitter=emitter.replace('        // PS4Recomp: not an error by itself. A plain read with such an offset is done by the\n        // shader (LowerDynamicReadConst); a pointer read that way loses the reads through it\n        // (logged once per shader by VisitPointer).','        // Unsupported expressions remain unknown. The caller rolls back bytecode.')
    analysis=up[up.index('static bool IsReadConstSource'):up.index('\n#else\n')]
    includes=up[:up.index('#ifdef ARCH_X86_64')]
    includes='\n'.join(l for l in includes.splitlines() if not any(x in l for x in ['xbyak','common/arch.h','common/decoder.h','common/io_file.h','common/path_util.h','common/signal_context.h','core/emulator_settings.h','core/signals.h']))+'\n#include <magic_enum/magic_enum.hpp>\n\n'
    result=includes+pre+emitter+analysis
    assert not any(x in result for x in ['Xbyak','StorePtr','LowerDynamicReadConst','dynamic_reads','ptr_slot'])
    assert analysis in result and pre in result
    (C/path).write_text(result)
    srt=(ROOT/'third_party/shadps4_shader/src/shader_recompiler/ir/passes/srt.h').read_text()
    enum=srt[srt.index('enum class SrtOp'):srt.index('    // PS4Recomp: dst:')]+ '};\n'
    base=(ROOT/'renderer/base133/base/shader_recompiler/ir/passes/srt.h').read_text()
    a=base.index('enum class SrtOp'); b=base.index('\nvoid RunSrtProgram',a)
    base=base[:a]+'inline constexpr u32 SRT_PROGRAM_VERSION = 2;\n'+enum+base[b:]
    (C/'shader_recompiler/ir/passes/srt.h').write_text(base)
    record=dict(base_commit='17feab403969d90aca6a0e206d6b1325fe2f4a70',upstream_commit='1cf28cbc96c062a255e25f319026d1eb86721237',upstream_files=rows,analysis_byte_identical=True,pass_info_byte_identical=True,portable_source_sha256=sha(portable.encode()),candidate_sha256=sha(result.encode()),bytecode_version=2,production_modified=False,ready=False)
    (O/'materialization.json').write_text(json.dumps(record,indent=2)); print(json.dumps({k:v for k,v in record.items() if k!='upstream_files'}))
if __name__=='__main__': materialize()

