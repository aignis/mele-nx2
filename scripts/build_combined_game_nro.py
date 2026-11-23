"""Build a review-only Horizon runtime/corpus unit using the existing Switch pipeline (WSL)."""
import argparse,hashlib,json,os,shutil,subprocess,sys,re
from pathlib import Path
import cpu_abi,link_guard,check_nro
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stall-observer',action='store_true');p.add_argument('--hle-observer',action='store_true');a=p.parse_args()
if a.hle_observer and not a.stall_observer:p.error('--hle-observer requires --stall-observer')
root=Path(__file__).resolve().parents[1];out=a.out.resolve();out.mkdir(exist_ok=False,parents=True)
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git_head():
 dotgit=root/'.git'
 gitdir=dotgit.read_text().strip().removeprefix('gitdir: ') if dotgit.is_file() else str(dotgit)
 if re.match(r'^[A-Za-z]:/',gitdir):
  # Windows worktrees have Windows commondir paths; use their native Git.
  native=shutil.which('git.exe') or '/mnt/c/Program Files/Git/cmd/git.exe'
  winroot=subprocess.check_output(['wslpath','-w',str(root)],text=True).strip()
  return subprocess.check_output([native,'-C',winroot,'rev-parse','HEAD'],text=True).strip()
 return subprocess.check_output(['git','--git-dir='+gitdir,'rev-parse','HEAD'],cwd=root,text=True).strip()
base=root.parent/'cpu-link-fp-integrated';jt=root.parent/'jump-table-recovery';directed=root.parent/'runtime-thread-sd-review-v3'
old=json.loads((base/'guard-v2/link-manifest.json').read_text());oldwd=Path(old['cwd'])
inputs={}
for folder in ['runtime/switch/source','runtime/bare','runtime/host','scripts','out/lift-gen','out/pd3-gen','out/codex-imports/final']:
 for f in (root/folder).rglob('*'):
  if f.is_file() and f.suffix in ('.c','.cpp','.h','.S','.sed','.py'):
   inputs[str(f.relative_to(root))]=h(f)
