"""Idempotent hooks on the effective 87 compiler tree; no meta layout changes."""
from pathlib import Path
import shutil

def generate(tree,project,pristine=None):
 tree=Path(tree);project=Path(project)
 shutil.copy2(project/'renderer/switch_videocore/include/t1059_shader_capture.h',tree/'t1059_shader_capture.h')
 def edit(rel,fn):
  p=tree/rel
  if not p.exists() and (tree.parent/'src'/rel).exists():p=tree.parent/'src'/rel
  if p.exists():s=p.read_text()
  else:
   assert pristine is not None, rel
   s=(Path(pristine)/'src'/rel).read_text()
   p=tree/rel if rel.endswith('.h') else tree.parent/'src'/rel
   p.parent.mkdir(parents=True,exist_ok=True)
  if 'T1059' not in s:p.write_text('#include "t1059_shader_capture.h"\n'+fn(s))
 def pipeline(s):
  needle='    auto runtime_info = BuildRuntimeInfo(stage, l_stage);'
  assert s.count(needle) in (1,2)
  s=s.replace(needle,'    T1059::Context capture(params.code.data(), params.code.size_bytes(), params.user_data.data(), params.user_data.size_bytes(), params.Base(), &profile, sizeof(profile));\n'+needle)
  needle='        RegisterShaderMeta(info, spec.fetch_shader_data, spec, perm_hash, perm_idx);'
  assert s.count(needle) in (1,2)
  s=s.replace(needle,'        if (capture.enabled) {\n            auto exact_spec = Shader::StageSpecialization(new_info, runtime_info, profile, spec.start);\n            Serialization::Archive old_ar, new_ar;\n            info.Serialize(old_ar); new_info.Serialize(new_ar);\n            if (!(exact_spec == spec) || old_ar.TakeOff() != new_ar.TakeOff())\n                capture.Fail("translated inputs disagree with registered meta");\n        }\n'+needle)
  s=s.replace('    DumpShader(code, info.pgm_hash, info.stage, perm_idx, \"bin\");', '    if (T1059::current) T1059::current->translation=true;\n    DumpShader(code, info.pgm_hash, info.stage, perm_idx, \"bin\");')
  return '#include "common/serdes.h"\n'+s
 edit('video_core/renderer_vulkan/vk_pipeline_cache.cpp',pipeline)
 def fetch(s):
  needle='        data.size += inst.length;'
  assert s.count(needle) in (1,2)
  return s.replace(needle,needle+'\n        if (data.size > 65536 && T1059::current) T1059::current->Fail("fetch limit");')
 edit('shader_recompiler/frontend/fetch_shader.cpp',fetch)
 def decoder(s):
  def record(n):
   return ('\n#ifdef __SWITCH__\n        if (T1059::current) {\n'
           '            const auto address = T8::GuestOffset(m_ptr);\n'
           '            if (address < T8::guest_size) {\n'
           '                if (!T8::Mapped(address, '+str(n)+')) T1059::current->Fail("unvalidated decoder read");\n'
           '                else T1059::Record(address, &value, '+str(n)+', true, 1);\n'
           '            }\n        }\n#endif\n')
  s=s.replace('        return m_ptr[id];','        const u32 value = m_ptr[id];'+record(4).replace('GuestOffset(m_ptr)', 'GuestOffset(m_ptr + id)')+'        return value;')
  assert 'return *(m_ptr++);' in s
  s=s.replace('        return *(m_ptr++);','        const u32 value = *m_ptr;'+record(4)+'        ++m_ptr;\n        return value;')
  s=s.replace('        const u64 value = *(u64*)m_ptr;','        const u64 value = *(u64*)m_ptr;'+record(8))
  return s
 edit('shader_recompiler/frontend/decode.h',decoder)
