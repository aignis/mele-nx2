"""Compile VMA JSON, official backend and accepted point-2 hooks; no library/NRO."""
from pathlib import Path
import hashlib,json,shutil,subprocess,sys,os
r=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False);u=Path('/home/icasula/e3-t5-f952-20261123/upstream');commands=[]
def run(c,label,env=None):
 c=list(map(str,c));p=subprocess.run(c,cwd=r,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(out/(label+'.log')).write_text(p.stdout);commands.append({'command':c,'rc':p.returncode});(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');assert p.returncode==0,p.stdout[-4000:]
# Copy the immutable accepted point-2 generated sources, never E3's live overlay.
base=Path('/home/icasula/e1-buffer-fatal-final-20261124/overlay');p2=out/'point2'
for name in ['include','src']:shutil.copytree(base/name,p2/name)
for name in ['t8_buffer_fatal_diag.cpp','t8_buffer_fatal_diag.h','t8_oom_diag.cpp','t8_oom_diag.h']:
 expected=subprocess.check_output(['git','-C',str(r),'show','02cb8240:renderer/switch_videocore/diagnostics/'+name]);assert (p2/'include'/name).read_bytes()==expected,name
sys.path.insert(0,str(r/'scripts'));from t8_vma_dump_overlay import apply
apply(r,u,p2)
# Official E2 overlay supplies the backend's own coherent component headers.
official=out/'official';env=dict(os.environ,T8_OVERLAY_ROOT=str(official),T8_DRAIN_OVERLAY_INPUT=str(r/'scripts/t8_drain_overlay.py'),T8_DRAIN_LIBRARY='/home/icasula/e3-t8b-drain-v3-20261124/libshadps4_videocore_sw2.a');run(['python3','scripts/t8_prepare_overlay.py'],'official-overlay',env)
records=json.loads(subprocess.check_output(['git','-C',str(r),'show','02cb8240:docs/reports/buffer-fatal-stop-20261124/real-objects-commands.json'],text=True))
objects=[]
for label,c in records:
 if not label.startswith('switch-'):continue
 command=[x.replace(str(base),str(p2)) for x in c];obj=out/(label+'.o');command[command.index('-o')+1]=str(obj);run(command,label);objects.append(obj)
old=r/'out/memory-series-independent-20261124-delivery/switch';record=json.loads((old/'callback-commands.json').read_text());command=next(x['command'] for x in record if x['command'][x['command'].index('-c')+1].endswith('backend.cpp'));command=[x.replace(str(old),str(official)) for x in command];command[command.index('-o')+1]=str(out/'backend.o');run(command,'backend');objects.append(out/'backend.o')
# Same target flags, actual implementation macro configuration used by adapter.
vma_src=out/'vma.cpp';vma_src.write_text('#define VMA_IMPLEMENTATION\n#define VMA_STATIC_VULKAN_FUNCTIONS 0\n#define VMA_DYNAMIC_VULKAN_FUNCTIONS 0\n#include <vk_mem_alloc.h>\n');vma_command=command[:command.index('-c')]+['-c',str(vma_src),'-o',str(out/'vma.o')];run(vma_command,'vma');objects.append(out/'vma.o')
cflags=json.loads((r/'out/gc-trace-sink-switch-20261124/commands.json').read_text())
for name in ['lift_nro_io','lift_profile_integration']:
 c=list(next(x['command'] for x in cflags if '-c' in x['command'] and x['command'][x['command'].index('-c')+1].endswith(name+'.c')));c[c.index('-o')+1]=str(out/(name+'.o'));run(c,name);objects.append(out/(name+'.o'))
isa={};hashes={}
for p in objects:
 dis=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d',str(p)],text=True).lower();counts={name:dis.count(name) for name in ['tpidr_el0','tpidr2_el0','gcspr_el0','cntvct_el0','axflag','xaflag']};assert not any(counts.values()),(str(p),counts);isa[p.name]=counts;hashes[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
(out/'isa.json').write_text(json.dumps(isa,indent=2)+'\n');(out/'object-hashes.json').write_text(json.dumps(hashes,indent=2)+'\n')
symbols={}
for p in objects:
 symbols[p.name]=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(p)],text=True)
for name in ['t8_vma_json_init','t8_vma_json_detach','t8_vma_json_oom','lift_vma_json_sample','lift_vma_json_snapshot']:assert symbols['backend.o'].count(' T '+name+'\n')==1,name
assert ' U t8_vma_json_init\n' in symbols['switch-buffer.o'] and ' U t8_vma_json_oom\n' in symbols['switch-buffer.o']
assert ' U t8_vma_json_detach\n' in symbols['switch-vk_instance.o']
assert ' T vmaBuildStatsString\n' in symbols['vma.o']
(out/'symbol-audit.json').write_text(json.dumps({'backend_single_C_definitions':True,'buffer_fatal_and_init_references':True,'instance_detach_reference':True,'bounded_vma_provider':True},indent=2)+'\n')
text=(p2/'include/t8_buffer_fatal_diag.cpp').read_text();assert text.index('if (buffer_fatal_fd >= 0) (void)persist_fatal(line.data, line.n);')<text.index('t8_vma_json_oom(allocator,buffer->size,result)')<text.index('std::abort();')
(out/'scope.json').write_text(json.dumps({'point2_commit':'02cb824069019e112eeb34f2a28d73f02d9c7fda','point2_components':['buffer.cpp','vk_instance.cpp'],'backend_component':'official E2 overlay','abi_complete_archive':False,'minimum_before_json_before_abort':True,'no_library_or_nro':True},indent=2)+'\n');print('VMA_JSON_SIX_DEVKITA64_O2_OBJECTS_ISA_PASS MRS_TPIDR_EL0=0')