inputs['runtime/switch/Makefile.runtime-lift']=h(root/'runtime/switch/Makefile.runtime-lift')
identity={'sources':inputs,'corpus_manifest':h(jt/'review-manifest.json'),'quota':1000}
if a.stall_observer:identity['diagnostic']='LIFT_STALL_OBSERVER-v1'
if a.hle_observer:identity['hle_observer']='LIFT_HLE_OBSERVER-v1'
build_id=('ME1-STALL-' if a.stall_observer else 'ME1-COMBINED-')+hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()[:16]
(out/'build-id.txt').write_text(build_id+'\n');build=out/'objects';build.mkdir();logs=out/'logs';logs.mkdir();commands=[]
def run(cmd,name,cwd=build,expect=0):
 cmd=list(map(str,cmd));commands.append({'cmd':cmd,'cwd':str(cwd),'log':name});r=subprocess.run(cmd,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(logs/(name+'.txt')).write_bytes(r.stdout)
 if r.returncode!=expect:raise RuntimeError((name,r.returncode,r.stdout[-1600:]))
 return r
# Preserve exact reviewed corpus order, replacing each object by the ABI-v2 JumpTables result.
paths=link_guard.verify.parse_rsp(base/'corpus.rsp');corpus=out/'corpus';corpus.mkdir();objects=[]
for path in paths:
 src=jt/'corpus-evaluation/on/objects'/Path(path).name;assert src.exists(),src
 dst=corpus/src.name;shutil.copyfile(src,dst);objects.append(dst)
assert len(objects)==466
rsp=out/'corpus.rsp';rsp.write_text('\n'.join('"'+str(x)+'"' for x in objects)+'\n')
# The PC corpus intentionally uses CNTVCT. Apply the existing Switch timer policy
# to code_006 only; every instruction other than these two MRS must stay identical.
source=jt/'corpus-evaluation/on/objects/code_006.s'
text=source.read_text();assert text.count('cntvct_el0')==2
switchasm=corpus/'code_006.s'
switchasm.write_bytes(subprocess.check_output(['sed','-f',str(root/'runtime/host/host_timer_patch.sed'),str(source)]))
run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-mcpu=cortex-a78c+crypto','-c',switchasm,'-o',corpus/'code_006.o'],'corpus-console-counter')
# Renderer and memory accounting objects stay exactly as linked in the historical candidate.
keep={'lift_render_job.o','lift_gfx.o','overlay.o','me1_replay.o','ouncevk_channel_tap.o','shadps4_formats.o','liverpool_to_vk.o','number_utils.o','shadps4_tiling.o','amdgpu_tiling.o','shadps4_rt.o','lift_guest_timing.o','lift_job_memory.o'}
oldobjs=[x for x in old['command'] if x.endswith('.o')];rebuild=[x for x in oldobjs if x not in keep]+['bare_guest_context.o','bare_guest_context_asm.o']
for name in keep:
 src=oldwd/name;assert h(src)==old['after']['files'][name]['sha256'];shutil.copyfile(src,build/name)
defines='-DLIFT_NOLOG -DLIFT_YIELD_QUOTA=1000 -DLIFT_COMBINED_REVIEW -DLIFT_BUILD_HASH="'+build_id+'"'
# Make passes CFLAGS through a shell, retain quotes at that boundary.
if a.stall_observer:defines+=' -DLIFT_STALL_OBSERVER'
if a.hle_observer:defines+=' -DLIFT_HLE_OBSERVER'
defines=defines.replace('"','\\"')
run(['make','-j8','-f',root/'runtime/switch/Makefile.runtime-lift','TOPDIR='+str(root/'runtime/switch'),'DEPSDIR='+str(build),'BUILD='+build.name,'GFX=1','GFX_TARGET='+build_id,'HEAP=1','NORING=1','SPIN_YIELD=0','CORPUS_RSP='+str(rsp),'DEFINES='+defines,'DUMP_ME1=/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1']+rebuild,'compile')
abi=cpu_abi.require(objects+[build/'bare_guest_context.o',build/'bare_guest_context_asm.o']);(out/'cpu-abi.json').write_text(json.dumps(abi,indent=2))
cmd=[]
for x in old['command']:
 if x.startswith('-Wl,-Map,'):x='-Wl,-Map,'+str(out/'final.map')
 elif x.startswith('@'):x='@'+str(rsp)
 elif x==str(base/'libgcn_unique.a'):
  shutil.copyfile(x,out/'libgcn_unique.a');x=str(out/'libgcn_unique.a')
 elif x==old['elf']['path']:x=str(out/'candidate.elf')
 cmd.append(x)
idx=cmd.index('bare_guest_call.o');cmd[idx:idx]=['bare_guest_context.o','bare_guest_context_asm.o']
run(cmd,'plan-link');shutil.copyfile(out/'final.map',out/'plan.map')
snap=link_guard.snapshot(out/'plan.map',rsp,build);policy={'files':{k:v['sha256'] for k,v in snap['files'].items()},'members':snap['members'],'cpu_abi':cpu_abi.ABI_ID.decode()};(out/'policy.json').write_text(json.dumps(policy,indent=2))
run(['python3',root/'scripts/link_guard.py','--plan-map',out/'plan.map','--map',out/'final.map','--rsp',rsp,'--policy',out/'policy.json','--manifest',out/'link-manifest.json','--elf',out/'candidate.elf','--']+cmd,'guarded-link')
run(['python3',root/'scripts/patch_replay_libgcc.py',out/'candidate.elf',out/'candidate-nx2.elf'],'libgcc-patch')
run(['nacptool','--create',build_id,'me1-sw2','review',out/'candidate.nacp'],'nacp')
delivery=out/'delivery/switch';delivery.mkdir(parents=True);nro=delivery/(build_id+'.nro')
run(['elf2nro',out/'candidate-nx2.elf',nro,'--nacp='+str(out/'candidate.nacp')],'elf2nro')
checks=check_nro.check_nro(str(nro))+check_nro.check_elf(str(out/'candidate.elf'));assert not any(x.verdict=='FAIL' for x in checks)
(out/'static-checks.json').write_text(json.dumps([{'name':x.name,'verdict':x.verdict,'detail':x.detail} for x in checks],indent=2))
header=hashlib.sha256(nro.read_bytes()[:128]).hexdigest();(out/'header.sha256').write_text(header+'\n')
run(['python3',root/'scripts/postlink.py','--elf',out/'candidate.elf','--nro',nro,'--map',out/'final.map','--rsp',rsp,'--link-manifest',out/'link-manifest.json','--header-sha256',header,'--patch','libgcc','--out',out/'postlink.json'],'postlink')
# Actual linked runtime call order / identity and emitted accessor checks.
run(['python3',root/'scripts/check_guest_accessor_static.py','--linux',jt/'corpus-evaluation/on/link-ordered/lift-host','--switch',out/'candidate.elf','--out',out/'accessor.json'],'accessor',root)
run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-an',out/'candidate.elf'],'symbols')
run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d','--disassemble=runtime_thread',out/'candidate.elf'],'runtime-thread-disasm')
text=(logs/'runtime-thread-disasm.txt').read_text();assert text.index('<me1_threads_activate_main>')<text.index('<call_guest_prologue>')
assert b'consoleInit' not in subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(out/'candidate.elf')])
origins={'corpus':{x.name:{'source':str(jt/'corpus-evaluation/on/objects'/x.name),'sha256':h(x),'pc_source_sha256':h(jt/'corpus-evaluation/on/objects'/x.name),'console_timer_reassembled':x.name=='code_006.o'} for x in objects},'preserved_objects':{x:h(build/x) for x in sorted(keep)}}
(out/'object-origins.json').write_text(json.dumps(origins,indent=2))
# Snapshot sources, generated adapters and prerequisite identities; no historical file is changed.
sources=out/'sources';sources.mkdir()
for rel,digest in inputs.items():
 src=root/rel;assert h(src)==digest;dst=sources/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
for f in build.iterdir():
 if f.suffix in ('.c','.S','.d','.txt'):shutil.copyfile(f,sources/f.name)
manifest={'build_id':build_id,'git':git_head(),'sources':inputs,'commands':commands,'quota':1000,'spin_yield':0,'liveness':'on','renderer':'historical linked objects unchanged','nro':{'path':str(nro),'sha256':h(nro)},'jump_tables_commit':'22786c64418cfda61c44bbfc6aea6abd336e2d7f','prerequisites':{str(f):h(f) for f in [jt/'review-manifest.json',directed/'review-manifest.json',base/'guard-v2/link-manifest.json']},'transferred':False,'promoted':False,'stall_observer':a.stall_observer,'hle_observer':a.hle_observer}
(out/'build-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('COMBINED_BUILD_PASS',build_id,h(nro),flush=True)
