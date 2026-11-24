"""Verify dedicated status from VMA itself and allocator-owned Vulkan callbacks."""
from pathlib import Path
import hashlib,json,os,statistics,subprocess,sys
r=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]).resolve();out.mkdir(exist_ok=False);u=Path('/home/icasula/e3-t5-f952-20261123/upstream')
sys.path.insert(0,str(r/'scripts'));from t8_vma_stats_overlay import generate_header
generate_header(u/'externals/vma/include/vk_mem_alloc.h',out/'vk_mem_alloc.h',r)
commands=[]
def run(c,label,env=None):
 c=list(map(str,c));p=subprocess.run(c,cwd=r,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120);(out/(label+'.log')).write_text(p.stdout);commands.append({'label':label,'command':c,'rc':p.returncode});(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');assert p.returncode==0,p.stdout[-3500:];return p.stdout
result={}
for mode,extra in [('O2',[]),('asan-ubsan',['-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie'])]:
 exe=out/mode;run(['g++','-std=c++20','-O2','-g',*extra,'-I'+str(out),'-I'+str(u/'externals/vulkan-headers/include'),r/'tests/vma_dedicated/query.cpp','-lvulkan','-o',exe],mode+'-compile')
 text=run([exe],mode+'-run',dict(os.environ,VK_ICD_FILENAMES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1'))
 assert 'VMA_DEDICATED_QUERY_AND_CALLBACK_COUNTS_PASS' in text
 data=[json.loads(l) for l in text.splitlines() if l.startswith('{')];cases={x['case']:x for x in data if 'case'in x};stages={x['stage']:x for x in data if 'stage'in x}
 assert cases['pooled_equal_size_offset_zero']['dedicatedMemory']==0 and cases['pooled_equal_size_offset_zero']['allocation_bytes']==cases['pooled_equal_size_offset_zero']['block_bytes']
 assert cases['automatic_policy_not_flag']['flags_requested']==0 and cases['automatic_policy_not_flag']['dedicatedMemory']==1
 assert cases['forced_dedicated']['dedicatedMemory']==1
 assert stages['two_pooled']['live_vulkan_memory']==1 and stages['two_pooled']['vma_allocations']==2
 assert stages['pooled_objects_freed_block_retained']['observed_frees']==0 and stages['pooled_objects_freed_block_retained']['vma_allocations']==0
 assert stages['all_resources_freed']['observed_allocations']==stages['all_resources_freed']['observed_frees']==3
 result[mode]={'records':data,'negative_flag_inference_detected':True,'negative_size_inference_detected':True}
# Public VMA query ABI compiled under the actual target component flags.
probe=out/'target-query.cpp';probe.write_text("""#include <vk_mem_alloc.h>
extern "C" int e2_vma_dedicated_contract_probe(VmaAllocator allocator,VmaAllocation allocation,VmaAllocationInfo2 *out) {
 vmaGetAllocationInfo2(allocator,allocation,out);
 return out->dedicatedMemory==VK_TRUE;
}
""")
base=r/'out/gc-series-binding-switch-20261124/commands.json'
c=list(json.loads(base.read_text())[0]['command']);c[c.index('-c')+1]=str(probe);c[c.index('-o')+1]=str(out/'target-query.o');run(c,'target-query')
dis=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d',out/'target-query.o'],text=True).lower();isa={n:dis.count(n) for n in ['tpidr_el0','tpidr2_el0','gcspr_el0','cntvct_el0','axflag','xaflag']};assert not any(isa.values())
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',out/'target-query.o'],text=True);assert ' U vmaGetAllocationInfo2' in nm
result['switch']={'isa':isa,'requires_vmaGetAllocationInfo2':True,'sha256':hashlib.sha256((out/'target-query.o').read_bytes()).hexdigest()}
(out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print('VMA_DEDICATED_REAL_QUERY_O2_ASAN_UBSAN_PASS')
