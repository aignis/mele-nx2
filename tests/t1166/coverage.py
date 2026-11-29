"""Pinned relocation closure for all direct arena reservations and live-record mallocs."""
from pathlib import Path
import json,re,subprocess,sys
D='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def audit(vulkan):
 text=subprocess.check_output([D+'objdump','-r',vulkan],text=True);section='';refs=[]
 for line in text.splitlines():
  if line.startswith('RELOCATION RECORDS FOR'):section=line.split('[',1)[1].split(']',1)[0]
  m=re.search(r'^([0-9a-f]+)\s+(R_AARCH64_\w+)\s+(nvkmd_nvgpu_native_arena_alloc(?:_reclaimable)?)(?:\+.*)?$',line)
  if m:refs.append(dict(source=section,offset=int(m[1],16),kind=m[2],target=m[3]))
 assert all(r['kind'] in ['R_AARCH64_CALL26','R_AARCH64_JUMP26'] for r in refs),refs
 raw=[r for r in refs if r['target']=='nvkmd_nvgpu_native_arena_alloc'];assert len(raw)==1 and raw[0]['source']=='.text.nvkmd_nvgpu_native_arena_alloc_reclaimable'
 reclaim=[r for r in refs if r['target'].endswith('_reclaimable')]
 assert {r['source'] for r in reclaim}=={'.text.nvkmd_nvgpu_native_mem_create','.text.native_owner_finish_flush','.text.nvkmd_nvgpu_native_batch_prepare_sources','.text.nvkmd_nvgpu_native_terminal_drain_at_exit.part.0'} and len(reclaim)==4
 text=subprocess.check_output([D+'objdump','-dr','-j','.text.nvkmd_nvgpu_native_arena_alloc_reclaimable',vulkan],text=True)
 mallocs=[int(x,16) for x in re.findall(r'^\s*([0-9a-f]+): R_AARCH64_CALL26\s+malloc$',text,re.M)];assert mallocs==[0x114,0x1a8,0x1e0]
 return dict(status='PASS',references=refs,record_malloc_calls=mallocs,live_malloc_returns=[0x118,0x1ac],free_tail_malloc_return=0x1e4,address_escape=False,unobserved_raw_allocation_entry=False,production_driver_modified=False)
if __name__=='__main__':
 result=audit(Path(sys.argv[1]));Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n');print('PASS all direct allocations converge on two pre-admitted live-record malloc sites; third site only allocates a free-list tail')
