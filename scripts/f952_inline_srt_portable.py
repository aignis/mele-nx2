"""Reuse the upstream inline flattening/GVN pass without its x86 SRT JIT scaffold."""
def body(text,signature):
 start=text.index(signature);brace=text.index('{',start);depth=1;end=brace+1
 while depth:
  depth+=(text[end]=='{')-(text[end]=='}');end+=1
 return text[start:end]

def portable(original):
 # The existing inline boundary first rejects roots requiring a guest pointer walker.
 # Keep PassInfo and FlattenExtendedUserdataPass byte-for-byte; only platform scaffolding
 # and GenerateSrtProgram are replaced. No host ISA code or SRT fallback is generated.
 state=body(original,'struct PassInfo {')+';'
 flatten=body(original,'void FlattenExtendedUserdataPass(')
 return '''// SPDX-License-Identifier: GPL-2.0-or-later
#include <unordered_map>
#include <stdexcept>
#include <boost/container/flat_map.hpp>
#include "common/logging/log.h"
#include "shader_recompiler/info.h"
#include "shader_recompiler/ir/breadth_first_search.h"
#include "shader_recompiler/ir/opcodes.h"
#include "shader_recompiler/ir/passes/srt.h"
#include "shader_recompiler/ir/program.h"
#include "shader_recompiler/ir/reg.h"
#include "shader_recompiler/ir/srt_gvn_table.h"
#include "shader_recompiler/ir/value.h"
namespace {using namespace Shader;
'''+state+'''
static void GenerateSrtProgram(Shader::Info&,PassInfo& info){
 if(!info.srt_roots.empty())throw std::runtime_error("SRT indirect roots outside frozen inline cut");
}
}
namespace Shader {PFN_SrtWalker RegisterWalkerCode(const u8*,size_t){throw std::runtime_error("SRT executable code outside frozen inline cut");}}
namespace Shader::Optimization {
'''+flatten+'\n}\n'
